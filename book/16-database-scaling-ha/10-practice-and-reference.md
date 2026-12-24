# 16.10 — Practice and Reference

Consolidate scaling decisions, troubleshooting, exercises, recall, flashcards, and resources.

## When to use / when not to

**Add a pooler when:**
- many short-lived connections contend for `max_connections`.

**Add a read replica when:**
- read volume (not query shape) is the limit and a staleness budget is acceptable.

**Use synchronous replication when:**
- losing the last few commits is unacceptable and you accept the write-latency cost.

**Partition when:**
- retention, vacuum, or scan pruning on a large table is the pain.

**Use CQRS when:**
- the read shape is expensive and eventual consistency is acceptable.

**Shard when:**
- a single primary cannot meet the write/storage SLO after all cheaper rungs.

**Do not:**
- shard to fix a missing index;
- read money from a lagging replica;
- auto-route every `SELECT` to a replica without a consistency story;
- run migrations on a replica;
- promote a standby without fencing;
- partition a small table “for the future”;
- build a projection without a rebuild path.

## Production considerations

- **Measure lag as a first-class SLI** (seconds and bytes), with an alert and a dashboard.
- **Size pools for workers × concurrency**, and reserve connections for admin, backups, and migrations.
- **Set timeouts** (`pool_timeout`, `statement_timeout`, `lock_timeout`) so a bad query fails instead of exhausting the pool.
- **Backups and PITR** are still required with replicas; a replica is not a backup (Chapter 17).
- **Failover runbook** with roles, fencing, DNS/proxy update, reconnection, and rebuild.
- **Schema changes** must be compatible with the replication topology and the rolling deploy.
- **Observability per node**: role, lag, connections, replication slots, disk.
- **Replication slots can retain WAL forever** if a consumer disappears; monitor slot lag and size.
- **Cost**: replicas, poolers, and cross-AZ traffic are line items; a read replica is not free.

## Security notes

- **Replication is privileged.** Use a dedicated role, restrict `pg_hba` to the replication network, and protect its password.
- **Encrypt replication traffic** with TLS; a replica carries the same sensitive data as the primary.
- **PgBouncer holds credentials.** Protect `userlist.txt`, use SCRAM, and do not expose port 6432 publicly.
- **Read replicas are not a security boundary.** Same data, same access rules; apply the same roles and RLS.
- **Partitions do not change authorization.** Row-level security and grants apply to the parent/children consistently; verify.
- **Failover must not bypass controls.** A promoted node must have the same TLS, roles, and audit configuration; automate it, then verify.
- **CQRS projections can leak.** A read model may join data that was previously protected per-tenant; scope projections by tenant in queries and tests.
- **Backups and detach operations contain PII.** Encrypt archives and set retention.

## Common errors and fixes

### 1. `prepared statement "__asyncpg_stmt_1__" does not exist`

**Symptom:** errors appear only after moving the app behind PgBouncer.

**Cause:** transaction pooling breaks asyncpg's cached prepared statements.

**Fix:** set `connect_args={"statement_cache_size": 0}` for pooled connections, or use a validated prepared-statement mode/session pooling. Test on the exact PgBouncer version.

### 2. `FATAL: sorry, too many clients already`

**Symptom:** connection failures under load; the database reports no slots.

**Cause:** workers × pool (plus overflow, workers, admin) exceeds `max_connections`.

**Fix:** recompute the pool math, reduce `max_overflow`, fix leaked sessions, add PgBouncer, and reserve admin connections. Do not just raise `max_connections` until the machine falls over.

### 3. A user does not see the record they just created

**Symptom:** the create returns `201`, the next list is missing it.

**Cause:** the read was routed to a lagging replica.

**Fix:** use read-your-writes (sticky/primary/LSN), or route that endpoint to the primary. Test with an artificial replication delay, not only on a fast local network.

### 4. Failover produces two writers and divergent data

**Symptom:** after a partition or a stuck primary, both nodes accept writes; rows conflict later.

**Cause:** no fencing/consensus; a human promoted a standby while the old primary was alive.

**Fix:** stop, isolate the old primary immediately, choose the authoritative node, restore from PITR if needed, and adopt a proper HA controller (Patroni/managed) with fencing.

### 5. A new month's rows land in the default partition

**Symptom:** pruning scans the default; adding the intended partition is slow.

**Cause:** partitions were not pre-created before the month boundary.

**Fix:** automate partition creation ahead of time, monitor the default partition, and add a check that fails if the default has rows. Adding a partition over default data can require a scan; plan it.

