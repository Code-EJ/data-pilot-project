from collections.abc import Iterator
from datetime import datetime, timezone
from unittest.mock import patch

import jwt
import pytest
import sqlalchemy as sa
from fastapi import Depends
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import current_user, get_uow
from app.application.dtos.auth_dto import LoginRequestDTO
from app.application.services.login_service import LoginService
from app.application.services.current_user_service import CurrentUserService
from app.domain.entities.user import User
from app.domain.exceptions import InvalidCredentialsException, UserNotFoundException
from app.infrastructure.auth.jwt import create_access_token, decode_access_token
from app.infrastructure.auth.password import (
    get_password_hash,
    simulate_password_verification,
    verify_password,
)
from app.infrastructure.config.settings import get_settings
from app.infrastructure.repositories.in_memory_user_repository import (
    InMemoryUserRepository,
)
from app.infrastructure.uow import SqlAlchemyUnitOfWork
from app.main import app
from tests.fakes.uow_fake import FakeUnitOfWork


@pytest.fixture
def password_hash_test() -> str:
    return get_password_hash("senha_secreta_123")


@pytest.fixture
def active_user(password_hash_test: str) -> User:
    return User(
        id=7,
        name="Marina Alves",
        email="usuario.ativo@exemplo.com",
        password_hash=password_hash_test,
    )


@pytest.fixture
def fake_uow(active_user: User) -> FakeUnitOfWork:
    return FakeUnitOfWork(users=InMemoryUserRepository([active_user]))


@pytest.fixture
def login_service(fake_uow: FakeUnitOfWork) -> LoginService:
    return LoginService(uow=fake_uow)


@pytest.fixture
def auth_client(fake_uow: FakeUnitOfWork) -> Iterator[TestClient]:
    if not any(getattr(route, "path", None) == "/api/v1/protected-test" for route in app.routes):
        @app.get("/api/v1/protected-test")
        def protected_test_route(user_id: int = Depends(current_user)):
            return {"user_id": user_id}

    app.dependency_overrides[get_uow] = lambda: fake_uow
    with TestClient(app, base_url="https://testserver") as client:
        yield client
    app.dependency_overrides.clear()


class TestLoginRequestDTO:
    def test_valid_payload_instantiation(self) -> None:
        dto = LoginRequestDTO(email="usuario@exemplo.com", password="minha_senha_forte")
        assert dto.email == "usuario@exemplo.com"
        assert dto.password == "minha_senha_forte"

    def test_email_normalization_strip_and_lower(self) -> None:
        raw_email = "   UsUaRiO.TeStE@ExEmPlo.CoM.BR   "
        dto = LoginRequestDTO(email=raw_email, password="123")
        assert dto.email == "usuario.teste@exemplo.com.br"

    def test_invalid_email_format_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            LoginRequestDTO(email="email_invalido_sem_arroba", password="123")

    def test_empty_password_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            LoginRequestDTO(email="user@example.com", password="")

    def test_password_not_exposed_in_repr_or_str(self) -> None:
        dto = LoginRequestDTO(email="user@example.com", password="minha_senha_ultra_secreta")
        assert "minha_senha_ultra_secreta" not in repr(dto)
        assert "minha_senha_ultra_secreta" not in str(dto)


