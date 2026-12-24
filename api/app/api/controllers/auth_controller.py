from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.dependencies import (
    current_user,
    get_current_user_service,
    get_login_service,
    get_register_service,
    optional_current_user,
)
from app.application.dtos.auth_dto import (
    AuthErrorDTO,
    AuthValidationErrorDTO,
    CurrentUserResponseDTO,
    LoginRequestDTO,
    RegisterRequestDTO,
)
from app.application.services.current_user_service import CurrentUserService
from app.application.services.login_service import LoginService
from app.application.services.register_service import RegisterService
from app.infrastructure.config.settings import Settings, get_settings

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=CurrentUserResponseDTO,
    responses={
        409: {"model": AuthErrorDTO},
        422: {"model": AuthValidationErrorDTO},
    },
)
def register(
    dto: RegisterRequestDTO,
    service: Annotated[RegisterService, Depends(get_register_service)],
) -> CurrentUserResponseDTO:
    """Cria a conta pública; o login é uma chamada separada."""
    return service.register(dto)


@router.post(
    "/login",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        401: {"model": AuthErrorDTO},
        422: {"model": AuthValidationErrorDTO},
    },
)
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


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    _user_id: Annotated[int | None, Depends(optional_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Encerra a sessão no navegador, mesmo se já estiver expirada."""
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    # SameSite=Lax normalmente retém o cookie em POST cross-site.
    # Se ele não foi enviado, não há credencial a remover.
    if settings.jwt_cookie_name not in request.cookies:
        return response
    response.delete_cookie(
        key=settings.jwt_cookie_name,
        path=settings.jwt_cookie_path,
        secure=settings.jwt_cookie_secure,
        httponly=True,
        samesite=settings.jwt_cookie_samesite,
    )
    return response


@router.get(
    "/me",
    response_model=CurrentUserResponseDTO,
    responses={401: {"model": AuthErrorDTO}},
)
def get_me(
    user_id: Annotated[int, Depends(current_user)],
    service: Annotated[CurrentUserService, Depends(get_current_user_service)],
) -> CurrentUserResponseDTO:
    """Devolve somente os dados públicos da conta autenticada."""
    return service.get_current_user(user_id)
