"""Navigation: routing profiles, accessibility constraints, evacuation."""
from httpx import AsyncClient


async def test_fastest_route(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/navigation/route",
        json={"origin": "GA", "destination": "S3", "profile": "fastest"},
        headers=fan_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["steps"][0]["zone_code"] == "GA"
    assert body["steps"][-1]["zone_code"] == "S3"
    assert body["total_distance_m"] > 0
    assert body["estimated_minutes"] > 0


async def test_wheelchair_route_only_accessible_zones(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/navigation/route",
        json={"origin": "P1", "destination": "S5", "profile": "wheelchair"},
        headers=fan_headers,
    )
    assert response.status_code == 200
    assert all(step["is_accessible"] for step in response.json()["steps"])


async def test_least_crowded_route_valid(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/navigation/route",
        json={"origin": "GB", "destination": "S4", "profile": "least_crowded"},
        headers=fan_headers,
    )
    assert response.status_code == 200
    assert 0 <= response.json()["crowd_exposure"] <= 1


async def test_route_unknown_zone_404(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/navigation/route",
        json={"origin": "XX", "destination": "S1", "profile": "fastest"},
        headers=fan_headers,
    )
    assert response.status_code == 404


async def test_evacuation_returns_gate_routes(client: AsyncClient, volunteer_headers: dict):
    response = await client.post(
        "/api/v1/navigation/evacuation", json={"zone_code": "S1"}, headers=volunteer_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["guidance"]
    assert 1 <= len(body["routes"]) <= 3
    for route in body["routes"]:
        assert route["steps"][-1]["zone_code"].startswith("G")
    minutes = [r["estimated_minutes"] for r in body["routes"]]
    assert minutes == sorted(minutes)


async def test_evacuation_requires_volunteer(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/navigation/evacuation", json={"zone_code": "S1"}, headers=fan_headers
    )
    assert response.status_code == 403
