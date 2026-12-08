"""TablesDB schema: the single source of truth for tables, columns and indexes.

Table IDs are fixed here (not in .env): the setup script creates each table with this
exact ID, so it's the same in every environment. Repositories use e.g. `USERS.id`.

`scripts/setup_appwrite.py` creates anything listed here that's missing, and the startup
check makes sure every table exists. To add a table or column, add it here and rerun the script.
"""

from dataclasses import dataclass, field
from typing import Literal

ColumnType = Literal["varchar", "boolean", "datetime"]


@dataclass(frozen=True)
class Column:
    key: str
    type: ColumnType
    required: bool = False
    size: int = 255  # varchar only
    default: str | bool | None = None


@dataclass(frozen=True)
class Index:
    key: str
    columns: tuple[str, ...]
    unique: bool = False


@dataclass(frozen=True)
class Table:
    id: str
    name: str
    columns: tuple[Column, ...]
    indexes: tuple[Index, ...] = field(default_factory=tuple)


USERS = Table(
    id="users",
    name="Users",
    columns=(
        Column("email", "varchar", required=True, size=320),
        Column("hashed_password", "varchar", required=True, size=255),
        Column("display_name", "varchar", size=50),
        Column("is_active", "boolean", default=True),
        Column("email_verified", "boolean", default=False),
    ),
    indexes=(Index("uq_users_email", ("email",), unique=True),),
)

TABLES: tuple[Table, ...] = (USERS,)
