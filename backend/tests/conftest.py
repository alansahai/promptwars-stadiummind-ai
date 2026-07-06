"""Test fixtures: in-memory SQLite, seeded zone graph, authenticated clients.

The suite exercises the real application (routers, services, repositories);
only the database URL and the simulator are swapped out.
"""
import os

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-ci-only")
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("RATE_LIMIT_PER_MINUTE", "10000")

import pytest
from httpx import ASGITransport, AsyncClient

import app.core.cache as cache
import app.core.database as database
import app.seed as seed_module
from app.core.database import Base


@pytest.fixture()
async def client():
    """Fresh app + fresh in-memory database and cache per test."""
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    cache._redis_healthy = False  # force in-memory cache in tests
    cache._memory_store.clear()

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    factory = async_sessionmaker(engine, expire_on_commit=False)
    database._engine = engine
    database._session_factory = factory

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_module.seed()

    from app.main import create_app

    app = create_app()
    # Bypass lifespan: seeding is done above and the simulator must not run in tests.
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as http:
        yield http

    await engine.dispose()
    database._engine = None
    database._session_factory = None


async def _login(client: AsyncClient, email: str, password: str) -> dict[str, str]:
    response = await client.post("/api/v1/auth/login/json", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
async def fan_headers(client: AsyncClient) -> dict[str, str]:
    return await _login(client, "fan@stadiummind.ai", "StadiumMind!Fan1")


@pytest.fixture()
async def volunteer_headers(client: AsyncClient) -> dict[str, str]:
    return await _login(client, "volunteer@stadiummind.ai", "StadiumMind!Vol1")


@pytest.fixture()
async def operator_headers(client: AsyncClient) -> dict[str, str]:
    return await _login(client, "operator@stadiummind.ai", "StadiumMind!Ops1")


@pytest.fixture()
async def commander_headers(client: AsyncClient) -> dict[str, str]:
    return await _login(client, "commander@stadiummind.ai", "StadiumMind!Cmd1")
