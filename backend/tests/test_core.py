"""Core-layer tests: exception envelope, RBAC helpers, security primitives."""
import pytest
from fastapi import HTTPException
from httpx import AsyncClient

from app.core.security import (
    ROLE_HIERARCHY,
    Role,
    TokenPayload,
    create_access_token,
    decode_token,
    hash_password,
    require_any_role,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("S3cret!pass")
    assert hashed != "S3cret!pass"
    assert verify_password("S3cret!pass", hashed)
    assert not verify_password("wrong", hashed)


def test_role_hierarchy_is_strictly_increasing():
    order = [Role.FAN, Role.VOLUNTEER, Role.OPERATOR, Role.COMMANDER, Role.ADMIN]
    ranks = [ROLE_HIERARCHY[r] for r in order]
    assert ranks == sorted(ranks)
    assert len(set(ranks)) == len(ranks)


def test_token_roundtrip_preserves_subject_and_role():
    token = create_access_token("ops@stadiummind.ai", Role.OPERATOR)
    payload = decode_token(token)
    assert payload.sub == "ops@stadiummind.ai"
    assert payload.role == Role.OPERATOR
    assert payload.type == "access"


def test_decode_rejects_garbage_token():
    with pytest.raises(HTTPException) as exc:
        decode_token("not-a-jwt")
    assert exc.value.status_code == 401


async def test_require_any_role_admin_always_passes():
    checker = require_any_role([Role.COMMANDER])
    admin = TokenPayload(sub="a@x.com", role=Role.ADMIN, exp=9999999999)
    assert (await checker(admin)).role == Role.ADMIN


async def test_require_any_role_rejects_outsiders():
    checker = require_any_role([Role.COMMANDER])
    fan = TokenPayload(sub="f@x.com", role=Role.FAN, exp=9999999999)
    with pytest.raises(HTTPException) as exc:
        await checker(fan)
    assert exc.value.status_code == 403


async def test_unknown_route_returns_json_error(client: AsyncClient):
    response = await client.get("/api/v1/does-not-exist")
    assert response.status_code == 404


async def test_validation_error_envelope_shape(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/navigation/route",
        json={"origin": "GA", "destination": "S1", "profile": "teleport"},
        headers=fan_headers,
    )
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    assert isinstance(body["details"], list)


async def test_refresh_rejects_deleted_account(client: AsyncClient):
    """A refresh token for a non-existent account must not mint new tokens."""
    from app.core.security import create_refresh_token

    ghost_refresh = create_refresh_token("ghost@nowhere.ai", Role.FAN)
    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": ghost_refresh})
    assert response.status_code == 401
