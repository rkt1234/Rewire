import os

# Must be set before importing the app (settings load at import time).
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-long-enough-1234567890"
os.environ["APPWRITE_ENDPOINT"] = "https://example.invalid/v1"
os.environ["APPWRITE_PROJECT_ID"] = "test-project"
os.environ["APPWRITE_DATABASE_ID"] = "test-db"
os.environ["APPWRITE_API_KEY"] = "test-key"  # tests never call the real Appwrite

from collections.abc import AsyncIterator  # noqa: E402

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.security import create_access_token  # noqa: E402
from app.utils.database import get_db  # noqa: E402
from main import app  # noqa: E402
from tests.fake_tables_db import FakeTablesDB  # noqa: E402


@pytest.fixture
def fake_db() -> FakeTablesDB:
    return FakeTablesDB()


@pytest.fixture
async def client(fake_db) -> AsyncIterator[AsyncClient]:
    app.dependency_overrides[get_db] = lambda: fake_db
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def token() -> str:
    return create_access_token("user-123")


USER = {"email": "Solver@Example.com", "password": "riddle-me-this", "display_name": "Solver"}


@pytest.fixture
async def signed_in(client: AsyncClient) -> dict:
    """Creates USER via sign-in; returns auth headers."""
    res = await client.post("/api/v1/auth/signin", json=USER)
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}
