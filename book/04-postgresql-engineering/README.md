# 04 — PostgreSQL Engineering: Speed, Correctness, and Operations

> **You are here:** Stage 2 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL and Database Design](../03-sql-and-database-design/README.md) → **04 PostgreSQL Engineering** → [05 Python, SQLAlchemy, Alembic](../05-python-sqlalchemy-alembic/README.md)

In chapter 03 you designed the schema. In this chapter you will make that schema **fast under load**, **correct under concurrency**, and **safe to operate**.

This is the chapter where PostgreSQL stops being a place you store rows and becomes a system you can reason about.

This chapter is split into five topic files. They share one lab database and are meant to be read in order; later files assume the lab state from earlier ones.

## What you will build

You will build a lab on top of the `taskapi` database from chapter 03:

- Add lab-only columns and tables.
- Load about 100,000 task rows.
- Measure a slow query with `EXPLAIN`.
- Add several index types (B-tree, partial, composite, covering, expression, GIN, BRIN) and full-text search, then watch the plan change.
- Reproduce a lost update, write skew, a serialization failure, and a deadlock.
- Fix each concurrency problem.
- Create a read-only role and a row-level security policy.
- Write functions and procedures, run the operational queries you will use when something is slow, and reclaim bloat with `REPACK (CONCURRENTLY)`.
- Back up and restore the database.

You will keep the `taskapi` lab database. Chapter 05 connects SQLAlchemy to the separate `app` database.

## Why this matters

A backend has two kinds of failure:

1. **It is slow.** A query that took 2 ms at 1,000 rows takes 8 seconds at 10 million rows because the plan changed.
2. **It is wrong.** Two requests update the same row at the same time, and one update disappears.

Both failures are invisible in a small demo. Both are normal in production. This chapter teaches you to see them before your users do.

The good news: PostgreSQL gives you excellent tools. You do not need to guess.

- `EXPLAIN` shows the plan.
- `pg_stat_activity` shows what is running.
- `pg_stat_statements` shows what is expensive.
- Isolation levels and locks let you choose the trade-off.
- `VACUUM`, `ANALYZE`, and indexes keep performance stable.
- Roles and row-level security limit the damage of a bug.

## New terms

| Term | Meaning |
|---|---|
| **MVCC** | Multi-version concurrency control. PostgreSQL keeps old row versions until no transaction needs them. |
| **WAL** | Write-ahead log. Changes are written to WAL before data files, enabling crash recovery and replication. |
| **`EXPLAIN (ANALYZE, BUFFERS)`** | The command that shows the planner's chosen plan plus actual timing and I/O. |
| **Partial index** | An index that only covers rows matching a `WHERE` predicate. |
| **Covering index** | An index with `INCLUDE` columns so the query can be answered without visiting the heap. |
| **Serialization failure** | PostgreSQL aborts a `SERIALIZABLE`/`REPEATABLE READ` transaction because the result could not be serial. |
| **Deadlock** | Two transactions each wait for a lock the other holds. PostgreSQL aborts one. |
| **`SKIP LOCKED`** | Skip rows already locked by another transaction; the standard job queue pattern. |
| **Row-level security (RLS)** | PostgreSQL filters rows by policy per role; a defense-in-depth layer for multi-tenant data. |
| **`VACUUM`** | Reclaims dead tuples and updates the visibility map; does not shrink the table file. |
| **Transaction ID wraparound** | If old transaction IDs are not frozen, PostgreSQL stops accepting writes. |
| **PITR** | Point-in-time recovery: restore a base backup and replay WAL to a target moment. |
| **RPO / RTO** | Recovery point objective (data loss tolerance) and recovery time objective (downtime tolerance). |
| **Least privilege** | Give each role only the permissions it needs; the application should not be a superuser. |

## The five topic files

| File | What it covers | Read when |
|---|---|---|
| [00-mental-model-and-lab.md](00-mental-model-and-lab.md) | ACID, MVCC, WAL, the planner, autovacuum, and the lab setup | Start here |
| [01-data-types-and-advanced-sql.md](01-data-types-and-advanced-sql.md) | Data types; CTEs, windows, `LATERAL`, `FILTER`, `GROUPING SETS`; views, materialized views, triggers, functions and procedures, upsert, exclusion constraints | After the lab exists |
| [02-indexes-and-query-plans.md](02-indexes-and-query-plans.md) | B-tree, partial, composite, covering, expression, GIN, BRIN, full-text search; reading `EXPLAIN (ANALYZE, BUFFERS)` | After you can write the queries |
| [03-transactions-and-concurrency.md](03-transactions-and-concurrency.md) | Transactions, savepoints, isolation, lost updates, write skew, row locks, `SKIP LOCKED`, advisory locks, deadlocks, double-booking, ledger invariants | After you understand indexes |
| [04-operations-and-security.md](04-operations-and-security.md) | Vacuum, bloat, `REPACK (CONCURRENTLY)`, wraparound, backups, restores, PITR, pooling, roles, least privilege, RLS, SQL injection | Before you operate the database |

