cat >> "$PGDATA/postgresql.auto.conf" <<'EOF'
archive_mode = 'on'
archive_timeout = '60s'
archive_command = 'if test -f /var/lib/postgresql/wal_archive/%f; then cmp -s %p /var/lib/postgresql/wal_archive/%f; else cp %p /var/lib/postgresql/wal_archive/%f; fi'
EOF
