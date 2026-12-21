#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
compose=(docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml")
api_url="${P4_API_URL:-http://127.0.0.1:8004}"
[[ -f "$env_file" ]] || { echo "Missing P4 .env file" >&2; exit 2; }

echo "Fencing old primary before promotion."
"${compose[@]}" stop api
"${compose[@]}" stop postgres
echo "Promoting the streaming standby."
"${compose[@]}" exec -T replica pg_ctl -D /var/lib/postgresql/19/docker promote -w
sed -i 's/^P4_ACTIVE_DB_HOST=.*/P4_ACTIVE_DB_HOST=replica/' "$env_file"
"${compose[@]}" up -d --no-deps --force-recreate api
for attempt in $(seq 1 60); do
  if curl --fail --silent "$api_url/readyz" >/dev/null; then
    echo "API ready on promoted standby."
    exit 0
  fi
  sleep 2
done
echo "API did not recover on promoted standby; preserve evidence and execute rollback plan." >&2
exit 1
