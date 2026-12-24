from pydantic import ValidationError
import pytest

from app.application.dtos.auth_dto import LoginRequestDTO, RegisterRequestDTO
from app.domain.entities.user import User
from app.infrastructure.auth.password import get_password_hash, verify_password
from app.infrastructure.config.settings import Settings
from app.infrastructure.database import get_session_factory
from app.main import app


def test_openapi_contract_is_typed_and_public():
    schema = app.openapi()
    paths = schema["paths"]
    models = schema["components"]["schemas"]
    assert set(models["CurrentUserResponseDTO"]["properties"]) == {"id", "name", "email"}
    assert models["RegisterRequestDTO"]["properties"]["password"]["writeOnly"]
    assert not models["RegisterRequestDTO"]["properties"]["password"].get("default")
    register = paths["/api/v1/auth/register"]["post"]["responses"]
    login = paths["/api/v1/auth/login"]["post"]["responses"]
    logout = paths["/api/v1/auth/logout"]["post"]["responses"]
    me = paths["/api/v1/auth/me"]["get"]["responses"]
    assert {"201", "409", "422"} <= register.keys()
    assert {"204", "401", "422"} <= login.keys()
    assert {"204"} <= logout.keys()
    assert {"200", "401"} <= me.keys()
    for response in (register["201"], me["200"]):
        assert response["content"]["application/json"]["schema"]["$ref"].endswith(
            "/CurrentUserResponseDTO"
        )
    assert "content" not in login["204"]
    assert "content" not in logout["204"]


def test_password_and_hash_are_omitted_from_repr_and_validation_exception():
    password = "private-password-never-log"
    dto = RegisterRequestDTO(name="Pessoa", email="person@example.com", password=password)
    assert password not in repr(dto)
    assert password not in repr(LoginRequestDTO(email=dto.email, password=password))
    assert password not in repr(User(1, dto.name, dto.email, password))
    with pytest.raises(ValidationError) as exc:
        RegisterRequestDTO(name="Pessoa", email="person@example.com", password=password * 4)
    assert password not in str(exc.value)


@pytest.mark.parametrize(
    "settings",
    [
        {"jwt_cookie_secure": False},
        {"jwt_cookie_samesite": "none"},
    ],
)
def test_production_rejects_insecure_session_settings(settings):
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret="production-like-test-secret-never-used",
            **settings,
        )



def test_password_helper_never_truncates_even_outside_http():
    password = "é" * 36
    hashed = get_password_hash(password)
    assert verify_password(password, hashed)
    assert not verify_password(password + "x", hashed)
    with pytest.raises(ValueError):
        get_password_hash(password + "x")



def test_database_session_factory_hides_bind_parameters():
    get_session_factory.cache_clear()
    factory = get_session_factory()
    engine = factory.kw["bind"]
    try:
        assert engine.hide_parameters
    finally:
        engine.dispose()
        get_session_factory.cache_clear()
