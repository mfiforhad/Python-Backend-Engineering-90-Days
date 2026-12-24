# 16 — Database Scaling & High Availability

> **Prerequisite path:** [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [11 Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) → [13 Deployment & DevOps](../13-deployment-devops/README.md) → [14 Observability](../14-observability/README.md) → [15 Performance & Load Testing](../15-performance-load-testing/README.md) → **16 Database Scaling & HA**
>
> **Roadmap reference:** [Part 16 — Database Scaling and High Availability](../../archive/Python-Backend-Engineering-90-Days.md#part-16-database-scaling-and-high-availability)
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

> **Execution status (2026-12-21):** PostgreSQL 19.0 streaming replication, synchronous-commit behavior, fencing/promotion to timeline 2, and old-primary rejoin were executed. In that drill the rejoin command reported `pg_rewind: no rewind required`, so divergent-history reconciliation was not exercised there; a separate controlled divergent-history drill (17-T7) verified it (`docs/evidence/chapter-17/rewind-divergence/report.md`). PgBouncer, partitioning, and sharding/CQRS exercises were not run. Evidence and corrections: `docs/evidence/chapter-16/replication-report.md` and `docs/evidence/chapter-17/disaster-recovery-report.md`.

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

**EXECUTED (2026-12-21)** for streaming replication, synchronous commit, fencing, and promotion (PostgreSQL 19.0). Old-primary rejoin after fencing was verified in the first drill (`no rewind required`); the separate controlled divergent-history drill 17-T7 verified `pg_rewind` reconciliation. PgBouncer, partitioning, and sharding/CQRS exercises were not run. Every PostgreSQL command below assumes a running server; do not paste them into a production console without reading them first.

---


## Learning path

This is a Professional chapter. Its prerequisites are Chapters 04, 10, 11, 13, 14, and 15. Complete Chapter 15 and the named production foundations first; revisit the Chapter 04 PostgreSQL foundations and M4 ledger project where indicated. Read the lessons in order: the optimization ladder deliberately puts simpler remedies before high-complexity scaling patterns.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [Optimization ladder](01-optimization-ladder.md) | Use an ordered decision process before adding replicas, partitions, sharding, or CQRS. |
| 2 | [Connection pooling and PgBouncer](02-connection-pooling-and-pgbouncer.md) | Size application pools, reason about total connections, and understand transaction pooling and prepared statements. |
| 3 | [PostgreSQL replication](03-postgresql-replication.md) | Understand physical and logical replication, synchronous versus asynchronous commits, lag, and promotion. |
| 4 | [Read/write splitting](04-read-write-splitting.md) | Route reads and writes deliberately while preserving read-your-writes and staleness guarantees. |
| 5 | [High availability and failover](05-high-availability-and-failover.md) | Design database HA boundaries and practice promotion, fencing, reconnection, and failover verification. |
| 6 | [Table partitioning](06-table-partitioning.md) | Use declarative partitioning, pruning, retention, and partition-aware constraints. |
| 7 | [Sharding](07-sharding.md) | Evaluate shard-key selection, cross-shard costs, rebalancing, and why sharding is a last resort. |
| 8 | [CQRS read models](08-cqrs-read-models.md) | Build projections with explicit consistency and idempotency rules, and understand when CQRS is unnecessary. |
| 9 | [M4 ledger under replicas and partitions](09-ledger-under-replicas-and-partitions.md) | Revisit wallet/ledger invariants under replication lag and partitioned data. |
| 10 | [Practice and reference](10-practice-and-reference.md) | Consolidate scaling decisions, troubleshooting, exercises, recall, flashcards, and resources. |

## Chapter outcome

You will make evidence-based decisions about pools, replicas, failover, partitioning, sharding, and read models while preserving data correctness.

## Next

Continue to [Chapter 17 — Disaster Recovery](../17-disaster-recovery/README.md) when that chapter is migrated.

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
