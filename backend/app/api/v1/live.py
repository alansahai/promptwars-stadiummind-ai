"""WebSocket live telemetry feed.

Clients authenticate by passing their JWT as a `token` query parameter, then
receive a heatmap + KPI snapshot every few seconds. A background simulator
drifts the underlying readings so the demo feels alive.
"""
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.core.database import get_session_factory
from app.core.logging import get_logger
from app.core.security import decode_token
from app.services.gemini import get_gemini
from app.services.insights import InsightsService

router = APIRouter(tags=["live"])
logger = get_logger(__name__)

BROADCAST_INTERVAL_SECONDS = 4


@router.websocket("/ws/live")
async def live_feed(websocket: WebSocket, token: str = "") -> None:
    try:
        payload = decode_token(token)
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await websocket.accept()
    logger.info("WebSocket connected", extra={"user": payload.sub})
    try:
        while True:
            async with get_session_factory()() as session:
                service = InsightsService(session, get_gemini())
                dashboard = await service.dashboard()
                heatmap = await service.crowd.heatmap()
            await websocket.send_json(
                {
                    "type": "snapshot",
                    "kpis": dashboard.kpis.model_dump(mode="json"),
                    "alerts": [a.model_dump(mode="json") for a in dashboard.alerts],
                    "zones": [z.model_dump(mode="json") for z in heatmap.zones],
                }
            )
            await asyncio.sleep(BROADCAST_INTERVAL_SECONDS)
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected", extra={"user": payload.sub})
