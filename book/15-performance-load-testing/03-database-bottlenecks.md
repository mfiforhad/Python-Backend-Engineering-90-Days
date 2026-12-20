# 15.3 — Database Bottlenecks

Diagnose query plans, N+1 behavior, connection pools, and cache correctness.

## Part C — 🟡 The database bottleneck

### C.1 Start with the query, not the ORM

Enable the extension and find the expensive statements. `pg_stat_statements` needs `shared_preload_libraries` to be configured **before** the server starts; check your image/parameters first.

```sql
-- RUN IN: psql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

SELECT
  calls,
  round(total_exec_time::numeric, 1) AS total_ms,
  round(mean_exec_time::numeric, 2) AS mean_ms,
  rows,
  left(query, 80) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

**NOT YET RUN** (no database daemon here). `total_exec_time` is the modern column (PostgreSQL 13+); older guides say `total_time`. Read **total** time to find what dominates, and **mean** time to find what is individually slow. A query called 2 million times at 1 ms can matter more than one 800 ms report.

### C.2 `EXPLAIN (ANALYZE, BUFFERS)`

```sql
-- RUN IN: psql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, status
FROM tasks
WHERE owner_id = '...' AND status = 'todo'
ORDER BY created_at DESC
LIMIT 50;
```

Look for:

- **Seq Scan** on a large table where a filter should be selective.
- **Rows** estimates wildly different from **actual rows** (stale statistics).
- **Nested Loop** with a high loop count (a hidden N+1).
- **Buffers: shared read** high (cache misses), **hit** high but still slow (CPU/row volume).
- **Sort** spilling to disk (`Sort Method: external merge`).

The composite index `(owner_id, status, created_at)` can serve the filter and the order; a single-column index on `owner_id` may still sort. Prove it with the plan, not by adding every possible index.

### C.3 N+1 in the ORM

```python
# BAD: one query for tasks, then one per task for the owner
tasks = (await db.scalars(select(Task))).all()
for task in tasks:
    print(task.owner.email)
```

```python
# GOOD: eager-load the relationship
tasks = (
    await db.scalars(select(Task).options(selectinload(Task.owner)))
).all()
```

Chapter 05 measured the eager-loading change (6 → 2 queries). The symptom in production is familiar: p50 looks fine, p95 climbs with row count, and the database shows thousands of identical small queries.

### C.4 Connection pools

```python
# FILE: app/db/session.py (shape)
engine = create_async_engine(
    settings.async_database_url,
    pool_size=10,
    max_overflow=20,
    pool_timeout=5,
    pool_pre_ping=True,
)
```

Pool math:

```text
api_workers × (pool_size + max_overflow) + worker_processes × pool + admin_headroom
≤ postgres max_connections
```

If four API workers each open 30 connections, that is 120 before the job worker connects. PostgreSQL's default `max_connections` is 100; you will exhaust it and see `remaining connection slots are reserved` or `FATAL: sorry, too many clients already`. The pool is not a performance dial you turn up until latency improves; it is a contract with the database.

Warnings:

- **`pool_pre_ping`** costs a round trip if it pings every checkout; use it for unreliable networks, not blindly at high volume.
- **Pool wait** is a symptom: export `checkedout`/wait time and alert on it.
- **Async pools are per process.** `uvicorn --workers 4` means four pools.
- **PgBouncer** (Chapter 16) lets many app connections share few database connections; it changes the math.

### C.5 Caching is a performance feature with a correctness price

Chapter 10's cache-aside reduces repeated work, but:

- **Measure the hit ratio**; a cache that misses does extra work.
- **Warm vs cold** changes results; declare the state in the report.
- **Invalidation bugs** trade performance for wrong answers.
- **Stampedes** at expiry can create a worse spike than no cache.

### C.6 Checkpoint

- [ ] You found the top statements by total time.
- [ ] You read a plan with actual rows and buffers.
- [ ] You can spot an N+1 from query counts.
- [ ] Pool size is computed from worker count and `max_connections`.
- [ ] Cache state is part of the test method.

---
