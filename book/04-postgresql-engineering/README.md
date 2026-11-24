# 04 — PostgreSQL Engineering: Speed, Correctness, and Operations

> **You are here:** Part 2 → [03 SQL and Database Design](../03-sql-and-database-design.md) → **04 PostgreSQL Engineering** → `05-python-sqlalchemy-alembic.md` (planned)

In chapter 03 you designed the schema. In this chapter you will make that schema **fast under load**, **correct under concurrency**, and **safe to operate**.

This is the chapter where PostgreSQL stops being a place you store rows and becomes a system you can reason about.

This chapter is split into five topic files. They share one lab database and are meant to be read in order, but each file is self-contained enough to revisit later.

## What you will build

You will build a lab on top of the `taskapi` database from chapter 03:

- Add lab-only columns and tables.
- Load about 100,000 task rows.
- Measure a slow query with `EXPLAIN`.
- Add four kinds of indexes and watch the plan change.
- Reproduce a lost update, a serialization failure, and a deadlock.
- Fix each concurrency problem.
- Create a read-only role and a row-level security policy.
- Run the operational queries you will use when something is slow.
- Back up and restore the database.

You will keep this database. Chapter 05 connects SQLAlchemy to it.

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

## The five topic files

| File | What it covers | Read when |
|---|---|---|
| [00-mental-model-and-lab.md](00-mental-model-and-lab.md) | ACID, MVCC, WAL, the planner, autovacuum, and the lab setup | Start here |
| [01-data-types-and-advanced-sql.md](01-data-types-and-advanced-sql.md) | Data types; CTEs, windows, `LATERAL`, `FILTER`, `GROUPING SETS`; views, materialized views, triggers, upsert | After the lab exists |
| [02-indexes-and-query-plans.md](02-indexes-and-query-plans.md) | B-tree, partial, composite, covering, expression, GIN, BRIN; reading `EXPLAIN (ANALYZE, BUFFERS)` | After you can write the queries |
| [03-transactions-and-concurrency.md](03-transactions-and-concurrency.md) | Transactions, savepoints, isolation, lost updates, row locks, `SKIP LOCKED`, advisory locks, deadlocks | After you understand indexes |
| [04-operations-and-security.md](04-operations-and-security.md) | Vacuum, bloat, wraparound, backups, restores, PITR, pooling, roles, least privilege, RLS, SQL injection | Before you operate the database |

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
- Docker Desktop running, or a local PostgreSQL 15+ installation.
- About 2 GB of free disk space. The lab uses roughly 50–100 MB, but indexes and backups need room.
- Two terminal windows for the concurrency labs.
- A text editor for `sql/04-lab.sql`.

Start the database.

**RUN IN: PowerShell**

```powershell
docker compose up -d db
```

Verify it is running.

**RUN IN: PowerShell**

```powershell
docker compose exec db psql -U taskapi -d taskapi -c "SELECT count(*) AS tasks FROM tasks;"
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

**RUN IN: PowerShell**

```powershell
docker compose exec db psql -U taskapi -d taskapi
```

with:

**RUN IN: Any shell**

```text
psql -h localhost -p 5433 -U taskapi -d taskapi
```

The host port `5433` is the one used in chapter 03 to avoid the native PostgreSQL service on `5432`.

> **Warning:** Some commands in this chapter change data or take locks. Run them on the lab database, not on a production database. The `EXPLAIN ANALYZE` examples on writes are wrapped in a transaction and rolled back.

Unless a step says otherwise:

- SQL blocks are typed at the `psql` prompt (**RUN IN: psql**).
- `docker compose` blocks run in PowerShell (**RUN IN: PowerShell**), or the shell named in the step.
- `psql -h localhost ...` blocks run from any shell where `psql` is on `PATH`.

## Spaced repetition

Use this schedule across all five files.

| Day | Review task |
|---|---|
| **Day 1** | Re-run the status query before/after `tasks_status_created_idx`. Explain why the sort disappeared. |
| **Day 3** | Reproduce the lost update and fix it with `FOR UPDATE`. Explain the difference from optimistic locking. |
| **Day 7** | Reproduce the deadlock. Fix it with consistent lock ordering. Read the PostgreSQL locking docs. |
| **Day 14** | Enable RLS, test as a non-superuser, and explain why `taskapi` (superuser) bypasses it. |
| **Day 21** | Run `pg_stat_statements` and `pg_stat_activity` on the lab. Find one query to improve. |
| **Day 30** | Take a backup, restore it into a scratch database, and verify row counts. |
| **Day 60** | Design indexes for a new query. Predict the plan before running `EXPLAIN`. |

## Production checklist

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

### Security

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

## What just happened

You turned the `taskapi` schema into an engineered database:

- You added lab columns, 100,000 rows, an audit table, a category tree, and a job queue.
- You measured a query with `EXPLAIN` and watched a partial index remove a 40,000-row sort.
- You added composite, covering, expression, GIN, and BRIN indexes and learned when each is appropriate.
- You reproduced a lost update, a serialization failure, and a deadlock.
- You fixed them with `FOR UPDATE`, retry logic, and consistent lock ordering.
- You used `SKIP LOCKED` for a worker queue.
- You created least-privilege roles and an RLS policy.
- You ran the operational queries that answer "what is slow?" and "what is blocked?"
- You backed up and restored the database.

This is the difference between "it works on my machine" and "it works when 100 users hit it at once."

## Next

Next chapter: `05-python-sqlalchemy-alembic.md` (planned).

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
