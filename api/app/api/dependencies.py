from functools import lru_cache
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status

from app.application.services.current_user_service import CurrentUserService
from app.application.services.health_service import HealthService
from app.application.services.login_service import LoginService
from app.application.services.register_service import RegisterService
from app.domain.uow import AbstractUnitOfWork
from app.infrastructure.auth.jwt import decode_access_token
from app.infrastructure.config.settings import get_settings
from app.infrastructure.database import Session, get_session
from app.infrastructure.repositories.in_memory_health_repository import (
    InMemoryHealthRepository,
)
from app.infrastructure.uow import SqlAlchemyUnitOfWork


@lru_cache
def get_health_service() -> HealthService:
    repository = InMemoryHealthRepository()
    return HealthService(repository=repository)


def get_uow(
    session: Annotated[Session, Depends(get_session)],
) -> AbstractUnitOfWork:
    return SqlAlchemyUnitOfWork(session=session)


def get_login_service(
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)],
) -> LoginService:
    return LoginService(uow=uow)



def get_register_service(
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)],
) -> RegisterService:
    return RegisterService(uow=uow)


def get_current_user_service(
    uow: Annotated[AbstractUnitOfWork, Depends(get_uow)],
) -> CurrentUserService:
    return CurrentUserService(uow=uow)


def optional_current_user(request: Request) -> int | None:
    """Usado na saída: um cookie expirado também deve poder ser removido."""
    settings = get_settings()
    token = request.cookies.get(settings.jwt_cookie_name)
    if not token:
        return None
    try:
        return decode_access_token(token)
    except jwt.InvalidTokenError:
        return None


def current_user(request: Request) -> int:
    user_id = optional_current_user(request)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return user_id
