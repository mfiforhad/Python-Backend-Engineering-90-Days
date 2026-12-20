# 16 — Database Scaling & High Availability

> **You are here:** Stage 5 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → [13 Deployment & DevOps](13-deployment-devops/README.md) → [14 Observability](14-observability/README.md) → [15 Performance & Load Testing](15-performance-load-testing.md) → **16 Database Scaling & HA** → 17 Disaster Recovery
>
> **Roadmap reference:** [Part 16 — Database Scaling and High Availability](../archive/Python-Backend-Engineering-90-Days.md#part-16-database-scaling-and-high-availability)
>
> **Tier:** 🟡 Professional · **Time:** 14–18 hours · **Prerequisite chapters:** `04`, `10`, `11`, `13`, `14`, `15`

## What you will build

Chapter 15 told you where the database breaks. This chapter gives you the **ordered** ways to fix it, from cheap to extreme:

1. **The optimization ladder** — index, query, pool, cache, replica, partition, shard. You will not skip a rung because a blog post mentioned sharding.
2. **Connection pooling that survives concurrency** — SQLAlchemy pool sizing, pool exhaustion, and PgBouncer in transaction mode, including the prepared-statement trap.
3. **Streaming replication** — a primary and a read replica, asynchronous and synchronous commit, replication lag, promotion, and the split-brain risk.
4. **Read/write splitting** — explicit read sessions, a staleness budget, and read-your-writes for the request that just wrote.
5. **Failover drills** — promoting a replica, fencing the old primary, reconnecting clients, and proving the app degrades instead of lying.
6. **Table partitioning** — range partitions for `audit_logs`, partition pruning, retention by detaching, and the uniqueness/foreign-key constraints that follow the key.
7. **Sharding awareness** — shard-key selection, cross-shard queries, distributed transactions, and why most teams should not shard.
8. **CQRS** — a projection for dashboard counts, built from the outbox, with lag monitoring and a rebuild path.
9. **M4 under replicas** — why a ledger balance must not be read from a lagging replica and how to keep idempotency and invariants intact.

```text
task-api/
├── app/
│   ├── db/
│   │   ├── session.py                 # write + read engines, pool settings
│   │   └── deps.py                    # get_db, get_read_db
│   ├── api/v1/
│   │   ├── tasks.py                   # explicit read endpoints
│   │   └── dashboard.py               # NEW: CQRS projection read
│   └── services/
│       └── projections.py             # NEW: task_stats from outbox
├── deploy/
│   ├── pgbouncer/
│   │   ├── pgbouncer.ini              # NEW
│   │   └── userlist.txt               # NEW (local only)
│   └── replica/
│       └── README.md                  # NEW: basebackup + promote steps
├── migrations/versions/
│   ├── ..._partition_audit_logs.py    # NEW
│   └── ..._task_stats_projection.py   # NEW
├── docs/
│   ├── scaling.md                     # NEW: ladder decisions
│   └── shard-key.md                   # NEW: decision record
└── tests/
    └── test_read_split.py             # NEW: staleness behaviour
```

By the end you will:

- Choose the next scaling step from evidence, not fashion.
- Compute a pool size that cannot exhaust `max_connections`.
- Run PgBouncer without breaking asyncpg's prepared statements.
- Stand up a streaming replica and measure lag in both directions.
- Route a read to a replica **explicitly**, and explain when that is wrong.
- Promote a replica, fence the old primary, and reconnect without data loss.
- Partition a growing audit table and detach old months without a long lock.
- Write a shard-key decision that states what breaks if you are wrong.
- Build an eventually consistent read model and monitor its lag.

## Why it matters

A city library has one front desk and one back office.

- **Indexes and better queries** are rearranging the shelves so the clerk walks less. Do this first; it is free.
- **A connection pool** is a limited set of clerks. Too few and the line waits; too many and they trip over each other and block the door.
- **PgBouncer** is a dispatcher who lets 500 visitors share 20 clerks, as long as each visit is short and stateless.
- **A read replica** is a second reading room with a copy of the catalogue. It is great for browsing; it may be a few seconds behind, so never send someone there to check whether a just-returned book is available.
- **Failover** is the fire drill: the back office is unusable, so the assistant takes over. If nobody controls who is in charge, two people claim the desk and the records diverge.
- **Partitioning** is organizing shelves by year so old newspapers can be moved to storage without closing the room.
- **Sharding** is building a second library across town. Now a request that spans both buildings needs a courier, and a transaction across buildings is a project. Do it when the building is genuinely full, not because the lobby is busy.
- **CQRS** is a separate “what’s popular” board at the entrance, updated from the front desk. It is fast to read and slightly behind. That is fine for a display; it is not fine for an account balance.

The order is the lesson. Most “we need sharding” incidents are an unindexed query, an N+1, a pool of 5, or a dashboard scanning 40 million rows. This chapter teaches the expensive tools **and** the discipline to earn them.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Vertical scaling** | A bigger machine | more CPU/RAM/IOPS |
| **Horizontal scaling** | More machines | replicas, shards |
| **Connection pool** | Reusable database connections | `pool_size=10` |
| **Pool exhaustion** | All connections in use; waiters queue | `pool_timeout` |
| **PgBouncer** | External pooler between app and database | port 6432 |
| **Session pooling** | Server connection held for the client session | full compatibility |
| **Transaction pooling** | Server connection held per transaction | high multiplexing |
| **Statement pooling** | Connection held per statement | no multi-statement transactions |
| **Prepared statement** | Server-side parsed query plan | breaks under some poolers |
| **Primary** | The writable database | accepts `INSERT` |
| **Replica / standby** | A copy that follows the primary | read-only |
| **Streaming replication** | Continuous WAL shipping and replay | physical copy |
| **Logical replication** | Row-level changes for selected tables | selective, version-flexible |
| **WAL** | Write-ahead log | the unit of replication |
| **Replication slot** | Keeps WAL until a consumer reads it | avoids lost segments |
| **Replication lag** | How far the replica is behind | seconds or bytes |
| **Synchronous commit** | Commit waits for a standby | durability, latency |
| **Asynchronous replication** | Commit returns before standby confirms | faster, possible loss |
| **Promotion** | Turning a replica into the primary | failover step |
| **Fencing** | Preventing the old primary from accepting writes | avoid split-brain |
| **Split-brain** | Two primaries accept writes | divergent data |
| **Quorum** | Majority agreement for leadership | 2 of 3 |
| **Read-your-writes** | A client sees its own committed write | sticky to primary |
| **Staleness budget** | How old a replica read may be | 2 seconds |
| **Partition** | A physical child of a logical table | one month of audits |
| **Partition pruning** | Skipping partitions not needed by the query | `EXPLAIN` shows one |
| **Detach** | Remove a partition from the table | archive old data |
| **Shard** | An independent database holding a slice of data | tenants A–M |
| **Shard key** | The column that decides the shard | `tenant_id` |
| **Cross-shard query** | A query spanning shards | global search |
| **Two-phase commit** | Atomic commit across databases | distributed writes |
| **Consistent hashing** | Rebalancing with minimal key movement | caches, shards |
| **CQRS** | Separate write model and read model | dashboard counts |
| **Projection** | A derived read table built from events | `task_stats` |
| **Eventual consistency** | Replicas converge after a delay | lag window |
| **Outbox** | Durable events written with the transaction | Chapter 10 |
| **Failover** | Switching to a standby | planned or unplanned |
| **RPO / RTO** | Data loss / downtime tolerance | minutes |

## Before you start

Use the `task-api` project from Chapters 05–15. The database is PostgreSQL 19 via Docker Compose on host port `5433`; the app uses async SQLAlchemy with asyncpg.

Environment during authoring: Windows, Python 3.13.7, uv 0.12.7, Docker 29.8.2 installed but **not running**. No replica, PgBouncer, partitioning, or failover was executed here, so those steps are labeled **NOT YET RUN**. The pool math and code are written against SQLAlchemy 2.x and PostgreSQL 19.

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv run python --version
uv run pytest -q -m "not e2e"
```

Start the database and seed data for the partition lab:

```bash
# RUN IN: Any shell
docker compose up -d db redis
uv run alembic upgrade head
```

**NOT YET RUN** (Docker daemon unavailable). Every PostgreSQL command below assumes a running server; do not paste them into a production console without reading them first.

---

## Part A — 🟡 The optimization ladder

### A.1 Climb in order

```mermaid
flowchart TD
    A[Slow database] --> B[1. Measure and index]
    B --> C[2. Fix queries and N+1]
    C --> D[3. Tune the pool and timeouts]
    D --> E[4. Cache read-heavy work]
    E --> F[5. Add a read replica]
    F --> G[6. Partition large tables]
    G --> H[7. CQRS read models]
    H --> I[8. Shard]
```

*Caption: each rung buys capacity at a higher operational cost; do not pay for rung 8 to fix a rung 1 problem.*

| Rung | Cost | Fixes | Does not fix |
|---|---|---|---|
| Index/query | low | scans, sorts, N+1 | write volume |
| Pool/timeouts | low | queueing, connection storms | slow queries |
| Cache | medium | repeated reads | correctness, writes |
| Read replica | medium | read throughput | write throughput |
| Partition | medium | large-table maintenance/scan pruning | single-row write rate |
| CQRS | medium-high | read shape and load | write consistency |
| Shard | very high | write/storage beyond one primary | joins, transactions, operations |

Chapter 15's tools decide rung 1–2. This chapter covers 3–8.

### A.2 A written decision

```markdown
# FILE: docs/scaling.md
# Scaling decisions

## Current
- Indexes reviewed; top statements from pg_stat_statements.
- Pool: 4 API workers × (8 + 8) + 2 workers × 4 + 20 reserve = 92/100.
- Replica: not yet; read ratio ~90%, but p95 is still improved by index work.

## Next
- Add a read replica when read volume, not query shape, is the limit.
- Partition audit_logs when the table exceeds ~20 GB or retention becomes painful.
- Sharding: not on the roadmap until a single primary cannot meet write SLO after
  pooling, partitioning, and CQRS.

## Constraints
- 5-year retention for audit rows.
- Tenant isolation is a product requirement.
```

Write it down so the next person does not "helpfully" shard a problem that an index solved.

### A.3 Checkpoint

- [ ] You can name all eight rungs and their costs.
- [ ] Your current bottleneck is measured, not assumed.
- [ ] The next scaling step is written with a trigger.

---

## Part B — 🟡 Connections: the pool and PgBouncer

### B.1 Connection lifecycle

A database connection is expensive: TCP, TLS, authentication, and a PostgreSQL backend process with memory. The API should **borrow** connections for a request and return them promptly, not create one per query or hold one while calling a payment provider.

```python
# FILE: app/db/session.py (shape)
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

engine = create_async_engine(
    settings.async_database_url,
    pool_size=8,
    max_overflow=8,
    pool_timeout=5,
    pool_pre_ping=True,
    pool_recycle=1800,
)
Session = async_sessionmaker(engine, expire_on_commit=False)
```

- **`pool_size`**: persistent connections per process.
- **`max_overflow`**: temporary extras above the pool.
- **`pool_timeout`**: how long a request waits before failing; a short timeout turns a hang into a fast `503`.
- **`pool_pre_ping`**: checks liveness on checkout (costs a round trip; use with unreliable networks or failover).
- **`pool_recycle`**: recycles connections after a platform/proxy idle timeout.

A session is a **unit of work**, not a global. Create it per request, close it in a dependency, and never share it across `await` boundaries between concurrent requests.

### B.2 Pool math

```text
API workers × (pool_size + max_overflow)
+ job workers × pool_size
+ admin/backup/migration reserve
≤ max_connections
```

Example for `max_connections=100`:

```text
4 × (8 + 8) = 64
2 × 4       = 8
reserve      20
total        92
```

If you set `max_overflow=100`, the limit is not solved; it is moved into PostgreSQL's error. Exhaustion looks like:

```text
sqlalchemy.exc.TimeoutError: QueuePool limit of size 8 overflow 8 reached
FATAL: sorry, too many clients already
```

Both are symptoms. Check for a leaked session, a slow query holding a connection, or genuinely too much concurrency.

### B.3 PgBouncer

PgBouncer sits between many app connections and few PostgreSQL connections. In **transaction mode**, a server connection is returned after each transaction, so a thousand idle clients can share twenty server connections.

```ini
; FILE: deploy/pgbouncer/pgbouncer.ini
[databases]
app = host=db port=5432 dbname=app

[pgbouncer]
listen_addr = 0.0.0.0
listen_port = 6432
auth_type = scram-sha-256
auth_file = /etc/pgbouncer/userlist.txt
pool_mode = transaction
max_client_conn = 1000
default_pool_size = 20
min_pool_size = 5
reserve_pool_size = 5
server_idle_timeout = 60
```

```text
; FILE: deploy/pgbouncer/userlist.txt (local only; never commit real passwords)
"app" "SCRAM-SHA-256$4096:...$..."
```

The app points at PgBouncer:

```text
DATABASE_URL=postgresql+asyncpg://app:...@pgbouncer:6432/app
```

```yaml
# FILE: compose.prod.yaml (addition)
  pgbouncer:
    image: edoburu/pgbouncer:latest
    environment:
      DB_HOST: db
      DB_USER: app
      DB_PASSWORD: ${POSTGRES_PASSWORD}
      POOL_MODE: transaction
      MAX_CLIENT_CONN: "1000"
      DEFAULT_POOL_SIZE: "20"
    depends_on:
      db:
        condition: service_healthy
    expose: ["6432"]
```

**NOT YET RUN** (no Docker daemon). The image tag is an example; pin a version and read its environment-variable contract.

### B.4 The prepared-statement trap

Transaction pooling breaks session state. The classic failure with asyncpg is prepared statements: asyncpg caches statements on a connection, but the client is no longer pinned to one server connection between transactions.

Symptom:

```text
asyncpg.exceptions.InvalidSQLStatementNameError: prepared statement "__asyncpg_stmt_1__" does not exist
```

Fixes, in order of preference:

1. Disable the client-side statement cache for pooled connections:

```python
engine = create_async_engine(
    settings.async_db_url,
    connect_args={"statement_cache_size": 0},
)
```

2. Use a PgBouncer version and configuration that supports protocol-level prepared statements, if your exact combination is validated.
3. Use **session pooling** for the specific service that needs session state (lower multiplexing).
4. Avoid transaction pooling for features that rely on session state.

Also incompatible or risky in transaction mode: `SET` that must persist, session-level advisory locks (`pg_advisory_lock` instead of `pg_advisory_xact_lock`), `LISTEN`/`NOTIFY` across transactions, temporary tables used later, and server-side cursors held across transactions.

### B.5 Where PgBouncer helps, and where it does not

- **Helps**: many short-lived app connections, serverless bursts, multi-worker apps, database `max_connections` pressure.
- **Does not help**: a single slow query holding a connection for 30 seconds; pool exhaustion from a leak; too few actual database resources.
- **Placement**: in front of the primary for writes, and in front of replicas separately; do not mix read and write connections behind one pool without a reason.

### B.6 Checkpoint

- [ ] Pool size is computed and fits under `max_connections`.
- [ ] The app handles pool timeout as a fast failure.
- [ ] PgBouncer mode is chosen deliberately.
- [ ] Prepared statements are configured for the pooler, and it is tested.

---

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
CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD '...';
```

```text
# pg_hba.conf
host replication replicator 0.0.0.0/0 scram-sha-256
```

Take a base backup to the replica's data directory:

```bash
# RUN IN: WSL2 (Bash) on the replica host/container
PGPASSWORD=... pg_basebackup \
  -h primary -U replicator \
  -D "$PGDATA" -Fp -Xs -P -R
```

`-R` writes `standby.signal` and a `primary_conninfo`, so PostgreSQL starts as a standby. Start the replica and verify:

```sql
-- RUN IN: psql (replica)
SELECT pg_is_in_recovery();                 -- t
SELECT now() - pg_last_xact_replay_timestamp() AS replay_lag;
```

On the primary:

```sql
-- RUN IN: psql (primary)
SELECT client_addr, state, sync_state, write_lag, flush_lag, replay_lag
FROM pg_stat_replication;
```

**NOT YET RUN** (no containers). Container replicas need the same major version, matching locale/encoding, and a data volume the replica can write.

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

`ANY 1` means one of the two standbys must confirm. A single synchronous standby that dies can stall commits; quorum and timeout design matter. Synchronous replication trades write latency for RPO.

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

Planned promotion:

```bash
# RUN IN: WSL2 (Bash) on the replica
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

## Part D — 🟡 Read/write splitting in the app

### D.1 Two engines, explicit dependencies

Do not auto-route every `SELECT` by inspecting SQL. Route **explicitly** at the endpoint level:

```python
# FILE: app/db/session.py (addition)
write_engine = create_async_engine(settings.async_database_url, ...)
read_engine = create_async_engine(settings.async_replica_url, ...)

WriteSession = async_sessionmaker(write_engine, expire_on_commit=False)
ReadSession = async_sessionmaker(read_engine, expire_on_commit=False)
```

```python
# FILE: app/api/deps.py (shape)
async def get_db() -> AsyncIterator[AsyncSession]:
    async with WriteSession() as session:
        yield session


async def get_read_db() -> AsyncIterator[AsyncSession]:
    if not settings.replica_enabled:
        async with WriteSession() as session:
            yield session
        return
    async with ReadSession() as session:
        yield session
```

Then a read endpoint declares its intent:

```python
@router.get("/tasks")
async def list_tasks(db: Annotated[AsyncSession, Depends(get_read_db)]):
    ...
```

If no replica is configured, the read dependency falls back to the primary. That makes the feature deployable before the replica exists and removable if it causes trouble.

### D.2 Read-your-writes

```python
# FILE: app/api/v1/tasks.py (shape)
@router.post("/tasks", status_code=201)
async def create_task(
    payload: TaskCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    response: Response,
) -> TaskRead:
    task = await create_task(db, payload)
    response.headers["X-DB-Write"] = "primary"
    return task
```

Strategies, from simple to precise:

1. **Sticky reads after a write** for a short window (for example 2 seconds) using a cookie or server-side session. Simple; can exceed the staleness budget under lag.
2. **Route the specific follow-up read to the primary** (the client requests “fresh”). Predictable; the client must cooperate.
3. **LSN token**: return the write's WAL position, and have the replica wait until `pg_last_wal_replay_lsn() >= token` (with a timeout). Precise; more moving parts.
4. **Version column on the row**: a replica that lacks the requested version returns not-found/retry, or the read goes to the primary.

For this course, implement (1) plus an explicit `?fresh=true` escape hatch, and document the budget. The point is that the behavior is **chosen and tested**, not accidental.

### D.3 Replica rules

- **No writes, no migrations, no DDL** on a replica.
- **No `SELECT FOR UPDATE`** or `SERIALIZABLE` writes; a replica is read-only.
- **A replica can lag or be temporarily unavailable**: fall back to the primary or fail closed by policy.
- **A replica can be promoted**: connection strings and roles change; clients must retry.
- **Sequences may be ahead** after failover; do not assume a gap-free audit ID means a lost row.

### D.4 Checkpoint

- [ ] Reads and writes use explicit dependencies.
- [ ] The app falls back cleanly when no replica exists.
- [ ] Read-your-writes has a stated strategy and a test.
- [ ] Replica staleness is bounded by product decision.

---

## Part E — 🟡 High availability and failover

### E.1 The pieces of HA

- **Redundancy**: more than one database node or a managed multi-AZ service.
- **Detection**: health checks that distinguish “slow” from “dead”.
- **Leadership**: consensus so only one primary accepts writes.
- **Fencing**: guarantee the old primary is out before the new one is in.
- **Reconnection**: clients find the new primary (DNS/VIP/proxy) and retry.
- **Recovery**: rebuild the failed node and rejoin it as a standby.
- **Testing**: a failover drill, not a diagram.

### E.2 Managed vs self-managed

| Option | What you get | What you still own |
|---|---|---|
| Managed PostgreSQL (RDS/Cloud SQL/Render) | automated failover, backups, PITR | schema, queries, connection pooling, data correctness |
| Patroni / `pg_auto_failover` | automated cluster failover | consensus config, fencing, upgrades, monitoring |
| Manual primary/standby | full control | everything, including split-brain risk |

For most teams, a managed service is the correct default. Self-managed HA is a specialization; do not invent it during an incident.

### E.3 Health checks for databases

- **Process**: `pg_isready`.
- **Role**: `SELECT pg_is_in_recovery()`.
- **Lag**: `pg_last_wal_replay_lag()` on the standby; `replay_lag` on the primary.
- **Writability**: a write probe only on the primary, with a disposable table.
- **Read-only**: `SHOW transaction_read_only`.

Do not make a **liveness** check depend on replication lag; a lagging replica should be removed from read rotation, not killed. Route by role and lag.

### E.4 Failover drill

```bash
# RUN IN: WSL2 (Bash) on the standby
pg_ctl promote -D "$PGDATA"

# RUN IN: Any shell, against the new primary
psql "$DATABASE_URL" -c "SELECT pg_is_in_recovery();"   # f
```

Then:

1. Fence the old primary (stop it or revoke its endpoint).
2. Point the app/proxy at the new primary.
3. Confirm writes succeed.
4. Rebuild the old node as a standby.
5. Record the drill: detection time, promotion time, data loss (RPO), and errors.

**NOT YET RUN** here. A failover you have not practiced is a hypothesis, and hypotheses fail at the worst time.

### E.5 Checkpoint

- [ ] HA roles (detection/leadership/fencing/reconnect/recovery) are named.
- [ ] You know whether a managed service handles failover.
- [ ] Lag removes a replica from read rotation without killing it.
- [ ] A failover drill has been run and timed.

---

## Part F — 🟡 Partitioning large tables

### F.1 When to partition

Partition when a table is large enough that one or more of these hurts:

- **Retention**: deleting old rows is a huge `DELETE` with bloat.
- **Maintenance**: vacuum/index rebuild takes too long.
- **Scan pruning**: most queries touch a small time range, but the table is huge.
- **Hot/cold separation**: old data can live on cheaper storage.

Partitioning does **not** make a single-row lookup faster by itself, and it adds planning/constraint complexity. Do not partition a 2 GB table with 90 days of data.

### F.2 Declarative range partitioning

```sql
-- RUN IN: psql
CREATE TABLE audit_logs (
  id          bigint GENERATED ALWAYS AS IDENTITY,
  user_id     uuid NOT NULL,
  action      text NOT NULL,
  entity      text NOT NULL,
  entity_id   text,
  created_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (created_at, id)
) PARTITION BY RANGE (created_at);

CREATE TABLE audit_logs_2026_11 PARTITION OF audit_logs
  FOR VALUES FROM ('2026-11-01') TO ('2026-12-01');
CREATE TABLE audit_logs_2026_12 PARTITION OF audit_logs
  FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
CREATE TABLE audit_logs_default PARTITION OF audit_logs DEFAULT;
```

Notes:

- **The partition key must be in the primary key** (`created_at, id`): a unique constraint on a partitioned table must include the partition key, so the same `id` could exist in two months otherwise. This is a design consequence, not a bug.
- **Indexes on the parent** are created on each partition (and future ones). `CREATE INDEX ON audit_logs (user_id)` is a partitioned index.
- **A `DEFAULT` partition** catches out-of-range rows, but adding a new partition that overlaps default data can require a scan/lock. Monitor the default and pre-create partitions.
- **Foreign keys** referencing a partitioned table and `ON CONFLICT` have version-specific limits; verify on your PostgreSQL version and keep the partition key in uniqueness.
- **Autovacuum** runs per partition; analyze each.

### F.3 Pruning

```sql
-- RUN IN: psql
EXPLAIN (ANALYZE, BUFFERS)
SELECT count(*) FROM audit_logs
WHERE created_at >= '2026-12-01' AND created_at < '2027-01-01';
```

A good plan scans one partition (`audit_logs_2026_12`), not all of them. Pruning needs a comparison against the partition key with a value the planner can see. A query with no bound on `created_at` scans everything; a prepared statement with a generic plan can prune less effectively — check the actual plan.

### F.4 Retention without a giant DELETE

```sql
-- RUN IN: psql
ALTER TABLE audit_logs DETACH PARTITION audit_logs_2025_12 CONCURRENTLY;
```

`DETACH ... CONCURRENTLY` avoids a long `ACCESS EXCLUSIVE` lock on the parent for the common case (it has restrictions; verify your version). Then archive or drop the detached table on your schedule. Retention becomes metadata, not a row-by-row delete.

### F.5 Hash and list partitioning

- **List**: partition by a discrete value (region, tenant group).
- **Hash**: distribute rows evenly across N partitions by `tenant_id` or `id` (`MODULUS 4, REMAINDER 0`). Useful for even distribution, but you lose range pruning and range drops.
- **Range**: dates and monotonic keys; best for retention.

Choose by the **query and retention pattern**, not by aesthetics.

### F.6 The lab: partition audit logs

```sql
-- RUN IN: psql
CREATE TABLE audit_logs_partitioned (LIKE audit_logs INCLUDING ALL)
  PARTITION BY RANGE (created_at);
```

Then move data in month batches, create indexes, and verify a retention query prunes. **NOT YET RUN** here. In a real migration, do this with an expand/contract plan (Chapter 13): new partitioned table, dual-write/backfill, cut reads over, then remove the old table.

### F.7 Checkpoint

- [ ] Partitioning is justified by retention/maintenance/pruning.
- [ ] The partition key is in the uniqueness design.
- [ ] `EXPLAIN` shows pruning.
- [ ] Retention uses detach/drop, not huge deletes.
- [ ] A default partition is monitored.

---

## Part G — 🟡 Sharding: the last resort

### G.1 When sharding is justified

Shard only when a **single primary** cannot meet the write/storage SLO after:

1. indexing and query fixes,
2. pool and timeout tuning,
3. caching,
4. read replicas,
5. partitioning,
6. CQRS/offloading analytics.

Sharding multiplies operational complexity: schema migrations across shards, cross-shard queries, distributed transactions, rebalancing, backups, and per-shard observability.

### G.2 Choosing a shard key

Good candidates keep **related data together** and distribute load evenly:

- **`tenant_id`** for multi-tenant SaaS: all of a tenant's rows live on one shard, so tenant-scoped queries stay single-shard.
- **`user_id`** for user-centric data, if cross-user queries are rare.
- **Time** keys create a hot shard for current writes; use only with care.

Bad keys create hotspots or force cross-shard joins: random UUIDs are fine for distribution but bad for locality; low-cardinality enums are terrible.

### G.3 What breaks

- **Joins across shards** need application-side joins or duplicated reference data.
- **Unique constraints** are now local unless you use a global ID service or a coordination table.
- **Transactions** across shards need two-phase commit or a saga with compensating actions (Chapter 19).
- **Migrations** run N times; a partial failure leaves a mixed schema.
- **Analytics** must aggregate from every shard or a warehouse.
- **Rebalancing** moves data while serving traffic.

### G.4 Consistent hashing and rebalancing

Consistent hashing maps keys to a ring so adding a shard moves only a fraction of keys, not `(N−1)/N`. Virtual nodes smooth distribution. Even so, moving a shard's data live requires dual-write or a copy-and-cutover plan, and a rollback story.

### G.5 A shard-key decision record

```markdown
# FILE: docs/shard-key.md
# Shard key decision (deferred)

## Candidate: tenant_id
- Pros: tenant-scoped queries and writes stay single-shard; tenant isolation.
- Cons: a very large tenant becomes a hotspot; cross-tenant admin queries fan out.
- Mitigation: cap tenant size or isolate large tenants on dedicated shards.

## Not chosen: created_at
- Every current write hits one shard; a hot partition under load.

## Trigger to revisit
Single-primary write SLO missed after pooling, partitioning, and CQRS for two
consecutive quarters. Until then, do not shard.
```

### G.6 Checkpoint

- [ ] Sharding is deferred with a written trigger.
- [ ] A shard key is chosen by access pattern and hotspot risk.
- [ ] Cross-shard joins/transactions/uniqueness are acknowledged.
- [ ] Rebalancing and rollback are someone's job.

---

## Part H — 🟡 CQRS read models

### H.1 Separate the read shape from the write shape

The write model is normalized and enforces invariants. Dashboards often need a cheap aggregate:

```sql
-- RUN IN: psql
CREATE TABLE task_stats (
  owner_id   uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  total      integer NOT NULL DEFAULT 0,
  todo       integer NOT NULL DEFAULT 0,
  done       integer NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now(),
  last_event_id uuid
);
```

A projection updates `task_stats` from the outbox events created in Chapter 10, inside the worker:

```python
# FILE: app/services/projections.py (shape)
async def apply_task_event(db: AsyncSession, event) -> None:
    if await already_applied(db, event.id):
        return
    await db.execute(
        text(
            "INSERT INTO task_stats (owner_id, total, todo, done, updated_at, last_event_id) "
            "VALUES (:owner, 1, :todo, :done, now(), :event) "
            "ON CONFLICT (owner_id) DO UPDATE SET "
            "  total = task_stats.total + 1, "
            "  todo = task_stats.todo + EXCLUDED.todo, "
            "  done = task_stats.done + EXCLUDED.done, "
            "  updated_at = now(), "
            "  last_event_id = EXCLUDED.last_event_id"
        ),
        {
            "owner": event.payload["owner_id"],
            "todo": 1 if event.payload["status"] == "todo" else 0,
            "done": 1 if event.payload["status"] == "done" else 0,
            "event": event.id,
        },
    )
    await mark_applied(db, event.id)
```

### H.2 Correctness rules

- **Idempotent application**: retries happen; `last_event_id` plus a processed-events table prevents double counting.
- **Ordered per key**: process events for one aggregate in order, or include a version and ignore stale updates.
- **Outbox, not dual writes**: writing the row and the projection in separate transactions creates drift. Publish from the outbox (Chapter 10).
- **Lag is a product decision**: a dashboard 5 seconds stale is fine; a balance is not.
- **Rebuildable**: you must be able to drop the projection and replay from the source. If you cannot replay, it is not a projection; it is a second source of truth.

### H.3 When not to use CQRS

- One read shape, no aggregate cost: a plain query or materialized view is enough.
- Strong consistency is required and the read model cannot be version-checked.
- The team cannot operate two models and their reconciliation.

A materialized view refreshed on a schedule is a simpler read model for some dashboards; PostgreSQL full-text search (Chapter 11) and CQRS are both derived views with the same warning: **the primary remains the record.**

### H.4 Checkpoint

- [ ] The projection is built from outbox events, not dual writes.
- [ ] Application is idempotent and ordered per key.
- [ ] Lag is measured and bounded by product need.
- [ ] A rebuild path exists and has been run.

---

## Part I — M4 under replicas and partitions

Chapter 04's M4 wallet/ledger invariants assumed one primary. Scaling changes the failure modes.

### I.1 Ledger invariants

1. Every entry is append-only; corrections are new entries.
2. A debit and credit for one transfer sum to zero.
3. An idempotency key prevents a duplicate transfer.
4. The balance is derived from entries or a snapshot, never edited in place.
5. Money is `NUMERIC`, time is UTC `TIMESTAMPTZ`.

### I.2 What replicas add

- **A replica can return a stale balance.** A user who just transferred may see the old balance. For money decisions, read the primary or a version token; do not “round” the lag away.
- **A promotion can move the primary.** A connection pool full of old connections must reconnect and must not retry a debit blindly (the request may have committed). Idempotency keys make retries safe.
- **A read replica is not an audit log.** Do not use it as the record for a dispute; the primary/PITR is the record.

### I.3 What partitions add

- **The partition key must be in uniqueness.** For ledger entries partitioned by month, a global idempotency key needs its own table or a key that includes the partition (for example `(account_id, idempotency_key)` within a partition, plus a global dedupe table).
- **Cross-partition balances** need an aggregate table or a query over the needed months.
- **Retention** must never delete financial history casually; partition for maintenance, archive per policy, and keep the audit trail.

### I.4 Lab

- [ ] Read a balance from the primary and from a lagging replica; demonstrate the difference.
- [ ] Replay a transfer with the same idempotency key after a simulated failover; prove one entry.
- [ ] Partition ledger entries by month and prove a same-month transfer stays atomic.
- [ ] Write the decision: which ledger reads may use a replica (none for balances; yes for an admin trend with a lag label).

### I.5 Checkpoint

- [ ] Money reads do not come from a lagging replica.
- [ ] Idempotency survives failover and retries.
- [ ] Partitioning preserves global uniqueness and invariants.
- [ ] Retention never destroys financial history by accident.

---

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

Deck export: [`book/revision/16-database-scaling-ha.tsv`](revision/16-database-scaling-ha.tsv).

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
