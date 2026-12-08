from app.application.dtos.auth_dto import LoginRequestDTO
from app.domain.exceptions import InvalidCredentialsException
from app.domain.uow import AbstractUnitOfWork
from app.infrastructure.auth.jwt import create_access_token
from app.infrastructure.auth.password import (
    simulate_password_verification,
    verify_password,
)


class LoginService:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def authenticate(self, dto: LoginRequestDTO) -> str:
        with self._uow:
            user = self._uow.users.get_by_email(dto.email)

        if user is None or not user.password_hash:
            simulate_password_verification()
            raise InvalidCredentialsException()

        if not verify_password(dto.password, user.password_hash):
            raise InvalidCredentialsException()

        return create_access_token(user.id)
