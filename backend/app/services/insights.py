"""Operations Dashboard KPIs and Gemini-powered AI Insights."""
import math
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache_get, cache_set
from app.core.config import get_settings
from app.core.constants import CongestionLevel
from app.repositories.incidents import IncidentRepository
from app.schemas.dashboard import Alert, DashboardResponse, InsightsResponse, KpiSnapshot
from app.services.crowd import CrowdService
from app.services.gemini import GeminiService

# Empirically calibrated demo constants for the energy model.
ENERGY_BASE_KWH = 3200.0
ENERGY_PER_OCCUPANT_KWH = 0.042


class InsightsService:
    def __init__(self, session: AsyncSession, gemini: GeminiService) -> None:
        self.crowd = CrowdService(session, gemini)
        self.incidents = IncidentRepository(session)
        self.gemini = gemini

    async def dashboard(self) -> DashboardResponse:
        heatmap = await self.crowd.heatmap()
        queues = await self.crowd.queue_estimates()
        active_incidents = await self.incidents.active_count()
        critical_zones = [z for z in heatmap.zones if z.congestion == CongestionLevel.CRITICAL]
        high_zones = [z for z in heatmap.zones if z.congestion == CongestionLevel.HIGH]
        gates = [z for z in heatmap.zones if z.zone_type == "gate"]

        avg_wait = sum(q.estimated_wait_minutes for q in queues) / len(queues) if queues else 0.0
        occupancy_pct = heatmap.total_occupancy / heatmap.stadium_capacity * 100
        energy = ENERGY_BASE_KWH + heatmap.total_occupancy * ENERGY_PER_OCCUPANT_KWH
        throughput = sum(math.ceil(z.occupancy / 60) for z in gates)

        kpis = KpiSnapshot(
            generated_at=heatmap.generated_at,
            total_occupancy=heatmap.total_occupancy,
            stadium_capacity=heatmap.stadium_capacity,
            occupancy_pct=round(occupancy_pct, 1),
            avg_queue_wait_minutes=round(avg_wait, 1),
            active_incidents=active_incidents,
            critical_zones=len(critical_zones),
            energy_usage_kwh=round(energy, 1),
            gate_throughput_per_min=throughput,
        )
        alerts = [
            Alert(
                id=str(uuid.uuid4()), severity="critical" if z in critical_zones else "high",
                title=f"{z.name} at {z.density:.0%} capacity ({z.trend})",
                zone_code=z.code, created_at=heatmap.generated_at,
            )
            for z in [*critical_zones, *high_zones]
        ]
        return DashboardResponse(kpis=kpis, alerts=alerts)

    async def ai_insights(self) -> InsightsResponse:
        cached = await cache_get("insights:latest")
        if cached:
            return InsightsResponse(**cached)

        dashboard = await self.dashboard()
        kpis = dashboard.kpis
        incidents, _ = await self.incidents.list_paginated(page=1, page_size=5)
        hot = [a.title for a in dashboard.alerts[:4]]

        fallback = {
            "executive_summary": (
                f"{get_settings().stadium_name} is operating at {kpis.occupancy_pct:.0f}% capacity "
                f"({kpis.total_occupancy:,} spectators) with {kpis.active_incidents} active incident(s) and "
                f"{kpis.critical_zones} zone(s) at critical density. Average concession wait is "
                f"{kpis.avg_queue_wait_minutes:.0f} minutes. Overall posture: "
                + ("ELEVATED — proactive crowd interventions recommended." if kpis.critical_zones or kpis.active_incidents else "NOMINAL — routine monitoring.")
            ),
            "current_risks": hot or ["No zones above the high-density threshold."],
            "recommended_actions": (
                [
                    "Stage stewards at zones trending toward critical density before halftime egress",
                    "Open auxiliary concourse routes to laminate flows around hotspots",
                    "Pre-position one medical team near the busiest concourse",
                ]
                if hot
                else ["Maintain routine patrol cadence and telemetry review every 15 minutes."]
            ),
            "operational_insights": [
                f"Gate throughput is {kpis.gate_throughput_per_min}/min across all gates",
                f"Energy draw is {kpis.energy_usage_kwh:,.0f} kWh — {'above' if kpis.energy_usage_kwh > 6000 else 'within'} the event baseline",
                f"{len(incidents)} incident(s) in the recent log; review resolution times post-event",
            ],
        }
        data = await self.gemini.generate_json(
            f"Stadium KPIs: {kpis.model_dump()}. Active alerts: {hot}. Recent incidents: "
            f"{[(i.incident_type, i.severity, i.status) for i in incidents]}. "
            "Produce JSON: executive_summary (3 sentences), current_risks (list), "
            "recommended_actions (list), operational_insights (list).",
            fallback=fallback,
        )
        response = InsightsResponse(
            generated_at=datetime.now(UTC),
            **{**fallback, **{k: v for k, v in data.items() if v}},
        )
        await cache_set("insights:latest", response.model_dump(mode="json"), ttl=60)
        return response