### 6. `unique constraint ... does not include the partition key`

**Symptom:** a migration adding a unique key to a partitioned table fails.

**Cause:** a partitioned table's unique constraint must include the partition key.

**Fix:** include `created_at` (or the partition key) in the key, and use a separate dedupe table/global ID where global uniqueness is required.

### 7. Replication lag grows without bound

**Symptom:** `replay_lag` climbs; replicas fall behind.

**Cause:** replica CPU/IO too small, a long-running query holding a snapshot, network saturation, or a slot retaining WAL.

**Fix:** check `pg_stat_replication` and replica `pg_stat_activity`; add resources, cancel long read transactions, fix network, and monitor slots. A replica under-provisioned on IOPS is a common culprit.

### 8. Migration runs on both a primary and a promoted replica

**Symptom:** two nodes apply the same migration concurrently; deadlocks or errors.

**Cause:** deploy automation targeted a DNS name that now points at the promoted node, or a script ran on both nodes.

**Fix:** run migrations through one controlled job with a database advisory lock, verify the role before migrating, and make migrations idempotent.

### 9. CQRS dashboard double-counts

**Symptom:** totals grow after a retry or a worker restart.

**Cause:** the projection is applied more than once, or events are processed out of order.

**Fix:** idempotency (processed-events table/`last_event_id`), per-key ordering, and a rebuild from the source. Add a reconciliation check that compares the projection with a direct count.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — Pool math and PgBouncer (time-box: 55 minutes)

Compute a safe pool for four API workers and two job workers against `max_connections=100`. Then put PgBouncer in transaction mode in front of the primary, point the app at it, and prove prepared statements still work.

<details><summary>Hint 1 — direction</summary>
Use `4 × (pool + overflow) + 2 × pool + reserve ≤ 100`. For PgBouncer, start with `default_pool_size=20` and the app's pool small. asyncpg needs its statement cache disabled or a pooler mode that supports it.
</details>

<details><summary>Hint 2 — specific approach</summary>
Set `connect_args={"statement_cache_size": 0}` on the engine and run the full test suite, which exercises repeated queries. Watch `pg_stat_activity` for server connection counts.
</details>

<details><summary>Full solution</summary>

```text
4 API × (8 + 8) = 64
2 job × 4        = 8
reserve          20
total            92 ≤ 100
```

```python
# FILE: app/db/session.py
engine = create_async_engine(
    settings.async_database_url,
    pool_size=8,
    max_overflow=8,
    pool_timeout=5,
    connect_args={"statement_cache_size": 0},
)
```

```yaml
# compose addition
pgbouncer:
  image: edoburu/pgbouncer:latest
  environment:
    DB_HOST: db
    POOL_MODE: transaction
    DEFAULT_POOL_SIZE: "20"
```

**Expected output:** `uv run pytest -q` passes through PgBouncer; no `prepared statement ... does not exist` errors; `pg_stat_activity` shows at most roughly the PgBouncer pool size in server connections. **NOT YET RUN.**

**Common wrong turns:** leaving asyncpg's cache on, using session-only features in transaction mode, and setting app pools so large that PgBouncer never multiplexes.
</details>

### Exercise 2 — Stand up a streaming replica (time-box: 70 minutes)

Create a replica from a base backup, start it in recovery, write to the primary, and measure replay lag from both nodes. Then stop the replica and confirm the primary keeps accepting writes (asynchronous mode).

<details><summary>Hint 1 — direction</summary>
Configure `wal_level=replica` and `max_wal_senders`, create a replication role, run `pg_basebackup -R`, and start the standby. Use `pg_stat_replication` on the primary and `pg_is_in_recovery()` on the replica.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `-Xs` for WAL streaming and `-P` for progress. Verify `standby.signal` exists. After writes, query `now() - pg_last_xact_replay_timestamp()` and `replay_lag` on the primary.
</details>

<details><summary>Full solution</summary>
Use C.1–C.3.

```bash
# RUN IN: WSL2 (Bash) on the replica
PGPASSWORD=... pg_basebackup -h primary -U replicator \
  -D "$PGDATA" -Fp -Xs -P -R
pg_ctl start -D "$PGDATA"
```

```sql
-- replica
SELECT pg_is_in_recovery();
SELECT now() - pg_last_xact_replay_timestamp() AS replay_lag;
-- primary
SELECT client_addr, state, sync_state, replay_lag FROM pg_stat_replication;
```

