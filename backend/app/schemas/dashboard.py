from datetime import datetime

from pydantic import BaseModel


class KpiSnapshot(BaseModel):
    generated_at: datetime
    total_occupancy: int
    stadium_capacity: int
    occupancy_pct: float
    avg_queue_wait_minutes: float
    active_incidents: int
    critical_zones: int
    energy_usage_kwh: float
    gate_throughput_per_min: int


class Alert(BaseModel):
    id: str
    severity: str
    title: str
    zone_code: str
    created_at: datetime


class DashboardResponse(BaseModel):
    kpis: KpiSnapshot
    alerts: list[Alert]


class InsightsResponse(BaseModel):
    generated_at: datetime
    executive_summary: str
    current_risks: list[str]
    recommended_actions: list[str]
    operational_insights: list[str]
