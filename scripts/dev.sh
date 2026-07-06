#!/usr/bin/env bash
# Local development bootstrap: Postgres + Redis in Docker, apps on the host.
set -euo pipefail

docker compose up -d postgres redis

(
  cd backend
  python -m venv .venv 2>/dev/null || true
  # shellcheck disable=SC1091
  source .venv/bin/activate 2>/dev/null || source .venv/Scripts/activate
  pip install -q -r requirements-dev.txt
  uvicorn app.main:app --reload --port 8000 &
)

(
  cd frontend
  npm install
  npm run dev
)
