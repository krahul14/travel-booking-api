import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_login_me_and_logout(client: AsyncClient):
    # Register
    reg = await client.post(
        "/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "password123"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "bob@example.com"

    # Duplicate email fails
    dup = await client.post(
        "/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "password123"},
    )
    assert dup.status_code == 409

    # Login
    login = await client.post(
        "/auth/login",
        json={"email": "bob@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Protected /auth/me
    me = await client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["name"] == "Bob"

    # Logout blacklists token
    logout = await client.post("/auth/logout", headers=headers)
    assert logout.status_code == 200

    me_after = await client.get("/auth/me", headers=headers)
    assert me_after.status_code == 401
