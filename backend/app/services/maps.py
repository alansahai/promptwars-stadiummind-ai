"""Google Maps integration: transit directions to the stadium.

When GOOGLE_MAPS_API_KEY is configured, journeys are planned live via the
Google Maps Directions API (transit mode). Without a key the service serves
the curated matchday transit guide, so the feature keeps working in any
environment — the same graceful-degradation contract as GeminiService.
"""
from typing import Any

import httpx

from app.core.cache import cache_get, cache_set
from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.navigation import TransitResponse, TransitStep

logger = get_logger(__name__)

DIRECTIONS_URL = "https://maps.googleapis.com/maps/api/directions/json"
STADIUM_ADDRESS = "Estadio Azteca, Calz. de Tlalpan 3465, Mexico City, Mexico"

OFFLINE_GUIDE: list[TransitStep] = [
    TransitStep(mode="walk", instruction="Walk to your nearest Metro station", duration_min=8),
    TransitStep(
        mode="transit",
        instruction="Take Metro Line 2 toward Tasqueña, then Tren Ligero to Estadio Azteca station",
        duration_min=35,
    ),
    TransitStep(
        mode="walk",
        instruction="Follow the signed fan walkway from the station to your assigned gate (A–D)",
        duration_min=12,
    ),
]


class MapsService:
    """Thin async wrapper over the Google Maps Directions API with offline fallback."""

    def __init__(self) -> None:
        self._api_key = get_settings().google_maps_api_key

    @property
    def live(self) -> bool:
        return bool(self._api_key)

    @staticmethod
    def _parse_steps(route: dict[str, Any]) -> tuple[list[TransitStep], int]:
        leg = route["legs"][0]
        steps: list[TransitStep] = []
        for step in leg["steps"]:
            mode = step.get("travel_mode", "TRANSIT").lower()
            if mode == "transit":
                transit = step.get("transit_details", {})
                line = transit.get("line", {}).get("short_name") or transit.get("line", {}).get("name", "")
                arrival = transit.get("arrival_stop", {}).get("name", "")
                instruction = f"Take {line} to {arrival}".strip()
            else:
                instruction = step.get("html_instructions", "Continue")
                # Directions API returns HTML; strip tags for a plain-text UI.
                for tag in ("<b>", "</b>", "<div style=\"font-size:0.9em\">", "</div>", "&nbsp;"):
                    instruction = instruction.replace(tag, " ")
                instruction = " ".join(instruction.split())
            steps.append(
                TransitStep(
                    mode=mode,
                    instruction=instruction,
                    duration_min=max(1, round(step["duration"]["value"] / 60)),
                )
            )
        total_min = max(1, round(leg["duration"]["value"] / 60))
        return steps, total_min

    async def transit_to_stadium(self, origin: str) -> TransitResponse:
        cache_key = f"maps:transit:{origin.lower().strip()}"
        cached = await cache_get(cache_key)
        if cached:
            return TransitResponse(**cached)

        response = await self._plan(origin)
        await cache_set(cache_key, response.model_dump(mode="json"), ttl=300)
        return response

    async def _plan(self, origin: str) -> TransitResponse:
        fallback = TransitResponse(
            origin=origin,
            destination=STADIUM_ADDRESS,
            total_duration_min=sum(s.duration_min for s in OFFLINE_GUIDE),
            steps=OFFLINE_GUIDE,
            source="offline_guide",
        )
        if not self._api_key:
            return fallback
        try:
            async with httpx.AsyncClient(timeout=8) as client:
                result = await client.get(
                    DIRECTIONS_URL,
                    params={
                        "origin": origin,
                        "destination": STADIUM_ADDRESS,
                        "mode": "transit",
                        "key": self._api_key,
                    },
                )
                result.raise_for_status()
                payload = result.json()
            if payload.get("status") != "OK" or not payload.get("routes"):
                logger.warning("Directions API returned %s; serving offline guide", payload.get("status"))
                return fallback
            steps, total_min = self._parse_steps(payload["routes"][0])
            return TransitResponse(
                origin=origin,
                destination=STADIUM_ADDRESS,
                total_duration_min=total_min,
                steps=steps,
                source="google_maps",
            )
        except Exception:
            logger.exception("Directions API call failed; serving offline guide")
            return fallback


_service: MapsService | None = None


def get_maps() -> MapsService:
    global _service
    if _service is None:
        _service = MapsService()
    return _service
