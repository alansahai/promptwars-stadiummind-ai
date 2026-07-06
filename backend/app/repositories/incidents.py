from collections.abc import Sequence

from sqlalchemy import desc, func, select

from app.models import AuditLog, Incident
from app.repositories.base import BaseRepository


class IncidentRepository(BaseRepository[Incident]):
    model = Incident

    async def list_paginated(
        self, *, page: int = 1, page_size: int = 20, status: str | None = None
    ) -> tuple[Sequence[Incident], int]:
        query = select(Incident).order_by(desc(Incident.created_at))
        count_query = select(func.count()).select_from(Incident)
        if status:
            query = query.where(Incident.status == status)
            count_query = count_query.where(Incident.status == status)
        total = int((await self.session.execute(count_query)).scalar_one())
        result = await self.session.execute(query.offset((page - 1) * page_size).limit(page_size))
        return result.scalars().all(), total

    async def active_count(self) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Incident).where(Incident.status != "resolved")
        )
        return int(result.scalar_one())


class AuditRepository(BaseRepository[AuditLog]):
    model = AuditLog

    async def record(self, actor: str, action: str, resource: str, detail: dict | None = None) -> AuditLog:
        entry = AuditLog(actor=actor, action=action, resource=resource, detail=detail or {})
        return await self.add(entry)
