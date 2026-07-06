# StadiumMind AI

**AI Operating System for FIFA World Cup 2026 Smart Stadium Operations**

[![CI](https://img.shields.io/badge/CI-GitHub_Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/ci.yml)
[![Backend tests](https://img.shields.io/badge/backend_tests-53_passing-success)](backend/tests)
[![Coverage](https://img.shields.io/badge/coverage-79%25-brightgreen)](backend/pyproject.toml)
[![CodeQL](https://img.shields.io/badge/CodeQL-enabled-2088FF?logo=github)](.github/workflows/codeql.yml)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

StadiumMind AI is a production-grade platform that fuses **live stadium telemetry** with
**Google Gemini** reasoning to run every operational surface of a World Cup venue:
crowd intelligence, indoor navigation, emergency command, volunteer copiloting,
fan experience, and executive decision support — in eight languages, fully accessible.

![Architecture](docs/architecture.md)

## Modules

| Module | What it does | AI |
|---|---|---|
| **Crowd Intelligence** | Live density heatmap on a digital-twin floor plan, damped-flow congestion forecasting, queue-wait estimation | Gemini explains every forecast in plain language (explainable AI) |
| **Smart Navigation** | Dijkstra routing over the venue graph with fastest / least-crowded / wheelchair / evacuation profiles, plus city-to-stadium transit planning via **Google Maps Directions** | Gemini generates crowd advisories and calm evacuation guidance |
| **Emergency Command Center** | Fire, medical, security, lost-child, crowd-surge and infrastructure incidents with full decision timelines | Gemini adapts response doctrine into per-incident checklists, dispatch and risk analysis |
| **Volunteer AI Copilot** | Conversational guidance, action plans, instant translation | Gemini grounded in live telemetry + incident registry |
| **Fan Assistant** | Schedules, food, parking, transport, tickets, accessibility — in 8 languages | Gemini grounded in live queues and occupancy |
| **Operations Dashboard** | Live KPIs (occupancy, queues, incidents, energy, throughput) over WebSockets with alert stream | — |
| **AI Insights** | Executive summaries, current risks, recommended actions | Gemini synthesis of the full KPI picture |

**Bonus**: digital-twin stadium map, live heatmap, decision timelines, explainable
forecasts, PWA manifest, offline-capable AI fallback, high-contrast mode.

## Architecture at a glance

```
Next.js 15 (App Router, TS, Tailwind, shadcn-style UI, Framer Motion)
        │  REST (typed client) + WebSocket /ws/live
        ▼
FastAPI  ──  Routers → Services → Repositories → SQLAlchemy (async)
        │        │
        │        ├─ GeminiService (Google AI SDK, deterministic offline fallback)
        │        └─ Digital-twin simulator (mean-reverting telemetry)
        ▼
PostgreSQL 16  +  Redis 7 (caching, rate limiting)
```

Clean Architecture, SOLID, dependency injection via FastAPI `Depends`, Repository
Pattern, typed API contract mirrored between Pydantic and TypeScript. See
[docs/architecture.md](docs/architecture.md).

## Quick start

### One command (Docker)

```bash
cp .env.example .env          # set JWT_SECRET_KEY; GEMINI_API_KEY optional
docker compose up --build
```

- Frontend: http://localhost:3000
- API docs (OpenAPI): http://localhost:8000/docs

> **No Gemini key?** Every AI feature still works: the platform degrades to a
> deterministic expert-system fallback (same schemas, same UX), which is also how
> the test suite runs hermetically in CI.

### Demo accounts (seeded automatically)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@stadiummind.ai` | `StadiumMind!Admin1` |
| Commander | `commander@stadiummind.ai` | `StadiumMind!Cmd1` |
| Operator | `operator@stadiummind.ai` | `StadiumMind!Ops1` |
| Volunteer | `volunteer@stadiummind.ai` | `StadiumMind!Vol1` |
| Fan | `fan@stadiummind.ai` | `StadiumMind!Fan1` |

### Local development

```bash
# Backend
cd backend && python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload          # SQLite fallback works without Docker

# Frontend
cd frontend && npm install && npm run dev
```

### Tests

```bash
cd backend && ruff check app tests && mypy app && pytest   # 53 tests, mypy-clean
cd frontend && npm run lint && npm run test:unit && npm run test:e2e   # incl. axe-core WCAG AA scans
```

## Security

JWT access/refresh tokens, five-tier RBAC (fan → volunteer → operator → commander →
admin), bcrypt hashing, Redis-backed rate limiting, strict security headers
(CSP, HSTS, frame-deny), Pydantic input validation on every endpoint, audit
logging of privileged actions, secrets exclusively via environment. Details in
[SECURITY.md](SECURITY.md).

## Accessibility

WCAG AA targeted: full keyboard navigation, skip-nav link, ARIA labels/landmarks
throughout, `aria-live` regions for streaming data, high-contrast toggle,
`prefers-reduced-motion` respected, wheelchair-first routing as a product feature.

## Repository layout

```
backend/    FastAPI app (core / models / schemas / repositories / services / api) + pytest suite
frontend/   Next.js 15 app (src/app routes, components, hooks, lib) + Playwright E2E
docs/       Architecture, API reference, deployment, prompt documentation
scripts/    dev.sh, deploy.sh
.github/    CI pipeline (lint, tests, coverage, E2E, Docker build)
```

## Documentation

- [Architecture](docs/architecture.md) · [API reference](docs/api.md) ·
  [Deployment guide](docs/deployment.md) · [Prompt documentation](docs/prompts.md)
- [SECURITY.md](SECURITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [LICENSE](LICENSE)

---

Built for **PromptWars Challenge 4** — StadiumMind AI, 2026.