**Expected output:** `pg_is_in_recovery()` is `t`; lag is small and returns to near zero after a burst; the primary accepts writes with the replica stopped (async). **NOT YET RUN.**

**Common wrong turns:** mismatched major versions/encoding, forgetting `-R`, opening the replica to writes, and assuming a replica is a backup.
</details>

### Exercise 3 — Explicit read splitting and read-your-writes (time-box: 60 minutes)

Add `get_read_db`, route the list endpoint to it, and add a `?fresh=true` path that uses the primary. Test with an artificially lagging replica: create, list, and prove that `fresh=true` shows the row while the stale path may not.

<details><summary>Hint 1 — direction</summary>
Two sessionmakers, two dependencies. Fall back to the primary when `replica_enabled` is false. For the stale test, update the replica from an older snapshot or add a sleep/delay proxy.
</details>

<details><summary>Hint 2 — specific approach</summary>
The cleanest test is an integration test that commits a write, then reads from a deliberately delayed connection. In the lab, simulate with a replica whose replay is paused (`pg_wal_replay_pause()`), then resume.
</details>

<details><summary>Full solution</summary>
Use D.1–D.2.

```python
# deps
async def get_read_db():
    if not settings.replica_enabled:
        async with WriteSession() as session:
            yield session
        return
    async with ReadSession() as session:
        yield session


# endpoint
@router.get("/tasks")
async def list_tasks(
    fresh: bool = False,
    db: AsyncSession = Depends(get_db if fresh else get_read_db),
):
    ...
```

```sql
-- on the replica, to simulate lag
SELECT pg_wal_replay_pause();
```

**Expected output:** the stale read may miss the new task; the fresh read returns it; when the replica is disabled, both use the primary. **NOT YET RUN.**

**Common wrong turns:** auto-routing SQL by string matching, forgetting writes/DDL on a replica, and testing only with zero lag.
</details>

### Exercise 4 — Failover drill (time-box: 60 minutes)

Promote the replica, fence the old primary, point the app at the new node, and confirm writes. Then rebuild the old node as a standby. Record detection, promotion, and errors.

<details><summary>Hint 1 — direction</summary>
Stop the old primary or revoke its endpoint before promotion in a scripted drill. Promote with `pg_ctl promote`. Reconnect the app and run the smoke test.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use a disposable environment. After promotion, `SELECT pg_is_in_recovery()` must be false on the new primary and the old node must be unreachable. Rebuild the old node with `pg_basebackup`.
</details>

<details><summary>Full solution</summary>
Use C.4 and E.4.

```bash
# RUN IN: WSL2 (Bash)
pg_ctl promote -D "$PGDATA"          # on the standby
# fence old primary: stop it or revoke the endpoint
psql "$DATABASE_URL" -c "SELECT pg_is_in_recovery();"   # f
```

Then run a smoke test, rebuild the old node, and write the timeline. **NOT YET RUN.**

**Common wrong turns:** promoting without fencing, forgetting pooled connections hold the old node, and declaring success before a write succeeds.
</details>

### Exercise 5 — Partition `audit_logs` by month (time-box: 70 minutes)

Create a partitioned copy, backfill two months, add the parent index, and verify that a month-bounded query prunes to one partition. Detach the older month and drop it.

<details><summary>Hint 1 — direction</summary>
The partition key must be in the primary key. Create partitions ahead of time and a default with monitoring. Use `DETACH ... CONCURRENTLY` for retention.
</details>

<details><summary>Hint 2 — specific approach</summary>
`CREATE TABLE ... PARTITION BY RANGE (created_at)`, then `CREATE TABLE ... PARTITION OF ... FOR VALUES ...`. Run `EXPLAIN (ANALYZE)` with a `created_at` range and look for a single partition scan. Detach, then drop the detached table.
</details>

<details><summary>Full solution</summary>
Use F.2–F.4.

```sql
CREATE TABLE audit_logs (
  id bigint GENERATED ALWAYS AS IDENTITY,
  user_id uuid NOT NULL,
  action text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (created_at, id)
) PARTITION BY RANGE (created_at);

CREATE TABLE audit_logs_2026_11 PARTITION OF audit_logs
  FOR VALUES FROM ('2026-11-01') TO ('2026-12-01');
CREATE TABLE audit_logs_2026_12 PARTITION OF audit_logs
  FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');

EXPLAIN (ANALYZE, BUFFERS)
SELECT count(*) FROM audit_logs
WHERE created_at >= '2026-12-01' AND created_at < '2027-01-01';

ALTER TABLE audit_logs DETACH PARTITION audit_logs_2026_11 CONCURRENTLY;
DROP TABLE audit_logs_2026_11;
```

