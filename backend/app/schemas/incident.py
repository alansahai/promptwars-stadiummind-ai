from datetime import datetime

from pydantic import BaseModel, Field

from app.core.constants import IncidentSeverity, IncidentStatus, IncidentType


class IncidentCreate(BaseModel):
    incident_type: IncidentType
    severity: IncidentSeverity
    title: str = Field(min_length=4, max_length=255)
    description: str = Field(min_length=4, max_length=4000)
    zone_code: str = Field(min_length=1, max_length=16)


class TimelineEvent(BaseModel):
    at: datetime
    event: str
    actor: str


class DispatchRecommendation(BaseModel):
    unit: str
    count: int
    staging_zone: str
    rationale: str


class IncidentPlan(BaseModel):
    checklist: list[str]
    dispatch: list[DispatchRecommendation]
    risk_analysis: str
    estimated_resolution_minutes: int


class IncidentOut(BaseModel):
    id: str
    incident_type: IncidentType
    severity: IncidentSeverity
    status: IncidentStatus
    title: str
    description: str
    zone_code: str
    ai_plan: dict
    timeline: list
    created_at: datetime
    resolved_at: datetime | None = None

    model_config = {"from_attributes": True}


class IncidentStatusUpdate(BaseModel):
    status: IncidentStatus
    note: str = Field(default="", max_length=1000)


class PaginatedIncidents(BaseModel):
    items: list[IncidentOut]
    total: int
    page: int
    page_size: int
