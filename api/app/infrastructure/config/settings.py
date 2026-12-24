from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://projetopiloto:projetopiloto@db:5432/projetopiloto"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )
    jwt_secret: str = Field(
        default="local-development-only-change-this-secret-key",
        min_length=32,
    )

    jwt_algorithm: str = "HS256"

    jwt_cookie_name: str = "access-token"

    jwt_expiration_seconds: int = 28800

    jwt_cookie_secure: bool = True
    jwt_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    jwt_cookie_path: str = "/"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_session_settings(self) -> "Settings":
        if self.app_env == "production":
            if self.jwt_secret.startswith("local-development-only"):
                raise ValueError("JWT_SECRET precisa ser definido em produção.")
            if not self.jwt_cookie_secure:
                raise ValueError("JWT_COOKIE_SECURE precisa ser true em produção.")
            if self.jwt_cookie_samesite == "none":
                raise ValueError("A sessão de produção exige SameSite Lax ou Strict.")
        if self.jwt_cookie_samesite == "none" and not self.jwt_cookie_secure:
            raise ValueError("Cookies SameSite=None exigem Secure.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
