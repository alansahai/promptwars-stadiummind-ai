"""Smart Indoor Navigation endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_navigation_service
from app.core.security import Role, TokenPayload, get_current_user, require_role
from app.schemas.navigation import EvacuationRequest, EvacuationResponse, RouteRequest, RouteResponse
from app.services.navigation import NavigationService

router = APIRouter(prefix="/navigation", tags=["navigation"])

NavDep = Annotated[NavigationService, Depends(get_navigation_service)]


@router.post("/route", response_model=RouteResponse)
async def compute_route(
    payload: RouteRequest, service: NavDep, _: Annotated[TokenPayload, Depends(get_current_user)]
):
    return await service.route(payload.origin, payload.destination, payload.profile)


@router.post("/evacuation", response_model=EvacuationResponse)
async def evacuation_routes(
    payload: EvacuationRequest,
    service: NavDep,
    _: Annotated[TokenPayload, Depends(require_role(Role.VOLUNTEER))],
):
    return await service.evacuation(payload.zone_code)
