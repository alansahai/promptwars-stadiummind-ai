"""Incidents: creation with AI plan, lifecycle, pagination, RBAC."""
from httpx import AsyncClient

INCIDENT = {
    "incident_type": "medical",
    "severity": "high",
    "title": "Collapsed spectator in North Stand",
    "description": "Male, ~60, unresponsive near sector 104 row F. Bystander started CPR.",
    "zone_code": "S1",
}


async def test_create_incident_generates_plan(client: AsyncClient, volunteer_headers: dict):
    response = await client.post("/api/v1/incidents", json=INCIDENT, headers=volunteer_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "reported"
    plan = body["ai_plan"]
    assert len(plan["checklist"]) >= 3
    assert plan["dispatch"][0]["count"] >= 1
    assert plan["risk_analysis"]
    assert plan["estimated_resolution_minutes"] > 0
    assert len(body["timeline"]) == 2


async def test_severity_scales_dispatch(client: AsyncClient, volunteer_headers: dict):
    low = await client.post(
        "/api/v1/incidents", json={**INCIDENT, "severity": "low"}, headers=volunteer_headers
    )
    critical = await client.post(
        "/api/v1/incidents", json={**INCIDENT, "severity": "critical"}, headers=volunteer_headers
    )
    low_eta = low.json()["ai_plan"]["estimated_resolution_minutes"]
    critical_eta = critical.json()["ai_plan"]["estimated_resolution_minutes"]
    assert critical_eta > low_eta


async def test_status_update_requires_commander(
    client: AsyncClient, volunteer_headers: dict, commander_headers: dict
):
    created = await client.post("/api/v1/incidents", json=INCIDENT, headers=volunteer_headers)
    incident_id = created.json()["id"]

    denied = await client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "dispatched", "note": "Units en route"},
        headers=volunteer_headers,
    )
    assert denied.status_code == 403

    updated = await client.patch(
        f"/api/v1/incidents/{incident_id}/status",
        json={"status": "resolved", "note": "Patient stabilised"},
        headers=commander_headers,
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["status"] == "resolved"
    assert body["resolved_at"] is not None
    assert any("resolved" in e["event"] for e in body["timeline"])


async def test_pagination_and_filter(client: AsyncClient, volunteer_headers: dict):
    for _ in range(3):
        await client.post("/api/v1/incidents", json=INCIDENT, headers=volunteer_headers)
    response = await client.get(
        "/api/v1/incidents?page=1&page_size=2&status=reported", headers=volunteer_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2


async def test_invalid_incident_rejected(client: AsyncClient, volunteer_headers: dict):
    response = await client.post(
        "/api/v1/incidents",
        json={**INCIDENT, "incident_type": "alien_invasion"},
        headers=volunteer_headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