**Expected output:** the plan references only `audit_logs_2026_12`; detach completes without a long lock on the parent. **NOT YET RUN.**

**Common wrong turns:** setting the primary key to `id` only (fails/duplicates across partitions), adding a partition after default data exists, and deleting old rows with a giant `DELETE`.
</details>

### Exercise 6 — A CQRS projection and a shard-key decision (time-box: 65 minutes)

Build `task_stats` from outbox events, make it idempotent, measure lag, and write `docs/shard-key.md` explaining why this project does or does not shard now.

<details><summary>Hint 1 — direction</summary>
Consume the outbox written in Chapter 10. Store a processed event id, apply the aggregate update in the same transaction, and expose the projection through a dashboard endpoint.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `ON CONFLICT ... DO UPDATE` and a processed-events table. Rebuild by truncating the projection and replaying. Measure lag as the newest event timestamp minus the newest applied timestamp.
</details>

<details><summary>Full solution</summary>
Use H.1–H.3 and G.5.

```sql
-- RUN IN: psql
CREATE TABLE task_stats (
  owner_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  total integer NOT NULL DEFAULT 0,
  todo integer NOT NULL DEFAULT 0,
  done integer NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now(),
  last_event_id uuid
);
```

Apply events idempotently in the worker, expose `/dashboard/stats` from `task_stats`, and alert when projection lag exceeds the budget. Write the shard-key document with a deferred decision and a trigger.

**Expected output:** the projection survives a replayed event without double counting; lag is measured; `shard-key.md` names a key and a trigger. **NOT YET RUN.**

**Common wrong turns:** writing the projection in the request transaction (dual write), skipping the processed-events check, and choosing `created_at` as a shard key.
</details>

### Exercise 7 — M4 ledger under a lagging replica (time-box: 50 minutes)

Demonstrate a stale balance read from a replica, then fix it by reading the primary (or version-checking). Replay a transfer after a simulated failover and prove one ledger entry.

<details><summary>Hint 1 — direction</summary>
Pause WAL replay on the replica, make a transfer, and read the balance from both nodes. Then resume replay and show convergence.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `pg_wal_replay_pause()` on the replica. The balance read must use the write session. For idempotency, the transfer carries a unique idempotency key enforced by a constraint.
</details>

<details><summary>Full solution</summary>
Use I.2–I.4.

```sql
-- replica
SELECT pg_wal_replay_pause();
-- app: transfer on primary, read balance on replica (stale), read on primary (fresh)
-- replica
SELECT pg_wal_replay_resume();
```

**Expected output:** the replica shows the old balance while paused; the primary shows the new balance; after resume they converge; a replayed transfer with the same key inserts nothing. **NOT YET RUN.**

**Common wrong turns:** “eventual consistency is fine for money”, retrying a debit without an idempotency key, and dropping financial history during partition retention.
</details>

## Active recall

Answer before opening the details.

<details><summary>1. What is the optimization ladder order?</summary>
Measure/index, fix queries/N+1, tune pool/timeouts, cache, read replica, partition, CQRS, shard. Each rung costs more operationally; do not skip to sharding.
</details>

<details><summary>2. How do you size a connection pool?</summary>
`workers × (pool + overflow) + job pools + admin reserve ≤ max_connections`, with headroom and a short pool timeout.
</details>

<details><summary>3. What does PgBouncer transaction pooling break?</summary>
Session state: prepared statements (unless configured/supported), session `SET`, session advisory locks, `LISTEN/NOTIFY`, temp tables across transactions, and server-side cursors.
</details>

<details><summary>4. How do you fix asyncpg prepared statements behind PgBouncer?</summary>
Disable the client statement cache (`statement_cache_size=0`) for pooled connections, or use a validated pooler prepared-statement mode or session pooling.
</details>

<details><summary>5. What is the difference between async and sync replication?</summary>
Async commits before the standby confirms (faster, possible recent-commit loss). Sync waits for a standby (slower, narrower RPO) and needs careful quorum/timeout design.
</details>

<details><summary>6. How do you measure replication lag?</summary>
Replica: `now() - pg_last_xact_replay_timestamp()`. Primary: `replay_lag`/`write_lag` in `pg_stat_replication`. Track it as an SLI.
</details>

