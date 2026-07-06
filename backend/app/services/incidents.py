"""Emergency Command Center: incident lifecycle with AI-generated response plans."""
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import IncidentSeverity, IncidentStatus, IncidentType
from app.core.exceptions import NotFoundError
from app.models import Incident
from app.repositories.incidents import AuditRepository, IncidentRepository
from app.schemas.incident import IncidentCreate, IncidentStatusUpdate
from app.services.gemini import GeminiService

# Deterministic response doctrine per incident type — used directly as the
# fallback plan and as grounding context for Gemini in live mode.
RESPONSE_DOCTRINE: dict[str, dict] = {
    IncidentType.FIRE.value: {
        "checklist": [
            "Confirm alarm and locate fire source via CCTV",
            "Notify fire brigade and on-site fire marshal",
            "Trigger PA evacuation announcement for affected sector",
            "Unlock all emergency exits in adjacent zones",
            "Shut down HVAC in the affected sector to limit smoke spread",
            "Establish exclusion perimeter and reroute crowd flows",
        ],
        "dispatch": [
            {"unit": "Fire suppression team", "count": 2, "rationale": "Primary response and containment"},
            {"unit": "Medical team", "count": 2, "rationale": "Smoke inhalation and evacuation injuries"},
            {"unit": "Stewards", "count": 12, "rationale": "Directed evacuation of adjacent sectors"},
        ],
        "risk": "Fire in an occupied sector risks smoke propagation through concourses and panic-driven crowd surges at exits. Priority is compartmentalisation and phased evacuation.",
        "eta": 25,
    },
    IncidentType.MEDICAL.value: {
        "checklist": [
            "Dispatch nearest medical responder with AED",
            "Clear a corridor for stretcher access",
            "Alert stadium medical center to prepare receiving bay",
            "Collect witness statements and incident details",
            "Log patient handover and notify next of kin desk",
        ],
        "dispatch": [
            {"unit": "Paramedic team", "count": 1, "rationale": "Immediate patient stabilisation"},
            {"unit": "Stewards", "count": 4, "rationale": "Crowd screen and corridor clearance"},
        ],
        "risk": "Delayed access through dense crowds is the primary risk; response time is the dominant survival factor for cardiac events.",
        "eta": 12,
    },
    IncidentType.SECURITY.value: {
        "checklist": [
            "Verify threat via CCTV and nearest steward",
            "Dispatch security team; establish soft perimeter",
            "Notify police liaison officer in the command center",
            "Preserve CCTV footage for evidence",
            "De-escalate and remove subjects via service corridor",
        ],
        "dispatch": [
            {"unit": "Security team", "count": 2, "rationale": "Containment and de-escalation"},
            {"unit": "Police liaison", "count": 1, "rationale": "Statutory response and arrest authority"},
        ],
        "risk": "Escalation in a dense crowd can trigger secondary surges; discreet containment beats visible force.",
        "eta": 15,
    },
    IncidentType.LOST_CHILD.value: {
        "checklist": [
            "Broadcast description to all stewards via radio (not PA)",
            "Secure all exit gates with soft-hold protocol",
            "Review CCTV from last known location outward",
            "Escort guardian to the family reunification point",
            "On location, verify guardian identity before reunification",
        ],
        "dispatch": [
            {"unit": "Stewards", "count": 8, "rationale": "Sector sweep from last known location"},
            {"unit": "Security team", "count": 1, "rationale": "Gate soft-hold and CCTV review"},
        ],
        "risk": "The first 10 minutes are critical; gate soft-holds must balance child safety against exit-flow congestion.",
        "eta": 20,
    },
    IncidentType.CROWD_SURGE.value: {
        "checklist": [
            "Freeze inbound flow to the affected zone at upstream pinch points",
            "Open all auxiliary corridors and relief gates",
            "Deploy stewards to slow and laminate crowd flow",
            "Issue calm PA guidance with alternate route instructions",
            "Monitor density telemetry until below 70% threshold",
        ],
        "dispatch": [
            {"unit": "Stewards", "count": 16, "rationale": "Flow lamination and rerouting"},
            {"unit": "Medical team", "count": 1, "rationale": "Standby for crush injuries"},
        ],
        "risk": "Density above 5 people/m² risks progressive crowd collapse; upstream flow cutoff is the only reliable control.",
        "eta": 18,
    },
    IncidentType.INFRASTRUCTURE.value: {
        "checklist": [
            "Isolate affected system (power/water/HVAC) at local panel",
            "Dispatch facilities engineer with fault diagnosis kit",
            "Assess spectator impact and activate contingency (lighting/generators)",
            "Cordon hazardous area and post signage",
            "Log fault and schedule permanent repair post-event",
        ],
        "dispatch": [
            {"unit": "Facilities engineers", "count": 2, "rationale": "Fault isolation and repair"},
            {"unit": "Stewards", "count": 2, "rationale": "Area cordon"},
        ],
        "risk": "Cascading utility failures can disable safety systems; verify fire alarm and emergency lighting integrity first.",
        "eta": 40,
    },
}

