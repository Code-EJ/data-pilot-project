from collections.abc import Callable

from sqlalchemy.orm import Session

from app.domain.uow import AbstractUnitOfWork
from app.infrastructure.repositories.sqlalchemy_user_repository import (
    SqlAlchemyUserRepository,
)


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    """Transaction boundary; a request-scoped Session is borrowed, not owned.

    A factory may be supplied for standalone use cases and existing callers;
    the UoW owns and closes a session only when created from that factory.
    """

    def __init__(
        self,
        session_factory: Callable[[], Session] | None = None,
        *,
        session: Session | None = None,
    ) -> None:
        if (session_factory is None) == (session is None):
            raise ValueError("Provide exactly one session or session factory")
        self.session_factory = session_factory
        self._request_session = session

    def __enter__(self):
        if self._request_session is not None:
            self.session = self._request_session
        else:
            assert self.session_factory is not None
            self.session = self.session_factory()
        self.users = SqlAlchemyUserRepository(self.session)
        return super().__enter__()

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            super().__exit__(exc_type, exc_val, exc_tb)
            # Do not allow an uncommitted transaction to leak into a later
            # use case sharing the request's session.
            if exc_type is None and self.session.in_transaction():
                self.rollback()
        finally:
            if self._request_session is None:
                self.session.close()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
