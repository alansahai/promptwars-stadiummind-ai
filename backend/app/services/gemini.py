"""Google Gemini integration.

Every AI feature in StadiumMind routes through this service. When a
`GEMINI_API_KEY` is configured, calls go to the live Gemini API via the
Google AI SDK. Without a key (CI, offline demos, judges cloning the repo),
the service degrades to a deterministic expert-system fallback so every
feature remains fully functional — this is also what makes the AI layer
unit-testable.
"""
import asyncio
import json
import re
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

SYSTEM_PERSONA = (
    "You are StadiumMind AI, the operations intelligence for a FIFA World Cup 2026 "
    "smart stadium. Be precise, calm and safety-first. Ground every answer in the "
    "live telemetry provided. Never invent zone names or numbers."
)


class GeminiService:
    """Thin async wrapper over the Google AI SDK with a deterministic fallback."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._model = None
        if self._settings.gemini_api_key:
            try:
                import google.generativeai as genai

                genai.configure(api_key=self._settings.gemini_api_key)
                self._model = genai.GenerativeModel(
                    self._settings.gemini_model, system_instruction=SYSTEM_PERSONA
                )
                logger.info("Gemini live mode enabled (%s)", self._settings.gemini_model)
            except Exception:
                logger.exception("Gemini SDK init failed; using deterministic fallback")
        else:
            logger.info("No GEMINI_API_KEY set; using deterministic AI fallback")

    @property
    def live(self) -> bool:
        return self._model is not None

    async def generate(self, prompt: str, *, fallback: str) -> str:
        """Generate free text; return `fallback` if the live model is unavailable."""
        if not self._model:
            return fallback
        try:
            response = await asyncio.to_thread(self._model.generate_content, prompt)
            return response.text.strip()
        except Exception:
            logger.exception("Gemini call failed; serving fallback")
            return fallback

    async def generate_json(self, prompt: str, *, fallback: dict[str, Any]) -> dict[str, Any]:
        """Generate structured JSON; validate and fall back on any failure."""
        if not self._model:
            return fallback
        try:
            response = await asyncio.to_thread(
                self._model.generate_content,
                prompt + "\n\nRespond with a single valid JSON object and nothing else.",
            )
            text = response.text.strip()
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            return fallback
        except Exception:
            logger.exception("Gemini JSON call failed; serving fallback")
            return fallback


_service: GeminiService | None = None


def get_gemini() -> GeminiService:
    global _service
    if _service is None:
        _service = GeminiService()
    return _service
