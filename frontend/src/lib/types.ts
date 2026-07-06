/** Typed API contract mirrored from the backend Pydantic schemas. */

export type Role = "admin" | "commander" | "operator" | "volunteer" | "fan";
export type Congestion = "low" | "moderate" | "high" | "critical";
export type RouteProfile = "fastest" | "least_crowded" | "wheelchair" | "evacuation";
export type IncidentType = "fire" | "medical" | "security" | "lost_child" | "crowd_surge" | "infrastructure";
export type IncidentSeverity = "low" | "medium" | "high" | "critical";
export type IncidentStatus = "reported" | "dispatched" | "in_progress" | "resolved";

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  preferred_language: string;
}

export interface ZoneDensity {
  code: string;
  name: string;
  zone_type: string;
  x: number;
  y: number;
  occupancy: number;
  capacity: number;
  density: number;
  congestion: Congestion;
  trend: "rising" | "falling" | "stable";
}

export interface Heatmap {
  generated_at: string;
  total_occupancy: number;
  stadium_capacity: number;
  zones: ZoneDensity[];
}

export interface ForecastPoint {
  minutes_ahead: number;
  predicted_density: number;
  congestion: Congestion;
}

export interface ZoneForecast {
  zone_code: string;
  zone_name: string;
  current_density: number;
  forecast: ForecastPoint[];
  explanation: string | null;
}

export interface QueueEstimate {
  zone_code: string;
  zone_name: string;
  queue_length: number;
  service_rate_per_min: number;
  estimated_wait_minutes: number;
  congestion: Congestion;
}

export interface RouteStep {
  zone_code: string;
  zone_name: string;
  x: number;
  y: number;
  level: number;
  instruction: string;
  density: number;
  is_accessible: boolean;
}

export interface Route {
  profile: RouteProfile;
  total_distance_m: number;
  estimated_minutes: number;
  crowd_exposure: number;
  steps: RouteStep[];
  advisory: string | null;
}

export interface TransitStep {
  mode: string;
  instruction: string;
  duration_min: number;
}

export interface Transit {
  origin: string;
  destination: string;
  total_duration_min: number;
  steps: TransitStep[];
  source: "google_maps" | "offline_guide";
}

export interface Evacuation {
  from_zone: string;
  routes: Route[];
  guidance: string;
}

export interface Incident {
  id: string;
  incident_type: IncidentType;
  severity: IncidentSeverity;
  status: IncidentStatus;
  title: string;
  description: string;
  zone_code: string;
  ai_plan: {
    checklist: string[];
    dispatch: { unit: string; count: number; staging_zone: string; rationale: string }[];
    risk_analysis: string;
    estimated_resolution_minutes: number;
  };
  timeline: { at: string; event: string; actor: string }[];
  created_at: string;
  resolved_at: string | null;
}

export interface PaginatedIncidents {
  items: Incident[];
  total: number;
  page: number;
  page_size: number;
}

export interface Kpis {
  generated_at: string;
  total_occupancy: number;
  stadium_capacity: number;
  occupancy_pct: number;
  avg_queue_wait_minutes: number;
  active_incidents: number;
  critical_zones: number;
  energy_usage_kwh: number;
  gate_throughput_per_min: number;
}

export interface Alert {
  id: string;
  severity: string;
  title: string;
  zone_code: string;
  created_at: string;
}

export interface Insights {
  generated_at: string;
  executive_summary: string;
  current_risks: string[];
  recommended_actions: string[];
  operational_insights: string[];
}

export interface ChatResponse {
  reply: string;
  suggestions: string[];
  grounded_on: string[];
}

export interface LiveSnapshot {
  type: "snapshot";
  kpis: Kpis;
  alerts: Alert[];
  zones: ZoneDensity[];
}
