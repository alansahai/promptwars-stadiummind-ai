# Deployment Guide

## Prerequisites
- Docker Engine 24+ with Compose v2
- (Optional) A Google Gemini API key from https://aistudio.google.com — without
  it the platform runs in deterministic offline-AI mode.

## Production deployment (Docker Compose)

```bash
git clone <repo> && cd stadiummind-ai
cp .env.example .env
# Edit .env:
#   POSTGRES_PASSWORD  → strong random value
#   JWT_SECRET_KEY     → `openssl rand -hex 32`
#   GEMINI_API_KEY     → your key (optional)
./scripts/deploy.sh
```

The script builds both images, starts Postgres, Redis, backend and frontend,
and waits for the health check. The backend seeds the zone graph and demo
accounts on first boot (idempotent).

| Service | Port | Health |
|---|---|---|
| frontend | 3000 | `GET /login` |
| backend | 8000 | `GET /health` |
| postgres | internal | `pg_isready` |
| redis | internal | `PING` |

## Configuration reference

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | postgres in compose | Async SQLAlchemy DSN (SQLite supported for dev) |
| `REDIS_URL` | redis in compose | Cache + rate limiting (in-memory fallback if down) |
| `JWT_SECRET_KEY` | — (required) | HS256 signing key, ≥32 chars |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | Access token TTL |
| `RATE_LIMIT_PER_MINUTE` | 120 | Per-IP request budget |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | CORS allowlist, comma-separated |
| `GEMINI_API_KEY` | empty | Enables live Gemini mode |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Model selection |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend URL baked into the frontend |

## Cloud notes (GCP)

- **Cloud Run**: both images are stateless and standalone; point `DATABASE_URL`
  at Cloud SQL (Postgres) and `REDIS_URL` at Memorystore. Set min instances = 1
  so the telemetry simulator keeps the twin alive.
- **Secrets**: mount `JWT_SECRET_KEY` and `GEMINI_API_KEY` from Secret Manager.
- **TLS/WebSockets**: Cloud Run supports WSS natively; ensure the frontend is
  built with the HTTPS API URL.

## Operations

```bash
docker compose logs -f backend        # structured JSON logs with request IDs
docker compose exec backend python -m app.seed   # re-run seed (idempotent)
docker compose down -v                # full reset including database
```

Zero-downtime updates: `docker compose build && docker compose up -d` performs
a rolling container replacement; the database volume persists.
