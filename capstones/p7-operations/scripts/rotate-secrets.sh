#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
old_token="${P4_OLD_TOKEN:-}"
[[ -f "$env_file" ]] || { echo "Missing $env_file; copy .env.example and configure it first." >&2; exit 2; }
[[ -n "$old_token" ]] || { echo "Set P4_OLD_TOKEN to a currently valid disposable test token." >&2; exit 2; }

# Read the currently active disposable credentials before replacing the env file.
set -a
source "$env_file"
set +a
old_db="${P4_APP_DB_PASSWORD:?P4_APP_DB_PASSWORD must be set in the P4 .env file}"
: "${P4_LOGIN_TENANT_SLUG:?Set P4_LOGIN_TENANT_SLUG for a disposable owner account}"
: "${P4_LOGIN_EMAIL:?Set P4_LOGIN_EMAIL for a disposable owner account}"
: "${P4_LOGIN_PASSWORD:?Set P4_LOGIN_PASSWORD for a disposable owner account}"

new_jwt=$(openssl rand -hex 32)
new_db=$(openssl rand -hex 32)
sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$new_jwt/" "$env_file"
sed -i "s/^P4_APP_DB_PASSWORD=.*/P4_APP_DB_PASSWORD=$new_db/" "$env_file"
export JWT_SECRET="$new_jwt" P4_APP_DB_PASSWORD="$new_db"

active_host=$(grep -E '^P4_ACTIVE_DB_HOST=' "$env_file" | cut -d= -f2- || true)
active_host="${active_host:-postgres}"
echo "Updated JWT and application DB secrets in .env; altering p4_app on $active_host."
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
echo "PgBouncer recreated; recreating API slots and Nginx."
docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml" \
  up -d --no-deps --force-recreate api api-green worker
docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml" \
  up -d --no-deps --force-recreate nginx

api_url="${P4_API_URL:-http://127.0.0.1:8004}"
echo "Waiting for API readiness."
ready=0
for attempt in $(seq 1 90); do
  if curl --max-time 5 --fail --silent "$api_url/readyz" >/dev/null; then
    ready=1
    break
  fi
  sleep 2
done
[[ "$ready" == "1" ]] || { echo "API did not become ready after rotation." >&2; exit 1; }
echo "API ready; checking old JWT rejection."
old_status=$(curl --max-time 20 --silent --output /dev/null --write-out '%{http_code}' \
  -H "Authorization: Bearer $old_token" "$api_url/api/v1/projects")
if [[ "$old_status" != "401" ]]; then
  echo "Expected old JWT to be rejected with 401, got $old_status" >&2
  exit 1
fi
echo "Old JWT rejected (401); checking new DB credentials through PgBouncer."
curl --max-time 20 --fail --silent --show-error "$api_url/readyz" >/dev/null
psql "postgresql://p4_app:$new_db@127.0.0.1:6439/p4" -v ON_ERROR_STOP=1 -Atc "SELECT 1" >/dev/null
active_port=5439
[[ "$active_host" == "replica" ]] && active_port=5440
if PGPASSWORD="$old_db" psql "host=127.0.0.1 port=$active_port dbname=p4 user=p4_app" -v ON_ERROR_STOP=1 -Atc "SELECT 1" >/dev/null 2>&1; then
  echo "Old database password still authenticates; rotation failed." >&2
  exit 1
fi

login_response=$(curl --fail --silent --show-error "$api_url/api/v1/auth/login" \
  -H 'Content-Type: application/json' \
  --data "$(python -c 'import json,os; print(json.dumps({"tenant_slug":os.environ["P4_LOGIN_TENANT_SLUG"],"email":os.environ["P4_LOGIN_EMAIL"],"password":os.environ["P4_LOGIN_PASSWORD"]}))')")
new_token=$(python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])' <<<"$login_response")
new_status=$(curl --silent --output /dev/null --write-out '%{http_code}' \
  -H "Authorization: Bearer $new_token" "$api_url/api/v1/projects")
[[ "$new_status" == "200" ]] || { echo "New JWT was not accepted (HTTP $new_status)." >&2; exit 1; }

echo "Rotation applied. Old JWT rejected, new login/token accepted, old DB password revoked, and new DB password accepted."
echo "Do not publish generated secrets or login credentials; keep the updated .env in the local secret store."
