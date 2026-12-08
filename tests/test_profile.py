from tests.conftest import USER

URL = "/api/v1/profile"


async def test_profile_requires_auth(client):
    assert (await client.get(URL)).status_code == 401
    assert (await client.patch(URL, json={})).status_code == 401
    assert (await client.delete(URL)).status_code == 401


async def test_get_profile(client, signed_in):
    res = await client.get(URL, headers=signed_in)
    assert res.status_code == 200
    body = res.json()
    assert body["email"] == "solver@example.com"
    assert body["display_name"] == "Solver"
    assert "hashed_password" not in body


async def test_update_display_name(client, signed_in):
    res = await client.patch(URL, json={"display_name": "Riddler"}, headers=signed_in)
    assert res.status_code == 200
    assert res.json()["display_name"] == "Riddler"
    assert res.json()["email"] == "solver@example.com"  # untouched


async def test_update_email_taken(client, signed_in):
    await client.post("/api/v1/auth/signin", json={**USER, "email": "other@example.com"})
    res = await client.patch(URL, json={"email": "Other@Example.com"}, headers=signed_in)
    assert res.status_code == 409


async def test_update_email_to_own_email_ok(client, signed_in):
    res = await client.patch(URL, json={"email": USER["email"]}, headers=signed_in)
    assert res.status_code == 200


async def test_update_empty_body_returns_profile(client, signed_in):
    res = await client.patch(URL, json={}, headers=signed_in)
    assert res.status_code == 200
    assert res.json()["display_name"] == "Solver"


async def test_delete_profile(client, signed_in):
    res = await client.delete(URL, headers=signed_in)
    assert res.status_code == 200
    assert res.json() == {"message": "Profile deleted"}

    # The token is still a valid JWT, but the user is gone.
    assert (await client.get(URL, headers=signed_in)).status_code == 404
    assert (await client.delete(URL, headers=signed_in)).status_code == 404
