cat >> "$PGDATA/postgresql.auto.conf" <<'EOF'
archive_mode = 'on'
archive_timeout = '60s'
archive_command = 'cp %p /var/lib/postgresql/wal_archive/%f.partial && mv -f /var/lib/postgresql/wal_archive/%f.partial /var/lib/postgresql/wal_archive/%f'
EOF
