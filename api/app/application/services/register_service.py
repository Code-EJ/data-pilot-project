from app.application.dtos.auth_dto import CurrentUserResponseDTO, RegisterRequestDTO
from app.domain.uow import AbstractUnitOfWork
from app.infrastructure.auth.password import get_password_hash


class RegisterService:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def register(self, dto: RegisterRequestDTO) -> CurrentUserResponseDTO:
        # Calcular o hash antes de abrir a transação, sem guardar a senha.
        password_hash = get_password_hash(dto.password)
        with self._uow:
            user = self._uow.users.add(
                name=dto.name, email=dto.email, password_hash=password_hash
            )
            response = CurrentUserResponseDTO(id=user.id, name=user.name, email=user.email)
            self._uow.commit()
        return response
