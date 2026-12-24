"""PostgreSQL fixtures. Every DB test runs against a migrated, unique schema."""

import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

from tests.db_safety import TEST_DATABASE_URL, require_test_database


API_ROOT = Path(__file__).resolve().parents[1]


def pytest_configure(config):
    # Run prior to imports of app.main/settings at collection time.
    if os.getenv("APP_ENV", "test") != "test":
        raise pytest.UsageError("APP_ENV deve ser test antes de executar pytest.")
    if os.getenv("PGHOSTADDR") or os.getenv("PGSERVICE") or os.getenv("PGOPTIONS"):
        raise pytest.UsageError("Remova PGHOSTADDR, PGSERVICE e PGOPTIONS antes de executar pytest.")
    try:
        require_test_database(os.getenv("DATABASE_URL", TEST_DATABASE_URL))
    except ValueError as exc:
        raise pytest.UsageError(str(exc)) from None
    os.environ.setdefault("APP_ENV", "test")
    os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)


@pytest.fixture(scope="session")
def db_engine():
    url = require_test_database(os.environ["DATABASE_URL"])
    engine = create_engine(url, connect_args={"connect_timeout": 5})
    try:
        # Also verify the server's report before issuing DDL.
        with engine.connect() as connection:
            database, user = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()
            assert database == "uow_db" and user == "usuario_teste", (
                "Servidor não corresponde ao banco/usuário de teste."
            )
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session_factory(db_engine):
    schema = f"test_{uuid4().hex}"
    with db_engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    # Apply the actual Alembic history, not an ORM create_all approximation.
    # The search_path is only this schema, so committed data and even migration
    # versions do not bleed into other tests or the public schema.
    url = require_test_database(os.environ["DATABASE_URL"])
    database_url = f"{url.render_as_string(hide_password=False)}?options=-csearch_path={schema}"
    engine = create_engine(
        url, connect_args={"options": f"-csearch_path={schema}", "connect_timeout": 5}
    )
    try:
        env = {**os.environ, "APP_ENV": "test", "DATABASE_URL": database_url}
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=API_ROOT, env=env, check=True, timeout=60,
        )
        with engine.connect() as connection:
            assert connection.execute(text("SELECT current_schema()")).scalar_one() == schema
        yield sessionmaker(bind=engine, expire_on_commit=False)
    finally:
        engine.dispose()
        with db_engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))


@pytest.fixture
def db_session(db_session_factory):
    with db_session_factory() as session:
        yield session


@pytest.fixture
def user(db_session):
    from app.infrastructure.auth.password import get_password_hash

    password = "senha-ficticia-de-teste"
    row = db_session.execute(
        text(
            """INSERT INTO users(name, email, password_hash)
               VALUES (:name, :email, :password_hash)
               RETURNING id, name, email, created_at"""
        ),
        {"name": "Pessoa teste", "email": "pessoa@example.com", "password_hash": get_password_hash(password)},
    ).mappings().one()
    db_session.commit()
    return {**row, "password": password}


@pytest.fixture
def organization(db_session, user):
    row = db_session.execute(
        text(
            """INSERT INTO organizations(name, created_by)
               VALUES (:name, :created_by) RETURNING id, name, created_by"""
        ),
        {"name": "Empresa teste", "created_by": user["id"]},
    ).mappings().one()
    db_session.commit()
    return dict(row)


@pytest.fixture
def membership(db_session, user, organization):
    row = db_session.execute(
        text(
            """INSERT INTO memberships(organization_id, user_id, role, created_by)
               VALUES (:organization_id, :user_id, 'admin', :user_id)
               RETURNING id, organization_id, user_id, role"""
        ),
        {"organization_id": organization["id"], "user_id": user["id"]},
    ).mappings().one()
    db_session.commit()
    return dict(row)


@pytest.fixture
def client(db_session_factory):
    from fastapi.testclient import TestClient

    from app.api.dependencies import get_session
    from app.main import app

    def isolated_session():
        with db_session_factory() as session:
            try:
                yield session
            except BaseException:
                session.rollback()
                raise

    original_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_session] = isolated_session
    try:
        with TestClient(app, base_url="https://testserver") as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
