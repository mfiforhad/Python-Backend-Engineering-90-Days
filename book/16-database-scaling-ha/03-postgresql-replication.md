# 16.3 — PostgreSQL Replication

Understand physical and logical replication, synchronous versus asynchronous commits, lag, and promotion.

## Part C — 🟡 Replication

### C.1 Physical streaming replication

A physical replica applies the primary's WAL, block by block. It is an exact copy, including indexes and extensions.

On the primary (`postgresql.conf`):

```text
wal_level = replica
max_wal_senders = 10
max_replication_slots = 10
```

Create a replication role and allow it in `pg_hba.conf`:

```sql
-- RUN IN: psql (primary)
CREATE ROLE replicator WITH REPLICATION LOGIN;
-- Then use psql's interactive password prompt (not a literal in shell history):
\password replicator
```

```text
# pg_hba.conf
# Replace this example CIDR with the private subnet of the replica hosts.
# Never expose the replication role to the whole Internet. This private-subnet
# lab rule does not encrypt traffic; use hostssl plus verified TLS certificates
# and sslmode=verify-full in production.
host replication replicator 10.20.0.0/24 scram-sha-256
```

Take a base backup to the replica's data directory:

```bash
# RUN IN: WSL2 (Bash) on the replica host/container
# Prefer a protected PGPASSFILE (mode 0600) over shell history/process arguments.
# The .pgpass entry must match host:port:replication:replicator:password
# and the file must be chmod 0600.
PGPASSFILE="$HOME/.pgpass" pg_basebackup \
  --dbname="host=primary user=replicator application_name=replica1" \
  --pgdata="$PGDATA" --format=plain --wal-method=stream \
  --progress --write-recovery-conf --create-slot --slot=replica1
```

`-R` writes `standby.signal` and a `primary_conninfo`, so PostgreSQL starts as a standby. **Verified gotcha (PostgreSQL 19.0):** `application_name=replica1` in `--dbname` is **not** propagated into the generated `primary_conninfo`, so the primary reports the walreceiver as `walreceiver` and `synchronous_standby_names = 'ANY 1 (replica1)'` never matches. Add `application_name=replica1` to the standby's `primary_conninfo` (edit `postgresql.auto.conf`, or set it via `ALTER SYSTEM` and reload) so lag/sync views identify it. Start the replica and verify:

```sql
-- RUN IN: psql (replica)
SELECT pg_is_in_recovery();                 -- t
SELECT now() - pg_last_xact_replay_timestamp() AS replay_lag;
-- On an idle system this timestamp can be NULL; also monitor byte lag:
SELECT pg_wal_lsn_diff(pg_last_wal_receive_lsn(),
                       pg_last_wal_replay_lsn()) AS received_not_replayed_bytes;
```

On the primary:

```sql
-- RUN IN: psql (primary)
SELECT application_name, client_addr, state, sync_state,
       write_lag, flush_lag, replay_lag,
       pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS replay_byte_lag
FROM pg_stat_replication;
```

The target data directory must be empty. A physical standby must use a compatible PostgreSQL major version and matching locale/encoding; give it a writable persistent data volume. Monitor replication-slot retained WAL so a disconnected replica cannot fill the primary disk.

**EXECUTED (2026-12-21, PostgreSQL 19.0):** two containers; `pg_stat_replication` showed `streaming`, slot `replica1` active with 0 retained WAL, standby `pg_is_in_recovery() = t`, replay lag 0, and an inserted row `hello-replica` appeared on the standby. Synchronous mode showed `sync_state = quorum`; with the standby stopped, a commit did not return (client timeout) and no row became visible, then committed once the standby returned. Evidence: `docs/evidence/chapter-16/replication-report.md`.

### C.2 Asynchronous vs synchronous

| Mode | Commit returns | Risk | Use |
|---|---|---|---|
| **Asynchronous** (default) | before the standby confirms | failover can lose recent commits | most read replicas |
| **Synchronous** | after standby writes/flushes | slower commits if standby is slow | money/audit where loss is unacceptable |

```text
# primary postgresql.conf
synchronous_standby_names = 'ANY 1 (replica1, replica2)'
synchronous_commit = on
```

`ANY 1` means one of the two standbys must confirm. The names in the list match each standby's `application_name` as reported by `pg_stat_replication` (normally set in `primary_conninfo`; see the C.1 gotcha). A single synchronous standby that dies can stall commits; quorum and timeout design matter. With `synchronous_commit = on`, the primary waits for synchronous standby flush confirmation, not necessarily query replay/visibility. Use `remote_apply` only when the commit must wait until the standby has replayed the transaction. Synchronous replication trades write latency and availability for a stronger RPO. `ANY 1 (...)` reports `sync_state = quorum` in `pg_stat_replication`; `FIRST 1 (...)` reports `sync`.

### C.3 What lag does to your product

A replica is a **copy from the past**. If writes happen at 1,000 rows/s and the replica is 2 seconds behind, a user who creates a task may not see it on the next read routed there.

Decide a **staleness budget** per read:

| Read | Budget | Route |
|---|---|---|
| Task list on a dashboard | 5 s | replica |
| “Did my payment succeed?” | 0 s (own write) | primary or version check |
| Public catalogue | 60 s | replica |
| Admin analytics | minutes | replica/CQRS |
| Ledger balance | 0 s | primary |
| Migration/DDL | n/a | primary only |

### C.4 Promoting a replica

Promotion is safe only after the old primary is fenced. For a planned switchover, stop or drain writes, wait until the standby has replayed the required WAL, stop/fence the old primary, and only then promote:

```bash
# RUN IN: platform control plane / WSL2 (Bash)
pg_ctl stop -m fast -D "$OLD_PGDATA"

# RUN IN: WSL2 (Bash) on the already-synchronized standby
pg_ctl promote -D "$PGDATA"
```

Unplanned failover requires more: detect death, **fence** the old primary (it must not accept writes), promote the most advanced standby, update the connection endpoint, and rebuild the old primary as a new standby.

**Split-brain** is the failure to avoid: two nodes accepting writes and diverging. Automatic failover needs a consensus layer (Patroni, `pg_auto_failover`, or a managed service) and fencing (STONITH, network isolation, or the platform revoking the old primary). A script that promotes a replica without fencing is a data-loss machine.

After promotion:

- Clients must reconnect; pools hold dead connections (`pool_pre_ping` helps).
- Migrations must not run concurrently on two primaries; use an advisory lock.
- Rebuild the old primary from the new one before returning it to service.

### C.5 Logical replication, briefly

Logical replication publishes row changes for selected tables. It is useful for upgrades across major versions, selective replication, and feeding another system. It does not replace physical replication for a full standby, and schema changes need coordination.

### C.6 Checkpoint

- [ ] You can describe WAL, standby, and basebackup.
- [ ] Lag is measured from both sides.
- [ ] Async vs sync is a deliberate RPO decision.
- [ ] Promotion includes fencing; you can name the split-brain risk.

---
