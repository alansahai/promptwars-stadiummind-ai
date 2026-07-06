"""Unit tests for the AI/infra service layer: Gemini fallback, cache, maps, simulator."""
import pytest
from httpx import AsyncClient

import app.core.cache as cache
from app.core.cache import cache_get, cache_incr_window, cache_set
from app.services.gemini import GeminiService
from app.services.maps import OFFLINE_GUIDE, MapsService

# --- GeminiService ----------------------------------------------------------

async def test_gemini_offline_serves_fallback_text():
    service = GeminiService()
    assert service.live is False
    result = await service.generate("any prompt", fallback="deterministic answer")
    assert result == "deterministic answer"


async def test_gemini_offline_serves_fallback_json():
    service = GeminiService()
    fallback = {"checklist": ["a", "b"], "eta": 5}
    result = await service.generate_json("any prompt", fallback=fallback)
    assert result == fallback


# --- Cache -------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _memory_cache():
    cache._redis_healthy = False
    cache._memory_store.clear()
    yield
    cache._memory_store.clear()


async def test_cache_roundtrip_and_expiry_key_isolation():
    await cache_set("k1", {"value": 42}, ttl=60)
    assert await cache_get("k1") == {"value": 42}
    assert await cache_get("other") is None


async def test_rate_limit_window_counts_monotonically():
    counts = [await cache_incr_window("rl:test", 60) for _ in range(5)]
    assert counts == [1, 2, 3, 4, 5]


# --- MapsService -------------------------------------------------------------

async def test_maps_offline_guide_without_key():
    service = MapsService()
    assert service.live is False
    result = await service.transit_to_stadium("Mexico City Airport")
    assert result.source == "offline_guide"
    assert result.steps == OFFLINE_GUIDE
    assert result.total_duration_min == sum(s.duration_min for s in OFFLINE_GUIDE)


async def test_transit_endpoint(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/navigation/transit", json={"origin": "Zócalo, Mexico City"}, headers=fan_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source"] in ("offline_guide", "google_maps")
    assert len(body["steps"]) >= 1
    assert body["total_duration_min"] > 0


async def test_transit_requires_auth(client: AsyncClient):
    response = await client.post("/api/v1/navigation/transit", json={"origin": "Zócalo"})
    assert response.status_code == 401


async def test_transit_validates_origin_length(client: AsyncClient, fan_headers: dict):
    response = await client.post("/api/v1/navigation/transit", json={"origin": "ab"}, headers=fan_headers)
    assert response.status_code == 422


# --- Digital-twin simulator ---------------------------------------------------

async def test_simulator_tick_appends_readings(client: AsyncClient, fan_headers: dict):
    """One simulator tick must produce a fresh reading for every zone."""
    from sqlalchemy import func, select

    import app.core.database as database
    from app.models import ZoneReading
    from app.services.simulator import _tick

    factory = database.get_session_factory()
    async with factory() as session:
        before = (await session.execute(select(func.count()).select_from(ZoneReading))).scalar_one()

    await _tick()

    async with factory() as session:
        after = (await session.execute(select(func.count()).select_from(ZoneReading))).scalar_one()
    assert after == before + 27  # one new reading per seeded zone

    # Occupancy stays within physical bounds after the tick.
    heatmap = await client.get("/api/v1/crowd/heatmap", headers=fan_headers)
    for zone in heatmap.json()["zones"]:
        assert 0 <= zone["occupancy"] <= zone["capacity"] * 1.1 + 1
