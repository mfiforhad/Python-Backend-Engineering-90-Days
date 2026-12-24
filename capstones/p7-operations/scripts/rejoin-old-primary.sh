#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
compose=(docker compose --project-directory "$p4_dir" --env-file "$env_file" -f "$p4_dir/docker-compose.yml")
[[ -f "$env_file" ]] || { echo "Missing P4 .env file" >&2; exit 2; }

# The old primary must remain fenced and stopped. Create a fresh slot on the promoted node.
"${compose[@]}" exec -T replica psql -U p4_admin -d postgres -v ON_ERROR_STOP=1 \
  -c "SELECT pg_drop_replication_slot(slot_name) FROM pg_replication_slots WHERE slot_name='p4_primary_rejoin'" \
  -c "SELECT pg_create_physical_replication_slot('p4_primary_rejoin')"
# This local drill uses the disposable lab superuser only for pg_rewind source inspection.
"${compose[@]}" run --rm --no-deps --user postgres --entrypoint bash postgres -lc \
  'PGPASSWORD=p4_admin_local_only "$(pg_config --bindir)/pg_rewind" --target-pgdata="$PGDATA" --source-server="host=replica dbname=postgres user=p4_admin password=p4_admin_local_only" --progress --write-recovery-conf'
# Replace the temporary superuser connection written by -R with the replication-only account.
"${compose[@]}" run --rm --no-deps --user postgres --entrypoint bash postgres -lc \
  "printf '%s\\n' \"primary_conninfo = 'host=replica port=5432 user=p4_replicator password=p4_replica_local_only application_name=p4_old_primary'\" \"primary_slot_name = 'p4_primary_rejoin'\" >> \"\$PGDATA/postgresql.auto.conf\""
"${compose[@]}" start postgres
for attempt in $(seq 1 60); do
  state=$("${compose[@]}" exec -T postgres psql -U p4_admin -d postgres -Atc "SELECT CASE WHEN pg_is_in_recovery() THEN 't' ELSE 'f' END || ':' || COALESCE((SELECT status FROM pg_stat_wal_receiver),'none')" 2>/dev/null || true)
  if [[ "$state" == "t:streaming" ]]; then
    echo "Old primary rejoined as standby."
    exit 0
  fi
  sleep 2
done
echo "Old primary did not rejoin; keep it fenced and preserve evidence." >&2
exit 1
