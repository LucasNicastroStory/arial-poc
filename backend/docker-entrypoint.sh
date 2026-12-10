#!/bin/sh
# Migrate, seed (idempotent), then serve. Any failure stops the container with a clear log line.
set -eu
echo "[arial] applying database migrations"
alembic upgrade head
echo "[arial] loading seed data"
python -m arial.seed
echo "[arial] starting API"
exec uvicorn arial.api.main:app --host 0.0.0.0 --port 8000 --proxy-headers