SEVERITY_MULTIPLIER = {
    IncidentSeverity.LOW.value: 0.6,
    IncidentSeverity.MEDIUM.value: 1.0,
    IncidentSeverity.HIGH.value: 1.5,
    IncidentSeverity.CRITICAL.value: 2.0,
}


class IncidentService:
    def __init__(self, session: AsyncSession, gemini: GeminiService) -> None:
        self.repo = IncidentRepository(session)
        self.audit = AuditRepository(session)
        self.gemini = gemini

    async def _generate_plan(self, payload: IncidentCreate) -> dict:
        doctrine = RESPONSE_DOCTRINE[payload.incident_type.value]
        multiplier = SEVERITY_MULTIPLIER[payload.severity.value]
        fallback = {
            "checklist": doctrine["checklist"],
            "dispatch": [
                {**d, "count": max(1, round(d["count"] * multiplier)), "staging_zone": payload.zone_code}
                for d in doctrine["dispatch"]
            ],
            "risk_analysis": doctrine["risk"],
            "estimated_resolution_minutes": round(doctrine["eta"] * multiplier),
        }
        prompt = (
            f"Incident: {payload.incident_type.value} ({payload.severity.value}) in zone {payload.zone_code}. "
            f"Title: {payload.title}. Details: {payload.description}. "
            f"Standard doctrine: {doctrine}. "
            "Produce JSON with keys: checklist (list of strings), dispatch (list of "
            "{unit, count, staging_zone, rationale}), risk_analysis (string), estimated_resolution_minutes (int). "
            "Adapt the doctrine to the specific details."
        )
        return await self.gemini.generate_json(prompt, fallback=fallback)

    async def create(self, payload: IncidentCreate, actor: str) -> Incident:
        plan = await self._generate_plan(payload)
        now = datetime.now(UTC).isoformat()
        incident = Incident(
            incident_type=payload.incident_type.value,
            severity=payload.severity.value,
            status=IncidentStatus.REPORTED.value,
            title=payload.title,
            description=payload.description,
            zone_code=payload.zone_code.upper(),
            reported_by=actor,
            ai_plan=plan,
            timeline=[
                {"at": now, "event": "Incident reported", "actor": actor},
                {"at": now, "event": "AI response plan generated", "actor": "StadiumMind AI"},
            ],
        )
        await self.repo.add(incident)
        await self.audit.record(actor, "incident.create", f"incident:{incident.id}",
                                {"type": payload.incident_type.value, "severity": payload.severity.value})
        return incident

    async def update_status(self, incident_id: str, update: IncidentStatusUpdate, actor: str) -> Incident:
        incident = await self.repo.get(incident_id)
        if not incident:
            raise NotFoundError("Incident not found")
        now = datetime.now(UTC)
        incident.status = update.status.value
        event = f"Status changed to {update.status.value}" + (f" — {update.note}" if update.note else "")
        incident.timeline = [*incident.timeline, {"at": now.isoformat(), "event": event, "actor": actor}]
        if update.status == IncidentStatus.RESOLVED:
            incident.resolved_at = now
        await self.audit.record(actor, "incident.status", f"incident:{incident.id}", {"status": update.status.value})
        return incident

    async def list(self, page: int, page_size: int, status: str | None):
        return await self.repo.list_paginated(page=page, page_size=page_size, status=status)

    async def get(self, incident_id: str) -> Incident:
        incident = await self.repo.get(incident_id)
        if not incident:
            raise NotFoundError("Incident not found")
        return incident
