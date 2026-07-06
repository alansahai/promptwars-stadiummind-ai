"""Dashboard KPIs, alerts and AI insights."""
from httpx import AsyncClient


async def test_dashboard_kpis(client: AsyncClient, operator_headers: dict):
    response = await client.get("/api/v1/dashboard", headers=operator_headers)
    assert response.status_code == 200
    kpis = response.json()["kpis"]
    assert kpis["total_occupancy"] > 0
    assert 0 < kpis["occupancy_pct"] <= 110
    assert kpis["energy_usage_kwh"] > 0
    assert kpis["active_incidents"] == 0


async def test_dashboard_alerts_reference_real_zones(client: AsyncClient, operator_headers: dict):
    response = await client.get("/api/v1/dashboard", headers=operator_headers)
    zones = {z["code"] for z in (await client.get("/api/v1/crowd/zones", headers=operator_headers)).json()}
    for alert in response.json()["alerts"]:
        assert alert["zone_code"] in zones
        assert alert["severity"] in ("high", "critical")


async def test_insights_structure(client: AsyncClient, operator_headers: dict):
    response = await client.get("/api/v1/dashboard/insights", headers=operator_headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body["executive_summary"]) > 50
    assert body["current_risks"]
    assert body["recommended_actions"]
    assert body["operational_insights"]


async def test_health_endpoint_public(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_security_headers_present(client: AsyncClient):
    response = await client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "x-request-id" in response.headers
