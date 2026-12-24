from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain.entities.user import normalize_email


class CredentialsDTO(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False, hide_input_in_errors=True)

    email: EmailStr = Field(..., examples=["usuario@exemplo.com"])
    password: str = Field(
        ..., min_length=1, max_length=72, repr=False,
        json_schema_extra={"format": "password", "writeOnly": True},
    )

    @field_validator("email", mode="before")
    @classmethod
    def trim_and_lower_email(cls, value: Any) -> Any:
        if isinstance(value, str):
            return normalize_email(value)
        return value

    @field_validator("email")
    @classmethod
    def validate_email_length(cls, value: str) -> str:
        normalized = normalize_email(value)
        if len(normalized) > 254:
            raise ValueError("Informe um e-mail de até 254 caracteres.")
        return normalized

    @field_validator("password", mode="before")
    @classmethod
    def validate_bcrypt_password(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        if not value:
            raise ValueError("Informe sua senha.")
        # bcrypt ignora silenciosamente bytes após o limite de 72.
        # A senha não é aparada nem normalizada.
        if "\x00" in value:
            raise ValueError("A senha não pode conter caracteres nulos.")
        try:
            length = len(value.encode("utf-8"))
        except UnicodeError:
            raise ValueError("Informe uma senha com caracteres válidos.") from None
        if length > 72:
            raise ValueError("A senha deve ter no máximo 72 bytes em UTF-8.")
        return value


class LoginRequestDTO(CredentialsDTO):
    pass


class RegisterRequestDTO(CredentialsDTO):
    password: str = Field(
        ..., min_length=8, max_length=72, repr=False,
        json_schema_extra={"format": "password", "writeOnly": True},
    )
    name: str = Field(..., min_length=1, max_length=120)

    @field_validator("password", mode="before")
    @classmethod
    def validate_password_minimum(cls, value: Any) -> Any:
        if isinstance(value, str) and len(value) < 8:
            raise ValueError("A senha precisa ter ao menos 8 caracteres.")
        return value

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: Any) -> Any:
        if not isinstance(value, str):
            return value
        normalized = value.strip()
        if not normalized or len(normalized) > 120:
            raise ValueError("Informe um nome de 1 a 120 caracteres.")
        return normalized

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if any(ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF for char in value):
            raise ValueError("Informe um nome com caracteres válidos.")
        return value


class CurrentUserResponseDTO(BaseModel):
    id: int
    name: str
    email: EmailStr


class AuthErrorDTO(BaseModel):
    code: str
    message: str


class AuthValidationErrorDTO(AuthErrorDTO):
    fields: dict[str, str]