A text map of the same order:

```mermaid
flowchart LR
    A[00 Mental model and lab] --> B[01 Data types and advanced SQL]
    B --> C[02 Indexes and query plans]
    C --> D[03 Transactions and concurrency]
    D --> E[04 Operations and security]
```

The diagram shows the reading order; each file assumes the lab from `00` exists.

## Before you start

You need:

- Chapter 03 completed.
- The `taskapi` database with the six tables from chapter 03.
- Docker Desktop running, or a local PostgreSQL 19 installation.
- About 2 GB of free disk space. The lab uses roughly 50–100 MB, but indexes and backups need room.
- Two terminal windows for the concurrency labs.
- A text editor for `sql/04-lab.sql`.

## Version baseline and compatibility

- **Primary baseline:** PostgreSQL 19, using the `postgres:19` Docker image.
- **Compatibility floor:** PostgreSQL 16, with two exceptions. `uuidv7()` requires PostgreSQL 18+ (on 16 use `gen_random_uuid()`), and `REPACK (CONCURRENTLY)` in the operations chapter is PostgreSQL 19 only (on earlier versions use the `pg_repack` extension or `VACUUM FULL`).
- **Native fallback:** install PostgreSQL 19 if a reliable Windows `winget` package exists; otherwise use PostgreSQL 17 and label it as a fallback, not as equivalent to the baseline.
- **Upgrading an existing lab:** PostgreSQL data directories are version-specific. If you previously ran the 16 image, run `docker compose down -v` before starting 19. That deletes the lab database; re-run the chapter 03 seed and `sql/04-lab.sql`.

Start the database.

**RUN IN: Any shell**

```bash
docker compose up -d db
```

Verify it is running.

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi -c "SELECT count(*) AS tasks FROM tasks;"
```

Expected output:

```text
 tasks
-------
     5
(1 row)
```

Your count may be different if you added rows in chapter 03 exercises. That is fine.

If you use a local PostgreSQL instead of Docker, replace every command of the form:

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi
```

with:

**RUN IN: Any shell**

```text
psql -h localhost -p 5433 -U app -d taskapi
```

The host port `5433` is the one used in chapter 03 to avoid the native PostgreSQL service on `5432`.

> **Warning:** Some commands in this chapter change data or take locks. Run them on the lab database, not on a production database. The `EXPLAIN ANALYZE` examples on writes are wrapped in a transaction and rolled back.

Unless a step says otherwise:

- SQL blocks are typed at the `psql` prompt (**RUN IN: psql**).
- `docker compose` blocks run in any shell (**RUN IN: Any shell**), unless a step names a specific shell.
- `psql -h localhost ...` blocks run from any shell where `psql` is on `PATH`.

## Production considerations

Use this before you ship a database-backed feature.

### Schema

- [ ] Every table has a primary key.
- [ ] Foreign keys exist for real relationships.
- [ ] `NOT NULL` is set where the business rule requires it.
- [ ] `CHECK` constraints enforce simple invariants.
- [ ] `UNIQUE` constraints enforce real uniqueness.
- [ ] Timestamps use `TIMESTAMPTZ`.
- [ ] Money uses `NUMERIC` or integer cents.
- [ ] Enums are used only for stable, small sets.

### Indexes

- [ ] Foreign key columns used in joins are indexed.
- [ ] Hot queries have been checked with `EXPLAIN`.
- [ ] Composite index column order matches the query.
- [ ] Partial indexes are used for hot subsets.
- [ ] Covering indexes are used only for hot read queries.
- [ ] Unused indexes are reviewed, not dropped blindly.
- [ ] Index builds on production use `CONCURRENTLY`.
- [ ] `ANALYZE` runs after bulk loads.

### Queries

- [ ] No `SELECT *` in hot paths.
- [ ] Pagination uses keyset pagination for large offsets.
- [ ] No functions on indexed columns unless an expression index exists.
- [ ] N+1 queries are eliminated with joins or eager loading.
- [ ] `COUNT(*)` on huge tables is replaced with estimates or counters when possible.
- [ ] Slow queries are logged and reviewed.

