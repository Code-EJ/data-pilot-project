from dataclasses import replace
from datetime import datetime, timezone

from app.domain.entities.user import User, normalize_email
from app.domain.exceptions import DuplicateEmailException
from app.domain.repositories.user_repository import UserRepository


class InMemoryUserRepository(UserRepository):
    def __init__(self, initial_users: list[User] | None = None) -> None:
        self._users: dict[str, User] = {}
        for user in initial_users or []:
            email = normalize_email(user.email)
            if email in self._users:
                raise DuplicateEmailException()
            self._users[email] = replace(user, email=email)
        self._next_id = 1 + max((user.id for user in self._users.values()), default=0)

    def add(self, *, name: str, email: str, password_hash: str) -> User:
        email = normalize_email(email)
        if email in self._users:
            raise DuplicateEmailException()
        user = User(
            id=self._next_id,
            name=name,
            email=email,
            password_hash=password_hash,
            created_at=datetime.now(timezone.utc),
        )
        self._next_id += 1
        self._users[email] = user
        return user

    def get_by_email(self, email: str) -> User | None:
        return self._users.get(normalize_email(email))

    def get_by_id(self, user_id: int) -> User | None:
        return next(
            (user for user in self._users.values() if user.id == user_id),
            None,
        )
