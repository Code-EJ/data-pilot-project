from sqlalchemy import text

from app.application.dtos.auth_dto import LoginRequestDTO
from app.application.services.login_service import LoginService
from app.infrastructure.auth.jwt import decode_access_token
from app.infrastructure.config.settings import get_settings
from app.infrastructure.repositories.sqlalchemy_user_repository import (
    SqlAlchemyUserRepository,
)
from app.infrastructure.uow import SqlAlchemyUnitOfWork


def test_repository_service_and_http_use_same_schema(
    db_session, db_session_factory, user, organization, membership, client
):
    repo = SqlAlchemyUserRepository(db_session)
    found = repo.get_by_email(user["email"])
    assert found.id == user["id"]
    assert membership["organization_id"] == organization["id"]
    assert membership["user_id"] == user["id"]

    service = LoginService(uow=SqlAlchemyUnitOfWork(db_session_factory))
    token = service.authenticate(
        LoginRequestDTO(email=f"  {user['email'].upper()}  ", password=user["password"])
    )
    assert decode_access_token(token) == user["id"]

    response = client.post(
        "/api/v1/auth/login",
        json={"email": user["email"], "password": user["password"]},
    )
    assert response.status_code == 204
    cookie_name = get_settings().jwt_cookie_name
    assert decode_access_token(response.cookies[cookie_name]) == user["id"]


def test_migrated_schema_is_empty_independently(db_session):
    count = db_session.execute(text("SELECT count(*) FROM users")).scalar_one()
    assert count == 0
    assert db_session.execute(text("SELECT version_num FROM alembic_version")).scalar_one()


def test_committed_fixture_is_visible_in_another_connection(db_session_factory, user):
    with db_session_factory() as another:
        assert another.execute(
            text("SELECT email FROM users WHERE id = :id"), {"id": user["id"]}
        ).scalar_one() == user["email"]


def test_committed_fixture_does_not_leak_to_another_test(db_session):
    assert db_session.execute(text("SELECT count(*) FROM users")).scalar_one() == 0
    assert db_session.execute(text("SELECT count(*) FROM organizations")).scalar_one() == 0
    assert db_session.execute(text("SELECT count(*) FROM memberships")).scalar_one() == 0
