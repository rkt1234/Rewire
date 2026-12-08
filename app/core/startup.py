"""Connection checks run at startup. If one fails, the app refuses to start."""

import asyncio
import logging

from appwrite.exception import AppwriteException
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.utils.database import get_db
from app.utils.schema import TABLES

logger = logging.getLogger(__name__)


async def check_database() -> None:
    """Checks the Appwrite connection, API key and database ID, and that every table exists."""
    db = get_db()
    database = await run_in_threadpool(db.get, database_id=settings.APPWRITE_DATABASE_ID)
    missing = []
    for table in TABLES:
        try:
            await run_in_threadpool(
                db.get_table, database_id=settings.APPWRITE_DATABASE_ID, table_id=table.id
            )
        except AppwriteException as exc:
            if exc.code != 404:
                raise
            missing.append(table.id)
    if missing:
        raise RuntimeError(
            f"missing tables {missing}; run `python scripts/setup_appwrite.py` to create them"
        )
    logger.info(
        "Appwrite database connected: %s (%s) in project %s at %s",
        database.name,
        database.id,
        settings.APPWRITE_PROJECT_ID,
        settings.APPWRITE_ENDPOINT,
    )


async def run_startup_checks() -> None:
    timeout = settings.STARTUP_CHECK_TIMEOUT_SECONDS
    try:
        await asyncio.wait_for(check_database(), timeout=timeout)
    except TimeoutError as exc:
        logger.critical("Startup check failed: Appwrite did not respond within %ss", timeout)
        raise RuntimeError("database connection timed out") from exc
    except Exception as exc:
        logger.critical("Startup check failed: could not connect to the database: %s", exc)
        raise RuntimeError("database connection failed") from exc
