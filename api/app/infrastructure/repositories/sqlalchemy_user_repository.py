import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities.user import User, normalize_email
from app.domain.exceptions import DuplicateEmailException
from app.domain.repositories.user_repository import UserRepository
from app.infrastructure.mappers import user_to_entity
from app.infrastructure.models import UserModel


class SqlAlchemyUserRepository(UserRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> User | None:
        normalized_email = normalize_email(email)
        stmt = sa.select(UserModel).where(
            sa.func.lower(sa.func.trim(UserModel.email)) == normalized_email
        )
        model = self._session.scalars(stmt).first()
        return user_to_entity(model) if model is not None else None

    def get_by_id(self, user_id: int) -> User | None:
        model = self._session.get(UserModel, user_id)
        return user_to_entity(model) if model is not None else None

    def add(self, *, name: str, email: str, password_hash: str) -> User:
        normalized_email = normalize_email(email)
        # A busca também reconhece contas legadas com grafia diferente.
        # A unique constraint do PostgreSQL protege os inserts simultâneos.
        if self.get_by_email(normalized_email) is not None:
            raise DuplicateEmailException()
        model = UserModel(name=name, email=normalized_email, password_hash=password_hash)
        self._session.add(model)
        try:
            self._session.flush()
        except IntegrityError as exc:
            if (
                getattr(exc.orig, "sqlstate", None) == "23505"
                and getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
                == "uq_users_email"
            ):
                # Não fazer rollback aqui: o Unit of Work desfaz a transação
                # inteira, inclusive outras escritas do caso de uso.
                raise DuplicateEmailException() from None
            raise
        return user_to_entity(model)
