#!/usr/bin/env bash
# Production deployment via Docker Compose.
set -euo pipefail

if [[ ! -f .env ]]; then
  echo "ERROR: .env not found. Copy .env.example and set real secrets first." >&2
  exit 1
fi

docker compose build --pull
docker compose up -d

echo "Waiting for backend health…"
for _ in $(seq 1 30); do
  if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
    echo "✔ StadiumMind AI is live: frontend http://localhost:3000 · API http://localhost:8000/docs"
    exit 0
  fi
  sleep 2
done
echo "Backend failed to become healthy; check: docker compose logs backend" >&2
exit 1
