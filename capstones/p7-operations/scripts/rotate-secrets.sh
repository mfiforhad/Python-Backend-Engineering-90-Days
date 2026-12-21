#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
old_token="${P4_OLD_TOKEN:-}"
[[ -f "$env_file" ]] || { echo "Missing $env_file; copy .env.example and configure it first." >&2; exit 2; }
[[ -n "$old_token" ]] || { echo "Set P4_OLD_TOKEN to a currently valid disposable test token." >&2; exit 2; }

new_jwt=$(openssl rand -hex 32)
new_db=$(openssl rand -hex 32)
sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$new_jwt/" "$env_file"
sed -i "s/^P4_APP_DB_PASSWORD=.*/P4_APP_DB_PASSWORD=$new_db/" "$env_file"

active_host=$(grep -E '^P4_ACTIVE_DB_HOST=' "$env_file" | cut -d= -f2- || true)
active_host="${active_host:-postgres}"
docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml" \
  exec -T "$active_host" psql -U p4_admin -d p4 -v ON_ERROR_STOP=1 \
  -c "ALTER ROLE p4_app PASSWORD '$new_db';"
docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml" \
  up -d --no-deps --force-recreate pgbouncer
for attempt in $(seq 1 60); do
  if docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml" \
    exec -T pgbouncer pg_isready -h 127.0.0.1 -p 5432 -U p4_app -d p4 >/dev/null; then
    break
  fi
  sleep 2
done
docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml" \
  up -d --no-deps --force-recreate api api-green worker

api_url="${P4_API_URL:-http://127.0.0.1:8004}"
old_status=$(curl --silent --output /dev/null --write-out '%{http_code}' \
  -H "Authorization: Bearer $old_token" "$api_url/api/v1/projects")
if [[ "$old_status" != "401" ]]; then
  echo "Expected old JWT to be rejected with 401, got $old_status" >&2
  exit 1
fi
curl --fail --silent --show-error "$api_url/readyz"
psql "postgresql://p4_app:$new_db@127.0.0.1:6439/p4" -v ON_ERROR_STOP=1 -Atc "SELECT 1" >/dev/null
active_port=5439
[[ "$active_host" == "replica" ]] && active_port=5440
if PGPASSWORD=p4_app_local_only psql "postgresql://p4_app:p4_app_local_only@127.0.0.1:$active_port/p4" -v ON_ERROR_STOP=1 -Atc "SELECT 1" >/dev/null 2>&1; then
  echo "Old database password still authenticates; rotation failed." >&2
  exit 1
fi
echo "Rotation applied. Old JWT rejected and old DB password revoked. Obtain a new token through login and verify it."
echo "Do not publish the generated secrets; keep the updated .env in the local secret store."
