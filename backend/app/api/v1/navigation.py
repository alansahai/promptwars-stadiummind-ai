"""Smart Indoor Navigation endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_navigation_service
from app.core.security import Role, TokenPayload, get_current_user, require_role
from app.schemas.navigation import (
    EvacuationRequest,
    EvacuationResponse,
    RouteRequest,
    RouteResponse,
    TransitRequest,
    TransitResponse,
)
from app.services.maps import MapsService, get_maps
from app.services.navigation import NavigationService

router = APIRouter(prefix="/navigation", tags=["navigation"])

NavDep = Annotated[NavigationService, Depends(get_navigation_service)]
MapsDep = Annotated[MapsService, Depends(get_maps)]


@router.post("/route", response_model=RouteResponse)
async def compute_route(
    payload: RouteRequest, service: NavDep, _: Annotated[TokenPayload, Depends(get_current_user)]
):
    return await service.route(payload.origin, payload.destination, payload.profile)


@router.post("/transit", response_model=TransitResponse)
async def transit_to_stadium(
    payload: TransitRequest, service: MapsDep, _: Annotated[TokenPayload, Depends(get_current_user)]
):
    """Plan a public-transport journey to the stadium via Google Maps Directions."""
    return await service.transit_to_stadium(payload.origin)


@router.post("/evacuation", response_model=EvacuationResponse)
async def evacuation_routes(
    payload: EvacuationRequest,
    service: NavDep,
    _: Annotated[TokenPayload, Depends(require_role(Role.VOLUNTEER))],
):
    return await service.evacuation(payload.zone_code)
