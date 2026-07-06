/** Typed API client with JWT handling and structured error propagation. */
import type {
  ChatResponse,
  Evacuation,
  Heatmap,
  Incident,
  Insights,
  Kpis,
  Alert,
  PaginatedIncidents,
  QueueEstimate,
  Route,
  RouteProfile,
  TokenResponse,
  Transit,
  User,
  ZoneForecast,
} from "./types";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export const WS_BASE = API_BASE.replace(/^http/, "ws");

const TOKEN_KEY = "stadiummind.access";
const REFRESH_KEY = "stadiummind.refresh";

export const tokenStore = {
  get: () => (typeof window === "undefined" ? null : localStorage.getItem(TOKEN_KEY)),
  set: (tokens: TokenResponse) => {
    localStorage.setItem(TOKEN_KEY, tokens.access_token);
    localStorage.setItem(REFRESH_KEY, tokens.refresh_token);
  },
  clear: () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string
  ) {
    super(message);
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = tokenStore.get();
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init.headers,
    },
  });
  if (!response.ok) {
    let code = "unknown";
    let message = response.statusText;
    try {
      const body = await response.json();
      code = body?.error?.code ?? code;
      message = body?.error?.message ?? body?.detail ?? message;
    } catch {
      /* non-JSON error body */
    }
    if (response.status === 401 && typeof window !== "undefined") {
      tokenStore.clear();
    }
    throw new ApiError(response.status, code, message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  login: (email: string, password: string) =>
    request<TokenResponse>("/api/v1/auth/login/json", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<User>("/api/v1/auth/me"),

  heatmap: () => request<Heatmap>("/api/v1/crowd/heatmap"),
  forecast: (zone: string) => request<ZoneForecast>(`/api/v1/crowd/forecast/${zone}`),
  queues: () => request<QueueEstimate[]>("/api/v1/crowd/queues"),

  route: (origin: string, destination: string, profile: RouteProfile) =>
    request<Route>("/api/v1/navigation/route", {
      method: "POST",
      body: JSON.stringify({ origin, destination, profile }),
    }),
  transit: (origin: string) =>
    request<Transit>("/api/v1/navigation/transit", {
      method: "POST",
      body: JSON.stringify({ origin }),
    }),
  evacuation: (zone_code: string) =>
    request<Evacuation>("/api/v1/navigation/evacuation", {
      method: "POST",
      body: JSON.stringify({ zone_code }),
    }),

  incidents: (page = 1, status?: string) =>
    request<PaginatedIncidents>(
      `/api/v1/incidents?page=${page}&page_size=20${status ? `&status=${status}` : ""}`
    ),
  createIncident: (payload: {
    incident_type: string;
    severity: string;
    title: string;
    description: string;
    zone_code: string;
  }) => request<Incident>("/api/v1/incidents", { method: "POST", body: JSON.stringify(payload) }),
  updateIncidentStatus: (id: string, status: string, note: string) =>
    request<Incident>(`/api/v1/incidents/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, note }),
    }),

  fanChat: (message: string, history: { role: string; content: string }[], language = "en") =>
    request<ChatResponse>("/api/v1/assistant/fan/chat", {
      method: "POST",
      body: JSON.stringify({ message, history, language }),
    }),
  volunteerChat: (message: string, history: { role: string; content: string }[]) =>
    request<ChatResponse>("/api/v1/assistant/volunteer/chat", {
      method: "POST",
      body: JSON.stringify({ message, history }),
    }),
  translate: (text: string, target_language: string) =>
    request<{ translated: string }>("/api/v1/assistant/translate", {
      method: "POST",
      body: JSON.stringify({ text, target_language }),
    }),
  actionPlan: (situation: string, zone_code?: string) =>
    request<{ steps: string[]; escalate_to: string | null; talking_points: string[] }>(
      "/api/v1/assistant/volunteer/action-plan",
      { method: "POST", body: JSON.stringify({ situation, zone_code }) }
    ),

  dashboard: () => request<{ kpis: Kpis; alerts: Alert[] }>("/api/v1/dashboard"),
  insights: () => request<Insights>("/api/v1/dashboard/insights"),
};
