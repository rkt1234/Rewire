"""Create the TablesDB tables, columns and indexes defined in app/utils/schema.py.

Safe to rerun: it only creates what's missing and never changes or deletes anything.

    python scripts/setup_appwrite.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from appwrite.enums.tables_db_index_type import TablesDBIndexType  # noqa: E402
from appwrite.exception import AppwriteException  # noqa: E402
from appwrite.services.tables_db import TablesDB  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.utils.database import get_db  # noqa: E402
from app.utils.schema import TABLES, Column, Table  # noqa: E402

DB = settings.APPWRITE_DATABASE_ID
POLL_SECONDS = 1.0
POLL_TIMEOUT = 120.0


def ensure_table(tables: TablesDB, table: Table) -> None:
    try:
        tables.get_table(database_id=DB, table_id=table.id)
        print(f"  table '{table.id}' exists")
    except AppwriteException as exc:
        if exc.code != 404:
            raise
        # No permissions and no row security: only the server's API key can read or write rows.
        tables.create_table(
            database_id=DB, table_id=table.id, name=table.name, permissions=[], row_security=False
        )
        print(f"  table '{table.id}' created")


def create_column(tables: TablesDB, table_id: str, col: Column) -> None:
    common = {"database_id": DB, "table_id": table_id, "key": col.key, "required": col.required}
    # Appwrite rejects a default on a required column.
    default = None if col.required else col.default
    if col.type == "varchar":
        tables.create_varchar_column(**common, size=col.size, default=default)
    elif col.type == "boolean":
        tables.create_boolean_column(**common, default=default)
    elif col.type == "datetime":
        tables.create_datetime_column(**common, default=default)
    else:
        raise ValueError(f"unsupported column type {col.type}")


def ensure_columns(tables: TablesDB, table: Table) -> None:
    existing = {c.key for c in tables.list_columns(database_id=DB, table_id=table.id).columns}
    for col in table.columns:
        if col.key in existing:
            continue
        create_column(tables, table.id, col)
        print(f"  column '{table.id}.{col.key}' created")
    wait_until_available(
        lambda: tables.list_columns(database_id=DB, table_id=table.id).columns, "columns"
    )


def ensure_indexes(tables: TablesDB, table: Table) -> None:
    existing = {i.key for i in tables.list_indexes(database_id=DB, table_id=table.id).indexes}
    for idx in table.indexes:
        if idx.key in existing:
            continue
        tables.create_index(
            database_id=DB,
            table_id=table.id,
            key=idx.key,
            type=TablesDBIndexType.UNIQUE if idx.unique else TablesDBIndexType.KEY,
            columns=list(idx.columns),
        )
        print(f"  index '{table.id}.{idx.key}' created")
    wait_until_available(
        lambda: tables.list_indexes(database_id=DB, table_id=table.id).indexes, "indexes"
    )


def wait_until_available(fetch, what: str) -> None:
    """Appwrite builds columns and indexes in the background; wait until they're ready."""
    deadline = time.monotonic() + POLL_TIMEOUT
    while True:
        items = fetch()
        # The SDK returns status as an enum; compare by its string value.
        status = {i.key: getattr(i.status, "value", i.status) for i in items}
        failed = [k for k, v in status.items() if v == "failed"]
        if failed:
            raise RuntimeError(f"Appwrite failed to build {what}: {failed}")
        pending = [k for k, v in status.items() if v != "available"]
        if not pending:
            return
        if time.monotonic() > deadline:
            raise TimeoutError(f"{what} still not available: {pending}")
        time.sleep(POLL_SECONDS)


def main() -> None:
    tables = get_db()  # TablesDB
    db = tables.get(database_id=DB)
    print(f"Database: {db.name} ({db.id})")
    for table in TABLES:
        print(f"[{table.id}]")
        ensure_table(tables, table)
        ensure_columns(tables, table)
        ensure_indexes(tables, table)
    print("Done. Schema is up to date.")


if __name__ == "__main__":
    try:
        main()
    except AppwriteException as exc:
        sys.exit(f"Appwrite error {exc.code} ({exc.type}): {exc.message}")
