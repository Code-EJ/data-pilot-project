import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository
from app.infrastructure.mappers import user_to_entity
from app.infrastructure.models import UserModel


class SqlAlchemyUserRepository(UserRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()
        stmt = sa.select(UserModel).where(
            sa.func.lower(UserModel.email) == normalized_email
        )
        model = self._session.scalars(stmt).first()
        return user_to_entity(model) if model is not None else None
