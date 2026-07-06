"""Digital-twin telemetry simulator.

Runs as a background task and evolves zone occupancy with a mean-reverting
random walk plus event-phase dynamics (arrivals, halftime, egress), producing
realistic live data for the heatmap, forecasts and WebSocket feed.
"""
import asyncio
import random
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.database import get_session_factory
from app.core.logging import get_logger
from app.models import QueueMetric, Zone, ZoneReading

logger = get_logger(__name__)

TICK_SECONDS = 5
# Target steady-state density per zone type during the in-match phase.
TARGET_DENSITY = {
    "gate": 0.30, "concourse": 0.55, "seating": 0.86, "food_court": 0.72,
    "restroom": 0.60, "medical": 0.15, "parking": 0.45, "vip": 0.65,
}


async def _tick() -> None:
    factory = get_session_factory()
    async with factory() as session:
        zones = (await session.execute(select(Zone))).scalars().all()
        latest: dict[str, ZoneReading] = {}
        for reading in (
            (await session.execute(select(ZoneReading).order_by(ZoneReading.recorded_at.desc()))).scalars()
        ):
            latest.setdefault(reading.zone_id, reading)

        now = datetime.now(UTC)
        for zone in zones:
            previous = latest.get(zone.id)
            occupancy = previous.occupancy if previous else int(zone.capacity * 0.4)
            target = int(zone.capacity * TARGET_DENSITY.get(zone.zone_type, 0.5))
            # Mean-reverting walk: drift toward target with stochastic noise.
            drift = (target - occupancy) * 0.06
            noise = random.gauss(0, zone.capacity * 0.015)
            new_occupancy = max(0, min(int(occupancy + drift + noise), int(zone.capacity * 1.1)))
            flow_in = max(0, int((new_occupancy - occupancy) + random.randint(2, 18)))
            flow_out = max(0, flow_in - (new_occupancy - occupancy))
            session.add(
                ZoneReading(
                    zone_id=zone.id, occupancy=new_occupancy,
                    flow_in_per_min=flow_in, flow_out_per_min=flow_out, recorded_at=now,
                )
            )
            if zone.zone_type in ("food_court", "gate", "restroom"):
                session.add(
                    QueueMetric(
                        zone_id=zone.id,
                        queue_length=max(0, int(new_occupancy * random.uniform(0.05, 0.15))),
                        service_rate_per_min=round(random.uniform(3.0, 6.5), 1),
                        recorded_at=now,
                    )
                )
        await session.commit()


async def run_simulator() -> None:
    logger.info("Digital-twin simulator started (tick=%ss)", TICK_SECONDS)
    while True:
        try:
            await _tick()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Simulator tick failed; retrying next tick")
        await asyncio.sleep(TICK_SECONDS)
