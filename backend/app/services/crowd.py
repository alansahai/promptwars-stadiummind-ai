"""Crowd Intelligence: density heatmaps, congestion forecasts, queue estimates.

Forecasting uses net-flow extrapolation with damping (a transparent, explainable
model); Gemini layers a natural-language explanation on top of the numbers.
"""
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import cache_get, cache_set
from app.core.config import get_settings
from app.core.constants import CONGESTION_THRESHOLDS, CongestionLevel, ZoneType
from app.core.exceptions import NotFoundError
from app.repositories.telemetry import TelemetryRepository, ZoneRepository
from app.schemas.crowd import (
    CongestionForecastPoint,
    HeatmapResponse,
    QueueEstimate,
    ZoneDensity,
    ZoneForecast,
)
from app.services.gemini import GeminiService

FORECAST_HORIZONS_MIN = [10, 20, 30, 45, 60]
DAMPING = 0.85  # flow reverts toward equilibrium as gates/halftime effects decay


def classify_congestion(density: float) -> CongestionLevel:
    for level, threshold in CONGESTION_THRESHOLDS.items():
        if density <= threshold:
            return level
    return CongestionLevel.CRITICAL


class CrowdService:
    def __init__(self, session: AsyncSession, gemini: GeminiService) -> None:
        self.zones = ZoneRepository(session)
        self.telemetry = TelemetryRepository(session)
        self.gemini = gemini

    async def heatmap(self) -> HeatmapResponse:
        cached = await cache_get("crowd:heatmap")
        if cached:
            return HeatmapResponse(**cached)

        zones = await self.zones.list_all()
        readings = await self.telemetry.latest_readings(per_zone=2)
        densities: list[ZoneDensity] = []
        total = 0
        for zone in zones:
            history = readings.get(zone.id, [])
            occupancy = history[0].occupancy if history else 0
            previous = history[1].occupancy if len(history) > 1 else occupancy
            total += occupancy
            density = min(occupancy / zone.capacity, 1.0) if zone.capacity else 0.0
            trend = "rising" if occupancy > previous * 1.03 else "falling" if occupancy < previous * 0.97 else "stable"
            densities.append(
                ZoneDensity(
                    code=zone.code, name=zone.name, zone_type=ZoneType(zone.zone_type),
                    x=zone.x, y=zone.y, occupancy=occupancy, capacity=zone.capacity,
                    density=round(density, 3), congestion=classify_congestion(density), trend=trend,
                )
            )
        response = HeatmapResponse(
            generated_at=datetime.now(UTC),
            total_occupancy=total,
            stadium_capacity=get_settings().stadium_capacity,
            zones=densities,
        )
        await cache_set("crowd:heatmap", response.model_dump(mode="json"), ttl=10)
        return response

    async def forecast(self, zone_code: str, explain: bool = True) -> ZoneForecast:
        zone = await self.zones.get_by_code(zone_code)
        if not zone:
            raise NotFoundError(f"Zone '{zone_code}' not found")
        readings = (await self.telemetry.latest_readings(per_zone=1)).get(zone.id, [])
        occupancy = readings[0].occupancy if readings else 0
        net_flow = (readings[0].flow_in_per_min - readings[0].flow_out_per_min) if readings else 0

        points: list[CongestionForecastPoint] = []
        projected = float(occupancy)
        flow = float(net_flow)
        elapsed = 0
        for horizon in FORECAST_HORIZONS_MIN:
            step = horizon - elapsed
            projected = max(0.0, min(projected + flow * step, zone.capacity * 1.15))
            flow *= DAMPING
            elapsed = horizon
            density = min(projected / zone.capacity, 1.0) if zone.capacity else 0.0
            points.append(
                CongestionForecastPoint(
                    minutes_ahead=horizon,
                    predicted_density=round(density, 3),
                    congestion=classify_congestion(density),
                )
            )

        explanation = None
        if explain:
            peak = max(points, key=lambda p: p.predicted_density)
            fallback = (
                f"{zone.name} is at {occupancy / zone.capacity:.0%} of capacity with a net inflow of "
                f"{net_flow:+d} people/min. The damped-flow model projects a peak density of "
                f"{peak.predicted_density:.0%} in ~{peak.minutes_ahead} minutes "
                f"({peak.congestion.value} congestion). "
                + (
                    "Recommend opening auxiliary routes and staging stewards before the peak."
                    if peak.congestion in (CongestionLevel.HIGH, CongestionLevel.CRITICAL)
                    else "No intervention needed; continue passive monitoring."
                )
            )
            explanation = await self.gemini.generate(
                f"Zone {zone.name}: occupancy {occupancy}/{zone.capacity}, net flow {net_flow}/min, "
                f"forecast {[(p.minutes_ahead, p.predicted_density) for p in points]}. "
                "In 2-3 sentences, explain the congestion outlook and one recommended action for stadium operators.",
                fallback=fallback,
            )

        return ZoneForecast(
            zone_code=zone.code,
            zone_name=zone.name,
            current_density=round(min(occupancy / zone.capacity, 1.0), 3) if zone.capacity else 0.0,
            forecast=points,
            explanation=explanation,
        )

    async def queue_estimates(self) -> list[QueueEstimate]:
        cached = await cache_get("crowd:queues")
        if cached:
            return [QueueEstimate(**item) for item in cached]
        zones = {z.id: z for z in await self.zones.list_all()}
        metrics = await self.telemetry.latest_queue_metrics()
        estimates: list[QueueEstimate] = []
        for zone_id, metric in metrics.items():
            zone = zones.get(zone_id)
            if not zone:
                continue
            wait = metric.queue_length / metric.service_rate_per_min if metric.service_rate_per_min else 0.0
            density = min(metric.queue_length / max(zone.capacity, 1), 1.0)
            estimates.append(
                QueueEstimate(
                    zone_code=zone.code, zone_name=zone.name,
                    queue_length=metric.queue_length,
                    service_rate_per_min=metric.service_rate_per_min,
                    estimated_wait_minutes=round(wait, 1),
                    congestion=classify_congestion(density),
                )
            )
        estimates.sort(key=lambda e: e.estimated_wait_minutes, reverse=True)
        await cache_set("crowd:queues", [e.model_dump(mode="json") for e in estimates], ttl=15)
        return estimates
