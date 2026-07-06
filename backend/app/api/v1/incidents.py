"""Emergency Command Center endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_incident_service
from app.core.constants import IncidentStatus
from app.core.security import Role, TokenPayload, require_role
from app.schemas.incident import IncidentCreate, IncidentOut, IncidentStatusUpdate, PaginatedIncidents
from app.services.incidents import IncidentService

router = APIRouter(prefix="/incidents", tags=["incidents"])

IncidentDep = Annotated[IncidentService, Depends(get_incident_service)]
VolunteerUser = Annotated[TokenPayload, Depends(require_role(Role.VOLUNTEER))]
CommanderUser = Annotated[TokenPayload, Depends(require_role(Role.COMMANDER))]


@router.post("", response_model=IncidentOut, status_code=201)
async def create_incident(payload: IncidentCreate, service: IncidentDep, user: VolunteerUser):
    return await service.create(payload, actor=user.sub)


@router.get("", response_model=PaginatedIncidents)
async def list_incidents(
    service: IncidentDep,
    _: VolunteerUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: IncidentStatus | None = None,
):
    items, total = await service.list(page, page_size, status.value if status else None)
    return PaginatedIncidents(items=items, total=total, page=page, page_size=page_size)


@router.get("/{incident_id}", response_model=IncidentOut)
async def get_incident(incident_id: str, service: IncidentDep, _: VolunteerUser):
    return await service.get(incident_id)


@router.patch("/{incident_id}/status", response_model=IncidentOut)
async def update_status(
    incident_id: str, payload: IncidentStatusUpdate, service: IncidentDep, user: CommanderUser
):
    return await service.update_status(incident_id, payload, actor=user.sub)