<details><summary>7. What is read-your-writes and how do you implement it?</summary>
A client must see its own committed write. Route reads to the primary, use a short sticky window, an LSN token, or a row version check.
</details>

<details><summary>8. Why is a replica not a backup?</summary>
It mirrors the same data and the same mistakes (a bad delete replicates). Backups and PITR are separate, immutable copies.
</details>

<details><summary>9. What is split-brain and how do you prevent it?</summary>
Two nodes accept writes and diverge. Prevent with consensus leadership and fencing so the old primary cannot write before promotion.
</details>

<details><summary>10. When should you partition a table?</summary>
When retention, vacuum/index maintenance, or scan pruning on a large table is the pain. Partition by the access/retention key, usually time.
</details>

<details><summary>11. Why must the partition key be in a unique constraint?</summary>
Uniqueness is enforced per partition unless the partition key is included, so the same key could duplicate across months/partitions.
</details>

<details><summary>12. How do you delete old partitioned data safely?</summary>
`DETACH PARTITION CONCURRENTLY`, then archive or drop the detached table. Avoid a giant `DELETE` that bloats and locks.
</details>

<details><summary>13. When is sharding justified?</summary>
Only after indexing, queries, pooling, caching, replicas, partitioning, and CQRS fail to meet the write/storage SLO, and you accept cross-shard complexity.
</details>

<details><summary>14. What makes a good shard key?</summary>
Keeps related data together (tenant/user), distributes load evenly, avoids hotspots, and minimizes cross-shard queries.
</details>

<details><summary>15. What is CQRS and its main correctness risk?</summary>
Separate write and read models; the risk is drift. Fix with outbox-sourced, idempotent, ordered projections, lag monitoring, and a rebuild path.
</details>

<details><summary>16. Explain scaling a database to a child <span aria-hidden="true">🧸</span></summary>
Your toy box is full. First you tidy it so you can find things (indexes). Then you get a helper to hand out toys (pool). If everyone wants to look but not change anything, you make a copy for the reading corner (replica). If old toys pile up, you put them in boxes by year (partitions). Building a second toy room across town (sharding) is a lot of work, so you do it only when the first room is truly full.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Compute pool math for the lab; explain pool exhaustion and the timeout. |
| **Day 3** | Put PgBouncer in transaction mode; run the suite and fix prepared statements. |
| **Day 7** | Create a streaming replica and measure lag from both sides. |
| **Day 14** | Add read splitting and test read-your-writes with paused replay. |
| **Day 30** | Run a failover drill with fencing; write the timeline. |
| **Day 60** | Partition the audit table, detach a month, and rebuild the CQRS projection. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 16-001 | Connection pool | Reusable database connections borrowed per unit of work |
| 16-002 | Pool exhaustion | All connections in use; requests wait or fail |
| 16-003 | PgBouncer | External pooler between app and PostgreSQL |
| 16-004 | Transaction pooling | Server connection returned after each transaction |
| 16-005 | Prepared statement trap | Cached statements break under some transaction poolers |
| 16-006 | Primary | The writable database node |
| 16-007 | Replica | Read-only copy that follows the primary |
| 16-008 | WAL | Write-ahead log shipped from primary to standby |
| 16-009 | Replication lag | How far a replica is behind the primary |
| 16-010 | Synchronous commit | Commit waits for a standby confirmation |
| 16-011 | Promotion | Turning a standby into the primary |
| 16-012 | Fencing | Preventing the old primary from writing |
| 16-013 | Split-brain | Two primaries accepting writes and diverging |
| 16-014 | Read-your-writes | A client sees its own committed write |
| 16-015 | Staleness budget | Allowed replica lag for a given read |
| 16-016 | Partition pruning | Skipping partitions not needed by a query |
| 16-017 | DETACH PARTITION | Remove a partition from the table for retention |
| 16-018 | Shard key | Column that determines which shard holds a row |
| 16-019 | CQRS | Separate write and read models |
| 16-020 | Projection | Derived read table built from events |

Deck export: [`book/revision/16-database-scaling-ha.tsv`](../revision/16-database-scaling-ha.tsv).

## Quick reference

### The ladder

| Rung | Trigger | Cost |
|---|---|---|
| index/query | slow plans, N+1 | low |
| pool/timeouts | queueing, exhaustion | low |
| cache | repeated reads | medium |
| replica | read volume | medium |
| partition | retention/maintenance/scan | medium |
| CQRS | expensive read shape | medium-high |
| shard | write/storage beyond one primary | very high |

