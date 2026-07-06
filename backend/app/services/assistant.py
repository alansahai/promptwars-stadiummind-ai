"""Fan Assistant & Volunteer AI Copilot.

Both assistants are grounded in live stadium telemetry (occupancy, queues,
incidents) plus static event knowledge (schedule, food, transport). Gemini
answers in live mode; a keyword-routed knowledge base answers offline so the
demo never breaks.
"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import SUPPORTED_LANGUAGES
from app.repositories.incidents import IncidentRepository
from app.schemas.assistant import (
    ActionPlanRequest,
    ActionPlanResponse,
    ChatRequest,
    ChatResponse,
    TranslateRequest,
    TranslateResponse,
)
from app.services.crowd import CrowdService
from app.services.gemini import GeminiService

MATCH_SCHEDULE = [
    {"match": "Mexico vs Poland", "kickoff": "2026-07-06 17:00", "gate_open": "14:00"},
    {"match": "Brazil vs Morocco", "kickoff": "2026-07-08 20:00", "gate_open": "17:00"},
    {"match": "Quarter-final 2", "kickoff": "2026-07-11 16:00", "gate_open": "13:00"},
]

STATIC_KNOWLEDGE = {
    "food": "Food courts are on Level 1 (zones F1, F2) and Level 2 (F3). Shortest queues are usually at F3. Vegetarian, halal and gluten-free options at every outlet; tap-to-pay only.",
    "parking": "Parking lots P1–P4 open 4 hours before kickoff. Accessible parking is in P1 next to Gate A elevators. Pre-booking via the FIFA app is required on match days.",
    "transport": "Metro Line 2 (Estadio station) runs every 3 minutes after the final whistle. Shuttle buses to downtown depart from Gate D. Ride-share pickup is at Lot P4.",
    "accessibility": "Step-free routes connect every gate to all seating levels via elevators at Gates A and C. Wheelchair loans, sensory rooms and audio-descriptive commentary headsets are available at Guest Services (Zone CS1).",
    "schedule": "Upcoming here: " + "; ".join(f"{m['match']} — kickoff {m['kickoff']} (gates {m['gate_open']})" for m in MATCH_SCHEDULE),
    "tickets": "Mobile tickets only — have your FIFA app QR ready before the gate. Screenshots are rejected by the scanners.",
}

LANGUAGE_NAMES = {
    "en": "English", "es": "Spanish", "fr": "French", "pt": "Portuguese",
    "ar": "Arabic", "de": "German", "ja": "Japanese", "hi": "Hindi",
}


class AssistantService:
    def __init__(self, session: AsyncSession, gemini: GeminiService) -> None:
        self.gemini = gemini
        self.crowd = CrowdService(session, gemini)
        self.incidents = IncidentRepository(session)

    async def _live_context(self) -> tuple[str, list[str]]:
        heatmap = await self.crowd.heatmap()
        queues = await self.crowd.queue_estimates()
        busiest = sorted(heatmap.zones, key=lambda z: z.density, reverse=True)[:3]
        sources = ["zone occupancy telemetry", "queue wait estimates"]
        context = (
            f"Stadium occupancy: {heatmap.total_occupancy}/{heatmap.stadium_capacity}. "
            f"Busiest zones: {', '.join(f'{z.name} ({z.density:.0%})' for z in busiest)}. "
            f"Longest waits: {', '.join(f'{q.zone_name} ~{q.estimated_wait_minutes:.0f} min' for q in queues[:3])}."
        )
        return context, sources

    def _offline_answer(self, message: str, context: str) -> tuple[str, list[str]]:
        text = message.lower()
        for topic, answer in STATIC_KNOWLEDGE.items():
            keywords = {
                "food": ["food", "eat", "restaurant", "drink", "hungry", "snack"],
                "parking": ["park", "car", "lot"],
                "transport": ["metro", "bus", "train", "transport", "taxi", "uber", "leave"],
                "accessibility": ["wheelchair", "accessib", "disab", "elevator", "step-free", "sensory"],
                "schedule": ["match", "schedule", "kickoff", "game", "fixture", "when"],
                "tickets": ["ticket", "qr", "entry", "gate pass"],
            }[topic]
            if any(k in text for k in keywords):
                return f"{answer}\n\nLive update: {context}", [topic]
        return (
            "I can help with match schedules, food, directions, parking, transport, "
            f"tickets and accessibility. Live update: {context}",
            ["general"],
        )

    async def fan_chat(self, request: ChatRequest) -> ChatResponse:
        context, sources = await self._live_context()
        fallback_reply, topics = self._offline_answer(request.message, context)
        history = "\n".join(f"{m.role}: {m.content}" for m in request.history[-6:])
        reply = await self.gemini.generate(
            f"Live stadium telemetry: {context}\nEvent knowledge: {STATIC_KNOWLEDGE}\n"
            f"Conversation so far:\n{history}\nFan asks (answer in {LANGUAGE_NAMES.get(request.language, 'English')}): "
            f"{request.message}",
            fallback=fallback_reply,
        )
        return ChatResponse(
            reply=reply,
            suggestions=["Shortest food queue?", "Route to my seat", "Transport after the match", "Accessible facilities"],
            grounded_on=sources + topics,
        )

    async def volunteer_chat(self, request: ChatRequest) -> ChatResponse:
        context, sources = await self._live_context()
        active = await self.incidents.active_count()
        fallback = (
            f"Volunteer briefing — {context} Active incidents: {active}. "
            "For any medical situation call channel 3 immediately; for lost children use the radio "
            "(never the PA) and start the gate soft-hold protocol; for crowd concerns report density "
            "observations to the command center with your zone code."
        )
        history = "\n".join(f"{m.role}: {m.content}" for m in request.history[-6:])
        reply = await self.gemini.generate(
            f"You are briefing a stadium volunteer. Telemetry: {context} Active incidents: {active}.\n"
            f"Conversation:\n{history}\nVolunteer asks: {request.message}\n"
            "Give precise, procedural guidance. Escalate anything involving safety.",
            fallback=fallback,
        )
        return ChatResponse(reply=reply, suggestions=["Lost child protocol", "Report crowd surge", "Medical escalation steps"], grounded_on=sources + ["incident registry"])

    async def translate(self, request: TranslateRequest) -> TranslateResponse:
        target = LANGUAGE_NAMES.get(request.target_language, request.target_language)
        translated = await self.gemini.generate(
            f"Translate the following stadium message to {target}. Output only the translation.\n\n{request.text}",
            fallback=f"[{target}] {request.text}",
        )
        return TranslateResponse(
            translated=translated,
            source_language="auto",
            target_language=request.target_language
            if request.target_language in SUPPORTED_LANGUAGES
            else request.target_language,
        )

    async def action_plan(self, request: ActionPlanRequest) -> ActionPlanResponse:
        fallback = {
            "steps": [
                "Assess the situation from a safe position and note exact location",
                "Radio the command center with your zone code and a one-line summary",
                "Keep bystanders clear and reassure those affected",
                "Follow command center instructions; do not improvise beyond training",
                "Log the outcome in the volunteer app after resolution",
            ],
            "escalate_to": "Command Center (radio channel 1)",
            "talking_points": [
                "Help is on the way — trained responders have been notified.",
                "Please give us a little space so responders can work.",
            ],
        }
        data = await self.gemini.generate_json(
            f"A stadium volunteer reports: {request.situation} (zone {request.zone_code or 'unknown'}). "
            "Produce JSON: steps (5 concrete actions), escalate_to (string or null), "
            "talking_points (2 calm sentences to say to fans).",
            fallback=fallback,
        )
        return ActionPlanResponse(**{**fallback, **{k: v for k, v in data.items() if v}})
