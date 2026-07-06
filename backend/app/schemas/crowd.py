from datetime import datetime

from pydantic import BaseModel, Field

from app.core.constants import CongestionLevel, ZoneType


class ZoneOut(BaseModel):
    code: str
    name: str
    zone_type: ZoneType
    level: int
    capacity: int
    x: float
    y: float
    is_accessible: bool

    model_config = {"from_attributes": True}


class ZoneDensity(BaseModel):
    code: str
    name: str
    zone_type: ZoneType
    x: float
    y: float
    occupancy: int
    capacity: int
    density: float = Field(ge=0, description="occupancy / capacity")
    congestion: CongestionLevel
    trend: str = Field(description="rising | falling | stable")


class HeatmapResponse(BaseModel):
    generated_at: datetime
    total_occupancy: int
    stadium_capacity: int
    zones: list[ZoneDensity]


class CongestionForecastPoint(BaseModel):
    minutes_ahead: int
    predicted_density: float
    congestion: CongestionLevel


class ZoneForecast(BaseModel):
    zone_code: str
    zone_name: str
    current_density: float
    forecast: list[CongestionForecastPoint]
    explanation: str | None = None


class QueueEstimate(BaseModel):
    zone_code: str
    zone_name: str
    queue_length: int
    service_rate_per_min: float
    estimated_wait_minutes: float
    congestion: CongestionLevel
