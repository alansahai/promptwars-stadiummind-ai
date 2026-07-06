"""Auth: registration, login, RBAC enforcement, token lifecycle."""
from httpx import AsyncClient


async def test_register_and_login(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "new.fan@example.com", "full_name": "New Fan", "password": "Sup3rSecret!"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "fan"
    assert "hashed_password" not in body

    login = await client.post(
        "/api/v1/auth/login/json", json={"email": "new.fan@example.com", "password": "Sup3rSecret!"}
    )
    assert login.status_code == 200
    assert login.json()["access_token"]


async def test_register_cannot_self_assign_admin(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "sneaky@example.com", "full_name": "Sneaky User", "password": "Sup3rSecret!", "role": "admin"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "fan"


async def test_duplicate_registration_conflicts(client: AsyncClient):
    payload = {"email": "dup@example.com", "full_name": "Dup User", "password": "Sup3rSecret!"}
    assert (await client.post("/api/v1/auth/register", json=payload)).status_code == 201
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_wrong_password_rejected(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/login/json", json={"email": "fan@stadiummind.ai", "password": "wrong-password"}
    )
    assert response.status_code == 401


async def test_me_requires_token(client: AsyncClient, fan_headers: dict):
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    response = await client.get("/api/v1/auth/me", headers=fan_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "fan@stadiummind.ai"


async def test_refresh_flow(client: AsyncClient):
    login = await client.post(
        "/api/v1/auth/login/json", json={"email": "fan@stadiummind.ai", "password": "StadiumMind!Fan1"}
    )
    refresh_token = login.json()["refresh_token"]
    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    assert response.json()["access_token"]

    # An access token must not be usable as a refresh token.
    access_token = login.json()["access_token"]
    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert response.status_code == 401


async def test_rbac_fan_blocked_from_dashboard(client: AsyncClient, fan_headers: dict):
    response = await client.get("/api/v1/dashboard", headers=fan_headers)
    assert response.status_code == 403
