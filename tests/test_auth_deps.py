from fastapi import APIRouter, Depends

from app.utils.auth_deps import get_token_payload
from main import app

probe = APIRouter()


@probe.get("/__payload")
async def _payload(auth_data: dict = Depends(get_token_payload)):
    return auth_data


@probe.get("/__public")
async def _public():
    return {"ok": True}


app.include_router(probe)


async def test_payload_returned_for_valid_token(client, token):
    res = await client.get("/__payload", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["sub"] == "user-123"
    assert body["type"] == "access"
    assert {"exp", "iat", "jti"} <= body.keys()


async def test_missing_token(client):
    res = await client.get("/__payload")
    assert res.status_code == 401
    assert res.json()["error"]["message"] == "Not authenticated"


async def test_malformed_header(client):
    res = await client.get("/__payload", headers={"Authorization": "Token abc"})
    assert res.status_code == 401
    assert res.json()["error"]["message"] == "Invalid authorization header"


async def test_invalid_token(client):
    res = await client.get("/__payload", headers={"Authorization": "Bearer nope"})
    assert res.status_code == 401
    assert res.json()["error"]["message"] == "Invalid access token"


async def test_stale_token_does_not_block_public_routes(client):
    res = await client.get("/__public", headers={"Authorization": "Bearer garbage"})
    assert res.status_code == 200
