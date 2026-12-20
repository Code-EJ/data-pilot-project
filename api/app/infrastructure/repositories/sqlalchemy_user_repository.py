import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository

users_table = sa.table(
    "users",
    sa.column("id", sa.BigInteger),
    sa.column("name", sa.Text),
    sa.column("email", sa.Text),
    sa.column("password_hash", sa.Text),
    sa.column("created_at", sa.DateTime(timezone=True)),
)


class SqlAlchemyUserRepository(UserRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()
        stmt = sa.select(
            users_table.c.id,
            users_table.c.name,
            users_table.c.email,
            users_table.c.password_hash,
            users_table.c.created_at,
        ).where(sa.func.lower(users_table.c.email) == normalized_email)

        row = self._session.execute(stmt).mappings().first()
        if row is None:
            return None

        return User(
            id=int(row["id"]),
            name=str(row["name"]),
            email=str(row["email"]),
            password_hash=str(row["password_hash"]),
            created_at=row["created_at"],
        )

    def get_by_id(self, user_id: int) -> User | None:
        stmt = sa.select(
            users_table.c.id,
            users_table.c.name,
            users_table.c.email,
            users_table.c.password_hash,
            users_table.c.created_at,
        ).where(users_table.c.id == user_id)

        row = self._session.execute(stmt).mappings().first()
        if row is None:
            return None

        return User(
            id=int(row["id"]),
            name=str(row["name"]),
            email=str(row["email"]),
            password_hash=str(row["password_hash"]),
            created_at=row["created_at"],
        )
