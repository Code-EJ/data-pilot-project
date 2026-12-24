"""Sprint 2: persistência e contrato HTTP contra migrations reais do PostgreSQL."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import jwt
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError

from app.domain.exceptions import DuplicateEmailException
from app.infrastructure.auth.jwt import create_access_token
from app.infrastructure.auth.password import get_password_hash, verify_password
from app.infrastructure.config.settings import get_settings
from app.infrastructure.models import UserModel
from app.infrastructure.repositories.sqlalchemy_user_repository import (
    SqlAlchemyUserRepository,
)
from app.infrastructure.uow import SqlAlchemyUnitOfWork

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
LOGOUT = "/api/v1/auth/logout"
PASSWORD = "segredo fictício de teste"


def _payload(email="pessoa-auth@example.com", password=PASSWORD, name="  Pessoa Teste  "):
    return {"name": name, "email": email, "password": password}


def _count_users(db_session_factory):
    with db_session_factory() as session:
        return session.scalar(select(func.count()).select_from(UserModel))


def test_repository_insert_lookup_and_case_insensitive_conflict(db_session_factory):
    password_hash = get_password_hash(PASSWORD)
    with SqlAlchemyUnitOfWork(db_session_factory) as uow:
        created = uow.users.add(
            name="Pessoa", email="  USER@Example.COM   ", password_hash=password_hash
        )
        uow.commit()

    assert created.id > 0
    assert created.created_at is not None
    with SqlAlchemyUnitOfWork(db_session_factory) as uow:
        assert uow.users.get_by_id(created.id) == created
        assert uow.users.get_by_id(created.id + 1) is None
        assert uow.users.get_by_email(" USER@EXAMPLE.COM ") == created
        assert created.email == "user@example.com"
        assert created.password_hash == password_hash
        assert verify_password(PASSWORD, created.password_hash)

    with pytest.raises(DuplicateEmailException):
        with SqlAlchemyUnitOfWork(db_session_factory) as uow:
            uow.users.add(name="Duplicada", email="user@example.com", password_hash=password_hash)
            uow.commit()
    assert _count_users(db_session_factory) == 1


def test_legacy_email_casing_and_whitespace_is_recognized(db_session_factory):
    with db_session_factory.begin() as session:
        session.execute(text(
            "INSERT INTO users(name,email,password_hash) "
            "VALUES ('Legacy', ' MIXED@Example.com ', 'hash')"
        ))
    with SqlAlchemyUnitOfWork(db_session_factory) as uow:
        assert uow.users.get_by_email("mixed@example.com").name == "Legacy"
        with pytest.raises(DuplicateEmailException):
            uow.users.add(name="New", email="MIXED@example.com", password_hash="hash")
    assert _count_users(db_session_factory) == 1


def test_register_persists_hash_returns_only_public_fields(client, db_session_factory):
    response = client.post(REGISTER, json=_payload("  PERSON@EXAMPLE.COM  "))
    assert response.status_code == 201
    public = response.json()
    assert set(public) == {"id", "name", "email"}
    assert public["name"] == "Pessoa Teste"
    assert public["email"] == "person@example.com"
    assert PASSWORD not in response.text
    assert "set-cookie" not in response.headers
    with db_session_factory() as session:
        row = session.get(UserModel, public["id"])
        assert row.email == public["email"]
        assert row.password_hash != PASSWORD
        assert verify_password(PASSWORD, row.password_hash)
        assert row.password_hash not in response.text
        assert not session.scalar(text("SELECT count(*) FROM organizations"))
        assert not session.scalar(text("SELECT count(*) FROM memberships"))

    duplicate = client.post(REGISTER, json=_payload("PERSON@example.com"))
    assert duplicate.status_code == 409
    assert duplicate.json() == {
        "code": "conflict", "message": "Este e-mail já está cadastrado."
    }
    assert _count_users(db_session_factory) == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "  "),
        ("name", "A" * 121),
        ("name", "Pessoa\x00Teste"),
        ("email", "not-an-email"),
        ("password", "abcdefg"),
        ("password", "a" * 73),
        ("password", "😀" * 19),
        ("password", "not-a-nul\x00"),
    ],
)
def test_invalid_register_payload_does_not_persist(client, db_session_factory, field, value):
    payload = {**_payload(), field: value}
    response = client.post(REGISTER, json=payload)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert field in response.json()["fields"]
    if field == "password":
        assert value not in response.text
    assert _count_users(db_session_factory) == 0


def test_concurrent_register_conflict_is_mapped_by_database_constraint(
    client, db_session_factory, monkeypatch
):
    # Deterministic race: both transactions finish the SELECT before either
    # inserts. Only the PG unique constraint can prevent the second INSERT.
    barrier = Barrier(2, timeout=10)
    original = SqlAlchemyUserRepository.get_by_email

    def synchronized_lookup(self, email):
        result = original(self, email)
        if email.strip().lower() == "race@example.com":
            barrier.wait()
        return result

    monkeypatch.setattr(SqlAlchemyUserRepository, "get_by_email", synchronized_lookup)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(client.post, REGISTER, json=_payload(email))
            for email in ("race@example.com", " RACE@EXAMPLE.COM ")
        ]
        responses = [future.result(timeout=20) for future in futures]

    assert sorted(response.status_code for response in responses) == [201, 409]
    conflict = next(r for r in responses if r.status_code == 409)
    assert conflict.json()["code"] == "conflict"
    assert _count_users(db_session_factory) == 1


def test_login_profile_logout_and_repeat_logout(client):
    user = client.post(REGISTER, json=_payload()).json()
    assert client.get(ME).status_code == 401
    login = client.post(LOGIN, json={"email": user["email"], "password": PASSWORD})
    assert login.status_code == 204
    assert login.content == b""
    session_cookie = login.headers["set-cookie"]
    assert "HttpOnly" in session_cookie and "Secure" in session_cookie
    assert "Path=/" in session_cookie and "SameSite=lax" in session_cookie
    assert "Max-Age=28800" in session_cookie
    assert client.get(ME).json() == user

    logout = client.post(LOGOUT)
    assert logout.status_code == 204
    assert logout.content == b""
    deleted_cookie = logout.headers["set-cookie"]
    for component in ("access-token=", "HttpOnly", "Secure", "Path=/", "SameSite=lax", "Max-Age=0"):
        assert component in deleted_cookie
    assert "expires=" in deleted_cookie.lower()
    assert get_settings().jwt_cookie_name not in client.cookies
    assert client.get(ME).status_code == 401
    repeated = client.post(LOGOUT)
    assert repeated.status_code == 204
    assert "set-cookie" not in repeated.headers


def test_expired_or_invalid_cookie_is_rejected_and_can_be_cleared(client):
    settings = get_settings()
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
        settings.jwt_secret, algorithm=settings.jwt_algorithm,
    )
    for token in ("tampered.jwt.token", expired, create_access_token(999999)):
        client.cookies.set(settings.jwt_cookie_name, token)
        response = client.get(ME)
        assert response.status_code == 401
        assert response.json() == {"code": "unauthorized", "message": "Unauthorized"}
        assert client.post(LOGOUT).status_code == 204


def test_bcrypt_boundary_does_not_truncate_login_suffix(client):
    password = "é" * 36  # exactly 72 UTF-8 bytes
    account = client.post(REGISTER, json=_payload(password=password))
    assert account.status_code == 201
    login = client.post(LOGIN, json={"email": account.json()["email"], "password": password + "x"})
    assert login.status_code == 422
    assert "password" in login.json()["fields"]
    assert client.get(ME).status_code == 401
    assert client.post(LOGIN, json={
        "email": account.json()["email"], "password": password
    }).status_code == 204


def test_login_preserves_password_spaces(client):
    password = "  senha segura  "
    account = client.post(REGISTER, json=_payload(password=password))
    assert account.status_code == 201
    email = account.json()["email"]
    assert client.post(LOGIN, json={"email": email, "password": password.strip()}).status_code == 401
    assert client.post(LOGIN, json={"email": email, "password": password}).status_code == 204


def test_bad_persisted_hash_fails_like_unknown_user(client, db_session_factory):
    with db_session_factory.begin() as session:
        session.execute(text(
            "INSERT INTO users(name,email,password_hash) VALUES ('Legacy','legacy@example.com','invalid')"
        ))
    first = client.post(LOGIN, json={"email": "legacy@example.com", "password": PASSWORD})
    second = client.post(LOGIN, json={"email": "unknown@example.com", "password": PASSWORD})
    assert first.status_code == second.status_code == 401
    assert first.json() == second.json()



def test_logout_removes_custom_cookie_with_matching_flags(client, monkeypatch):
    monkeypatch.setenv("JWT_COOKIE_NAME", "test-custom-session")
    monkeypatch.setenv("JWT_COOKIE_PATH", "/api/v1/auth")
    monkeypatch.setenv("JWT_COOKIE_SAMESITE", "strict")
    monkeypatch.setenv("JWT_COOKIE_SECURE", "false")
    get_settings.cache_clear()
    try:
        account = client.post(REGISTER, json=_payload()).json()
        response = client.post(LOGIN, json={"email": account["email"], "password": PASSWORD})
        assert client.get(ME).status_code == 200
        deletion = client.post(LOGOUT)
        for header in (response.headers["set-cookie"], deletion.headers["set-cookie"]):
            assert "test-custom-session=" in header
            assert "Path=/api/v1/auth" in header
            assert "SameSite=strict" in header
            assert "HttpOnly" in header
            assert "Secure" not in header
        assert "Max-Age=0" in deletion.headers["set-cookie"]
        assert client.get(ME).status_code == 401
    finally:
        get_settings.cache_clear()


def test_repository_does_not_mask_unrelated_integrity_errors(db_session_factory):
    with pytest.raises(IntegrityError):
        with SqlAlchemyUnitOfWork(db_session_factory) as uow:
            uow.users.add(name=None, email="invalid-row@example.com", password_hash="hash")
            uow.commit()
    assert _count_users(db_session_factory) == 0
