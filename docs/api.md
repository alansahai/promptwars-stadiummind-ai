# API Reference

Interactive OpenAPI docs are served at **`/docs`** (Swagger UI) and **`/redoc`**.
All endpoints are prefixed with `/api/v1` and return JSON. Errors use a uniform
envelope:

```json
{ "error": { "code": "not_found", "message": "Zone 'XX' not found" } }
```

Authentication: `Authorization: Bearer <access_token>`. Roles form a hierarchy
`fan < volunteer < operator < commander < admin`; "min role" below means that
role or higher.

## Auth

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | — | Create account (fan/volunteer only; privileged roles are provisioned) |
| POST | `/auth/login` | — | OAuth2 form login → access + refresh tokens |
| POST | `/auth/login/json` | — | JSON login (same response) |
| POST | `/auth/refresh` | — | Exchange refresh token for new pair |
| GET | `/auth/me` | any | Current profile |

## Crowd Intelligence

| Method | Path | Min role | Description |
|---|---|---|---|
| GET | `/crowd/zones` | fan | Zone catalog (code, type, level, capacity, coordinates) |
| GET | `/crowd/heatmap` | fan | Live density per zone + congestion level + trend (10 s cache) |
| GET | `/crowd/forecast/{zone}` | volunteer | 10–60 min density forecast with Gemini explanation |
| GET | `/crowd/queues` | fan | Queue lengths and estimated waits, longest first |

## Navigation

| Method | Path | Min role | Description |
|---|---|---|---|
| POST | `/navigation/route` | fan | `{origin, destination, profile}` → steps, distance, ETA, crowd exposure |
| POST | `/navigation/transit` | fan | City-to-stadium public-transport plan via Google Maps Directions (offline guide fallback, 5 min cache) |
| POST | `/navigation/evacuation` | volunteer | Top-3 evacuation routes to gates + calm guidance |

Profiles: `fastest`, `least_crowded`, `wheelchair`, `evacuation`.

## Incidents (Emergency Command Center)

| Method | Path | Min role | Description |
|---|---|---|---|
| POST | `/incidents` | volunteer | Report incident → AI plan (checklist, dispatch, risk, ETA) generated synchronously |
| GET | `/incidents` | volunteer | Paginated log; filter by `status` |
| GET | `/incidents/{id}` | volunteer | Full incident with decision timeline |
| PATCH | `/incidents/{id}/status` | commander | Advance lifecycle (`reported → dispatched → in_progress → resolved`) |

Incident types: `fire`, `medical`, `security`, `lost_child`, `crowd_surge`, `infrastructure`.

## Assistant

| Method | Path | Min role | Description |
|---|---|---|---|
| POST | `/assistant/fan/chat` | fan | Grounded concierge chat; `language` selects the reply language |
| POST | `/assistant/volunteer/chat` | volunteer | Operational copilot grounded in telemetry + incidents |
| POST | `/assistant/translate` | fan | Translate a message into any of 8 languages |
| POST | `/assistant/volunteer/action-plan` | volunteer | Situation → 5-step plan, escalation target, talking points |

## Dashboard & Insights

| Method | Path | Min role | Description |
|---|---|---|---|
| GET | `/dashboard` | operator | KPI snapshot + active alerts |
| GET | `/dashboard/insights` | operator | Gemini executive summary, risks, actions (60 s cache) |

## Realtime

| Protocol | Path | Auth | Description |
|---|---|---|---|
| WebSocket | `/ws/live?token=<jwt>` | any | KPI + heatmap snapshot every 4 s |

## Operational endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness probe (public) |

Rate limiting: 120 requests/minute/IP (429 with `Retry-After`). Every response
carries `x-request-id` for log correlation.
