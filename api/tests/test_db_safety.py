import pytest

from tests.db_safety import TEST_DATABASE_URL, require_test_database


@pytest.mark.parametrize(
    "url",
    [
        "sqlite:///:memory:",
        "postgresql+psycopg://projetopiloto:pw@db:5432/projetopiloto",
        "postgresql+psycopg://usuario_teste:pw@db.example.com:5433/uow_db",
        "postgresql+psycopg://usuario_teste:pw@localhost:5432/uow_db",
        "postgresql+psycopg://usuario_teste:pw@localhost:5433/production",
        "postgresql+psycopg://admin:pw@localhost:5433/uow_db",
        "postgresql+psycopg://usuario_teste:pw@localhost:5433/uow_db?host=prod",
        "not-a-url",
    ],
)
def test_reject_unsafe_database_urls(url):
    with pytest.raises(ValueError, match="DATABASE_URL de teste inválida"):
        require_test_database(url)


def test_accept_dedicated_test_database():
    assert require_test_database(TEST_DATABASE_URL).database == "uow_db"
