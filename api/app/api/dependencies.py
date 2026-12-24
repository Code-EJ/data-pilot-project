from functools import lru_cache
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status

from app.application.services.health_service import HealthService
from app.application.services.login_service import LoginService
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


def current_user(request: Request) -> int:
    settings = get_settings()
    token = request.cookies.get(settings.jwt_cookie_name)

    if token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    try:
        user_id = decode_access_token(token)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    return user_id
