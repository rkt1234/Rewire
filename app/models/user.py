from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.core.time import parse_iso


@dataclass
class User:
    id: str
    email: str
    hashed_password: str
    display_name: str | None
    is_active: bool
    email_verified: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_row(cls, row: Any) -> "User":
        data = row.data
        return cls(
            id=row.id,
            email=data["email"],
            hashed_password=data["hashed_password"],
            display_name=data.get("display_name"),
            is_active=data.get("is_active", True),
            email_verified=data.get("email_verified", False),
            created_at=parse_iso(row.createdat),
            updated_at=parse_iso(row.updatedat),
        )
