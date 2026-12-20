from app.application.dtos.auth_dto import CurrentUserResponseDTO
from app.domain.exceptions import UserNotFoundException
from app.domain.uow import AbstractUnitOfWork


class CurrentUserService:
    def __init__(self, uow: AbstractUnitOfWork) -> None:
        self._uow = uow

    def get_current_user(self, user_id: int) -> CurrentUserResponseDTO:
        with self._uow:
            user = self._uow.users.get_by_id(user_id)

        if user is None:
            raise UserNotFoundException()

        return CurrentUserResponseDTO(
            id=user.id,
            name=user.name,
            email=user.email,
        )