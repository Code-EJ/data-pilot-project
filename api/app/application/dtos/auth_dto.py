from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class LoginRequestDTO(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    email: EmailStr = Field(..., examples=["usuario@exemplo.com"])
    password: str = Field(..., min_length=1, repr=False)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().lower()
        return value

class CurrentUserResponseDTO(BaseModel):
    id: int
    name: str
    email: EmailStr