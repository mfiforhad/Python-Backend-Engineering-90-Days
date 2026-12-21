#!/usr/bin/env bash
set -euo pipefail

: "${P4_ADMIN_DATABASE_URL:?Set P4_ADMIN_DATABASE_URL to the disposable P4 database admin URL}"
: "${P4_RESTORE_DATABASE_URL:?Set P4_RESTORE_DATABASE_URL to a fresh disposable restore database URL}"
: "${P4_DB_CONTAINER:?Set P4_DB_CONTAINER to the PostgreSQL container name}"
artifact_dir="${ARTIFACT_DIR:-./artifacts}"
mkdir -p "$artifact_dir"
dump="$artifact_dir/p4-$(date -u +%Y%m%dT%H%M%SZ).dump"
start_epoch=$(date +%s)
pg_dump "$P4_ADMIN_DATABASE_URL" --format=custom --no-owner --no-acl --file "$dump"
dump_done=$(date +%s)
pg_restore "$P4_RESTORE_DATABASE_URL" --exit-on-error --no-owner --no-acl "$dump"
restore_done=$(date +%s)
psql "$P4_RESTORE_DATABASE_URL" -v ON_ERROR_STOP=1 -Atc "SELECT count(*) FROM tenants;"
end_epoch=$(date +%s)
printf 'dump_seconds=%s\nrestore_seconds=%s\ntotal_seconds=%s\ndump_bytes=%s\n' \
  "$((dump_done-start_epoch))" "$((restore_done-dump_done))" "$((end_epoch-start_epoch))" "$(wc -c < "$dump")" \
  | tee "$artifact_dir/backup-restore-measurements.txt"
printf 'Record a known-write marker before backup and verify it after restore to calculate RPO.\n'
