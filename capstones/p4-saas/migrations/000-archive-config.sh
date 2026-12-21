cat >> "$PGDATA/postgresql.auto.conf" <<'EOF'
archive_mode = 'on'
archive_timeout = '60s'
archive_command = 'test ! -f /var/lib/postgresql/wal_archive/%f && cp %p /var/lib/postgresql/wal_archive/%f'
EOF
