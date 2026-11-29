#!/bin/sh
# Run the API from a local virtualenv against the Dockerised PostgreSQL and
# Redis. Use `docker compose up --build` instead to run the whole stack in
# containers.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
docker compose up -d postgres redis
(cd backend && "$ROOT/.venv/bin/alembic" upgrade head)
exec "$ROOT/.venv/bin/uvicorn" app.main:app --app-dir "$ROOT/backend" --host 127.0.0.1 --port "${API_PORT:-18110}"
