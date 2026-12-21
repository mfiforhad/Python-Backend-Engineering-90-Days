#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
compose=(docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml")
api_url="${P4_API_URL:-http://127.0.0.1:8004}"
prom_url="${P7_PROMETHEUS_URL:-http://127.0.0.1:9095}"
[[ -f "$env_file" ]] || { echo "Missing P4 .env file" >&2; exit 2; }
grep -q '^P4_ENABLE_FAILURE_INJECTION=true$' "$env_file" || {
  echo "Set P4_ENABLE_FAILURE_INJECTION=true in the disposable P4 .env first." >&2; exit 2;
}
cleanup() {
  sed -i 's/^P4_ENABLE_FAILURE_INJECTION=.*/P4_ENABLE_FAILURE_INJECTION=false/' "$env_file"
  "${compose[@]}" up -d --no-deps --force-recreate api api-green
}
trap cleanup EXIT

for attempt in $(seq 1 150); do
  status=$(curl --silent --output /dev/null --write-out '%{http_code}' "$api_url/__test/fail")
  [[ "$status" == "500" ]] || { echo "Expected injected 500, got $status" >&2; exit 1; }
  sleep 1
done
sleep 30
alerts=$(curl --fail --silent --show-error "$prom_url/api/v1/alerts")
python -c 'import json,sys; data=json.loads(sys.argv[1]); matches=[a for a in data["data"]["alerts"] if a["labels"].get("alertname")=="P4FastBurnRate" and a["state"]=="firing"]; print("P4FastBurnRate_firing=",bool(matches)); sys.exit(0 if matches else 1)' "$alerts"
echo "Forced-error burn-rate alert fired. The EXIT trap disables the test route and recreates both API slots."
