"""Assistant: fan chat grounding, volunteer copilot, translation, action plans."""
from httpx import AsyncClient


async def test_fan_chat_answers_food_question(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/assistant/fan/chat",
        json={"message": "Where can I get food with the shortest queue?"},
        headers=fan_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert "Food court" in body["reply"] or "food" in body["reply"].lower()
    assert body["grounded_on"]
    assert body["suggestions"]


async def test_fan_chat_grounded_in_live_telemetry(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/assistant/fan/chat", json={"message": "When is the next match?"}, headers=fan_headers
    )
    body = response.json()
    assert "zone occupancy telemetry" in body["grounded_on"]
    assert "kickoff" in body["reply"].lower() or "match" in body["reply"].lower()


async def test_volunteer_chat_requires_role(client: AsyncClient, fan_headers: dict, volunteer_headers: dict):
    payload = {"message": "A child is separated from parents at Gate B"}
    assert (
        await client.post("/api/v1/assistant/volunteer/chat", json=payload, headers=fan_headers)
    ).status_code == 403
    response = await client.post(
        "/api/v1/assistant/volunteer/chat", json=payload, headers=volunteer_headers
    )
    assert response.status_code == 200
    assert response.json()["reply"]


async def test_translation(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/assistant/translate",
        json={"text": "Please proceed to Gate C for entry.", "target_language": "es"},
        headers=fan_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["translated"]
    assert body["target_language"] == "es"


async def test_action_plan_structure(client: AsyncClient, volunteer_headers: dict):
    response = await client.post(
        "/api/v1/assistant/volunteer/action-plan",
        json={"situation": "Spilled drinks causing slip hazard near escalator", "zone_code": "C2"},
        headers=volunteer_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["steps"]) >= 3
    assert body["talking_points"]


async def test_chat_input_validation(client: AsyncClient, fan_headers: dict):
    response = await client.post(
        "/api/v1/assistant/fan/chat", json={"message": "x" * 5000}, headers=fan_headers
    )
    assert response.status_code == 422