### Transactions

- [ ] Transactions are short.
- [ ] Lock order is consistent.
- [ ] Serializable transactions have retry logic for SQLSTATE `40001`.
- [ ] Deadlock victims have retry logic for SQLSTATE `40P01`.
- [ ] `statement_timeout` and `lock_timeout` are set.
- [ ] No user interaction happens while holding locks.

### Operations

- [ ] `pg_stat_activity` and `pg_stat_statements` are available.
- [ ] Slow query logging is on.
- [ ] Autovacuum is enabled and monitored.
- [ ] Disk usage for data, WAL, and backups is monitored.
- [ ] Connection pooling is configured.
- [ ] Backups run on a schedule.
- [ ] Restore has been tested.
- [ ] RPO and RTO are documented.

## Security notes

- [ ] The application role is not a superuser.
- [ ] The application role cannot run DDL.
- [ ] Migrations use a separate role.
- [ ] Read-only reporting uses a read-only role.
- [ ] RLS is enabled for multi-tenant tables.
- [ ] Tenant context uses `SET LOCAL`.
- [ ] TLS is enabled in production.
- [ ] Secrets are not in Git.
- [ ] Public schema creation is restricted.
- [ ] Audit logging is enabled where required.

## When to use / when not to

| Technique | Use when | Avoid when |
|---|---|---|
| **B-tree index** | Equality, range, sort, most queries. | Tiny tables; columns with no selective queries. |
| **Partial index** | Queries always filter to a stable subset. | Queries can return rows outside the predicate. |
| **Covering index** | A hot read query needs a few extra columns. | The included columns are wide or frequently updated. |
| **Expression index** | Queries filter on `lower(email)` or another expression. | The query uses a different expression. |
| **GIN** | `jsonb`, arrays, full-text search. | Simple scalar equality or range queries. |
| **BRIN** | Huge append-only tables with natural order. | Random point lookups or heavy updates. |
| **Materialized view** | Expensive dashboard or report. | Data must be real-time. |
| **Trigger** | Audit rows, `updated_at`, simple invariants. | Heavy work or hidden core business logic. |
| **RLS** | Multi-tenant defense in depth. | You connect as a superuser or table owner without `FORCE`. |
| **Serializable** | Critical cross-row invariants. | High-contention hot rows without retry logic. |
| **`FOR UPDATE`** | Short critical section with frequent conflicts. | Long transactions or user think time. |
| **Optimistic locking** | Low-contention edits; retries are cheap. | High-contention rows where retries are expensive. |
| **`SKIP LOCKED`** | Job queue with independent jobs. | Strict ordering or exactly-once processing without idempotency. |
| **Connection pooler** | Many app instances and short transactions. | Long transactions or session state in transaction mode. |
| **Partitioning** | Very large tables with a natural partition key. | Small tables; premature complexity. |

## Active recall

Answer with the book closed. Then check.

<details>
<summary>1. What does MVCC mean, and why does it matter?</summary>

PostgreSQL keeps old row versions so readers do not block writers and writers do not block readers. Dead versions are cleaned up by `VACUUM`.

</details>

<details>
<summary>2. When does a partial index help, and when does it not?</summary>

It helps when every query includes the index predicate. It does not help when the query could return rows outside the predicate.

</details>

<details>
<summary>3. What is a lost update, and how do you fix it?</summary>

Two transactions read the same value and both write based on it. Fix with `SELECT ... FOR UPDATE`, atomic `UPDATE ... SET x = x + 1`, or optimistic locking with a version column.

</details>

<details>
<summary>4. Why do superusers bypass RLS?</summary>

Superusers have `BYPASSRLS` by design. Table owners also bypass unless `ALTER TABLE ... FORCE ROW LEVEL SECURITY` is set. Test RLS with the application's non-superuser role.

</details>

<details>
<summary>5. What is the difference between `pg_dump` and PITR?</summary>

`pg_dump` is a logical backup (SQL/custom format). PITR uses a physical base backup plus WAL replay to restore to any moment. `pg_dump` cannot do point-in-time recovery.

</details>

<details>
<summary>6. Why size the connection pool from the database side?</summary>

Total connections = `pool_size_per_instance * number_of_instances + admin_connections`. If this exceeds `max_connections`, new connections fail. More connections add memory and context-switch overhead without guaranteed throughput.

</details>

## Spaced repetition

Use this schedule across all five files.

