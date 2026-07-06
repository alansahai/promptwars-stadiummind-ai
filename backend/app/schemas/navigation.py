
from pydantic import BaseModel, Field

from app.core.constants import RouteProfile


class RouteRequest(BaseModel):
    origin: str = Field(min_length=1, max_length=16, description="Zone code")
    destination: str = Field(min_length=1, max_length=16, description="Zone code")
    profile: RouteProfile = RouteProfile.FASTEST


class RouteStep(BaseModel):
    zone_code: str
    zone_name: str
    x: float
    y: float
    level: int
    instruction: str
    density: float
    is_accessible: bool


class RouteResponse(BaseModel):
    profile: RouteProfile
    total_distance_m: float
    estimated_minutes: float
    crowd_exposure: float = Field(description="Mean density along the route, 0-1")
    steps: list[RouteStep]
    advisory: str | None = None


class EvacuationRequest(BaseModel):
    zone_code: str = Field(min_length=1, max_length=16)


class EvacuationResponse(BaseModel):
    from_zone: str
    routes: list[RouteResponse]
    guidance: str
