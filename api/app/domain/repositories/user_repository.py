from abc import ABC, abstractmethod

from app.domain.entities.user import User


class UserRepository(ABC):
    @abstractmethod
    def get_by_email(self, email: str) -> User | None:
        """Recupera um usuário pelo e-mail normalizado."""

    @abstractmethod
    def get_by_id(self, user_id: int) -> User | None:
        """Recupera um usuário pelo ID."""

    @abstractmethod
    def add(self, *, name: str, email: str, password_hash: str) -> User:
        """Inclui uma conta e devolve seu ID; apenas a senha já hasheada.

        Pode lançar DuplicateEmailException. O commit pertence ao caso de uso.
        """
