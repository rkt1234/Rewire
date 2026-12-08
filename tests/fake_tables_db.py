"""In-memory stand-in for appwrite's TablesDB, enough for our repositories.

Supports the query methods we use (equal, isNull, limit) and enforces the unique
indexes declared in app/utils/schema.py, so duplicate handling is tested for real.
"""

import json
from types import SimpleNamespace
from typing import Any

from appwrite.exception import AppwriteException
from appwrite.models.row import Row

from app.core.time import to_iso, utcnow
from app.utils.schema import TABLES


class FakeTablesDB:
    def __init__(self) -> None:
        self.rows: dict[str, dict[str, dict[str, Any]]] = {t.id: {} for t in TABLES}
        self._unique = {t.id: [idx.columns for idx in t.indexes if idx.unique] for t in TABLES}
        self._seq = 0

    # --- database / tables ---
    def get(self, database_id: str):
        return SimpleNamespace(id=database_id, name="Fake")

    def get_table(self, database_id: str, table_id: str):
        if table_id not in self.rows:
            raise AppwriteException("Table not found", 404, "table_not_found")
        return SimpleNamespace(id=table_id)

    # --- rows ---
    def create_row(self, database_id: str, table_id: str, row_id: str, data: dict, **_):
        table = self.rows[table_id]
        for cols in self._unique[table_id]:
            key = tuple(data.get(c) for c in cols)
            if any(tuple(r.get(c) for c in cols) == key for r in table.values()):
                raise AppwriteException("Row already exists", 409, "row_already_exists")
        self._seq += 1
        now = to_iso(utcnow())
        table[row_id] = {
            **data,
            "$id": row_id,
            "$sequence": str(self._seq),
            "$tableId": table_id,
            "$databaseId": database_id,
            "$createdAt": now,
            "$updatedAt": now,
            "$permissions": [],
        }
        return Row.with_data(table[row_id])

    def get_row(self, database_id: str, table_id: str, row_id: str, **_):
        row = self.rows[table_id].get(row_id)
        if row is None:
            raise AppwriteException("Row not found", 404, "row_not_found")
        return Row.with_data(row)

    def list_rows(self, database_id: str, table_id: str, queries: list[str] | None = None, **_):
        matches = self._filter(table_id, queries or [])
        return SimpleNamespace(rows=[Row.with_data(r) for r in matches], total=len(matches))

    def update_row(
        self, database_id: str, table_id: str, row_id: str, data: dict | None = None, **_
    ):
        row = self.rows[table_id].get(row_id)
        if row is None:
            raise AppwriteException("Row not found", 404, "row_not_found")
        for cols in self._unique[table_id]:
            new = {**row, **(data or {})}
            key = tuple(new.get(c) for c in cols)
            for other_id, other in self.rows[table_id].items():
                if other_id != row_id and tuple(other.get(c) for c in cols) == key:
                    raise AppwriteException("Row already exists", 409, "row_already_exists")
        row.update(data or {})
        row["$updatedAt"] = to_iso(utcnow())
        return Row.with_data(row)

    def delete_row(self, database_id: str, table_id: str, row_id: str, **_):
        if self.rows[table_id].pop(row_id, None) is None:
            raise AppwriteException("Row not found", 404, "row_not_found")
        return {}

    def update_rows(
        self,
        database_id: str,
        table_id: str,
        data: dict | None = None,
        queries: list[str] | None = None,
        **_,
    ):
        matches = self._filter(table_id, queries or [], apply_limit=False)
        for row in matches:
            row.update(data or {})
        return SimpleNamespace(rows=[Row.with_data(r) for r in matches], total=len(matches))

    # --- helpers ---
    def _filter(self, table_id: str, queries: list[str], apply_limit: bool = True):
        result = list(self.rows[table_id].values())
        limit = None
        for raw in queries:
            q = json.loads(raw)
            method = q["method"]
            if method == "equal":
                result = [r for r in result if r.get(q["attribute"]) in q["values"]]
            elif method == "isNull":
                result = [r for r in result if r.get(q["attribute"]) is None]
            elif method == "limit":
                limit = q["values"][0]
            else:
                raise NotImplementedError(f"query method {method}")
        return result[:limit] if apply_limit and limit is not None else result
