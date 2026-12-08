"""Appwrite connection setup and the database dependency.

@router.get("/things")
async def list_things(db: TablesDB = Depends(get_db)): ...
"""

from functools import lru_cache

from appwrite.client import Client
from appwrite.services.tables_db import TablesDB

from app.core.config import settings


@lru_cache
def get_client() -> Client:
    """Server-side Appwrite client (API key auth). One shared instance per process."""
    client = Client()
    client.set_endpoint(settings.APPWRITE_ENDPOINT)
    client.set_project(settings.APPWRITE_PROJECT_ID)
    client.set_key(settings.APPWRITE_API_KEY)
    return client


@lru_cache
def get_db() -> TablesDB:
    """The TablesDB database object. The SDK is synchronous: repositories run its
    calls in a thread pool so the event loop never blocks."""
    return TablesDB(get_client())