| Day | Review task |
|---|---|
| **Day 1** | Re-run the status query before/after `tasks_status_created_idx`. Explain why the sort disappeared. |
| **Day 3** | Reproduce the lost update and fix it with `FOR UPDATE`. Explain the difference from optimistic locking. |
| **Day 7** | Reproduce the deadlock. Fix it with consistent lock ordering. Read the PostgreSQL locking docs. |
| **Day 14** | Enable RLS, test as a non-superuser, and explain why `app` (superuser) bypasses it. |
| **Day 21** | Run `pg_stat_statements` and `pg_stat_activity` on the lab. Find one query to improve. |
| **Day 30** | Take a backup, restore it into a scratch database, and verify row counts. |
| **Day 60** | Design indexes for a new query. Predict the plan before running `EXPLAIN`. |

## Flashcards

Deck export: [`book/revision/04-postgresql-engineering.tsv`](../revision/04-postgresql-engineering.tsv), 66 cards total (`04-00-001`–`04-00-012`, `04-01-001`–`04-01-013`, `04-02-001`–`04-02-014`, `04-03-001`–`04-03-014`, `04-04-001`–`04-04-013`). The table below is a 24-card chapter summary.

| # | Front | Back |
|---|---|---|
| 1 | What is MVCC? | Multi-version concurrency control; readers do not block writers. |
| 2 | What does WAL do? | Writes changes to a log before data files; enables crash recovery and replication. |
| 3 | What is `EXPLAIN (ANALYZE, BUFFERS)`? | Shows the plan with actual timing, row counts, and buffer I/O. |
| 4 | When does a partial index apply? | When the query's `WHERE` implies the index predicate. |
| 5 | What is a covering index? | An index with `INCLUDE` columns that enables index-only scans. |
| 6 | What is a serialization failure? | `SERIALIZABLE`/`REPEATABLE READ` abort because result could not be serial; retry. |
| 7 | What causes a deadlock? | Two transactions wait for locks the other holds in a cycle. |
| 8 | What does `SKIP LOCKED` do? | Skips locked rows; standard pattern for job queues. |
| 9 | What is RLS? | Row-level security; policies filter rows per role. Superusers bypass it. |
| 10 | What does `VACUUM` do? | Marks dead tuples reusable; updates visibility map; does not shrink the file. |
| 11 | What is transaction ID wraparound? | Old XIDs must be frozen or PostgreSQL stops accepting writes. |
| 12 | What is PITR? | Restore base backup + replay WAL to a target time. |
| 13 | What is RPO? | Recovery point objective: how much data you can afford to lose. |
| 14 | What is RTO? | Recovery time objective: how long recovery may take. |
| 15 | What is least privilege? | Application role is not a superuser; separate migration role for DDL. |
| 16 | B-tree vs GIN vs BRIN? | B-tree: most queries. GIN: jsonb, arrays, tsvector. BRIN: huge append-only tables. |
| 17 | `FOR UPDATE` vs `SKIP LOCKED`? | `FOR UPDATE` waits; `SKIP LOCKED` ignores locked rows. |
| 18 | Optimistic vs pessimistic locking? | Optimistic: version column, retry on conflict. Pessimistic: lock early, hold briefly. |
| 19 | Why test a backup? | A backup is only real if it restores within RTO. |
| 20 | Why `SET LOCAL` for tenant? | Session-level `SET` can leak through a connection pool. |
| 21 | What does `pg_stat_statements` show? | Aggregated query stats by normalized query; sort by `total_exec_time`. |
| 22 | What does `pg_stat_activity` show? | Live sessions: state, wait event, query age, query text. |
| 23 | What does `ANALYZE` do? | Refreshes planner statistics; run after bulk load. |
| 24 | What does `REINDEX CONCURRENTLY` do? | Rebuilds an index without blocking writes. |

## Quick reference

### Chapter map

| File | Focus | Key skill |
|---|---|---|
| 00 | Mental model, ACID, MVCC, WAL, lab setup | Run the lab |
| 01 | Types, CTEs, windows, LATERAL, views, triggers, functions/procedures, upsert | Choose types; write set-based SQL |
| 02 | B-tree, partial, composite, covering, expression, GIN, BRIN, full-text; EXPLAIN | Measure, index, read plans |
| 03 | Transactions, isolation, lost update, write skew, FOR UPDATE, SKIP LOCKED, deadlocks | Make concurrent writes correct |
| 04 | VACUUM, REPACK, wraparound, backups, roles, RLS, SQL injection, TLS | Operate and secure the database |

