import asyncio

import pytest

from app.core import startup
from tests.fake_tables_db import FakeTablesDB


async def test_startup_passes_when_tables_exist(monkeypatch):
    monkeypatch.setattr(startup, "get_db", lambda: FakeTablesDB())
    await startup.run_startup_checks()


async def test_startup_fails_when_table_missing(monkeypatch):
    fake = FakeTablesDB()
    del fake.rows["users"]
    monkeypatch.setattr(startup, "get_db", lambda: fake)
    with pytest.raises(RuntimeError, match="database connection failed"):
        await startup.run_startup_checks()


async def test_startup_times_out(monkeypatch):
    async def hang():
        await asyncio.sleep(5)

    monkeypatch.setattr(startup.settings, "STARTUP_CHECK_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(startup, "check_database", hang)
    with pytest.raises(RuntimeError, match="database connection timed out"):
        await startup.run_startup_checks()
