from dataclasses import dataclass, field
from datetime import datetime


def normalize_email(email: str) -> str:
    """A identidade da conta não distingue caixa ou espaços externos."""
    return email.strip().lower()


@dataclass(frozen=True, slots=True)
class User:
    id: int
    name: str
    email: str
    password_hash: str = field(repr=False)
    created_at: datetime | None = None
