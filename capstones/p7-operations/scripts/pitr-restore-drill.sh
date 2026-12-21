#!/usr/bin/env bash
set -euo pipefail

p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
archive_dir="$p4_dir/artifacts/wal_archive"
backup_dir="${P4_PITR_BACKUP_DIR:-$p4_dir/artifacts/pitr-backup-$(date -u +%Y%m%dT%H%M%SZ)}"
container="p4-pitr-restore"
admin_uri="${P4_ADMIN_PGURI:?Set P4_ADMIN_PGURI to the active primary libpq URI}"
replication_uri="${P4_REPLICATION_PGURI:?Set P4_REPLICATION_PGURI to the active primary replication URI}"
restore_uri="postgresql://p4_admin:p4_admin_local_only@127.0.0.1:5459/p4"

cleanup() {
  docker rm -f "$container" >/dev/null 2>&1 || true
}
trap cleanup EXIT

mkdir -p "$backup_dir" "$archive_dir"
before_marker="pitr-before-$(date +%s)"
after_marker="pitr-after-$(date +%s)"
psql "$admin_uri" -v ON_ERROR_STOP=1 -c "INSERT INTO dr_markers(marker) VALUES ('$before_marker')"
echo "Starting physical base backup: $backup_dir"
pg_basebackup --dbname="$replication_uri" -D "$backup_dir" -Fp -Xs -P
pg_verifybackup "$backup_dir"

target_time=$(psql "$admin_uri" -Atv ON_ERROR_STOP=1 -c "SELECT clock_timestamp()::text")
psql "$admin_uri" -v ON_ERROR_STOP=1 -c "INSERT INTO dr_markers(marker) VALUES ('$after_marker')"
after_time=$(psql "$admin_uri" -Atv ON_ERROR_STOP=1 -c "SELECT created_at::text FROM dr_markers WHERE marker='$after_marker'")
wal_file=$(psql "$admin_uri" -Atv ON_ERROR_STOP=1 -c "SELECT pg_walfile_name(pg_current_wal_lsn())")
psql "$admin_uri" -v ON_ERROR_STOP=1 -c "SELECT pg_switch_wal()" >/dev/null
for attempt in $(seq 1 120); do
  [[ -s "$archive_dir/$wal_file" ]] && break
  sleep 1
done
[[ -s "$archive_dir/$wal_file" ]] || { echo "WAL segment $wal_file was not archived" >&2; exit 1; }

cat >> "$backup_dir/postgresql.auto.conf" <<EOF
restore_command = 'cp /wal_archive/%f %p'
recovery_target_time = '$target_time'
recovery_target_action = 'promote'
EOF
touch "$backup_dir/recovery.signal"
docker run --rm --user root -v "$backup_dir:/backup" --entrypoint bash postgres:19 -lc "chown -R postgres:postgres /backup"

docker rm -f "$container" >/dev/null 2>&1 || true
restore_started=$(date +%s)
docker run -d --name "$container" -p 127.0.0.1:5459:5432 \
  -e PGDATA=/var/lib/postgresql/19/docker \
  -v "$backup_dir:/var/lib/postgresql/19/docker" \
  -v "$archive_dir:/wal_archive:ro" postgres:19 \
  postgres -D /var/lib/postgresql/19/docker >/dev/null

recovered=0
for attempt in $(seq 1 180); do
  if state=$(psql "$restore_uri" -Atc "SELECT pg_is_in_recovery()" 2>/dev/null) && [[ "$state" == "f" ]]; then
    recovered=1
    break
  fi
  sleep 1
done
[[ "$recovered" == "1" ]] || { echo "PITR target did not finish recovery/promote" >&2; exit 1; }
restore_finished=$(date +%s)
rto_seconds=$((restore_finished-restore_started))

before_count=$(psql "$restore_uri" -Atc "SELECT count(*) FROM dr_markers WHERE marker='$before_marker'")
after_count=$(psql "$restore_uri" -Atc "SELECT count(*) FROM dr_markers WHERE marker='$after_marker'")
[[ "$before_count" == "1" && "$after_count" == "0" ]] || {
  echo "PITR marker assertions failed: before=$before_count after=$after_count" >&2; exit 1;
}
rpo_seconds=$(python -c 'from datetime import datetime; import sys; a=datetime.fromisoformat(sys.argv[1]); b=datetime.fromisoformat(sys.argv[2]); print(round((b-a).total_seconds(),3))' "$target_time" "$after_time")
echo "PITR PASS: target_time=$target_time before_marker=$before_marker after_marker=$after_marker"
echo "RTO_seconds=$rto_seconds RPO_window_seconds=$rpo_seconds backup_dir=$backup_dir"
echo "Restore target is disposable and will be removed by the EXIT cleanup."
