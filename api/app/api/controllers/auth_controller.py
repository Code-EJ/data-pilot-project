from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import get_login_service
from app.application.dtos.auth_dto import LoginRequestDTO
from app.application.services.login_service import LoginService
from app.infrastructure.config.settings import Settings, get_settings

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
def login(
    dto: LoginRequestDTO,
    service: Annotated[LoginService, Depends(get_login_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    token = service.authenticate(dto)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.set_cookie(
        key=settings.jwt_cookie_name,
        value=token,
        max_age=settings.jwt_expiration_seconds,
        httponly=True,
        secure=settings.jwt_cookie_secure,
        samesite=settings.jwt_cookie_samesite,
        path=settings.jwt_cookie_path,
    )
    return response
