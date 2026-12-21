#!/usr/bin/env bash
set -euo pipefail

compose_file="${P4_COMPOSE_FILE:-../p4-saas/docker-compose.yml}"
api_url="${P4_API_URL:-http://127.0.0.1:8004}"
echo "Stopping the disposable P4 Redis dependency."
docker compose -f "$compose_file" stop redis
set +e
curl --fail --silent --show-error "$api_url/readyz"
probe_rc=$?
set -e
echo "readiness_probe_exit=$probe_rc"
echo "Redis outage should be visible as a readiness failure. Record API request behavior and alert firing."
docker compose -f "$compose_file" start redis
docker compose -f "$compose_file" ps
curl --fail --silent --show-error "$api_url/readyz"