### Pool math

```text
workers × (pool_size + max_overflow) + job pools + admin reserve ≤ max_connections
```

### Replication commands

```bash
# RUN IN: WSL2 (Bash)
pg_basebackup -h primary -U replicator -D "$PGDATA" -Fp -Xs -P -R
pg_ctl promote -D "$PGDATA"
```

```sql
-- RUN IN: psql
SELECT pg_is_in_recovery();
SELECT now() - pg_last_xact_replay_timestamp() AS replay_lag;
SELECT client_addr, state, sync_state, replay_lag FROM pg_stat_replication;
SELECT pg_wal_replay_pause();
SELECT pg_wal_replay_resume();
```

### CQRS checklist

- [ ] Events come from the outbox.
- [ ] Application is idempotent and ordered per key.
- [ ] Lag is measured and bounded.
- [ ] A rebuild path exists and has been run.
- [ ] The projection is never the source of truth.

### Sharding checklist (before you commit)

- [ ] All cheaper rungs are measured and exhausted.
- [ ] Shard key keeps related data together and distributes load.
- [ ] Cross-shard query/transaction/uniqueness plan exists.
- [ ] Rebalancing and rollback are owned.
- [ ] Migrations and observability work per shard.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [PostgreSQL — High availability](https://www.postgresql.org/docs/current/high-availability.html) | Streaming replication and failover | The primary reference | 🟡 |
| [PostgreSQL — WAL](https://www.postgresql.org/docs/current/wal-intro.html) | Write-ahead logging | Why replicas work | 🟡 |
| [PostgreSQL — `pg_stat_replication`](https://www.postgresql.org/docs/current/monitoring-stats.html#MONITORING-PG-STAT-REPLICATION-VIEW) | Lag and standby state | Measuring replication | 🟡 |
| [PostgreSQL — Table partitioning](https://www.postgresql.org/docs/current/ddl-partitioning.html) | Declarative partitions | The audit lab | 🟡 |
| [PostgreSQL — `ALTER TABLE ... DETACH`](https://www.postgresql.org/docs/current/sql-altertable.html) | Detach/drop retention | Safe old-data removal | 🟡 |
| [PostgreSQL — `pg_stat_statements`](https://www.postgresql.org/docs/current/pgstatstatements.html) | Query stats | Find rung 1–2 work | 🟡 |
| [PgBouncer — Features](https://www.pgbouncer.org/features.html) | Pool modes and limits | Transaction pooling | 🟡 |
| [PgBouncer — Configuration](https://www.pgbouncer.org/config.html) | Pool sizes and auth | The ini file | 🟡 |
| [SQLAlchemy — Connection pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html) | Pool lifecycle | Sizing and timeouts | 🟡 |
| [asyncpg — PgBouncer notes](https://magicstack.github.io/asyncpg/current/faq.html) | Statement cache caveat | The prepared-statement fix | 🟡 |
| [Patroni](https://patroni.readthedocs.io/) | Automated HA | Self-managed failover | 🟡 |
| [pg_auto_failover](https://pg-auto-failover.readthedocs.io/) | Managed-style HA | An alternative controller | 🟡 |
| [Citus — Sharding](https://docs.citusdata.com/) | Distributed PostgreSQL | If sharding is truly needed | 🟡 |
| [PostgreSQL — Logical replication](https://www.postgresql.org/docs/current/logical-replication.html) | Selective replication | Upgrades and feeds | 🟡 |
| [AWS — Read replicas](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html) | Managed replicas | The concrete cloud shape | 🟢 |
| [AWS — Multi-AZ](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html) | Managed failover | What you outsource | 🟢 |
| [Microsoft — CQRS](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs) | Pattern trade-offs | When to use it | 🟡 |
| [Martin Fowler — CQRS](https://martinfowler.com/bliki/CQRS.html) | Origins and cautions | The honest caveats | 🟡 |
| [PostgreSQL — Partitioning performance](https://www.postgresql.org/docs/current/ddl-partitioning.html#DDL-PARTITIONING-DECLARATIVE) | Pruning and constraints | Design constraints | 🟡 |
| [Google SRE — Data integrity](https://sre.google/sre-book/data-integrity/) | Durability and backups | Why replicas are not backups | 🟡 |

## Next

Chapter 17 covers disaster recovery and business continuity: backups that restore, WAL archiving and PITR, RPO/RTO, restore drills, failover runbooks, and the X1 game day. Scaling without recovery is a faster way to lose more data.
