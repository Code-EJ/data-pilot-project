import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.infrastructure.uow import SqlAlchemyUnitOfWork


def add_user(session, name, email):
    return session.execute(
        text(
            "INSERT INTO users(name, email, password_hash) "
            "VALUES (:name, :email, 'not-a-real-hash') RETURNING id"
        ),
        {"name": name, "email": email},
    ).scalar_one()


def nomes_persistidos(session_factory):
    # Outra sessão confirma o estado persistido, fora da transação do caso de uso.
    with session_factory() as session:
        return session.scalars(text("SELECT name FROM users ORDER BY id")).all()


def test_commit_persiste_todas_as_gravacoes(db_session_factory):
    with SqlAlchemyUnitOfWork(db_session_factory) as uow:
        add_user(uow.session, "Primeira pessoa", "first@example.com")
        add_user(uow.session, "Segunda pessoa", "second@example.com")
        uow.commit()

    assert nomes_persistidos(db_session_factory) == ["Primeira pessoa", "Segunda pessoa"]


def test_erro_desfaz_gravacoes_ja_enviadas_ao_banco(db_session_factory):
    with pytest.raises(RuntimeError, match="Falha no caso de uso"):
        with SqlAlchemyUnitOfWork(db_session_factory) as uow:
            user_id = add_user(uow.session, "Primeira pessoa", "first@example.com")
            uow.session.execute(
                text("INSERT INTO organizations(name, created_by) VALUES ('Empresa', :user_id)"),
                {"user_id": user_id},
            )
            raise RuntimeError("Falha no caso de uso")

    assert nomes_persistidos(db_session_factory) == []
    with db_session_factory() as session:
        assert session.scalar(text("SELECT count(*) FROM organizations")) == 0


def test_erro_de_integridade_desfaz_gravacao_anterior(db_session_factory):
    with pytest.raises(IntegrityError):
        with SqlAlchemyUnitOfWork(db_session_factory) as uow:
            add_user(uow.session, "Pessoa válida", "first@example.com")
            add_user(uow.session, "Pessoa duplicada", "first@example.com")
            uow.commit()

    assert nomes_persistidos(db_session_factory) == []


def test_saida_sem_commit_nao_persiste_gravacoes(db_session_factory):
    with SqlAlchemyUnitOfWork(db_session_factory) as uow:
        add_user(uow.session, "Pessoa não confirmada", "first@example.com")

    assert nomes_persistidos(db_session_factory) == []
