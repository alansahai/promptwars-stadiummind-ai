"""Crowd intelligence: heatmap, forecasting, queue estimation."""
from httpx import AsyncClient

from app.core.constants import CongestionLevel
from app.services.crowd import classify_congestion


def test_congestion_classification_boundaries():
    assert classify_congestion(0.0) == CongestionLevel.LOW
    assert classify_congestion(0.45) == CongestionLevel.LOW
    assert classify_congestion(0.60) == CongestionLevel.MODERATE
    assert classify_congestion(0.80) == CongestionLevel.HIGH
    assert classify_congestion(0.95) == CongestionLevel.CRITICAL
    assert classify_congestion(1.0) == CongestionLevel.CRITICAL


async def test_heatmap_returns_all_zones(client: AsyncClient, fan_headers: dict):
    response = await client.get("/api/v1/crowd/heatmap", headers=fan_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["stadium_capacity"] > 0
    assert len(body["zones"]) == 27
    zone = body["zones"][0]
    assert {"code", "density", "congestion", "trend", "occupancy"} <= zone.keys()
    assert 0 <= zone["density"] <= 1


async def test_forecast_known_zone(client: AsyncClient, volunteer_headers: dict):
    response = await client.get("/api/v1/crowd/forecast/C1", headers=volunteer_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["zone_code"] == "C1"
    assert len(body["forecast"]) == 5
    assert body["explanation"]
    horizons = [p["minutes_ahead"] for p in body["forecast"]]
    assert horizons == sorted(horizons)


async def test_forecast_unknown_zone_404(client: AsyncClient, volunteer_headers: dict):
    response = await client.get("/api/v1/crowd/forecast/NOPE", headers=volunteer_headers)
    assert response.status_code == 404


async def test_forecast_requires_volunteer_role(client: AsyncClient, fan_headers: dict):
    response = await client.get("/api/v1/crowd/forecast/C1", headers=fan_headers)
    assert response.status_code == 403


async def test_queue_estimates_sorted_desc(client: AsyncClient, fan_headers: dict):
    response = await client.get("/api/v1/crowd/queues", headers=fan_headers)
    assert response.status_code == 200
    waits = [q["estimated_wait_minutes"] for q in response.json()]
    assert waits == sorted(waits, reverse=True)
    assert len(waits) > 0
