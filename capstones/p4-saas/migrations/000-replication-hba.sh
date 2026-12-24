#!/bin/sh
# The official image only permits replication from localhost. The streaming
# standby connects over the private Compose network, so allow only the
# dedicated replication role to open replication connections remotely.
if ! grep -qx 'host replication p4_replicator all scram-sha-256' "$PGDATA/pg_hba.conf"; then
  printf '%s\n' 'host replication p4_replicator all scram-sha-256' >> "$PGDATA/pg_hba.conf"
fi