### One-liners you will reuse

| Task | Command |
|---|---|
| Lab psql | `docker compose exec db psql -U app -d taskapi` |
| Explain with timing | `EXPLAIN (ANALYZE, BUFFERS) SELECT ...` |
| Index build online | `CREATE INDEX CONCURRENTLY ...` |
| Reindex online | `REINDEX INDEX CONCURRENTLY index_name` |
| Reclaim bloat online (PG19) | `REPACK (CONCURRENTLY) table_name` |
| Vacuum and analyze | `VACUUM (ANALYZE) tasks` |
| Top queries | `SELECT ... FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10` |
| Active sessions | `SELECT ... FROM pg_stat_activity ORDER BY query_age DESC` |
| Blocked sessions | `SELECT pid, pg_blocking_pids(pid) FROM pg_stat_activity WHERE ...` |
| Backup (custom) | `pg_dump -Fc -f backup.dump database` |
| Restore | `pg_restore -d database backup.dump` |
| Create app role | `CREATE ROLE app_rw LOGIN PASSWORD '...'; GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES ...` |
| Enable RLS | `ALTER TABLE t ENABLE ROW LEVEL SECURITY; CREATE POLICY p ON t USING (tenant_id = current_setting('app.tenant_id',true)::uuid) WITH CHECK (...)` |
| Set tenant | `SET LOCAL app.tenant_id = '...';` |

## What just happened

You turned the `taskapi` schema into an engineered database:

- You added lab columns, 100,000 rows, an audit table, a category tree, and a job queue.
- You measured a query with `EXPLAIN` and watched a partial index remove a 40,000-row sort.
- You added composite, covering, expression, GIN, and BRIN indexes and learned when each is appropriate.
- You added full-text search with `tsvector`, `ts_rank`, and `pg_trgm`.
- You reproduced a lost update, write skew, a serialization failure, and a deadlock.
- You fixed them with `FOR UPDATE`, retry logic, and consistent lock ordering.
- You used `SKIP LOCKED` for a worker queue.
- You prevented double bookings with an exclusion constraint.
- You enforced a balanced ledger with a deferred constraint trigger.
- You created least-privilege roles and an RLS policy.
- You ran the operational queries that answer "what is slow?" and "what is blocked?"
- You wrote functions and procedures, backed up and restored the database, and reclaimed bloat with `REPACK (CONCURRENTLY)`.

This is the difference between "it works on my machine" and "it works when 100 users hit it at once."

## Next

Next chapter: [05-python-sqlalchemy-alembic.md](../05-python-sqlalchemy-alembic/README.md) (Done).

You will connect Python to this database with SQLAlchemy, model the tables, manage sessions and transactions, and use Alembic to evolve the schema safely. The indexes and constraints you built here become part of the application's model.

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [PostgreSQL documentation](https://www.postgresql.org/docs/current/) | The authoritative reference for every feature | Beginner–Advanced |
| [EXPLAIN basics](https://www.postgresql.org/docs/current/using-explain.html) | Reading plans and actual execution data | Intermediate |
| [Indexes](https://www.postgresql.org/docs/current/indexes.html) | Index types, costs, and usage | Intermediate |
| [Transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html) | Isolation levels and anomalies | Intermediate–Advanced |
| [Explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html) | Row, table, and advisory locks | Advanced |
| [Row-level security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) | Policies and multi-tenant access | Intermediate–Advanced |
| [pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html) | Aggregated query statistics | Intermediate |
| [Backup and restore](https://www.postgresql.org/docs/current/backup.html) | Logical, physical, and PITR strategies | Intermediate |
| [Use The Index, Luke!](https://use-the-index-luke.com/) | Index design across databases | Intermediate–Advanced |
| [PostgreSQL wiki — Using EXPLAIN](https://wiki.postgresql.org/wiki/Using_EXPLAIN) | Plan-reading walkthroughs | Intermediate |
| [PostgreSQL Exercises](https://pgexercises.com/) | Practice SQL against real schemas | Beginner–Intermediate |
| [explain.dalibo.com](https://explain.dalibo.com/) | Visual plan analysis | Intermediate |
| [pgtune](https://pgtune.leopard.in.ua/) | Starting configuration for your hardware | Intermediate |
| [PgBouncer](https://www.pgbouncer.org/) | Connection pooling modes and setup | Intermediate–Advanced |
| [pg_repack](https://reorg.github.io/pg_repack/) | Online table and index rebuilds | Advanced |
