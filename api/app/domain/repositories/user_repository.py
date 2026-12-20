from abc import ABC, abstractmethod

from app.domain.entities.user import User


class UserRepository(ABC):
    @abstractmethod
    def get_by_email(self, email: str) -> User | None:
        """Recupera um usuário pelo e-mail normalizado."""

    @abstractmethod
    def get_by_id(self, user_id: int) -> User | None:
        """Recupera um usuário pelo ID."""
