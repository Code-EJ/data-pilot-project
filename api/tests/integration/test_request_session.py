from typing import Annotated
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateSchema, DropSchema

from app.api.dependencies import get_session, get_uow
from app.domain.uow import AbstractUnitOfWork
from app.infrastructure import database


URL_TEST = "postgresql+psycopg://usuario_teste:senha_secreta@localhost:5433/uow_db"
metadata = MetaData()
probe = Table(
    "request_session_probe",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String, nullable=False),
)


@pytest.fixture
def session_tracking(monkeypatch):
    engine = create_engine(URL_TEST, connect_args={"connect_timeout": 5})
    schema = f"test_request_session_{uuid4().hex}"
    sessions = []

    class TrackingSession(Session):
        def close(self):
            self.closed_by_dependency = True
            super().close()

        def rollback(self):
            self.rolled_back = True
            super().rollback()

    try:
        with engine.begin() as conn:
            conn.execute(CreateSchema(schema))
        try:
            isolated = engine.execution_options(schema_translate_map={None: schema})
            metadata.create_all(isolated)
            factory = sessionmaker(bind=isolated, class_=TrackingSession)

            def tracked_factory():
                session = factory()
                session.closed_by_dependency = False
                session.rolled_back = False
                sessions.append(session)
                return session

            monkeypatch.setattr(
                database, "get_session_factory", lambda: tracked_factory
            )
            yield sessions, factory
        finally:
            with engine.begin() as conn:
                conn.execute(DropSchema(schema, cascade=True))
    finally:
        engine.dispose()


@pytest.fixture
def client():
    app = FastAPI()

    @app.get("/reuse")
    def reuse(
        session: Annotated[Session, Depends(get_session)],
        uow: Annotated[AbstractUnitOfWork, Depends(get_uow)],
    ):
        with uow:
            assert uow.session is session
        assert not session.closed_by_dependency
        return {"reuse": True}

    @app.post("/fail")
    def fail(session: Annotated[Session, Depends(get_session)]):
        session.execute(probe.insert().values(id=1, name="pending"))
        raise HTTPException(400, "intentional failure")

    @app.post("/no-commit")
    def no_commit(session: Annotated[Session, Depends(get_session)]):
        session.execute(probe.insert().values(id=1, name="pending"))
        return {"ok": True}

    @app.post("/commit")
    def commit(uow: Annotated[AbstractUnitOfWork, Depends(get_uow)]):
        with uow:
            uow.session.execute(probe.insert().values(id=1, name="committed"))
            uow.commit()
        return {"ok": True}

    @app.post("/uow-no-commit")
    def uow_no_commit(uow: Annotated[AbstractUnitOfWork, Depends(get_uow)]):
        with uow:
            uow.session.execute(probe.insert().values(id=1, name="not confirmed"))
        with uow:
            uow.session.execute(probe.insert().values(id=2, name="confirmed"))
            uow.commit()
        return {"ok": True}

    with TestClient(app) as client:
        yield client


def test_single_session_per_request_closes_and_is_not_reused_between_requests(
    client, session_tracking
):
    sessions, _ = session_tracking
    assert client.get("/reuse").json() == {"reuse": True}
    assert client.get("/reuse").json() == {"reuse": True}
    assert len(sessions) == 2
    assert sessions[0] is not sessions[1]
    assert all(s.closed_by_dependency for s in sessions)


def test_failure_rolls_back_and_next_request_is_healthy(client, session_tracking):
    sessions, factory = session_tracking
    assert client.post("/fail").status_code == 400
    assert sessions[0].rolled_back and sessions[0].closed_by_dependency
    with factory() as session:
        assert session.execute(select(probe)).all() == []
    assert client.post("/commit").status_code == 200
    with factory() as session:
        assert session.scalar(select(probe.c.name)) == "committed"


def test_dependency_never_commits_automatically(client, session_tracking):
    _, factory = session_tracking
    assert client.post("/no-commit").status_code == 200
    with factory() as session:
        assert session.execute(select(probe)).all() == []


def test_uncommitted_uow_does_not_leak_into_next_uow(client, session_tracking):
    _, factory = session_tracking
    assert client.post("/uow-no-commit").status_code == 200
    with factory() as session:
        assert session.scalars(select(probe.c.name)).all() == ["confirmed"]