class TestSecurityAndJwt:
    def test_verify_password_matches(self) -> None:
        raw = "minhasenha123"
        pwd_hash = get_password_hash(raw)
        assert verify_password(raw, pwd_hash) is True
        assert verify_password("outrasenha", pwd_hash) is False

    def test_simulate_password_verification_runs_dummy_verify(self) -> None:
        result = simulate_password_verification()
        assert isinstance(result, bool)

    def test_create_access_token_payload_and_expiration(self) -> None:
        settings = get_settings()
        token = create_access_token(42)
        assert decode_access_token(token) == 42

        decoded = jwt.decode(token, key=settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        assert set(decoded.keys()) == {"sub", "exp"}
        assert decoded["sub"] == "42"

        now_ts = datetime.now(timezone.utc).timestamp()
        assert abs(decoded["exp"] - (now_ts + settings.jwt_expiration_seconds)) < 10


class TestLoginService:
    def test_authenticate_success(self, login_service: LoginService) -> None:
        dto = LoginRequestDTO(email="usuario.ativo@exemplo.com", password="senha_secreta_123")
        token = login_service.authenticate(dto)
        assert decode_access_token(token) == 7

    def test_authenticate_user_not_found_calls_simulate_and_raises_401(
        self, login_service: LoginService
    ) -> None:
        dto = LoginRequestDTO(email="inexistente@exemplo.com", password="qualquer_senha")

        with patch("app.application.services.login_service.simulate_password_verification") as mock_sim:
            with pytest.raises(InvalidCredentialsException) as exc_info:
                login_service.authenticate(dto)

            mock_sim.assert_called_once()
            assert exc_info.value.status_code == 401
            assert exc_info.value.code == "unauthorized"
            assert exc_info.value.message == "Credenciais inválidas"

    def test_authenticate_user_without_hash_calls_simulate_and_raises_401(self) -> None:
        user_no_hash = User(
            id=9,
            name="Sem Hash",
            email="sem.hash@exemplo.com",
            password_hash="",
        )
        service = LoginService(uow=FakeUnitOfWork(users=InMemoryUserRepository([user_no_hash])))
        dto = LoginRequestDTO(email="sem.hash@exemplo.com", password="qualquer_senha")

        with patch("app.application.services.login_service.simulate_password_verification") as mock_sim:
            with pytest.raises(InvalidCredentialsException) as exc_info:
                service.authenticate(dto)

            mock_sim.assert_called_once()
            assert exc_info.value.status_code == 401
            assert exc_info.value.message == "Credenciais inválidas"

    def test_authenticate_wrong_password_raises_same_401(
        self, login_service: LoginService
    ) -> None:
        dto = LoginRequestDTO(email="usuario.ativo@exemplo.com", password="senha_incorreta_xyz")

        with pytest.raises(InvalidCredentialsException) as exc_info:
            login_service.authenticate(dto)

        assert exc_info.value.status_code == 401
        assert exc_info.value.code == "unauthorized"
        assert exc_info.value.message == "Credenciais inválidas"

    def test_uow_lifecycle_no_autocommit_on_read_and_rollback_on_error(
        self, login_service: LoginService, fake_uow: FakeUnitOfWork
    ) -> None:
        dto = LoginRequestDTO(email="usuario.ativo@exemplo.com", password="senha_secreta_123")
        login_service.authenticate(dto)

        assert fake_uow.commited is False
        assert fake_uow.rollbacked is False

        with patch.object(fake_uow.users, "get_by_email", side_effect=RuntimeError("db failure")):
            with pytest.raises(RuntimeError):
                login_service.authenticate(dto)

        assert fake_uow.rollbacked is True

    def test_sqlalchemy_uow_user_repository_integration(self, password_hash_test: str) -> None:
        engine = create_engine("sqlite+pysqlite:///:memory:")
        metadata = sa.MetaData()
        users = sa.Table(
            "users",
            metadata,
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("name", sa.Text, nullable=False),
            sa.Column("email", sa.Text, nullable=False, unique=True),
            sa.Column("password_hash", sa.Text, nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        metadata.create_all(engine)

        with engine.begin() as conn:
            conn.execute(
                users.insert().values(
                    id=15,
                    name="Usuário SQL",
                    email="sql.user@exemplo.com",
                    password_hash=password_hash_test,
                )
            )

        session_factory = sessionmaker(bind=engine, expire_on_commit=False)
        service = LoginService(uow=SqlAlchemyUnitOfWork(session_factory))
        token = service.authenticate(
            LoginRequestDTO(email="  SQL.USER@EXEMPLO.COM  ", password="senha_secreta_123")
        )
        assert decode_access_token(token) == 15
        engine.dispose()

class TestCurrentUserService:
    def test_get_current_user_returns_user_data(
        self, fake_uow: FakeUnitOfWork
    ) -> None:
        service = CurrentUserService(uow=fake_uow)

        result = service.get_current_user(user_id=7)

        assert result.id == 7
        assert result.name == "Marina Alves"
        assert result.email == "usuario.ativo@exemplo.com"
        assert not hasattr(result, "password_hash")

    def test_get_current_user_not_found_raises_exception(self) -> None:
        service = CurrentUserService(uow=FakeUnitOfWork())

        with pytest.raises(UserNotFoundException) as exc_info:
            service.get_current_user(user_id=999)

        assert exc_info.value.status_code == 401
        assert exc_info.value.code == "unauthorized"

class TestAuthEndpoint:
    def test_login_endpoint_success_returns_204_and_cookie(
        self, auth_client: TestClient
    ) -> None:
        settings = get_settings()
        payload = {
            "email": "   UsUaRiO.AtIvO@ExEmPlO.cOm   ",
            "password": "senha_secreta_123",
        }
        response = auth_client.post("/api/v1/auth/login", json=payload)

        assert response.status_code == 204
        assert response.content == b""
        assert settings.jwt_cookie_name in response.cookies

        cookie_value = response.cookies[settings.jwt_cookie_name]
        assert cookie_value != ""
        assert decode_access_token(cookie_value) == 7

        set_cookie_header = response.headers.get("set-cookie", "")
        assert f"{settings.jwt_cookie_name}=" in set_cookie_header
        assert "HttpOnly" in set_cookie_header
        assert "Max-Age=28800" in set_cookie_header
        assert "Path=/" in set_cookie_header
        assert "SameSite=lax" in set_cookie_header
        assert "Secure" in set_cookie_header

    def test_login_endpoint_user_not_found_and_wrong_password_return_same_401(
        self, auth_client: TestClient
    ) -> None:
        settings = get_settings()
        res_not_found = auth_client.post(
            "/api/v1/auth/login",
            json={"email": "nao_existe@exemplo.com", "password": "senha_qualquer"},
        )
        res_wrong_pwd = auth_client.post(
            "/api/v1/auth/login",
            json={"email": "usuario.ativo@exemplo.com", "password": "senha_errada_total"},
        )

        for response in (res_not_found, res_wrong_pwd):
            assert response.status_code == 401
            assert response.json() == {
                "code": "unauthorized",
                "message": "Credenciais inválidas",
            }
            assert settings.jwt_cookie_name not in response.cookies

    def test_login_endpoint_invalid_body_returns_standard_422(
        self, auth_client: TestClient
    ) -> None:
        response = auth_client.post(
            "/api/v1/auth/login",
            json={"email": "email-invalido", "password": "123"},
        )
        assert response.status_code == 422
        data = response.json()
        assert data["code"] == "validation_error"
        assert "email" in data["fields"]

    def test_cookie_secure_respects_environment_variable(
        self, fake_uow: FakeUnitOfWork, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("JWT_COOKIE_SECURE", "false")
        get_settings.cache_clear()
        app.dependency_overrides[get_uow] = lambda: fake_uow
        try:
            with TestClient(app) as client:
                res = client.post(
                    "/api/v1/auth/login",
                    json={"email": "usuario.ativo@exemplo.com", "password": "senha_secreta_123"},
                )
                assert res.status_code == 204
                set_cookie_header = res.headers.get("set-cookie", "")
                assert "Secure" not in set_cookie_header
        finally:
            app.dependency_overrides.clear()
            get_settings.cache_clear()

    def test_end_to_end_login_and_protected_route_access(
        self, auth_client: TestClient
    ) -> None:
        settings = get_settings()
        unauthorized_res = auth_client.get("/api/v1/protected-test")
        assert unauthorized_res.status_code == 401
        assert unauthorized_res.json() == {"code": "unauthorized", "message": "Unauthorized"}

        login_res = auth_client.post(
            "/api/v1/auth/login",
            json={"email": "usuario.ativo@exemplo.com", "password": "senha_secreta_123"},
        )
        assert login_res.status_code == 204
        assert settings.jwt_cookie_name in login_res.cookies

        protected_res = auth_client.get("/api/v1/protected-test")
        assert protected_res.status_code == 200
        assert protected_res.json() == {"user_id": 7}

    def test_protected_route_with_invalid_cookie_returns_401(
        self, auth_client: TestClient
    ) -> None:
        settings = get_settings()
        auth_client.cookies.set(settings.jwt_cookie_name, "invalid.jwt.token")
        response = auth_client.get("/api/v1/protected-test")
        assert response.status_code == 401
        assert response.json() == {"code": "unauthorized", "message": "Unauthorized"}

    def test_me_endpoint_returns_authenticated_user_data(
        self, auth_client: TestClient
    ) -> None:
        login_response = auth_client.post(
            "/api/v1/auth/login",
            json={
                "email": "usuario.ativo@exemplo.com",
                "password": "senha_secreta_123",
            },
        )
        assert login_response.status_code == 204

        response = auth_client.get("/api/v1/auth/me")

        assert response.status_code == 200
        assert response.json() == {
            "id": 7,
            "name": "Marina Alves",
            "email": "usuario.ativo@exemplo.com",
        }
        assert "password_hash" not in response.json()


    def test_me_endpoint_without_cookie_returns_401(
        self, auth_client: TestClient
    ) -> None:
        response = auth_client.get("/api/v1/auth/me")

        assert response.status_code == 401
        assert response.json() == {
            "code": "unauthorized",
            "message": "Unauthorized",
        }


    def test_me_endpoint_with_invalid_cookie_returns_401(
        self, auth_client: TestClient
    ) -> None:
        settings = get_settings()
        auth_client.cookies.set(settings.jwt_cookie_name, "invalid.jwt.token")

        response = auth_client.get("/api/v1/auth/me")

        assert response.status_code == 401
        assert response.json() == {
            "code": "unauthorized",
            "message": "Unauthorized",
        }
