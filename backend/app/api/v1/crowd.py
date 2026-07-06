"""Crowd Intelligence endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbDep, get_crowd_service
from app.core.security import Role, TokenPayload, get_current_user, require_role
from app.repositories.telemetry import ZoneRepository
from app.schemas.crowd import HeatmapResponse, QueueEstimate, ZoneForecast, ZoneOut
from app.services.crowd import CrowdService

router = APIRouter(prefix="/crowd", tags=["crowd"])

CrowdDep = Annotated[CrowdService, Depends(get_crowd_service)]


@router.get("/zones", response_model=list[ZoneOut])
async def list_zones(db: DbDep, _: Annotated[TokenPayload, Depends(get_current_user)]):
    return await ZoneRepository(db).list_all()


@router.get("/heatmap", response_model=HeatmapResponse)
async def heatmap(service: CrowdDep, _: Annotated[TokenPayload, Depends(get_current_user)]):
    return await service.heatmap()


@router.get("/forecast/{zone_code}", response_model=ZoneForecast)
async def forecast(
    zone_code: str,
    service: CrowdDep,
    _: Annotated[TokenPayload, Depends(require_role(Role.VOLUNTEER))],
    explain: bool = True,
):
    return await service.forecast(zone_code, explain=explain)


@router.get("/queues", response_model=list[QueueEstimate])
async def queues(service: CrowdDep, _: Annotated[TokenPayload, Depends(get_current_user)]):
    return await service.queue_estimates()
