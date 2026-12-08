from appwrite.exception import AppwriteException

from app.core.config import settings
from app.repositories.user_repo import UserRepo
from tests.conftest import USER

URL = "/api/v1/auth/signin"


async def test_new_email_creates_account(client, fake_db):
    res = await client.post(URL, json=USER)
    assert res.status_code == 201
    body = res.json()
    assert body["message"] == "Account created successfully"
    assert body["is_new_user"] is True
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    assert body["user"]["email"] == "solver@example.com"  # normalized
    assert body["user"]["display_name"] == "Solver"
    assert "password" not in res.text

    (row,) = fake_db.rows[settings.APPWRITE_USERS_TABLE_ID].values()
    assert row["hashed_password"] != USER["password"]  # stored hashed


async def test_existing_email_signs_in(client, fake_db):
    first = await client.post(URL, json=USER)
    res = await client.post(URL, json={"email": "SOLVER@example.com", "password": USER["password"]})
    assert res.status_code == 200
    body = res.json()
    assert body["message"] == "Signed in successfully"
    assert body["is_new_user"] is False
    assert body["user"]["id"] == first.json()["user"]["id"]
    assert len(fake_db.rows[settings.APPWRITE_USERS_TABLE_ID]) == 1  # no duplicate created


async def test_token_works_on_profile(client):
    res = await client.post(URL, json=USER)
    token = res.json()["access_token"]
    me = await client.get("/api/v1/profile", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["id"] == res.json()["user"]["id"]


async def test_existing_email_wrong_password(client, fake_db):
    await client.post(URL, json=USER)
    res = await client.post(URL, json={"email": USER["email"], "password": "wrong-password"})
    assert res.status_code == 401
    assert res.json()["error"]["message"] == "Invalid email or password"
    assert len(fake_db.rows[settings.APPWRITE_USERS_TABLE_ID]) == 1


async def test_disabled_account(client, fake_db):
    await client.post(URL, json=USER)
    for row in fake_db.rows[settings.APPWRITE_USERS_TABLE_ID].values():
        row["is_active"] = False
    res = await client.post(URL, json=USER)
    assert res.status_code == 401
    assert res.json()["error"]["message"] == "Account is disabled"


async def test_race_same_email_created_concurrently(client, monkeypatch):
    # Another request created the email between our lookup and our insert.
    await client.post(URL, json=USER)
    real_get = UserRepo.get_user_by_email
    calls = {"n": 0}

    async def first_miss(db, email):
        calls["n"] += 1
        return None if calls["n"] == 1 else await real_get(db, email)

    monkeypatch.setattr(UserRepo, "get_user_by_email", staticmethod(first_miss))
    res = await client.post(URL, json=USER)
    assert res.status_code == 200
    assert res.json()["is_new_user"] is False


async def test_validation_error(client):
    res = await client.post(URL, json={"email": "nope", "password": "short"})
    assert res.status_code == 422
    err = res.json()["error"]
    assert err["code"] == "validation_error"
    assert {d["field"] for d in err["details"]} == {"email", "password"}


async def test_signout_requires_token(client):
    assert (await client.post("/api/v1/auth/signout")).status_code == 401


async def test_signout(client, signed_in):
    res = await client.post("/api/v1/auth/signout", headers=signed_in)
    assert res.status_code == 200
    assert res.json() == {"message": "Signed out successfully"}


async def test_appwrite_failure_returns_502(client, fake_db, monkeypatch):
    def boom(**_):
        raise AppwriteException("Server error", 500, "general_unknown")

    monkeypatch.setattr(fake_db, "list_rows", boom)
    res = await client.post(URL, json=USER)
    assert res.status_code == 502
    assert res.json()["error"]["code"] == "upstream_error"
