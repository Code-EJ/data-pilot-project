"""Restrict destructive integration helpers to the dedicated local test DB."""

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


TEST_DATABASE_URL = (
    "postgresql+psycopg://usuario_teste:senha_secreta@localhost:5433/uow_db"
)


def require_test_database(raw_url: str) -> URL:
    message = (
        "DATABASE_URL de teste inválida: use apenas PostgreSQL local "
        "na porta 5433, banco uow_db e usuário usuario_teste "
        "(docker-compose.test.yml). A suíte não acessa bancos de desenvolvimento/produção."
    )
    try:
        url = make_url(raw_url)
    except (ArgumentError, TypeError, ValueError):
        raise ValueError(message) from None
    if (
        url.drivername != "postgresql+psycopg"
        or url.host not in {"localhost", "127.0.0.1"}
        or url.port != 5433
        or url.database != "uow_db"
        or url.username != "usuario_teste"
        or url.query
        or url.password != "senha_secreta"
    ):
        raise ValueError(message)
    return url
