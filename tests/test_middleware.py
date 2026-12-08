from fastapi import APIRouter

from main import app

boom = APIRouter()


@boom.get("/__boom")
async def _boom():
    raise RuntimeError("kaboom")


@boom.get("/__ping")
async def _ping():
    return {"status": "ok"}


app.include_router(boom)


async def test_request_id_generated(client):
    res = await client.get("/__ping")
    assert len(res.headers["X-Request-ID"]) == 32
    assert "X-Process-Time-Ms" in res.headers


async def test_request_id_propagated(client):
    res = await client.get("/__ping", headers={"X-Request-ID": "abc-123"})
    assert res.headers["X-Request-ID"] == "abc-123"


async def test_unsafe_request_id_replaced(client):
    res = await client.get("/__ping", headers={"X-Request-ID": "bad id <script>"})
    assert res.headers["X-Request-ID"] != "bad id <script>"


async def test_404_error_shape(client):
    res = await client.get("/api/v1/nope", headers={"X-Request-ID": "req-404"})
    assert res.status_code == 404
    body = res.json()["error"]
    assert body["code"] == "not_found"
    assert body["request_id"] == "req-404"


async def test_500_error_shape_hides_details(client):
    res = await client.get("/__boom", headers={"X-Request-ID": "req-500"})
    assert res.status_code == 500
    body = res.json()["error"]
    assert body == {
        "code": "internal_error",
        "message": "Something went wrong",
        "details": None,
        "request_id": "req-500",
    }
    assert "kaboom" not in res.text


async def test_cors_preflight(client):
    res = await client.options(
        "/__ping",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert res.headers["access-control-allow-origin"] == "http://localhost:3000"


async def test_health_endpoint(client):
    res = await client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
