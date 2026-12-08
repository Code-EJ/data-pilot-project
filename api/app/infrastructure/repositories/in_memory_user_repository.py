from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository


class InMemoryUserRepository(UserRepository):
    def __init__(self, initial_users: list[User] | None = None) -> None:
        self._users: dict[str, User] = {}
        if initial_users:
            for user in initial_users:
                self.add(user)

    def add(self, user: User) -> None:
        self._users[user.email.strip().lower()] = user

    def get_by_email(self, email: str) -> User | None:
        return self._users.get(email.strip().lower())
