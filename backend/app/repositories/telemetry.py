"""Zone, sensor-reading and queue-metric access."""
from collections.abc import Sequence

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import QueueMetric, Zone, ZoneReading
from app.repositories.base import BaseRepository


class ZoneRepository(BaseRepository[Zone]):
    model = Zone

    async def get_by_code(self, code: str) -> Zone | None:
        result = await self.session.execute(select(Zone).where(Zone.code == code.upper()))
        return result.scalar_one_or_none()

    async def list_all(self) -> Sequence[Zone]:
        result = await self.session.execute(select(Zone).order_by(Zone.code))
        return result.scalars().all()


class TelemetryRepository:
    """Read-optimized access to time-series readings."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def latest_readings(self, per_zone: int = 1) -> dict[str, list[ZoneReading]]:
        """Return the newest `per_zone` readings for every zone, newest first."""
        result = await self.session.execute(
            select(ZoneReading).order_by(ZoneReading.zone_id, desc(ZoneReading.recorded_at))
        )
        grouped: dict[str, list[ZoneReading]] = {}
        for reading in result.scalars():
            bucket = grouped.setdefault(reading.zone_id, [])
            if len(bucket) < per_zone:
                bucket.append(reading)
        return grouped

    async def latest_queue_metrics(self) -> dict[str, QueueMetric]:
        result = await self.session.execute(
            select(QueueMetric).order_by(QueueMetric.zone_id, desc(QueueMetric.recorded_at))
        )
        latest: dict[str, QueueMetric] = {}
        for metric in result.scalars():
            latest.setdefault(metric.zone_id, metric)
        return latest

    async def add_reading(self, reading: ZoneReading) -> ZoneReading:
        self.session.add(reading)
        await self.session.flush()
        return reading
