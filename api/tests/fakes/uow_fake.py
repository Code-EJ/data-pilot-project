from app.domain.repositories.user_repository import UserRepository
from app.domain.uow import AbstractUnitOfWork
from app.infrastructure.repositories.in_memory_user_repository import (
    InMemoryUserRepository,
)


class FakeUnitOfWork(AbstractUnitOfWork):
    """
    Implementação falsa (Fake) do Unit of Work para testes unitários.
    Registra em memória se o commit ou rollback foi acionado.
    """

    def __init__(self, users: UserRepository | None = None):
        self.users = users if users is not None else InMemoryUserRepository()
        self.commited = False
        self.rollbacked = False

    def commit(self):
        self.commited = True

    def rollback(self):
        self.rollbacked = True
