#!/usr/bin/env bash
set -euo pipefail
p4_dir="${P4_COMPOSE_DIR:-../p4-saas}"
env_file="$p4_dir/.env"
[[ -f "$env_file" ]] || { echo "Missing P4 .env file" >&2; exit 2; }
set -a; source "$env_file"; set +a

: "${P4_ADMIN_PGURI:?Set P4_ADMIN_PGURI to the active P4 primary libpq URI}"
: "${P4_RESTORE_DATABASE_URL:?Set P4_RESTORE_DATABASE_URL to a fresh empty restore database libpq URI}"
artifact_dir="${ARTIFACT_DIR:-./artifacts}"
mkdir -p "$artifact_dir"
dump="$artifact_dir/p4-$(date -u +%Y%m%dT%H%M%SZ).dump"
before_marker="logical-before-$(date +%s)"
after_marker="logical-after-$(date +%s)"
psql "$P4_ADMIN_PGURI" -v ON_ERROR_STOP=1 -c "INSERT INTO dr_markers(marker) VALUES ('$before_marker')"
snapshot_time=$(psql "$P4_ADMIN_PGURI" -Atv ON_ERROR_STOP=1 -c "SELECT clock_timestamp()::text")
start_epoch=$(date +%s)
pg_dump "$P4_ADMIN_PGURI" --format=custom --no-owner --no-acl --file "$dump"
dump_done=$(date +%s)
psql "$P4_ADMIN_PGURI" -v ON_ERROR_STOP=1 -c "INSERT INTO dr_markers(marker) VALUES ('$after_marker')"
after_time=$(psql "$P4_ADMIN_PGURI" -Atv ON_ERROR_STOP=1 -c "SELECT created_at::text FROM dr_markers WHERE marker='$after_marker'")
restore_started=$(date +%s)
pg_restore "$P4_RESTORE_DATABASE_URL" --exit-on-error --no-owner --no-acl "$dump"
before_count=$(psql "$P4_RESTORE_DATABASE_URL" -Atc "SELECT count(*) FROM dr_markers WHERE marker='$before_marker'")
after_count=$(psql "$P4_RESTORE_DATABASE_URL" -Atc "SELECT count(*) FROM dr_markers WHERE marker='$after_marker'")
tenant_count=$(psql "$P4_RESTORE_DATABASE_URL" -Atc "SELECT count(*) FROM tenants")
restore_done=$(date +%s)
[[ "$before_count" == "1" && "$after_count" == "0" ]] || {
  echo "Logical restore marker assertions failed: before=$before_count after=$after_count" >&2; exit 1;
}
rpo_seconds=$(python -c 'from datetime import datetime; import sys; a=datetime.fromisoformat(sys.argv[1]); b=datetime.fromisoformat(sys.argv[2]); print(round((b-a).total_seconds(),3))' "$snapshot_time" "$after_time")
printf 'dump_seconds=%s\nrestore_seconds=%s\nrestore_rto_seconds=%s\ntotal_elapsed_seconds=%s\nrpo_window_seconds=%s\ndump_bytes=%s\ntenant_rows=%s\nbefore_marker=%s\nafter_marker=%s\nsha256=%s\n' \
  "$((dump_done-start_epoch))" "$((restore_done-restore_started))" "$((restore_done-start_epoch))" "$rpo_seconds" \
  "$(wc -c < "$dump")" "$tenant_count" "$before_marker" "$after_marker" "$(sha256sum "$dump" | cut -d' ' -f1)" \
  | tee "$artifact_dir/backup-restore-measurements.txt"
echo "Logical backup/restore PASS. This format excludes roles/ownership/ACLs and requires a pre-created empty target database."
