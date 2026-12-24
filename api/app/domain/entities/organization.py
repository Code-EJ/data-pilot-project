from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Organization:
    id: int
    name: str
    tax_id: str | None
    active: bool
    created_by: int
    created_at: datetime | None = None
