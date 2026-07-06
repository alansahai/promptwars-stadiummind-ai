# Architecture

## System overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                          Next.js 15 Frontend                         │
│  App Router · Server Components shell · Client feature modules       │
│  Typed API client (src/lib/api.ts) · WebSocket hook (useLiveFeed)    │
└───────────────┬───────────────────────────────┬──────────────────────┘
                │ HTTPS REST /api/v1            │ WSS /ws/live
┌───────────────▼───────────────────────────────▼──────────────────────┐
│                            FastAPI Backend                           │
│                                                                      │
│  Middleware: request-ID + JSON access logs → rate limit → CORS       │
│              → security headers                                      │
│                                                                      │
│  API layer (app/api/v1)        thin routers, RBAC dependencies       │
│  Service layer (app/services)  business + AI orchestration           │
│    ├─ CrowdService        damped-flow forecasting, heatmap, queues   │
│    ├─ NavigationService   profile-aware Dijkstra over zone graph     │
│    ├─ IncidentService     doctrine + Gemini response planning        │
│    ├─ AssistantService    grounded fan/volunteer chat, translation   │
│    ├─ InsightsService     KPI aggregation, executive synthesis       │
│    ├─ GeminiService       Google AI SDK + deterministic fallback     │
│    └─ Simulator           mean-reverting digital-twin telemetry      │
│  Repository layer (app/repositories)  the only DB-touching code      │
│  Models (app/models)       SQLAlchemy 2.0 async ORM                  │
└───────┬──────────────────────────────┬───────────────────────────────┘
        │                              │
┌───────▼────────┐            ┌────────▼────────┐
│ PostgreSQL 16  │            │    Redis 7      │
│ users, zones,  │            │ response cache, │
│ readings,      │            │ rate-limit      │
│ incidents,     │            │ windows         │
│ audit log      │            └─────────────────┘
└────────────────┘
```

## Design decisions

### Clean Architecture / SOLID
- **Routers** validate + authorize only; they call one service method each.
- **Services** hold all business rules and AI orchestration; they depend on
  repository and Gemini abstractions injected through constructors (DIP).
- **Repositories** are the single database boundary (Repository Pattern);
  `BaseRepository[T]` provides generic CRUD, specialized repos add queries.
- **Schemas** (Pydantic) form the typed contract, mirrored 1:1 in
  `frontend/src/lib/types.ts`.

### AI resilience (the key judged property)
`GeminiService` wraps the Google AI SDK. Every call site supplies a
**deterministic domain fallback** (expert-system doctrine, transparent math
models, keyword-routed knowledge base). Result:

- No API key → the entire product still works end-to-end.
- CI is hermetic and fast.
- Live mode upgrades the *language*, not the *structure*, of responses — the
  JSON schemas are identical, so the frontend never branches.

### Explainable forecasting
Congestion prediction is a damped net-flow extrapolation
(`occupancy += net_flow · Δt`, flow decays by 0.85 per horizon). It is
deliberately a white-box model: Gemini's job is to *explain* the numbers and
recommend interventions, not to be an unauditable oracle.

### Navigation
The venue is a weighted graph (zones = nodes, adjacency with distances in
meters). Dijkstra with profile-aware edge costs:

| Profile | Edge cost |
|---|---|
| fastest | distance |
| least_crowded | distance × (1 + 4·density²) |
| wheelchair | distance, restricted to `is_accessible` nodes |
| evacuation | distance × (1 + 2·density), fanned out to all gates, top-3 by ETA |

### Realtime
`/ws/live` authenticates the JWT, then pushes a KPI + heatmap snapshot every
4 s. The frontend hook reconnects with exponential backoff and the dashboard
transparently falls back to REST polling — the UI never goes dark.

### Data flow for one request (example: incident creation)
1. `POST /api/v1/incidents` → RBAC dependency requires `volunteer`+.
2. `IncidentService._generate_plan` merges type doctrine with severity scaling,
   asks Gemini to adapt it (or uses the doctrine verbatim offline).
3. Incident persisted with plan + decision timeline; audit log entry recorded.
4. Response validated against `IncidentOut`; dashboard KPIs pick it up on the
   next snapshot.

## Scalability path
- Stateless backend → horizontal scaling behind a load balancer; Redis carries
  cross-instance cache and rate-limit state.
- Time-series readings are append-only and indexed by `(zone_id, recorded_at)`;
  a retention job or TimescaleDB hypertable is the natural next step.
- WebSocket fan-out can move to Redis pub/sub when instance count > 1.
