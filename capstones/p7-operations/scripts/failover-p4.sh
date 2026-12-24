#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
compose=(docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml")
api_url="${P4_API_URL:-http://127.0.0.1:8004}"
[[ -f "$env_file" ]] || { echo "Missing P4 .env file" >&2; exit 2; }

# If the pre-promotion catch-up check fails, restore service availability.
# Once the old primary is fenced, never restart it automatically: that would
# risk split brain and requires an explicit operator recovery decision.
old_primary_fenced=0
cleanup() {
  local rc=$?
  if [[ "$rc" -ne 0 && "$old_primary_fenced" -eq 0 ]]; then
    echo "Failover aborted before fencing; restarting the original P4 services." >&2
    "${compose[@]}" up -d pgbouncer api api-green worker || true
  elif [[ "$rc" -ne 0 ]]; then
    echo "Failover failed after fencing; old primary remains stopped for safety." >&2
  fi
}
trap cleanup EXIT

echo "Stopping API writes and checking the standby has replayed the primary WAL."
"${compose[@]}" stop api api-green worker pgbouncer
lag=1
for attempt in $(seq 1 30); do
  lag=$("${compose[@]}" exec -T postgres psql -U p4_admin -d postgres -Atc \
    "SELECT COALESCE(pg_wal_lsn_diff(sent_lsn,replay_lsn),-1)::bigint FROM pg_stat_replication WHERE application_name='p4_replica'")
  [[ "$lag" == "0" ]] && break
  sleep 1
done
if [[ "$lag" != "0" ]]; then
  echo "Standby is not caught up (sent/replay byte difference: $lag); aborting promotion." >&2
  exit 1
fi
echo "Fencing old primary before promotion."
"${compose[@]}" stop postgres
old_primary_fenced=1
echo "Promoting the streaming standby."
"${compose[@]}" exec -T replica pg_ctl -D /var/lib/postgresql/19/docker promote -w
sed -i 's/^P4_ACTIVE_DB_HOST=.*/P4_ACTIVE_DB_HOST=replica/' "$env_file"
sed -i 's|^P4_ADMIN_PGURI=.*|P4_ADMIN_PGURI=postgresql://p4_admin:p4_admin_local_only@127.0.0.1:5440/p4|' "$env_file"
sed -i 's|^P4_REPLICATION_PGURI=.*|P4_REPLICATION_PGURI=postgresql://p4_replicator:p4_replica_local_only@127.0.0.1:5440/postgres|' "$env_file"
sed -i 's|^P4_RESTORE_DATABASE_URL=.*|P4_RESTORE_DATABASE_URL=postgresql://p4_admin:p4_admin_local_only@127.0.0.1:5440/p4_restore|' "$env_file"
"${compose[@]}" up -d --no-deps --force-recreate pgbouncer
for attempt in $(seq 1 60); do
  if "${compose[@]}" exec -T pgbouncer pg_isready -h 127.0.0.1 -p 5432 -U p4_app -d p4 >/dev/null; then
    break
  fi
  sleep 2
done
"${compose[@]}" up -d --no-deps --force-recreate api api-green worker
"${compose[@]}" up -d --no-deps --force-recreate nginx
for attempt in $(seq 1 60); do
  if curl --fail --silent "$api_url/readyz" >/dev/null; then
    echo "API ready on promoted standby."
    exit 0
  fi
  sleep 2
done
echo "API did not recover on promoted standby; preserve evidence and execute rollback plan." >&2
exit 1
