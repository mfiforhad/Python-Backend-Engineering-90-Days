# 04 — PostgreSQL Engineering: Speed, Correctness, and Operations

> **You are here:** Part 2 → [03 SQL and Database Design](03-sql-and-database-design.md) → **04 PostgreSQL Engineering** → `05-python-sqlalchemy-alembic.md` (planned)

In chapter 03 you designed the schema. In this chapter you will make that schema **fast under load**, **correct under concurrency**, and **safe to operate**.

This is the chapter where PostgreSQL stops being a place you store rows and becomes a system you can reason about.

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

## New terms

| Term | Meaning |
|---|---|
| **Planner** | PostgreSQL component that chooses how to execute a query. |
| **Cost** | The planner's estimate of work. It is not milliseconds. |
| **Sequential scan** | Read every row in the table. Good for small tables, bad for selective queries on large tables. |
| **Index scan** | Walk an index, then fetch matching rows from the table. |
| **Bitmap scan** | Build a bitmap of matching rows, then fetch them in physical order. |
| **Index-only scan** | Answer the query from the index without visiting the table. |
| **Covering index** | An index that contains every column a query needs. |
| **Partial index** | An index over only the rows that match a `WHERE` clause. |
| **Expression index** | An index on an expression such as `lower(email)`. |
| **GIN** | Index type for values containing many items: `jsonb`, arrays, full-text search. |
| **GiST** | Index type for geometric data, ranges, and exclusion constraints. |
| **BRIN** | Tiny index for very large, naturally ordered tables such as time-series data. |
| **Statistics** | Summaries PostgreSQL keeps about column values. The planner uses them to estimate rows. |
| **`ANALYZE`** | Refresh table statistics. |
| **`VACUUM`** | Reclaim space from dead row versions. |
| **Autovacuum** | Background process that runs `VACUUM` and `ANALYZE` automatically. |
| **Bloat** | Space used by dead rows or old index entries that has not been reclaimed. |
| **WAL** | Write-ahead log. PostgreSQL writes changes there before changing data files. |
| **MVCC** | Multi-version concurrency control. Readers see a snapshot and do not block writers. |
| **Snapshot** | The set of row versions visible to one statement or transaction. |
| **Transaction** | A group of statements that commit or roll back together. |
| **Isolation level** | How much concurrent transactions can see of each other. |
| **Dirty read** | Reading uncommitted data. PostgreSQL does not allow this. |
| **Non-repeatable read** | Re-reading the same row inside one transaction gives a different value. |
| **Phantom read** | Re-running a query returns new rows inserted by another transaction. |
| **Serialization failure** | PostgreSQL aborts a transaction because it cannot prove the result is serializable. Retry it. |
| **Lost update** | Two transactions read the same value and both write based on it; one update disappears. |
| **Row lock** | A lock on one row, usually taken by `UPDATE`, `DELETE`, or `SELECT ... FOR UPDATE`. |
| **Table lock** | A lock on a whole table, often taken by DDL such as `ALTER TABLE`. |
| **Deadlock** | Two transactions each wait for a lock the other holds. PostgreSQL aborts one. |
| **Advisory lock** | A lock with an application-chosen number, used for coordination outside row data. |
| **RLS** | Row-level security. PostgreSQL filters rows by policy. |
| **Role** | A database user or group. Roles own privileges. |
| **Least privilege** | Give each role only the permissions it needs. |
| **Connection pool** | A small set of reusable database connections shared by many requests. |
| **`pg_stat_activity`** | Live view of sessions and queries. |
| **`pg_stat_statements`** | Aggregated query performance statistics. Requires configuration. |
| **`statement_timeout`** | Maximum time a single statement may run before PostgreSQL cancels it. |
| **Materialized view** | A stored query result that you refresh on demand. |
| **Trigger** | A function that PostgreSQL runs automatically before or after a table change. |
| **CTE** | Common table expression. A named subquery written with `WITH`. |
| **Window function** | A calculation across a set of rows related to the current row, without collapsing them. |
| **Keyset pagination** | Pagination with `WHERE (created_at, id) < (...)`, faster than large `OFFSET`. |

## Before you start

You need:

- Chapter 03 completed.
- The `taskapi` database with the six tables from chapter 03.
- Docker Desktop running, or a local PostgreSQL 15+ installation.
- About 2 GB of free disk space. The lab uses roughly 50–100 MB, but indexes and backups need room.
- Two terminal windows for the concurrency labs.
- A text editor for `sql/04-lab.sql`.

Start the database:

```powershell
docker compose up -d db
```

Verify it is running:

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

```powershell
docker compose exec db psql -U taskapi -d taskapi
```

with:

```powershell
psql -h localhost -p 5433 -U taskapi -d taskapi
```

The host port `5433` is the one used in chapter 03 to avoid the native PostgreSQL service on `5432`.

> **Warning:** Some commands in this chapter change data or take locks. Run them on the lab database, not on a production database. The `EXPLAIN ANALYZE` examples on writes are wrapped in a transaction and rolled back.

---

## Part A — The mental model

Before commands, you need a model. Four ideas explain most PostgreSQL behavior.

### A1. ACID in one page

| Property | Guarantee | What breaks it |
|---|---|---|
| **Atomicity** | A transaction either commits completely or has no effect. | A partial write without a transaction. |
| **Consistency** | Constraints are true at commit time. | Disabling constraints or bypassing the database. |
| **Isolation** | Concurrent transactions do not see each other's uncommitted work. | Choosing a weaker isolation level than the invariant needs. |
| **Durability** | A committed transaction survives a crash. | `fsync=off`, broken disks, or restoring the wrong backup. |

PostgreSQL gives you all four by default. You can weaken some of them for speed, but you must know what you are trading.

### A2. MVCC: readers do not block writers

PostgreSQL uses **MVCC** (multi-version concurrency control).

When you update a row, PostgreSQL does not overwrite it in place. It writes a new row version and marks the old version as no longer visible to new transactions.

That means:

- A reader sees a consistent snapshot.
- A reader does not block a writer.
- A writer does not block a reader.
- Two writers updating the same row still conflict; one waits for the other.

The old row versions are called **dead tuples**. They still occupy disk space until `VACUUM` reclaims them.

This is why:

- `DELETE` does not immediately shrink the table file.
- `UPDATE` can make a table grow.
- `VACUUM` matters for both space and performance.
- A long-running transaction can hold back cleanup and cause bloat.

### A3. WAL: durability and crash recovery

PostgreSQL writes changes to the **write-ahead log** (WAL) before it writes the data files.

On commit, the WAL record is flushed to disk (with `fsync`). If the server crashes, PostgreSQL replays the WAL to recover committed transactions.

WAL also powers:

- Streaming replication.
- Point-in-time recovery (PITR).
- Logical decoding.

The practical rules:

- Never disable `fsync` in production.
- Monitor WAL disk usage.
- Back up WAL if you need point-in-time recovery.
- A replica is not a backup by itself.

### A4. The planner is an economist

The **planner** chooses an execution plan by estimating cost.

It looks at:

- Table and index sizes.
- Column statistics from `ANALYZE`.
- Selectivity of `WHERE` conditions.
- Available indexes.
- Sort and join costs.
- `random_page_cost`, `work_mem`, and other settings.

The cost is an abstract number, not milliseconds. A plan with cost `100` is not "100 ms." Compare plans, not absolute costs.

The planner can be wrong when:

- Statistics are stale.
- Columns are correlated but PostgreSQL assumes independence.
- A query uses a function on an indexed column.
- A table is very small.
- A prepared statement gets a generic plan that fits poorly.

You will learn to read its choices with `EXPLAIN` in Part F.

### A5. Autovacuum is part of correctness

**Autovacuum** is a background process that:

- Reclaims dead tuples.
- Updates statistics.
- Helps prevent transaction ID wraparound.

It is not optional. Do not disable it. For large or busy tables, tune it.

A useful monitoring query:

```sql
SELECT relname,
       n_live_tup,
       n_dead_tup,
       last_autovacuum,
       last_autoanalyze
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC
LIMIT 10;
```

If `n_dead_tup` is large and `last_autovacuum` is old, investigate.

### Checkpoint A

You can explain:

- Why a reader does not block a writer.
- Why `DELETE` does not shrink a table immediately.
- Why stale statistics can produce a bad plan.
- Why autovacuum is not optional.

---

## Part B — Data types that matter

The schema from chapter 03 used `UUID`, `TEXT`, `TIMESTAMPTZ`, and enums. Here is the reasoning behind those choices, plus the types you will meet next.

### B1. IDs: UUID vs bigint

| Choice | Use when | Trade-off |
|---|---|---|
| `BIGINT GENERATED ALWAYS AS IDENTITY` | Internal IDs, single database, you want small and sequential. | Reveals row counts; harder to merge across systems. |
| `UUID` with `gen_random_uuid()` | Public IDs, distributed systems, IDs generated before insert. | Larger; random UUIDs have poor index locality. |
| `UUIDv7` with `uuidv7()` | You want time-ordered UUIDs on PostgreSQL 18+. | Newer; check your PostgreSQL version. |

Chapter 03 used UUIDs because the API exposes task IDs and because UUIDs are easy to generate in application code.

Test the built-in generators:

```sql
SELECT gen_random_uuid() AS random_uuid,
       uuidv7() AS time_ordered_uuid;
```

Expected output (your values will differ):

```text
            random_uuid            |         time_ordered_uuid
-----------------------------------+--------------------------------------
 4f1c2b7e-9a1d-4c3e-8f2a-1b2c3d4e5f60 | 01a205db-0005-7e5f-8ef7-1cf1898f9a17
(1 row)
```

`uuidv7()` is available in PostgreSQL 18. If you use an older version, use `gen_random_uuid()`.

Random UUIDs are fine for primary keys at moderate scale. If you insert millions of rows per day and index locality matters, consider UUIDv7 or a `bigint` internal key.

### B2. Text

Use `TEXT` for strings. In PostgreSQL, `TEXT` and `VARCHAR(n)` have the same performance. `VARCHAR(n)` only adds a length check.

Prefer:

```sql
title TEXT NOT NULL CHECK (length(trim(title)) > 0)
```

over:

```sql
title VARCHAR(255) NOT NULL
```

The `CHECK` expresses the real rule: the title must not be blank.

For case-insensitive email uniqueness, normalize on write:

```sql
CREATE UNIQUE INDEX users_email_lower_key ON users (lower(email));
```

Then query with the same expression:

```sql
SELECT id, email FROM users WHERE lower(email) = lower($1);
```

The expression must match the index expression exactly.

### B3. Time

Use `TIMESTAMPTZ` for timestamps that represent an instant in time.

- `TIMESTAMPTZ` stores UTC.
- It displays in the session time zone.
- `TIMESTAMP` (without time zone) stores a wall-clock value with no zone. It is easy to misuse.

Check your session:

```sql
SHOW timezone;
SELECT now() AS local_now,
       now() AT TIME ZONE 'UTC' AS utc_now;
```

Expected output (your zone may differ):

```text
  TimeZone
------------
 Asia/Dhaka
(1 row)

           local_now           |          utc_now
-------------------------------+----------------------------
 2026-11-23 06:47:02.072784+06 | 2026-11-23 00:47:02.072784
(1 row)
```

Rules:

- Store instants as `TIMESTAMPTZ`.
- Store birthdays and calendar dates as `DATE`.
- Store durations as `INTERVAL` or an integer number of seconds/minutes.
- Do not store timestamps as text.
- Do not assume the server time zone is UTC unless you set it.

### B4. Numbers

| Type | Use for | Avoid for |
|---|---|---|
| `INTEGER` | Counts up to about 2.1 billion. | Large IDs, money. |
| `BIGINT` | Large counts and IDs. | Money with decimals. |
| `NUMERIC(precision, scale)` | Money and exact decimals. | High-volume scientific calculations. |
| `DOUBLE PRECISION` | Measurements, approximate math. | Money. |

Test the difference:

```sql
SELECT 0.1::numeric + 0.2::numeric AS exact,
       0.1::float8 + 0.2::float8 AS approximate;
```

Expected output:

```text
 exact |     approximate
-------+---------------------
   0.3 | 0.30000000000000004
(1 row)
```

For money, use `NUMERIC(12, 2)` or store integer cents. Never use `float` for money.

### B5. JSONB

Use `JSONB` when the shape is genuinely flexible: webhook payloads, feature flags, unstructured metadata.

- `JSONB` is binary, supports indexing, and removes duplicate keys.
- `JSON` preserves the original text and key order, but is less useful for querying.

Test the operators:

```sql
SELECT '{"title":"Ship it","tags":["api","db"]}'::jsonb ->> 'title' AS title,
       ('{"title":"Ship it","tags":["api","db"]}'::jsonb -> 'tags') ->> 0 AS first_tag;
```

Expected output:

```text
  title  | first_tag
---------+-----------
 Ship it | api
(1 row)
```

Operators to remember:

- `->` returns `jsonb`.
- `->>` returns `text`.
- `@>` tests containment.
- `?` tests whether a key exists.
- `#>` and `#>>` access a path.

Do not put your entire schema in one `jsonb` column. Use it for the flexible part, not for fields you filter and join every day.

### B6. Arrays, ranges, and enums

**Arrays** are useful for small lists such as tags:

```sql
SELECT ARRAY['api', 'db'] @> ARRAY['db'] AS contains_db;
```

Expected output:

```text
 contains_db
-------------
 t
(1 row)
```

**Ranges** are useful for bookings and time windows:

```sql
SELECT tstzrange('2026-01-01 09:00+00', '2026-01-01 10:00+00')
       && tstzrange('2026-01-01 09:30+00', '2026-01-01 10:30+00') AS overlaps;
```

Expected output:

```text
 overlaps
----------
 t
(1 row)
```

An exclusion constraint can prevent overlapping bookings. That is a Part 16 topic, but the range type is available now.

**Enums** are good for a small, stable set of values: `todo`, `in_progress`, `done`, `archived`.

- Adding a value is easy: `ALTER TYPE task_status ADD VALUE 'blocked';`
- Removing or renaming values is harder.
- If users can edit the list, use a lookup table instead.

### B7. NULL and constraints

`NULL` means "unknown," not "empty string" and not "zero."

```sql
SELECT NULL = NULL AS equality,
       NULL IS NULL AS is_null,
       NULL IS DISTINCT FROM NULL AS distinct_from;
```

Expected output:

```text
 equality | is_null | distinct_from
----------+---------+---------------
          | t       | f
(1 row)
```

Rules:

- Use `IS NULL` and `IS NOT NULL`.
- Use `IS DISTINCT FROM` when you want a null-safe comparison.
- Use `COALESCE(value, fallback)` for defaults.
- Use `NULLIF(value, '')` to turn empty strings into `NULL`.
- Add `NOT NULL` wherever the business rule requires a value.
- Add `CHECK` constraints for rules the database can enforce.
- Add `UNIQUE` constraints for real uniqueness.
- Add foreign keys for real relationships.

A nullable boolean is a common mistake. It creates three states: true, false, unknown. If you want a flag, use `BOOLEAN NOT NULL DEFAULT false`.

### Checkpoint B

You can choose:

- `UUID` vs `bigint` for a new table.
- `TIMESTAMPTZ` vs `TIMESTAMP` for an event.
- `NUMERIC` vs `float` for money.
- `JSONB` vs a real column for a field you filter often.
- `NOT NULL` and `CHECK` for a business rule.

---

## Part C — Build the lab

The lab adds columns and tables to the `taskapi` database. It does not replace chapter 03.

### C1. Create `sql/04-lab.sql`

In PowerShell, from the project root:

```powershell
New-Item -ItemType Directory -Force sql
```

Create `sql/04-lab.sql` in VS Code and paste this:

```sql
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS description TEXT;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS priority_score INTEGER NOT NULL DEFAULT 0;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS tenant_id UUID;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 0;

UPDATE tasks
SET tenant_id = CASE
    WHEN owner_id = '11111111-1111-4111-8111-111111111111'::uuid
      OR owner_id = '22222222-2222-4222-8222-222222222222'::uuid
    THEN '99999999-9999-4999-8999-999999999999'::uuid
    ELSE '88888888-8888-4888-8888-888888888888'::uuid
END
WHERE tenant_id IS NULL;

ALTER TABLE tasks ALTER COLUMN tenant_id SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM tasks WHERE title = 'Seed task 1') THEN
        INSERT INTO tasks (
            project_id, owner_id, title, description, status, priority,
            priority_score, tenant_id, created_at
        )
        SELECT
            CASE WHEN g % 2 = 0
                 THEN 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'::uuid
                 ELSE 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'::uuid END,
            CASE WHEN g % 3 = 0
                 THEN '11111111-1111-4111-8111-111111111111'::uuid
                 WHEN g % 3 = 1
                 THEN '22222222-2222-4222-8222-222222222222'::uuid
                 ELSE '33333333-3333-4333-8333-333333333333'::uuid END,
            'Seed task ' || g,
            'Description for task ' || g,
            CASE WHEN g % 10 = 0 THEN 'done'::task_status
                 WHEN g % 10 < 4 THEN 'in_progress'::task_status
                 WHEN g % 10 < 8 THEN 'todo'::task_status
                 ELSE 'archived'::task_status END,
            CASE WHEN g % 5 = 0 THEN 'urgent'::task_priority
                 WHEN g % 5 = 1 THEN 'high'::task_priority
                 WHEN g % 5 = 2 THEN 'medium'::task_priority
                 ELSE 'low'::task_priority END,
            g % 100,
            CASE WHEN g % 2 = 0
                 THEN '99999999-9999-4999-8999-999999999999'::uuid
                 ELSE '88888888-8888-4888-8888-888888888888'::uuid END,
            now() - (g || ' minutes')::interval
        FROM generate_series(1, 100000) AS g;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS task_history (
    id BIGSERIAL PRIMARY KEY,
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    old_status task_status,
    new_status task_status NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    parent_id INTEGER REFERENCES categories(id)
);

INSERT INTO categories (id, name, parent_id) VALUES
(1, 'Work', NULL),
(2, 'Personal', NULL),
(3, 'Backend', 1),
(4, 'Database', 3),
(5, 'Indexes', 4)
ON CONFLICT (id) DO NOTHING;

CREATE TABLE IF NOT EXISTS jobs (
    id BIGSERIAL PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'running', 'done', 'failed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM jobs) THEN
        INSERT INTO jobs (status)
        SELECT 'pending' FROM generate_series(1, 100);
    END IF;
END $$;

ANALYZE;
```

What each part does:

- `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` adds lab columns without failing if you re-run.
- `tenant_id` is added nullable, backfilled, then made `NOT NULL`. This is the safe migration pattern from chapter 03.
- The `DO` block loads 100,000 rows only once.
- `task_history` supports the trigger lab.
- `categories` supports the recursive CTE lab.
- `jobs` supports the `SKIP LOCKED` lab.
- `ANALYZE` refreshes statistics after the bulk load.

### C2. Run the lab setup

Copy the file into the database container:

```powershell
docker compose cp sql/04-lab.sql db:/tmp/04-lab.sql
```

Run it:

```powershell
docker compose exec db psql -U taskapi -d taskapi -f /tmp/04-lab.sql
```

Expected output:

```text
ALTER TABLE
ALTER TABLE
ALTER TABLE
ALTER TABLE
ALTER TABLE
UPDATE 5
ALTER TABLE
DO
CREATE TABLE
CREATE TABLE
INSERT 0 5
CREATE TABLE
DO
ANALYZE
```

The exact `UPDATE` count depends on how many tasks you had. The important part is that every statement succeeds.

If you re-run the file later, you will see notices such as:

```text
NOTICE:  column "description" of relation "tasks" already exists, skipping
```

That is normal. The `IF NOT EXISTS` clauses make the script safe to repeat.

### C3. Verify the lab

```sql
SELECT count(*) AS tasks,
       count(*) FILTER (WHERE status = 'todo') AS todo,
       count(DISTINCT tenant_id) AS tenants
FROM tasks;
```

Expected output:

```text
 tasks  | todo  | tenants
--------+-------+---------
 100005 | 40002 |       2
(1 row)
```

Your count may be `100005` because the five chapter 03 tasks are still there. The seed added 100,000 more.

Check the size:

```sql
SELECT pg_size_pretty(pg_total_relation_size('tasks')) AS tasks_total_size;
```

Expected output:

```text
 tasks_total_size
------------------
 43 MB
(1 row)
```

Your size may differ slightly. It will grow as you add indexes.

### Checkpoint C

- `tasks` has about 100,000 rows.
- `task_history`, `categories`, and `jobs` exist.
- `tenant_id` has two values.
- `ANALYZE` has run.

Do not continue until this is true.

---

## Part D — Advanced SQL you will actually use

These features are not academic. They replace loops, extra round trips, and application code.

### D1. CTEs

A **CTE** is a named subquery:

```sql
WITH todo AS (
    SELECT owner_id, count(*) AS open_tasks
    FROM tasks
    WHERE status = 'todo' AND deleted_at IS NULL
    GROUP BY owner_id
)
SELECT u.display_name, t.open_tasks
FROM todo t
JOIN users u ON u.id = t.owner_id
ORDER BY t.open_tasks DESC;
```

Expected output:

```text
 display_name | open_tasks
--------------+------------
 Ada L.       |      13334
 Grace Hopper |      13334
 Alan Turing  |      13334
(3 rows)
```

CTEs make complex queries readable. In modern PostgreSQL, a CTE that is used once is usually inlined into the main query. If you need to force materialization, use:

```sql
WITH todo AS MATERIALIZED (
    ...
)
SELECT ...
```

Do not use `MATERIALIZED` by default. It can make queries slower.

### D2. Recursive CTEs

A **recursive CTE** walks a hierarchy. The `categories` table has `parent_id`.

```sql
WITH RECURSIVE tree AS (
    SELECT id, name, parent_id, 1 AS depth
    FROM categories
    WHERE parent_id IS NULL

    UNION ALL

    SELECT c.id, c.name, c.parent_id, t.depth + 1
    FROM categories c
    JOIN tree t ON c.parent_id = t.id
)
SELECT repeat('  ', depth - 1) || name AS label, depth
FROM tree
ORDER BY depth, name;
```

Expected output:

```text
     label     | depth
---------------+-------
 Personal      |     1
 Work          |     1
   Backend     |     2
     Database  |     3
       Indexes |     4
(5 rows)
```

Use recursive CTEs for org charts, category trees, comment threads, and graph walks. Always include a termination condition. A cycle in the data can otherwise loop forever.

### D3. Window functions

A **window function** calculates across related rows without collapsing them.

Top three open tasks per owner:

```sql
SELECT owner_id, rn, title
FROM (
    SELECT owner_id,
           title,
           row_number() OVER (
               PARTITION BY owner_id
               ORDER BY created_at DESC
           ) AS rn
    FROM tasks
    WHERE status = 'todo' AND deleted_at IS NULL
) ranked
WHERE rn <= 3
ORDER BY owner_id, rn;
```

Expected output:

```text
               owner_id               | rn |      title
--------------------------------------+----+------------------
 11111111-1111-4111-8111-111111111111 |  1 | Seed task 6
 11111111-1111-4111-8111-111111111111 |  2 | Seed task 15
 11111111-1111-4111-8111-111111111111 |  3 | Seed task 24
 22222222-2222-4222-8222-222222222222 |  1 | Seed task 4
 22222222-2222-4222-8222-222222222222 |  2 | Seed task 7
 22222222-2222-4222-8222-222222222222 |  3 | Seed task 16
 33333333-3333-4333-8333-333333333333 |  1 | Add error messages
 33333333-3333-4333-8333-333333333333 |  2 | Seed task 5
 33333333-3333-4333-8333-333333333333 |  3 | Seed task 14
(9 rows)
```

Functions to know:

- `row_number()` gives 1, 2, 3 with no ties.
- `rank()` gives 1, 2, 2, 4 for ties.
- `dense_rank()` gives 1, 2, 2, 3 for ties.
- `lag()` and `lead()` look at previous and next rows.
- `sum() OVER (...)` gives a running total.

Window functions are often faster and clearer than a self-join or a loop.

### D4. LATERAL joins

`LATERAL` lets a subquery reference columns from the table before it. This is perfect for "top N per group":

```sql
SELECT p.name AS project, t.title
FROM projects p
CROSS JOIN LATERAL (
    SELECT title
    FROM tasks
    WHERE project_id = p.id
      AND status = 'todo'
      AND deleted_at IS NULL
    ORDER BY created_at DESC
    LIMIT 3
) t
ORDER BY p.name, t.title;
```

Expected output:

```text
     project      |       title
------------------+-------------------
 Compiler rewrite | Add error messages
 Compiler rewrite | Seed task 5
 Compiler rewrite | Seed task 7
 Launch plan      | Seed task 14
 Launch plan      | Seed task 4
 Launch plan      | Seed task 6
(6 rows)
```

Without `LATERAL`, the subquery cannot see `p.id`.

### D5. FILTER and grouping sets

`FILTER` makes conditional aggregates readable:

```sql
SELECT owner_id,
       count(*) AS total,
       count(*) FILTER (WHERE status = 'todo') AS todo,
       count(*) FILTER (WHERE status = 'done') AS done
FROM tasks
GROUP BY owner_id
ORDER BY owner_id;
```

Expected output:

```text
               owner_id               | total | todo  | done
--------------------------------------+-------+-------+------
 11111111-1111-4111-8111-111111111111 | 33334 | 13334 | 3332
 22222222-2222-4222-8222-222222222222 | 33335 | 13334 | 3335
 33333333-3333-4333-8333-333333333333 | 33333 | 13334 | 3333
(3 rows)
```

`GROUPING SETS` returns several groupings in one pass:

```sql
SELECT status, priority, count(*) AS total
FROM tasks
GROUP BY GROUPING SETS ((status), (priority), ())
ORDER BY status NULLS LAST, priority NULLS LAST;
```

Expected output:

```text
   status    | priority | total
-------------+----------+--------
 todo        |          |  40002
 in_progress |          |  30002
 done        |          |  10001
 archived    |          |  20000
             | low      |  40001
             | medium   |  20002
             | high     |  20001
             | urgent   |  20001
             |          | 100005
(9 rows)
```

The row with both columns `NULL` is the grand total. Use `GROUPING(status)` if you need to distinguish a real `NULL` from a subtotal.

### D6. Views and materialized views

A **view** is a saved query. It runs every time you select from it:

```sql
CREATE OR REPLACE VIEW open_tasks AS
SELECT id, owner_id, title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL;

SELECT count(*) AS open_tasks FROM open_tasks;
```

Expected output:

```text
 open_tasks
------------
      40002
(1 row)
```

A **materialized view** stores the result. It is fast to read but stale until you refresh:

```sql
CREATE MATERIALIZED VIEW task_status_counts AS
SELECT status, count(*) AS total
FROM tasks
GROUP BY status;

CREATE UNIQUE INDEX task_status_counts_status_idx
ON task_status_counts (status);

REFRESH MATERIALIZED VIEW CONCURRENTLY task_status_counts;

SELECT status, total FROM task_status_counts ORDER BY status;
```

Expected output:

```text
   status    | total
-------------+--------
 todo        |  40002
 in_progress |  30002
 done        |  10001
 archived    |  20000
(4 rows)
```

`REFRESH MATERIALIZED VIEW CONCURRENTLY` requires a unique index. It also does more work than a plain refresh, but it does not block readers for the whole refresh.

Use a materialized view for expensive dashboards and reports. Do not use it when the data must be real-time.

### D7. Triggers

A **trigger** runs a function automatically when a table changes.

Keep `updated_at` correct:

```sql
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_set_updated_at
BEFORE UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

Test it:

```sql
SELECT updated_at FROM tasks
WHERE id = 'c0000001-0000-4000-8000-000000000001';

UPDATE tasks
SET title = 'Draft launch checklist v2'
WHERE id = 'c0000001-0000-4000-8000-000000000001';

SELECT updated_at FROM tasks
WHERE id = 'c0000001-0000-4000-8000-000000000001';
```

Expected: the second `updated_at` is later than the first.

Write an audit row when status changes:

```sql
CREATE OR REPLACE FUNCTION log_task_status_change()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        INSERT INTO task_history (task_id, old_status, new_status)
        VALUES (NEW.id, OLD.status, NEW.status);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_log_status
AFTER UPDATE OF status ON tasks
FOR EACH ROW EXECUTE FUNCTION log_task_status_change();
```

Test it:

```sql
UPDATE tasks
SET status = 'done'
WHERE id = 'c0000001-0000-4000-8000-000000000001';

SELECT task_id, old_status, new_status
FROM task_history
ORDER BY id DESC
LIMIT 1;
```

Expected output:

```text
               task_id                | old_status | new_status
--------------------------------------+------------+------------
 c0000001-0000-4000-8000-000000000001 | todo       | done
(1 row)
```

Trigger rules:

- `BEFORE` can modify `NEW`.
- `AFTER` sees the committed row and is good for audit.
- `FOR EACH ROW` runs once per changed row.
- A trigger runs inside the same transaction. If it raises an error, the whole statement rolls back.
- Keep triggers small. Heavy work in a trigger slows every write.
- Do not hide core business logic in triggers. Future developers will not see it in the application code.

### D8. Upsert and RETURNING

`INSERT ... ON CONFLICT` is an atomic upsert:

```sql
INSERT INTO users (email, display_name)
VALUES ('ada@example.com', 'Ada L.')
ON CONFLICT (email) DO UPDATE
SET display_name = EXCLUDED.display_name
RETURNING email, display_name;
```

Expected output:

```text
      email      | display_name
-----------------+--------------
 ada@example.com | Ada L.
(1 row)
```

`EXCLUDED` is the row you tried to insert. `RETURNING` gives you the final row without a second query.

Use this for idempotent writes: webhooks, retries, and "create or update" endpoints.

### Checkpoint D

You can:

- Write a CTE and a recursive CTE.
- Use `row_number()` for top N per group.
- Create a materialized view and refresh it concurrently.
- Write a trigger for `updated_at` and an audit table.
- Use `ON CONFLICT` for an idempotent write.

---

## Part E — Indexes: make the planner choose you

An index is a separate data structure that lets PostgreSQL find rows without reading the whole table.

The cost is real: every index must be updated on insert, update, and delete. Index the queries you run, not every column.

### E1. B-tree basics

The default index type is **B-tree**. It supports:

- Equality: `WHERE status = 'todo'`
- Ranges: `WHERE created_at >= ...`
- Sorting: `ORDER BY created_at DESC`
- Prefix matching: `WHERE title LIKE 'Seed%'` in the right collation

A composite index is ordered by its columns:

```sql
CREATE INDEX tasks_owner_status_created_idx
ON tasks (owner_id, status, created_at DESC);
```

This index can help:

- `WHERE owner_id = ...`
- `WHERE owner_id = ... AND status = ...`
- `WHERE owner_id = ... AND status = ... ORDER BY created_at DESC`

It cannot efficiently help a query that filters only on `status` or only on `created_at`. The leading column matters.

### E2. Measure a slow query

This query returns the 20 newest open tasks:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

On the test database, before adding an index, the plan looked like this (trimmed):

```text
Limit  (cost=4193.17..4193.22 rows=20 width=39)
       (actual time=87.887..87.891 rows=20.00 loops=1)
  Buffers: shared hit=2271
  ->  Sort  (cost=4193.17..4292.25 rows=39635 width=39)
            (actual time=87.884..87.885 rows=20.00 loops=1)
        Sort Key: created_at DESC
        Sort Method: top-N heapsort  Memory: 26kB
        ->  Bitmap Heap Scan on tasks  (cost=420.06..3138.49 rows=39635 width=39)
                                        (actual time=3.339..78.528 rows=40002.00 loops=1)
              Recheck Cond: (status = 'todo'::task_status)
              Filter: (deleted_at IS NULL)
              Heap Blocks: exact=2223
              ->  Bitmap Index Scan on tasks_project_status_idx
                  (cost=0.00..410.15 rows=39635 width=0)
                  (actual time=2.757..2.757 rows=40002.00 loops=1)
                    Index Cond: (status = 'todo'::task_status)
Execution Time: 88.408 ms
```

PostgreSQL 18 may use a bitmap scan on the existing `(project_id, status)` index. Older versions may choose a sequential scan instead. The important part is the same: the query reads about 40,000 rows and sorts them.

Read the story:

- PostgreSQL found about 40,000 matching rows.
- It sorted all of them to get the top 20.
- It read 2,223 heap blocks.
- Total time: about 88 ms.

The existing `(project_id, status)` index may help find rows on PostgreSQL 18, but it does not provide the `created_at` order. PostgreSQL still has to sort.

Now add an index that matches the query exactly:

```sql
CREATE INDEX tasks_status_created_idx
ON tasks (status, created_at DESC)
WHERE deleted_at IS NULL;
```

Run the same `EXPLAIN`:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

Expected plan (trimmed):

```text
Limit  (cost=0.42..5.35 rows=20 width=39)
       (actual time=0.127..0.137 rows=20.00 loops=1)
  Buffers: shared hit=2 read=3
  ->  Index Scan using tasks_status_created_idx on tasks
      (cost=0.42..9784.95 rows=39635 width=39)
      (actual time=0.123..0.131 rows=20.00 loops=1)
        Index Cond: (status = 'todo'::task_status)
Execution Time: 0.201 ms
```

What changed:

- No `Sort`. The index already stores rows in `created_at DESC` order.
- No `Bitmap Heap Scan` over 2,223 blocks. PostgreSQL reads only the rows it needs.
- Execution time dropped from about 88 ms to about 0.2 ms on this machine.

The `WHERE deleted_at IS NULL` makes this a **partial index**. It is smaller than a full index and only covers rows the query can use.

The partial index is used only when the query includes a predicate that matches the index predicate. If you query deleted rows too, you need a different index.

### E3. Composite index for a filtered list

Now filter by owner as well:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, created_at
FROM tasks
WHERE owner_id = '11111111-1111-4111-8111-111111111111'
  AND status = 'todo'
  AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

With only the status index, the plan may use it and then filter by owner:

```text
Index Scan using tasks_status_created_idx on tasks
  Index Cond: (status = 'todo'::task_status)
  Filter: (owner_id = '11111111-1111-4111-8111-111111111111'::uuid)
  Rows Removed by Filter: 41
```

Add the composite index:

```sql
CREATE INDEX tasks_owner_status_created_idx
ON tasks (owner_id, status, created_at DESC)
WHERE deleted_at IS NULL;
```

Run the query again. The plan should use the new index and show both conditions in `Index Cond`:

```text
Index Scan using tasks_owner_status_created_idx on tasks
  Index Cond: ((owner_id = '11111111-1111-4111-8111-111111111111'::uuid)
               AND (status = 'todo'::task_status))
```

`Rows Removed by Filter` disappears. That is the signal you want: the index is doing the filtering, not the executor.

On this small owner subset the time difference is tiny. The value shows up when the table is larger and the filter removes many more rows.

### E4. Covering indexes and index-only scans

A normal index scan finds a row in the index, then visits the table to get the other columns.

If the index contains every column the query needs, PostgreSQL can answer from the index alone. This is an **index-only scan**.

Add `title` to the index as an included column:

```sql
CREATE INDEX tasks_status_covering_idx
ON tasks (status, created_at DESC)
INCLUDE (title)
WHERE deleted_at IS NULL;

VACUUM (ANALYZE) tasks;
```

Run:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

Expected plan (trimmed):

```text
Limit  (cost=0.42..1.26 rows=20 width=23)
       (actual time=0.697..0.706 rows=20.00 loops=1)
  ->  Index Only Scan using tasks_status_covering_idx on tasks
      (cost=0.42..1656.46 rows=39545 width=23)
      (actual time=0.691..0.696 rows=20.00 loops=1)
        Index Cond: (status = 'todo'::task_status)
        Heap Fetches: 0
Execution Time: 0.793 ms
```

`Heap Fetches: 0` means PostgreSQL did not visit the table. That is the goal.

Why run `VACUUM` first? An index-only scan still needs to know whether each row version is visible. The visibility map tracks that. `VACUUM` updates it. If `Heap Fetches` is high, run `VACUUM` and try again.

Covering indexes are not free. They are wider, use more disk, and slow down writes. Use them for hot read queries, not every query.

### E5. Expression indexes

This query cannot use a normal index on `title`:

```sql
SELECT id, title
FROM tasks
WHERE lower(title) = 'seed task 99997';
```

Before the expression index, PostgreSQL scans the whole table:

```text
Seq Scan on tasks  (cost=0.00..3723.07 rows=500 width=31)
                   (actual time=106.282..106.288 rows=1.00 loops=1)
  Filter: (lower(title) = 'seed task 99997'::text)
  Rows Removed by Filter: 100004
Execution Time: 107.194 ms
```

Create an index on the expression:

```sql
CREATE INDEX tasks_title_lower_idx ON tasks (lower(title));
```

Run the query again:

```text
Bitmap Heap Scan on tasks  (cost=12.29..1212.40 rows=500 width=31)
                           (actual time=1.132..1.134 rows=1.00 loops=1)
  Recheck Cond: (lower(title) = 'seed task 99997'::text)
  ->  Bitmap Index Scan on tasks_title_lower_idx
      (cost=0.00..12.17 rows=500 width=0)
      (actual time=0.749..0.749 rows=1.00 loops=1)
        Index Cond: (lower(title) = 'seed task 99997'::text)
Execution Time: 1.748 ms
```

The query must use the same expression. `WHERE title = 'Seed task 99997'` will not use `lower(title)` index.

Expression indexes are ideal for case-insensitive lookups, normalized emails, and computed values.

### E6. Partial indexes

A partial index covers only rows that match a predicate:

```sql
CREATE INDEX tasks_open_created_idx
ON tasks (created_at DESC)
WHERE status = 'todo' AND deleted_at IS NULL;
```

This index is smaller and cheaper to maintain than a full index. It is useful when:

- Most queries only touch a small subset.
- The subset is stable and easy to express.
- The predicate is always included in queries.

It is not useful if the query does not include the predicate. PostgreSQL will not use a partial index to answer a query that could return rows outside the partial set.

### E7. Index types

| Type | Good for | Avoid for |
|---|---|---|
| **B-tree** | Equality, ranges, sorting, most queries. | Values with no useful order. |
| **GIN** | `jsonb`, arrays, full-text search, many-to-many containment. | Simple equality on a scalar; range queries. |
| **GiST** | Geometry, ranges, exclusion constraints, nearest-neighbor. | Simple scalar equality. |
| **BRIN** | Very large, append-only tables with natural order, such as time-series. | Random point lookups. |
| **Hash** | Equality only. | Range or sort. B-tree is usually a better default. |

A GIN example on `jsonb`:

```sql
CREATE INDEX tasks_metadata_gin_idx ON tasks USING GIN (metadata);

UPDATE tasks
SET metadata = '{"source":"seed","important":true}'::jsonb
WHERE title = 'Seed task 1';

EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title
FROM tasks
WHERE metadata @> '{"important": true}'::jsonb;
```

Expected plan (trimmed):

```text
Bitmap Heap Scan on tasks  (cost=74.89..78.90 rows=1 width=31)
                           (actual time=0.509..0.510 rows=1.00 loops=1)
  Recheck Cond: (metadata @> '{"important": true}'::jsonb)
  ->  Bitmap Index Scan on tasks_metadata_gin_idx
      (cost=0.00..74.89 rows=1 width=0)
      (actual time=0.040..0.040 rows=1.00 loops=1)
        Index Cond: (metadata @> '{"important": true}'::jsonb)
Execution Time: 1.032 ms
```

BRIN is worth knowing for append-only data:

```sql
CREATE INDEX tasks_created_brin_idx ON tasks USING BRIN (created_at);
```

A BRIN index stores min/max summaries for blocks. It is tiny compared with a B-tree. It works when values correlate with physical row order, such as `created_at` in an append-only table. It is a poor fit for random updates.

### E8. Creating indexes safely

On a production table, `CREATE INDEX` takes a lock that blocks writes for the whole build. Use `CREATE INDEX CONCURRENTLY` instead:

```sql
CREATE INDEX CONCURRENTLY tasks_priority_score_idx
ON tasks (priority_score);
```

Expected output:

```text
CREATE INDEX
```

`CONCURRENTLY` is slower and does more work, but it allows reads and writes while it builds.

It has rules:

- It cannot run inside a transaction block.
- It can fail and leave an invalid index.
- It takes longer on a busy table.
- It still needs disk space for the new index.

Test the transaction rule:

```sql
BEGIN;
CREATE INDEX CONCURRENTLY tasks_bad_idx ON tasks (priority);
```

Expected error:

```text
ERROR:  CREATE INDEX CONCURRENTLY cannot run inside a transaction block
```

End the aborted transaction:

```sql
ROLLBACK;
```

If a concurrent build fails, check for invalid indexes:

```sql
SELECT indexrelid::regclass AS index_name, indisvalid
FROM pg_index
WHERE indrelid = 'tasks'::regclass
ORDER BY indexrelid::regclass::text;
```

Drop the invalid index and rebuild:

```sql
DROP INDEX CONCURRENTLY tasks_bad_idx;
```

`REINDEX CONCURRENTLY` rebuilds an existing index without blocking writes:

```sql
REINDEX INDEX CONCURRENTLY tasks_status_created_idx;
```

### E9. Index hygiene

Indexes cost write performance. Find indexes that are not earning their keep:

```sql
SELECT relname,
       indexrelname,
       idx_scan,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
WHERE relname = 'tasks'
ORDER BY idx_scan, indexrelname;
```

Expected output (your counts will differ):

```text
 relname |          indexrelname          | idx_scan |  size
---------+--------------------------------+----------+--------
 tasks   | tasks_owner_created_idx        |        1 | 6096 kB
 tasks   | tasks_owner_status_created_idx |        1 | 4880 kB
 tasks   | tasks_status_covering_idx      |        1 | 4864 kB
 tasks   | tasks_title_lower_idx          |        1 | 3104 kB
 tasks   | tasks_status_created_idx       |        2 | 3104 kB
 tasks   | tasks_project_status_idx       |       21 | 656 kB
 tasks   | tasks_pkey                     |       26 | 4424 kB
(7 rows)
```

Your list will also include `tasks_open_created_idx`, `tasks_metadata_gin_idx`, `tasks_created_brin_idx`, and `tasks_priority_score_idx` if you followed every step. The exact `idx_scan` counts depend on which queries you have run.

`idx_scan = 0` after a representative workload is a candidate for review. But do not drop blindly:

- A unique index may enforce a constraint even if it is never scanned.
- A rare monthly report may still need the index.
- Statistics reset on restart unless you use a persistent stats system.
- Dropping an index can make a query much slower.

Check table and index sizes:

```sql
SELECT relname,
       pg_size_pretty(pg_total_relation_size(relid)) AS total_size
FROM pg_catalog.pg_statio_user_tables
ORDER BY pg_total_relation_size(relid) DESC
LIMIT 5;
```

Expected output (your sizes will differ):

```text
      relname       | total_size
--------------------+------------
 tasks              | 43 MB
 users              | 64 kB
 projects           | 48 kB
 task_status_counts | 32 kB
 categories         | 32 kB
(5 rows)
```

### E10. The tiny-table trap

The planner is allowed to ignore an index. That is correct behavior, not a bug.

Create an index on `users`:

```sql
CREATE INDEX users_email_lower_idx ON users (lower(email));

EXPLAIN (ANALYZE, BUFFERS)
SELECT id, email FROM users WHERE lower(email) = 'ada@example.com';
```

Expected plan:

```text
Seq Scan on users  (cost=0.00..1.06 rows=1 width=34)
                   (actual time=0.021..0.023 rows=1.00 loops=1)
  Filter: (lower(email) = 'ada@example.com'::text)
  Rows Removed by Filter: 3
Execution Time: 0.793 ms
```

With four rows, reading the whole table is cheaper than walking an index. The index will be used when the table grows and the query becomes selective.

Do not force the planner with `enable_seqscan = off` in production. Use it only to test a hypothesis.

### Checkpoint E

You can:

- Explain why the status query was slow.
- Add a partial index that removes the sort.
- Add a composite index that removes `Rows Removed by Filter`.
- Add a covering index and see `Heap Fetches: 0`.
- Add an expression index for `lower(title)`.
- Explain why a tiny table still uses a sequential scan.

---

## Part F — EXPLAIN: read the plan

`EXPLAIN` is the most important PostgreSQL skill in this chapter. It turns "the query is slow" into "the query reads 40,000 rows and sorts them."

### F1. EXPLAIN vs EXPLAIN ANALYZE

| Command | Runs the query? | Shows estimates? | Shows actual time? |
|---|---|---|---|
| `EXPLAIN` | No | Yes | No |
| `EXPLAIN ANALYZE` | Yes | Yes | Yes |
| `EXPLAIN (ANALYZE, BUFFERS)` | Yes | Yes | Yes, plus buffer usage |

Use `EXPLAIN` first. Use `EXPLAIN ANALYZE` when you need to know what actually happened.

`EXPLAIN ANALYZE` executes the statement. On an `UPDATE` or `DELETE`, that changes data. Wrap it in a transaction and roll back:

```sql
BEGIN;
EXPLAIN (ANALYZE, BUFFERS)
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
ROLLBACK;
```

Expected plan (trimmed):

```text
Update on tasks  (cost=0.42..8.44 rows=0 width=0)
                 (actual time=9.498..9.501 rows=0.00 loops=1)
  Buffers: shared hit=23 dirtied=1
  ->  Index Scan using tasks_pkey on tasks
      (cost=0.42..8.44 rows=1 width=10)
      (actual time=0.771..0.782 rows=1.00 loops=1)
        Index Cond: (id = 'c0000002-0000-4000-8000-000000000002'::uuid)
Execution Time: 14.996 ms
ROLLBACK
```

The `ROLLBACK` is essential. Without it, the update would commit.

### F2. How to read a plan

Read the tree from the inside out. The most indented node runs first.

Example:

```text
Limit  (cost=0.42..5.35 rows=20 width=39)
       (actual time=0.127..0.137 rows=20.00 loops=1)
  ->  Index Scan using tasks_status_created_idx on tasks
      (cost=0.42..9784.95 rows=39635 width=39)
      (actual time=0.123..0.131 rows=20.00 loops=1)
        Index Cond: (status = 'todo'::task_status)
```

- `cost=0.42..9784.95`: estimated startup cost and total cost.
- `rows=39635`: estimated rows.
- `width=39`: estimated average row width in bytes.
- `actual time=0.123..0.131`: actual startup and total time in milliseconds.
- `rows=20.00`: actual rows returned.
- `loops=1`: how many times this node ran.
- `Index Cond`: the condition the index used.
- `Filter`: a condition applied after the index.
- `Rows Removed by Filter`: rows the index returned but the filter rejected.
- `Buffers: shared hit=... read=...`: pages found in cache vs read from disk.

### F3. Scan types

| Scan | What it does | When it is good |
|---|---|---|
| **Seq Scan** | Reads every row. | Small tables; queries that need most rows. |
| **Index Scan** | Walks the index and fetches matching rows. | Selective queries; `ORDER BY` that matches the index. |
| **Index Only Scan** | Answers from the index alone. | Covering index; visibility map is up to date. |
| **Bitmap Index Scan + Bitmap Heap Scan** | Builds a bitmap of matches, then reads heap pages in physical order. | Many matching rows; avoids random I/O. Loses ordering. |

`Bitmap Heap Scan` often appears with a `Recheck Cond`. That is normal. The bitmap is approximate for some index types, so PostgreSQL rechecks the condition.

### F4. Join types

| Join | What it does | When it is good |
|---|---|---|
| **Nested Loop** | For each outer row, scan the inner side. | Small outer side; inner side has an index. |
| **Hash Join** | Builds a hash table from one side, probes with the other. | Large, unsorted inputs; equality joins. |
| **Merge Join** | Sorts both sides, then merges. | Both sides already sorted; large joins. |

If you see `Nested Loop` with `loops=100000`, check the inner side. It may be missing an index.

### F5. Sort and memory

A sort can be in memory or on disk:

```text
Sort Method: top-N heapsort  Memory: 26kB
```

`top-N heapsort` is good for `ORDER BY ... LIMIT n`. It keeps only the top N rows.

```text
Sort Method: external merge  Disk: 8192kB
```

This means the sort spilled to disk. Increase `work_mem` for that query, or add an index that provides the order.

`work_mem` is per sort or hash operation, not per connection. A complex query can use several multiples of it. Do not set it to a huge value globally.

### F6. Statistics and misestimates

The planner estimates rows from statistics. See them with:

```sql
SELECT attname, n_distinct, correlation
FROM pg_stats
WHERE tablename = 'tasks' AND attname IN ('status', 'owner_id', 'created_at')
ORDER BY attname;
```

Expected output (your numbers will differ):

```text
  attname   | n_distinct | correlation
------------+------------+-------------
 created_at |         -1 |  -0.9999996
 owner_id   |          3 |   0.3319216
 status     |          4 |  0.29869074
(3 rows)
```

- `n_distinct = -1` means the number of distinct values is growing with the table, which is typical for timestamps.
- `correlation` near `1` or `-1` means physical row order is strongly correlated with the column order. The sign shows the direction. BRIN indexes love this.
- `correlation` near `0` means the values are scattered.

If estimated rows are wildly different from actual rows, run:

```sql
ANALYZE tasks;
```

Then run `EXPLAIN` again.

For correlated columns, PostgreSQL assumes independence. If `city` and `postal_code` are correlated, estimates can be wrong. `CREATE STATISTICS` can help:

```sql
CREATE STATISTICS tasks_status_priority_stats (dependencies)
ON status, priority FROM tasks;

ANALYZE tasks;
```

That is an advanced tool. Use it when you have evidence of a misestimate.

### F7. Plan red flags

| Signal | Likely cause | Fix |
|---|---|---|
| `Seq Scan` on a large table with a selective filter | Missing index. | Add an index that matches the filter. |
| `Rows Removed by Filter` is huge | Index is not selective enough. | Composite or partial index. |
| `Sort` before `LIMIT` | No index provides the order. | Index the sort columns in the same order. |
| `Nested Loop` with high `loops` | Missing index on the inner side. | Add an index on the join key. |
| `external merge Disk` | `work_mem` too low. | Raise `work_mem` for the query or add an index. |
| `Heap Fetches` is high on an index-only scan | Visibility map is stale. | `VACUUM` the table. |
| Estimated rows 100x actual | Stale or insufficient statistics. | `ANALYZE`; consider `CREATE STATISTICS`. |
| `Filter` on a column you indexed | Expression mismatch or wrong column order. | Match the index expression and leading columns. |

### F8. EXPLAIN checklist

When a query is slow:

1. Run `EXPLAIN (ANALYZE, BUFFERS)`.
2. Find the node with the largest actual time.
3. Check whether it reads more rows than it returns.
4. Check whether a sort could be removed by an index.
5. Check whether the estimate is close to actual.
6. Add one index or rewrite one condition.
7. Run it again. Compare.

Change one thing at a time. Otherwise you will not know what helped.

### Checkpoint F

You can:

- Explain the difference between `EXPLAIN` and `EXPLAIN ANALYZE`.
- Read `cost`, `rows`, `actual time`, `loops`, and `Buffers`.
- Identify a sequential scan, index scan, index-only scan, and bitmap scan.
- Explain why a sort appears before a `LIMIT`.
- Explain what `Heap Fetches` means.

---

## Part G — Transactions and isolation

A transaction groups statements. Isolation controls what concurrent transactions see.

### G1. BEGIN, COMMIT, ROLLBACK, and savepoints

```sql
BEGIN;
UPDATE tasks SET title = 'Savepoint base'
WHERE id = 'c0000001-0000-4000-8000-000000000001';
SAVEPOINT sp1;
UPDATE tasks SET title = 'Savepoint changed'
WHERE id = 'c0000001-0000-4000-8000-000000000001';
ROLLBACK TO sp1;
COMMIT;
```

Expected output:

```text
BEGIN
UPDATE 1
SAVEPOINT
UPDATE 1
ROLLBACK
COMMIT
```

After the commit, the title is `Savepoint base`. The second update was rolled back to the savepoint.

Savepoints are useful for partial recovery inside a larger transaction. They are not a substitute for a clean transaction boundary.

### G2. Isolation levels

| Level | Sees | Allows | Use when |
|---|---|---|---|
| **Read Uncommitted** | Treated as Read Committed in PostgreSQL. | No dirty reads. | Never needed in PostgreSQL. |
| **Read Committed** | A new snapshot for each statement. | Non-repeatable reads, phantom reads. | Default; most web requests. |
| **Repeatable Read** | One snapshot for the whole transaction. | Serialization failures on concurrent updates. | Reports that must be consistent. |
| **Serializable** | One snapshot plus serialization checks. | Serialization failures; retry required. | Critical invariants, money, inventory. |

Set the level:

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
-- statements
COMMIT;
```

Or:

```sql
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
```

### G3. Read Committed demo

Open two terminals. In both, connect:

```powershell
docker compose exec db psql -U taskapi -d taskapi
```

The exact counts below assume you ran the trigger example in Part D, which changed one task to `done`. If your counts differ by a few, that is expected. Focus on whether the two counts change.

Terminal 1:

```sql
BEGIN;
SELECT count(*) AS before_count FROM tasks WHERE status = 'todo';
SELECT pg_sleep(3);
SELECT count(*) AS after_count FROM tasks WHERE status = 'todo';
COMMIT;
```

Terminal 2, while terminal 1 sleeps:

```sql
UPDATE tasks
SET status = 'done'
WHERE id = (
    SELECT id FROM tasks
    WHERE status = 'todo'
    LIMIT 1
);
```

Expected terminal 1 output on the test database:

```text
 before_count
--------------
        40001
(1 row)

 after_count
-------------
        40000
(1 row)
```

The two statements saw different snapshots. That is Read Committed: each statement gets a fresh view.

### G4. Repeatable Read demo

Run the same experiment, but start terminal 1 with:

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
```

Expected output:

```text
 before_count
--------------
        40000
(1 row)

 after_count
-------------
        40000
(1 row)
```

The transaction sees one snapshot for its whole life. The update in terminal 2 is invisible until the transaction ends.

### G5. Lost update

A lost update happens when two transactions read the same value and both write based on it.

Set a counter:

```sql
UPDATE tasks SET priority_score = 0
WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Terminal 1:

```sql
BEGIN;
SELECT priority_score AS read_value
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(3);
UPDATE tasks
SET priority_score = 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2, at the same time:

```sql
BEGIN;
SELECT priority_score AS read_value
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(3);
UPDATE tasks
SET priority_score = 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Both read `0`. Both write `1`. Final value:

```sql
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Expected output:

```text
 priority_score
----------------
              1
(1 row)
```

One increment disappeared. This is the classic lost update.

The fix: lock the row before reading it.

Terminal 1:

```sql
BEGIN;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002'
FOR UPDATE;
SELECT pg_sleep(3);
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2:

```sql
BEGIN;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002'
FOR UPDATE;
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2 waits at `FOR UPDATE` until terminal 1 commits. Then it reads the updated value (`1`) and increments to `2`.

Expected final value:

```text
 priority_score
----------------
              2
(1 row)
```

`FOR UPDATE` is **pessimistic locking**: you assume a conflict and block early. Keep the locked section short. Do not hold a row lock while waiting for a user or calling a slow API.

### G6. Optimistic locking

An alternative is a version column:

```sql
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 0;
```

Update with the expected version:

```sql
UPDATE tasks
SET title = 'Optimistic A', version = version + 1
WHERE id = 'c0000003-0000-4000-8000-000000000003'
  AND version = 0;
```

Expected:

```text
UPDATE 1
```

A second client that still has version `0` tries:

```sql
UPDATE tasks
SET title = 'Optimistic B', version = version + 1
WHERE id = 'c0000003-0000-4000-8000-000000000003'
  AND version = 0;
```

Expected:

```text
UPDATE 0
```

Zero rows updated means someone else changed the row. The application reloads, merges, and retries.

Optimistic locking is good for low-contention edits. Pessimistic locking is better when conflicts are frequent and retries are expensive.

### G7. Serialization failure and retry

Under `SERIALIZABLE`, PostgreSQL may abort a transaction to preserve correctness.

Terminal 1:

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(2);
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2:

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

One transaction can fail with:

```text
ERROR:  could not serialize access due to concurrent update
```

That is not a bug. It is PostgreSQL refusing to produce a result that could not have happened serially.

The application must:

1. Catch SQLSTATE `40001`.
2. Roll back.
3. Retry the whole transaction with a small random delay.
4. Give up after a limit.

Do not retry forever. Do not retry only the failed statement; retry the whole transaction.

### G8. Which isolation level should you use?

Start with **Read Committed**. It is the default and is enough for most CRUD endpoints.

Use **Repeatable Read** for reports that need a consistent snapshot across several queries.

Use **Serializable** for invariants that must be true across multiple rows, such as:

- Inventory cannot go below zero.
- A seat cannot be double-booked.
- A ledger must balance.
- A username must be unique across a complex workflow.

Serializable is not free. It can abort transactions under contention. Design for retries.

### Checkpoint G

You can:

- Explain Read Committed vs Repeatable Read.
- Reproduce a lost update.
- Fix it with `FOR UPDATE`.
- Explain optimistic locking.
- Recognize a serialization failure and retry the transaction.

---

## Part H — Locks and concurrency

PostgreSQL locks are mostly automatic. You need to know when it takes locks and how to avoid waiting forever.

### H1. Row lock modes

| Mode | Taken by | Conflicts with |
|---|---|---|
| `FOR UPDATE` | `SELECT ... FOR UPDATE` | Other `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE`, `FOR KEY SHARE`, and writes. |
| `FOR NO KEY UPDATE` | `UPDATE` that does not change a key. | `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE`, `FOR KEY SHARE`. |
| `FOR SHARE` | `SELECT ... FOR SHARE` | `FOR UPDATE`, `FOR NO KEY UPDATE`, and writes. |
| `FOR KEY SHARE` | `SELECT ... FOR KEY SHARE`; foreign key checks. | `FOR UPDATE` and key-changing updates. |

For application code, `FOR UPDATE` is the common choice.

`NOWAIT` fails immediately instead of waiting:

```sql
SELECT id FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE NOWAIT;
```

`SKIP LOCKED` skips rows that are already locked:

```sql
SELECT id FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

### H2. SKIP LOCKED as a job queue

`SKIP LOCKED` is the standard PostgreSQL pattern for a simple job queue.

Terminal 1 locks job 1:

```sql
BEGIN;
SELECT id, status
FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE;
SELECT pg_sleep(4);
COMMIT;
```

Terminal 2 asks for the next job:

```sql
SELECT id, status
FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

Expected terminal 2 output:

```text
 id | status
----+---------
  2 | pending
(1 row)
```

Terminal 2 did not wait for job 1. It skipped the locked row and took job 2.

A worker can use:

```sql
BEGIN;

WITH next_job AS (
    SELECT id
    FROM jobs
    WHERE status = 'pending'
    ORDER BY id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
UPDATE jobs
SET status = 'running'
WHERE id IN (SELECT id FROM next_job)
RETURNING id;

COMMIT;
```

Rules for this pattern:

- Keep the transaction short.
- Mark the job `running` in the same transaction that locks it.
- On success, mark `done`.
- On failure, mark `failed` or return it to `pending` with a retry count.
- Add a visibility timeout so a crashed worker does not leave a job `running` forever.
- Do not use `SKIP LOCKED` when every row must be processed in strict order.

### H3. Deadlocks

A deadlock happens when two transactions each hold a lock the other needs.

Both sessions target the same first two task IDs. The subqueries make the example reproducible without hardcoding UUIDs.

Terminal 1:

```sql
BEGIN;
UPDATE tasks SET title = 'Deadlock A1'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'Deadlock A2'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
COMMIT;
```

Terminal 2, at the same time:

```sql
BEGIN;
UPDATE tasks SET title = 'Deadlock B1'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'Deadlock B2'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
COMMIT;
```

One transaction fails with:

```text
ERROR:  deadlock detected
DETAIL:  Process 29424 waits for ShareLock on transaction 964;
         blocked by process 28084.
         Process 28084 waits for ShareLock on transaction 963;
         blocked by process 29424.
HINT:  See server log for query details.
CONTEXT:  while locking tuple (714,21) in relation "tasks"
ROLLBACK
```

The other transaction commits.

How to prevent deadlocks:

- Lock rows in a consistent order.
- Keep transactions short.
- Avoid user interaction while holding locks.
- Use one transaction per logical unit of work.
- Retry deadlock victims (SQLSTATE `40P01`).

Consistent order example: if you must update two tasks, always update the one with the smaller UUID first. Both transactions then wait in the same direction instead of forming a cycle.

### H4. Table locks and DDL

DDL takes stronger locks than DML:

- `ALTER TABLE` usually takes `ACCESS EXCLUSIVE`.
- `CREATE INDEX` (without `CONCURRENTLY`) blocks writes.
- `DROP TABLE` takes `ACCESS EXCLUSIVE`.
- `TRUNCATE` takes `ACCESS EXCLUSIVE`.

An `ACCESS EXCLUSIVE` lock waits for all readers and writers to finish. A long-running query can block your migration. Your migration can then block every new query behind it.

Use:

```sql
SET lock_timeout = '2s';
```

Then run the DDL. If it cannot get the lock, it fails quickly instead of blocking the whole application.

For indexes, use `CREATE INDEX CONCURRENTLY`. For table rewrites, use a migration tool and a maintenance window, or an online tool such as `pg_repack`.

### H5. Advisory locks

Advisory locks are application-level locks identified by a number:

```sql
SELECT pg_advisory_lock(42);
SELECT pg_advisory_unlock(42);
```

Expected output:

```text
 pg_advisory_lock
------------------

(1 row)

 pg_advisory_unlock
--------------------
 t
(1 row)
```

Use them for:

- Only one worker should run a cleanup job.
- Only one process should rebuild a cache.
- A coarse lock around an external resource.

Do not use them as a replacement for row locks. They do not protect rows automatically. You must use the same key everywhere.

There is also a transaction-level form:

```sql
SELECT pg_advisory_xact_lock(42);
```

It releases automatically at commit or rollback.

### H6. Lock monitoring

See blocked sessions:

```sql
SELECT pid,
       pg_blocking_pids(pid) AS blocked_by,
       left(query, 60) AS query
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0;
```

See locks on a table:

```sql
SELECT locktype,
       relation::regclass AS relation,
       mode,
       granted,
       pid
FROM pg_locks
WHERE relation = 'tasks'::regclass
ORDER BY pid, mode;
```

If a session is idle in transaction, it may be holding locks while doing nothing. Find it:

```sql
SELECT pid, state, now() - xact_start AS transaction_age, left(query, 60)
FROM pg_stat_activity
WHERE state = 'idle in transaction'
ORDER BY transaction_age DESC;
```

### H7. Timeouts

Set timeouts so one bad query cannot hold resources forever:

```sql
SET statement_timeout = '5s';
SET lock_timeout = '2s';
SET idle_in_transaction_session_timeout = '30s';
```

Test `statement_timeout`:

```sql
SET statement_timeout = '100ms';
SELECT pg_sleep(1);
```

Expected error:

```text
ERROR:  canceling statement due to statement timeout
```

Reset the timeout for your session:

```sql
RESET statement_timeout;
```

In production, set defaults per role:

```sql
ALTER ROLE app_rw SET statement_timeout = '5s';
ALTER ROLE app_rw SET idle_in_transaction_session_timeout = '30s';
```

Be careful with long-running analytics. Give the analytics role a larger timeout, or run reports on a replica.

### Checkpoint H

You can:

- Explain the difference between `FOR UPDATE` and `SKIP LOCKED`.
- Reproduce a deadlock.
- Explain how lock ordering prevents deadlocks.
- Set `statement_timeout` and `lock_timeout`.
- Find blocked sessions with `pg_blocking_pids`.

---

## Part I — Operations

You do not need to be a database administrator to operate PostgreSQL well. You need a small set of queries and habits.

### I1. What to monitor

At minimum:

- Active connections and connection saturation.
- Long-running queries.
- Locks and blocked queries.
- Cache hit ratio.
- Disk usage for data, WAL, and backups.
- Autovacuum activity and dead tuples.
- Replication lag, if you have replicas.
- Error rate and slow query count.

### I2. `pg_stat_activity`

See current sessions:

```sql
SELECT pid,
       usename,
       state,
       wait_event_type,
       wait_event,
       now() - query_start AS query_age,
       left(query, 80) AS query
FROM pg_stat_activity
WHERE datname = current_database()
ORDER BY query_age DESC NULLS LAST
LIMIT 10;
```

Important states:

- `active`: running a query.
- `idle`: connected, not running anything.
- `idle in transaction`: inside a transaction but not running a query. This is often a bug.
- `idle in transaction (aborted)`: a failed transaction that was not rolled back.

Cancel a query:

```sql
SELECT pg_cancel_backend(pid);
```

Terminate a connection:

```sql
SELECT pg_terminate_backend(pid);
```

`pg_cancel_backend` is gentler. `pg_terminate_backend` closes the connection and should be used carefully.

### I3. `pg_stat_statements`

`pg_stat_statements` aggregates query performance. It requires `shared_preload_libraries` and a restart.

For Docker Compose, add this to the `db` service:

```yaml
services:
  db:
    image: postgres:18
    command:
      - postgres
      - -c
      - shared_preload_libraries=pg_stat_statements
```

Then restart:

```powershell
docker compose up -d db
```

Create the extension:

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

Find the queries that consume the most time:

```sql
SELECT calls,
       round(total_exec_time::numeric, 2) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       rows,
       left(query, 80) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

Expected output shape:

```text
 calls | total_ms | mean_ms |  rows  |                     query
-------+----------+---------+--------+-----------------------------------------------
     2 |   694.93 |  347.46 |      1 | CREATE EXTENSION IF NOT EXISTS pg_stat_st...
     1 |     2.70 |    2.70 |      1 | SELECT calls, round(total_exec_time::numer...
     1 |     0.02 |    0.02 |      1 | SHOW shared_preload_libraries
(3 rows)
```

Your queries will be different. The point is to sort by `total_exec_time`, not by a single slow run.

On PostgreSQL 12 and older, the columns are named `total_time` and `mean_time` instead of `total_exec_time` and `mean_exec_time`.

Reset statistics after a deployment or before a benchmark:

```sql
SELECT pg_stat_statements_reset();
```

`pg_stat_statements` adds some overhead. It is usually worth it.

### I4. Table and index statistics

Table activity:

```sql
SELECT relname,
       seq_scan,
       idx_scan,
       n_live_tup,
       n_dead_tup,
       last_autovacuum,
       last_autoanalyze
FROM pg_stat_user_tables
WHERE relname = 'tasks';
```

Expected output shape:

```text
 relname | seq_scan | idx_scan | n_live_tup | n_dead_tup | last_autovacuum | last_autoanalyze
---------+----------+----------+------------+------------+-----------------+------------------
 tasks   |       29 |       24 |     100005 |          5 |                 |
(1 row)
```

I/O activity:

```sql
SELECT relname,
       heap_blks_read,
       heap_blks_hit,
       idx_blks_read,
       idx_blks_hit
FROM pg_statio_user_tables
WHERE relname = 'tasks';
```

Expected output shape:

```text
 relname | heap_blks_read | heap_blks_hit | idx_blks_read | idx_blks_hit
---------+----------------+---------------+---------------+--------------
 tasks   |           2227 |        353459 |           537 |       731048
(1 row)
```

A high `seq_scan` count on a large table is a hint, not proof. It may be a legitimate reporting query. Pair it with `EXPLAIN`.

Cache hit ratio for the database:

```sql
SELECT datname,
       blks_read,
       blks_hit,
       round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 2) AS cache_hit_pct
FROM pg_stat_database
WHERE datname = current_database();
```

Expected output shape:

```text
  datname   | blks_read | blks_hit | cache_hit_pct
------------+-----------+----------+---------------
 taskapi    |      3493 |  1766127 |         99.80
(1 row)
```

A high cache hit ratio is good, but it does not prove queries are fast. A bad plan can hit the cache and still do too much work.

### I5. VACUUM, ANALYZE, and bloat

`VACUUM` reclaims dead tuples. `ANALYZE` refreshes statistics.

```sql
VACUUM (ANALYZE) tasks;
```

Expected output:

```text
VACUUM
```

`VACUUM` does not shrink the table file. It marks space as reusable. `VACUUM FULL` rewrites the table and takes an `ACCESS EXCLUSIVE` lock. Do not run `VACUUM FULL` on a busy production table without a plan.

`REINDEX` rebuilds an index:

```sql
REINDEX INDEX CONCURRENTLY tasks_status_created_idx;
```

Expected output:

```text
REINDEX
```

Autovacuum runs automatically. For a large table, tune it per table:

```sql
ALTER TABLE tasks SET (autovacuum_vacuum_scale_factor = 0.02);
```

Monitor transaction ID age:

```sql
SELECT datname, age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY age(datfrozenxid) DESC
LIMIT 5;
```

Expected output shape:

```text
  datname  | xid_age
-----------+---------
 postgres  |     459
 template1 |     459
 template0 |     459
 taskapi   |     459
(4 rows)
```

If `xid_age` approaches the wraparound limit (about 2 billion), PostgreSQL will force aggressive vacuuming. Do not ignore warnings.

Bloat is dead space that has not been reclaimed. Exact measurement needs the `pgstattuple` extension, but `n_dead_tup` and table size trends are enough to start.

### I6. Configuration that matters

| Setting | What it does | Starting point |
|---|---|---|
| `shared_buffers` | PostgreSQL's own cache. | About 25% of RAM. |
| `effective_cache_size` | Planner's estimate of OS + PostgreSQL cache. | About 50–75% of RAM. |
| `work_mem` | Memory per sort or hash operation. | 4–16 MB; tune per query. |
| `maintenance_work_mem` | Memory for vacuum and index builds. | 64–256 MB. |
| `max_connections` | Maximum client connections. | Keep modest; use a pooler. |
| `random_page_cost` | Planner cost for a random page read. | 1.1 on SSD; 4 on spinning disk. |
| `effective_io_concurrency` | Expected parallel I/O. | 200 on SSD; 2 on spinning disk. |
| `wal_level` | WAL detail. | `replica` for replication/PITR. |
| `synchronous_commit` | Wait for WAL flush on commit. | `on`; `off` risks losing recent commits. |
| `statement_timeout` | Cancel long statements. | 5s for web roles; higher for analytics. |
| `idle_in_transaction_session_timeout` | Kill idle transactions. | 30s–5min. |
| `log_min_duration_statement` | Log slow statements. | 500ms–1s to start. |

Do not copy a tuning guide blindly. Use `pgtune` as a starting point, then measure with `EXPLAIN`, `pg_stat_statements`, and real load.

### I7. Connection pooling

Opening a PostgreSQL connection is expensive. A pool keeps a small number of connections open and reuses them.

Without a pool, each request opens a connection. Under load, you hit `max_connections`, memory pressure, and context-switch overhead.

Use:

- A pool in the application (SQLAlchemy's `QueuePool` or `AsyncAdaptedQueuePool`).
- PgBouncer in front of PostgreSQL when many app instances connect.
- A modest pool size per instance.

PgBouncer modes:

- **Session**: one server connection per client session. Safest, least efficient.
- **Transaction**: one server connection per transaction. Good for most web apps.
- **Statement**: one server connection per statement. Rarely appropriate.

Transaction mode has caveats:

- Session-level `SET` can leak to another client. Use `SET LOCAL` inside a transaction.
- Prepared statements may need configuration.
- Advisory session locks do not work as expected.
- `LISTEN`/`NOTIFY` is not supported across transactions.

Size the pool from the database side:

```text
pool_size_per_instance * number_of_instances + admin_connections < max_connections
```

Start small. More connections do not mean more throughput.

### I8. Backups and restore

A backup you have never restored is not a backup.

Logical backup with `pg_dump`:

```powershell
docker compose exec db pg_dump -U taskapi -d taskapi -Fc -f /tmp/taskapi.dump
docker compose cp db:/tmp/taskapi.dump ./taskapi.dump
```

The `-Fc` format is compressed and supports selective restore with `pg_restore`.

Restore into a scratch database:

```powershell
docker compose exec db createdb -U taskapi taskapi_restore
docker compose exec db pg_restore -U taskapi -d taskapi_restore /tmp/taskapi.dump
docker compose exec db psql -U taskapi -d taskapi_restore -c "SELECT count(*) FROM tasks;"
```

Expected output:

```text
 count
--------
 100005
(1 row)
```

Back up roles and global objects separately:

```powershell
docker compose exec db pg_dumpall -U taskapi --globals-only > roles.sql
```

`pg_dump` is logical: it exports SQL/Custom-format data. It does not back up the WAL stream. For point-in-time recovery, use a physical base backup plus WAL archiving.

Physical backup and PITR:

- Set `wal_level = replica`.
- Set `archive_mode = on`.
- Set `archive_command` to copy WAL files to durable storage.
- Take a base backup with `pg_basebackup`.
- Restore the base backup and replay WAL to the target time.
- Test the restore regularly.

Backup rules:

- Keep at least three copies.
- Keep one copy off-site.
- Encrypt backups at rest and in transit.
- Restrict who can restore.
- Test restore time, not just backup success.
- Document the recovery point objective (RPO) and recovery time objective (RTO).

### Checkpoint I

You can:

- Find active and blocked sessions.
- Find the most time-consuming queries with `pg_stat_statements`.
- Check table and index activity.
- Run `VACUUM (ANALYZE)`.
- Take a `pg_dump` backup and restore it into a scratch database.
- Explain why a backup must be tested.

---

## Part J — Security and multi-tenancy

Security is not a feature you add at the end. It is a set of boundaries.

### J1. Roles and least privilege

Use separate roles:

| Role | Purpose | Permissions |
|---|---|---|
| `app_rw` | Application runtime. | `SELECT`, `INSERT`, `UPDATE`, `DELETE` on app tables. No DDL. |
| `app_migrator` | Migrations. | DDL on the schema. Used only during deploy. |
| `analytics_reader` | Reporting. | `SELECT` only. |
| `backup_role` | Backups. | `SELECT` and replication permissions as needed. |

Create an application role. Run the `CREATE ROLE` line once; if the role already exists, skip it. The `GRANT` lines are safe to repeat.

```sql
CREATE ROLE app_rw LOGIN PASSWORD 'app_rw_dev_password';
GRANT CONNECT ON DATABASE taskapi TO app_rw;
GRANT USAGE ON SCHEMA public TO app_rw;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_rw;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_rw;
```

Test that it can read and write:

```powershell
docker compose exec -e PGPASSWORD=app_rw_dev_password db psql -U app_rw -d taskapi -c "SELECT count(*) FROM tasks;"
```

Expected output:

```text
 count
--------
 100005
(1 row)
```

Test that it cannot create tables. This command connects as `app_rw`:

```powershell
docker compose exec -e PGPASSWORD=app_rw_dev_password db psql -U app_rw -d taskapi -c "CREATE TABLE should_fail (id int);"
```

Expected error:

```text
ERROR:  permission denied for schema public
```

Create a read-only role. Again, run `CREATE ROLE` only if the role does not exist.

```sql
CREATE ROLE analytics_reader LOGIN PASSWORD 'analytics_dev_password';
GRANT CONNECT ON DATABASE taskapi TO analytics_reader;
GRANT USAGE ON SCHEMA public TO analytics_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader;
```

Test that writes fail. This command connects as `analytics_reader`:

```powershell
docker compose exec -e PGPASSWORD=analytics_dev_password db psql -U analytics_reader -d taskapi -c "DELETE FROM tasks WHERE id = 'c0000002-0000-4000-8000-000000000002';"
```

Expected error:

```text
ERROR:  permission denied for table tasks
```

Make future tables readable by the analytics role:

```sql
ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT SELECT ON TABLES TO analytics_reader;
```

Revoke public schema creation from everyone:

```sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
```

In PostgreSQL 15+, the `public` schema is already safer by default, but the explicit revoke documents the intent.

### J2. Row-level security

RLS lets PostgreSQL filter rows by policy. It is a defense-in-depth layer for multi-tenant data.

Enable it:

```sql
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tasks_tenant_isolation ON tasks;

CREATE POLICY tasks_tenant_isolation ON tasks
USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
```

Set the tenant for the transaction:

```sql
BEGIN;
SET LOCAL app.tenant_id = '99999999-9999-4999-8999-999999999999';
SELECT count(*) AS tenant_a FROM tasks;
COMMIT;
```

Test as a non-superuser role. In the Docker development setup, `taskapi` is a superuser, and **superusers bypass RLS**. That is a common trap.

Use `analytics_reader`:

```powershell
docker compose exec -e PGPASSWORD=analytics_dev_password db psql -U analytics_reader -d taskapi
```

Run these in the same interactive `psql` session. A session-level `SET` lasts until you disconnect:

```sql
SET app.tenant_id = '99999999-9999-4999-8999-999999999999';
SELECT count(*) AS tenant_a FROM tasks;

SET app.tenant_id = '88888888-8888-4888-8888-888888888888';
SELECT count(*) AS tenant_b FROM tasks;
```

Expected output:

```text
 tenant_a
----------
    50004
(1 row)

 tenant_b
----------
    50001
(1 row)
```

The counts differ because the five chapter 03 tasks are not split evenly. The point is that each tenant sees only its rows.

Without a tenant setting:

```sql
SELECT count(*) AS no_tenant FROM tasks;
```

Expected output:

```text
 no_tenant
-----------
         0
(1 row)
```

`current_setting('app.tenant_id', true)` returns `NULL` when the setting is missing, so no rows match.

RLS rules:

- Superusers and roles with `BYPASSRLS` bypass policies.
- Table owners bypass RLS unless you use `ALTER TABLE ... FORCE ROW LEVEL SECURITY`.
- `USING` filters rows for `SELECT`, `UPDATE`, and `DELETE`.
- `WITH CHECK` validates rows for `INSERT` and `UPDATE`.
- Use `SET LOCAL` inside a transaction. A session-level `SET` can leak to the next request when a connection is reused by a pool.
- Index `tenant_id` so the policy does not turn every query into a scan.
- Test with the same role the application uses, not as a superuser.

Add the tenant index:

```sql
CREATE INDEX IF NOT EXISTS tasks_tenant_id_idx ON tasks (tenant_id);
```

`WITH CHECK` is what rejects a row for another tenant on `INSERT` or `UPDATE`. If the role has `INSERT` permission and tries to write a row for a different tenant, PostgreSQL returns:

```text
ERROR:  new row violates row-level security policy for table "tasks"
```

Clean up the lab policy when you are done:

```sql
ALTER TABLE tasks DISABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tasks_tenant_isolation ON tasks;
```

### J3. SQL injection

SQL injection happens when user input becomes SQL code.

Never build SQL with string concatenation:

```python
# Do not do this.
query = f"SELECT * FROM users WHERE email = '{email}'"
```

Use parameters:

```sql
PREPARE find_task (uuid) AS
SELECT id, title FROM tasks WHERE id = $1;

EXECUTE find_task('c0000001-0000-4000-8000-000000000001');
```

Expected output:

```text
                  id                  |         title
--------------------------------------+------------------------
 c0000001-0000-4000-8000-000000000001 | Draft launch checklist
(1 row)
```

The `$1` placeholder is sent separately from the SQL text. The driver treats it as data, not code.

Rules:

- Use parameterized queries in application code.
- Do not trust ORMs to protect raw SQL you write yourself.
- Use `quote_ident()` for identifiers, not for values.
- Use least privilege so a successful injection has less to steal.
- Do not log secrets, tokens, or full connection strings.
- Validate input at the boundary, but keep database constraints as the final guard.

### J4. TLS and network exposure

In production:

- Enable TLS on PostgreSQL.
- Use `sslmode=verify-full` in the application.
- Do not expose port `5432` to the public internet.
- Restrict `pg_hba.conf` to the app network.
- Use `scram-sha-256` password authentication.
- Rotate credentials.
- Put secrets in a secret manager, not in Git.

A local Docker database on `localhost` is fine for development. It is not a production security model.

### J5. Auditing and retention

Log:

- DDL changes.
- Failed logins.
- Slow queries.
- Permission changes.
- Backups and restores.

Optional tools:

- `pgaudit` for detailed audit logs.
- `log_statement = 'ddl'` for schema changes.
- `log_min_duration_statement = '500ms'` for slow queries.

Retain logs long enough to investigate an incident, but not forever. Know your privacy and compliance requirements.

### Checkpoint J

You can:

- Create an application role and a read-only role.
- Prove that the read-only role cannot write.
- Enable RLS and test it as a non-superuser.
- Explain why a superuser bypasses RLS.
- Use `SET LOCAL` instead of `SET` for tenant context.
- Explain parameterized queries.

---

## Part K — Production checklist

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

## Common errors

### 1. `deadlock detected`

```text
ERROR:  deadlock detected
```

**Cause:** Two transactions hold locks the other needs.

**Fix:** Use a consistent lock order, keep transactions short, and retry the transaction that PostgreSQL aborts (SQLSTATE `40P01`).

### 2. `could not serialize access due to concurrent update`

```text
ERROR:  could not serialize access due to concurrent update
```

**Cause:** A `REPEATABLE READ` or `SERIALIZABLE` transaction tried to update a row changed after its snapshot.

**Fix:** Roll back and retry the whole transaction (SQLSTATE `40001`). Add jitter to the retry delay.

### 3. `canceling statement due to statement timeout`

```text
ERROR:  canceling statement due to statement timeout
```

**Cause:** A statement exceeded `statement_timeout`.

**Fix:** Optimize the query, add an index, or raise the timeout for the specific role. Do not raise it globally without investigating.

### 4. `permission denied for table tasks`

```text
ERROR:  permission denied for table tasks
```

**Cause:** The role lacks the required privilege.

**Fix:** `GRANT SELECT, INSERT, UPDATE, DELETE ON tasks TO app_rw;` and check `\dp tasks`.

### 5. `new row violates row-level security policy`

```text
ERROR:  new row violates row-level security policy for table "tasks"
```

**Cause:** The inserted or updated row does not satisfy the RLS `WITH CHECK` policy.

**Fix:** Set the tenant with `SET LOCAL app.tenant_id = ...` inside the transaction. Verify the row's `tenant_id`.

### 6. `CREATE INDEX CONCURRENTLY cannot run inside a transaction block`

```text
ERROR:  CREATE INDEX CONCURRENTLY cannot run inside a transaction block
```

**Cause:** You ran it inside `BEGIN` or a migration transaction.

**Fix:** Run it outside a transaction. Check for an invalid index afterward.

### 7. `VACUUM cannot run inside a transaction block`

```text
ERROR:  VACUUM cannot run inside a transaction block
```

**Cause:** You ran `VACUUM` inside `BEGIN`.

**Fix:** Run `VACUUM` as a standalone command.

### 8. `could not create unique index`

```text
ERROR:  could not create unique index "users_email_key"
DETAIL:  Key (email)=(ada@example.com) is duplicated.
```

**Cause:** Duplicate data violates the uniqueness rule.

**Fix:** Find and resolve duplicates before creating the unique index.

```sql
SELECT email, count(*)
FROM users
GROUP BY email
HAVING count(*) > 1;
```

### 9. `relation "tasks" does not exist`

```text
ERROR:  relation "tasks" does not exist
```

**Cause:** You are connected to the wrong database or the wrong schema.

**Fix:** Check `\conninfo`, `\dt`, and `SHOW search_path;`.

### 10. `column "..." does not exist`

```text
ERROR:  column "tenant_id" does not exist
```

**Cause:** The schema does not match the code. A migration may not have run.

**Fix:** Run `\d tasks`, apply migrations, and verify the database you are connected to.

### 11. `too many connections`

```text
FATAL:  sorry, too many clients already
```

**Cause:** The application opened more connections than `max_connections`.

**Fix:** Use a connection pool, reduce per-instance pool size, or add PgBouncer.

### 12. `pg_stat_statements must be loaded via shared_preload_libraries`

```text
ERROR:  pg_stat_statements must be loaded via "shared_preload_libraries"
```

**Cause:** The extension is installed but not preloaded.

**Fix:** Add `shared_preload_libraries=pg_stat_statements`, restart PostgreSQL, then `CREATE EXTENSION`.

### 13. `refresh materialized view ... concurrently requires a unique index`

```text
ERROR:  cannot refresh materialized view "task_status_counts" concurrently
DETAIL:  A unique index is required.
```

**Cause:** `REFRESH MATERIALIZED VIEW CONCURRENTLY` needs a unique index on the materialized view.

**Fix:** Create a unique index on a column set that uniquely identifies each row.

### 14. `invalid input syntax for type uuid`

```text
ERROR:  invalid input syntax for type uuid: "abc"
```

**Cause:** The value is not a UUID, or it contains whitespace or quotes.

**Fix:** Use a valid UUID and let the driver bind it as a parameter. Do not build UUID literals with string concatenation.

### 15. `duplicate key value violates unique constraint`

```text
ERROR:  duplicate key value violates unique constraint "users_email_key"
```

**Cause:** The row already exists.

**Fix:** Use `ON CONFLICT` for an idempotent write, or check first. Do not catch and ignore the error without understanding it.

### 16. `there is no unique or exclusion constraint matching the ON CONFLICT specification`

```text
ERROR:  there is no unique or exclusion constraint matching the ON CONFLICT specification
```

**Cause:** `ON CONFLICT (email)` has no matching unique constraint or index.

**Fix:** Add the unique constraint or index, or use the correct conflict target.

### 17. `lock timeout`

```text
ERROR:  canceling statement due to lock timeout
```

**Cause:** The statement waited longer than `lock_timeout` for a lock.

**Fix:** Find the blocking session with `pg_blocking_pids`, shorten the transaction, or retry later. Do not simply remove the timeout.

### 18. `canceling statement due to user request`

```text
ERROR:  canceling statement due to user request
```

**Cause:** Someone ran `pg_cancel_backend(pid)`.

**Fix:** This is expected when cancelling a runaway query. Investigate why the query was cancelled.

## Practice

Do the exercises before opening the solutions. Use the lab database.

### Exercise 1 — Verify the lab

Write one query that returns:

- Total tasks.
- Open tasks (`todo`, not deleted).
- Number of distinct tenants.

<details>
<summary>Solution</summary>

```sql
SELECT count(*) AS tasks,
       count(*) FILTER (WHERE status = 'todo' AND deleted_at IS NULL) AS open_tasks,
       count(DISTINCT tenant_id) AS tenants
FROM tasks;
```

Expected: about `100005`, `40002`, `2`. Your exact numbers may differ because of chapter 03 rows and later updates.

</details>

### Exercise 2 — Make the status query fast

Run `EXPLAIN (ANALYZE, BUFFERS)` for the 20 newest open tasks. Add an index that removes the sort. Run it again.

<details>
<summary>Solution</summary>

Before:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

Add:

```sql
CREATE INDEX tasks_status_created_idx
ON tasks (status, created_at DESC)
WHERE deleted_at IS NULL;
```

After, the plan should use `Index Scan using tasks_status_created_idx` and should not contain a `Sort` node. On the test machine, execution time dropped from about 88 ms to about 0.2 ms.

</details>

### Exercise 3 — Add a covering index

Make the status query return `title` and `created_at` from the index alone. Prove it with `Heap Fetches: 0`.

<details>
<summary>Solution</summary>

```sql
CREATE INDEX tasks_status_covering_idx
ON tasks (status, created_at DESC)
INCLUDE (title)
WHERE deleted_at IS NULL;

VACUUM (ANALYZE) tasks;

EXPLAIN (ANALYZE, BUFFERS)
SELECT title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

Look for `Index Only Scan` and `Heap Fetches: 0`.

</details>

### Exercise 4 — Index `lower(title)`

Find the task with title `Seed task 99997` case-insensitively. Compare the plan before and after an expression index.

<details>
<summary>Solution</summary>

Before:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title FROM tasks WHERE lower(title) = 'seed task 99997';
```

It uses a sequential scan.

Add:

```sql
CREATE INDEX tasks_title_lower_idx ON tasks (lower(title));
```

Run the query again. It should use `Bitmap Index Scan on tasks_title_lower_idx`.

</details>

### Exercise 5 — Find unused indexes

List indexes on `tasks` with `idx_scan` and size. Which ones are candidates for review?

<details>
<summary>Solution</summary>

```sql
SELECT relname,
       indexrelname,
       idx_scan,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
WHERE relname = 'tasks'
ORDER BY idx_scan, indexrelname;
```

Indexes with `idx_scan = 0` after a representative workload are candidates. Do not drop unique indexes or indexes used by rare reports without checking.

</details>

### Exercise 6 — Compare Read Committed and Repeatable Read

Use two terminals. In terminal 1, count open tasks, sleep, count again. In terminal 2, mark one open task done. Run the experiment under both isolation levels.

<details>
<summary>Solution</summary>

Read Committed:

```sql
BEGIN;
SELECT count(*) FROM tasks WHERE status = 'todo';
SELECT pg_sleep(3);
SELECT count(*) FROM tasks WHERE status = 'todo';
COMMIT;
```

Terminal 2:

```sql
UPDATE tasks SET status = 'done'
WHERE id = (SELECT id FROM tasks WHERE status = 'todo' LIMIT 1);
```

The two counts differ under Read Committed.

Repeat with:

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
```

The two counts are the same because the transaction uses one snapshot.

</details>

### Exercise 7 — Reproduce and fix a lost update

Use two transactions to read `priority_score`, then both set it to `1`. Show the final value is `1`. Then fix it with `FOR UPDATE` and show the final value is `2`.

<details>
<summary>Solution</summary>

Set the counter:

```sql
UPDATE tasks SET priority_score = 0
WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Run in both terminals:

```sql
BEGIN;
SELECT priority_score FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(3);
UPDATE tasks SET priority_score = 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Final value is `1`. One update was lost.

Fix:

```sql
BEGIN;
SELECT priority_score FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002'
FOR UPDATE;
SELECT pg_sleep(3);
UPDATE tasks SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Run it in both terminals. The second waits, then increments to `2`.

</details>

### Exercise 8 — Reproduce a deadlock

Pick two task IDs. In terminal 1, update A then B. In terminal 2, update B then A. Add `pg_sleep(1)` between updates.

<details>
<summary>Solution</summary>

Terminal 1:

```sql
BEGIN;
UPDATE tasks SET title = 'A1'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'A2'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
COMMIT;
```

Terminal 2:

```sql
BEGIN;
UPDATE tasks SET title = 'B1'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'B2'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
COMMIT;
```

One transaction fails with `deadlock detected`.

Fix: always update the first task before the second task in both transactions, or retry the deadlock victim. Consistent lock order prevents the cycle.

</details>

### Exercise 9 — Build a `SKIP LOCKED` worker

Lock the first pending job in terminal 1. In terminal 2, claim the next pending job without waiting.

<details>
<summary>Solution</summary>

Terminal 1:

```sql
BEGIN;
SELECT id, status FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE;
SELECT pg_sleep(4);
COMMIT;
```

Terminal 2:

```sql
SELECT id, status FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

Terminal 2 returns job `2`, not job `1`. That is `SKIP LOCKED`.

</details>

### Exercise 10 — Create a read-only role

Create `analytics_reader`, grant `SELECT`, and prove that `DELETE` fails.

<details>
<summary>Solution</summary>

```sql
CREATE ROLE analytics_reader LOGIN PASSWORD 'analytics_dev_password';
GRANT CONNECT ON DATABASE taskapi TO analytics_reader;
GRANT USAGE ON SCHEMA public TO analytics_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics_reader;
```

Connect:

```powershell
docker compose exec -e PGPASSWORD=analytics_dev_password db psql -U analytics_reader -d taskapi
```

Read:

```sql
SELECT count(*) FROM tasks;
```

Delete:

```sql
DELETE FROM tasks WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Expected error:

```text
ERROR:  permission denied for table tasks
```

</details>

### Exercise 11 — Add RLS for tenants

Enable RLS on `tasks`, add a policy for `tenant_id`, and test as `analytics_reader` with two different tenants.

<details>
<summary>Solution</summary>

As the owner:

```sql
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS tasks_tenant_isolation ON tasks;

CREATE POLICY tasks_tenant_isolation ON tasks
USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE INDEX IF NOT EXISTS tasks_tenant_id_idx ON tasks (tenant_id);
```

As `analytics_reader`:

```sql
SET app.tenant_id = '99999999-9999-4999-8999-999999999999';
SELECT count(*) FROM tasks;

SET app.tenant_id = '88888888-8888-4888-8888-888888888888';
SELECT count(*) FROM tasks;
```

Each count is about half the table. Without the setting, the count is `0`.

Remember: superusers bypass RLS. Test with a non-superuser role.

</details>

### Exercise 12 — Add an audit trigger

Create a trigger that writes a `task_history` row when `tasks.status` changes.

<details>
<summary>Solution</summary>

```sql
CREATE OR REPLACE FUNCTION log_task_status_change()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        INSERT INTO task_history (task_id, old_status, new_status)
        VALUES (NEW.id, OLD.status, NEW.status);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_log_status
AFTER UPDATE OF status ON tasks
FOR EACH ROW EXECUTE FUNCTION log_task_status_change();
```

Test:

```sql
UPDATE tasks SET status = 'done'
WHERE id = 'c0000001-0000-4000-8000-000000000001';

SELECT task_id, old_status, new_status
FROM task_history
ORDER BY id DESC
LIMIT 1;
```

</details>

### Exercise 13 — Walk the category tree

Write a recursive CTE that shows each category with its depth.

<details>
<summary>Solution</summary>

```sql
WITH RECURSIVE tree AS (
    SELECT id, name, parent_id, 1 AS depth
    FROM categories
    WHERE parent_id IS NULL

    UNION ALL

    SELECT c.id, c.name, c.parent_id, t.depth + 1
    FROM categories c
    JOIN tree t ON c.parent_id = t.id
)
SELECT repeat('  ', depth - 1) || name AS label, depth
FROM tree
ORDER BY depth, name;
```

Expected:

```text
 Personal      | 1
 Work          | 1
   Backend     | 2
     Database  | 3
       Indexes | 4
```

</details>

### Exercise 14 — Top 3 per owner

Return the three newest open tasks for each owner.

<details>
<summary>Solution</summary>

```sql
SELECT owner_id, rn, title
FROM (
    SELECT owner_id,
           title,
           row_number() OVER (
               PARTITION BY owner_id
               ORDER BY created_at DESC
           ) AS rn
    FROM tasks
    WHERE status = 'todo' AND deleted_at IS NULL
) ranked
WHERE rn <= 3
ORDER BY owner_id, rn;
```

`row_number()` gives exactly three rows per owner. Use `rank()` if ties should share a position.

</details>

### Exercise 15 — Materialized view

Create a materialized view of task counts by status, add a unique index, and refresh it concurrently.

<details>
<summary>Solution</summary>

```sql
CREATE MATERIALIZED VIEW task_status_counts AS
SELECT status, count(*) AS total
FROM tasks
GROUP BY status;

CREATE UNIQUE INDEX task_status_counts_status_idx
ON task_status_counts (status);

REFRESH MATERIALIZED VIEW CONCURRENTLY task_status_counts;

SELECT status, total FROM task_status_counts ORDER BY status;
```

`CONCURRENTLY` requires the unique index. A plain `REFRESH` is faster but blocks readers.

</details>

### Exercise 16 — Back up and restore

Take a custom-format backup of `taskapi`, restore it into `taskapi_restore`, and verify the task count.

<details>
<summary>Solution</summary>

```powershell
docker compose exec db pg_dump -U taskapi -d taskapi -Fc -f /tmp/taskapi.dump
docker compose cp db:/tmp/taskapi.dump ./taskapi.dump
docker compose exec db createdb -U taskapi taskapi_restore
docker compose exec db pg_restore -U taskapi -d taskapi_restore /tmp/taskapi.dump
docker compose exec db psql -U taskapi -d taskapi_restore -c "SELECT count(*) FROM tasks;"
```

Expected count: about `100005`.

If `taskapi_restore` already exists, drop it first with `docker compose exec db dropdb -U taskapi taskapi_restore`.

</details>

### Exercise 17 — Find the most expensive query

Enable `pg_stat_statements`, run a few queries, and list the top three by total execution time.

<details>
<summary>Solution</summary>

Add to the `db` service:

```yaml
command:
  - postgres
  - -c
  - shared_preload_libraries=pg_stat_statements
```

Restart and create the extension:

```powershell
docker compose up -d db
```

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

Run some queries, then:

```sql
SELECT calls,
       round(total_exec_time::numeric, 2) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms,
       left(query, 80) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 3;
```

`total_exec_time` is the right column for "what costs the most overall." A single slow query and a million fast queries are different problems.

</details>

### Exercise 18 — Explain a plan

Run `EXPLAIN (ANALYZE, BUFFERS)` on the status query and answer:

1. Which node takes the most time?
2. How many rows does it estimate vs return?
3. Is there a sort?
4. Is it reading from cache or disk?
5. What would you change?

<details>
<summary>Solution</summary>

Example answer:

1. The `Index Scan` or `Bitmap Heap Scan` is usually the largest node.
2. Compare `rows=` in the estimate with `rows=` in `actual`.
3. With `tasks_status_created_idx`, there is no sort.
4. `Buffers: shared hit=...` means cache; `read=...` means disk.
5. If there is a sort, add an index matching `ORDER BY`. If `Rows Removed by Filter` is high, add a composite index. If `Heap Fetches` is high, run `VACUUM`.

</details>

## Active recall

Answer with the book closed. Then check.

<details>
<summary>1. What does MVCC let readers do?</summary>

Readers see a consistent snapshot and do not block writers. Writers create new row versions instead of overwriting rows in place.

</details>

<details>
<summary>2. Why does `DELETE` not shrink the table file?</summary>

It marks row versions dead. `VACUUM` reclaims the space for reuse, but the file does not shrink. `VACUUM FULL` rewrites the table and can shrink it, but it locks the table.

</details>

<details>
<summary>3. What does `EXPLAIN ANALYZE` do that `EXPLAIN` does not?</summary>

It executes the statement and shows actual time and row counts. `EXPLAIN` only shows estimates and does not run the query.

</details>

<details>
<summary>4. What is the difference between an index scan and a bitmap heap scan?</summary>

An index scan walks the index and fetches rows in index order. A bitmap scan builds a bitmap of matching rows, then fetches heap pages in physical order. Bitmap scans lose ordering but can reduce random I/O for many rows.

</details>

<details>
<summary>5. What does `Heap Fetches: 0` mean?</summary>

The index-only scan answered the query without visiting the table. The visibility map says all needed rows are visible.

</details>

<details>
<summary>6. When does PostgreSQL use a partial index?</summary>

When the query's `WHERE` clause implies the index predicate. If the query can return rows outside the partial set, the index cannot be used.

</details>

<details>
<summary>7. What is the default isolation level, and what can happen under it?</summary>

Read Committed. Each statement gets a new snapshot, so non-repeatable reads and phantom reads are possible. Dirty reads are not possible.

</details>

<details>
<summary>8. What is a lost update, and how do you prevent it?</summary>

Two transactions read the same value and both write based on it, so one update disappears. Prevent it with `SELECT ... FOR UPDATE`, an atomic `UPDATE ... SET x = x + 1`, or optimistic locking with a version column.

</details>

<details>
<summary>9. What is a deadlock, and how does PostgreSQL handle it?</summary>

Two transactions each wait for a lock the other holds. PostgreSQL detects the cycle and aborts one transaction with `deadlock detected` (SQLSTATE `40P01`). The application should retry it. Consistent lock ordering prevents most deadlocks.

</details>

<details>
<summary>10. Why can RLS fail to protect you as a superuser?</summary>

Superusers bypass row-level security. Table owners also bypass it unless `FORCE ROW LEVEL SECURITY` is set. Test RLS with the same non-superuser role the application uses.

</details>

<details>
<summary>11. What does `CREATE INDEX CONCURRENTLY` avoid?</summary>

It avoids blocking writes for the whole index build. It is slower, cannot run inside a transaction, and can leave an invalid index if it fails.

</details>

<details>
<summary>12. Why must you test a backup?</summary>

A backup is only useful if it can be restored within your recovery time objective. Untested backups often fail because of missing roles, extensions, permissions, or corruption.

</details>

## Spaced repetition

| Day | Review task |
|---|---|
| **Day 1** | Re-run the status query before/after `tasks_status_created_idx`. Explain why the sort disappeared. |
| **Day 3** | Reproduce the lost update and fix it with `FOR UPDATE`. Explain the difference from optimistic locking. |
| **Day 7** | Reproduce the deadlock. Fix it with consistent lock ordering. Read the PostgreSQL locking docs. |
| **Day 14** | Enable RLS, test as a non-superuser, and explain why `taskapi` (superuser) bypasses it. |
| **Day 21** | Run `pg_stat_statements` and `pg_stat_activity` on the lab. Find one query to improve. |
| **Day 30** | Take a backup, restore it into a scratch database, and verify row counts. |
| **Day 60** | Design indexes for a new query. Predict the plan before running `EXPLAIN`. |

## Quick reference

### Commands

| Task | Command |
|---|---|
| Connect through Docker | `docker compose exec db psql -U taskapi -d taskapi` |
| Connect locally | `psql -h localhost -p 5433 -U taskapi -d taskapi` |
| List tables | `\dt` |
| Describe a table | `\d tasks` |
| List indexes | `\di` |
| Show privileges | `\dp tasks` |
| Show connection info | `\conninfo` |
| Time queries | `\timing` |
| Explain a query | `EXPLAIN (ANALYZE, BUFFERS) SELECT ...;` |
| Refresh statistics | `ANALYZE tasks;` |
| Reclaim dead tuples | `VACUUM (ANALYZE) tasks;` |
| Rebuild an index online | `REINDEX INDEX CONCURRENTLY index_name;` |
| Build an index online | `CREATE INDEX CONCURRENTLY ...;` |
| Back up | `pg_dump -Fc -f backup.dump database` |
| Restore | `pg_restore -d database backup.dump` |

### EXPLAIN signals

| Signal | Meaning |
|---|---|
| `Seq Scan` on a large table | Missing or unusable index. |
| `Index Scan` | Index used; check `Rows Removed by Filter`. |
| `Index Only Scan` with `Heap Fetches: 0` | Covering index worked. |
| `Bitmap Heap Scan` | Many rows; order is lost. |
| `Sort` before `Limit` | Index does not provide the order. |
| `Nested Loop` with high `loops` | Check the inner side for an index. |
| `external merge Disk` | Sort spilled; increase `work_mem` or add an index. |
| Estimated rows far from actual | Run `ANALYZE`; consider `CREATE STATISTICS`. |

### Index types

| Type | Best for |
|---|---|
| B-tree | Equality, range, sort, most queries. |
| GIN | `jsonb`, arrays, full-text search. |
| GiST | Geometry, ranges, exclusion constraints. |
| BRIN | Huge append-only tables with natural order. |
| Hash | Equality only; B-tree is usually better. |

### Isolation levels

| Level | Snapshot | Main risk |
|---|---|---|
| Read Committed | Per statement | Non-repeatable reads, phantoms. |
| Repeatable Read | Per transaction | Serialization failures on concurrent updates. |
| Serializable | Per transaction plus checks | More serialization failures; retry. |

### Lock modes

| Mode | Use |
|---|---|
| `FOR UPDATE` | Lock rows you will update. |
| `FOR NO KEY UPDATE` | Update non-key columns without blocking key shares. |
| `FOR SHARE` | Prevent writes while reading. |
| `FOR KEY SHARE` | Protect foreign key references. |
| `SKIP LOCKED` | Job queues; skip locked rows. |
| `NOWAIT` | Fail immediately instead of waiting. |

### Operations queries

```sql
-- Active sessions
SELECT pid, usename, state, wait_event_type, wait_event,
       now() - query_start AS query_age, left(query, 80) AS query
FROM pg_stat_activity
WHERE datname = current_database()
ORDER BY query_age DESC NULLS LAST
LIMIT 10;

-- Blocked sessions
SELECT pid, pg_blocking_pids(pid) AS blocked_by, left(query, 60) AS query
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0;

-- Table activity
SELECT relname, seq_scan, idx_scan, n_live_tup, n_dead_tup,
       last_autovacuum, last_autoanalyze
FROM pg_stat_user_tables
WHERE relname = 'tasks';

-- Index usage
SELECT relname, indexrelname, idx_scan,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
WHERE relname = 'tasks'
ORDER BY idx_scan, indexrelname;

-- Largest tables
SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) AS total_size
FROM pg_catalog.pg_statio_user_tables
ORDER BY pg_total_relation_size(relid) DESC
LIMIT 5;

-- Cache hit ratio
SELECT datname, blks_read, blks_hit,
       round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 2) AS cache_hit_pct
FROM pg_stat_database
WHERE datname = current_database();

-- Transaction ID age
SELECT datname, age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY age(datfrozenxid) DESC
LIMIT 5;
```

### Configuration reminders

| Setting | Reminder |
|---|---|
| `shared_buffers` | About 25% of RAM. |
| `effective_cache_size` | About 50–75% of RAM; planner hint. |
| `work_mem` | Per sort/hash; do not set globally huge. |
| `maintenance_work_mem` | For vacuum and index builds. |
| `max_connections` | Use a pool; more is not better. |
| `random_page_cost` | Lower for SSD (about 1.1). |
| `statement_timeout` | Protect the database from runaway queries. |
| `idle_in_transaction_session_timeout` | Kill idle transactions. |
| `log_min_duration_statement` | Log slow queries. |
| `wal_level` | `replica` for replication and PITR. |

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

- PostgreSQL documentation: https://www.postgresql.org/docs/current/
- `EXPLAIN` basics: https://www.postgresql.org/docs/current/using-explain.html
- Indexes: https://www.postgresql.org/docs/current/indexes.html
- Transaction isolation: https://www.postgresql.org/docs/current/transaction-iso.html
- Explicit locking: https://www.postgresql.org/docs/current/explicit-locking.html
- Row-level security: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- `pg_stat_statements`: https://www.postgresql.org/docs/current/pgstatstatements.html
- Backup and restore: https://www.postgresql.org/docs/current/backup.html
- Use The Index, Luke: https://use-the-index-luke.com/
- PostgreSQL wiki: Using EXPLAIN: https://wiki.postgresql.org/wiki/Using_EXPLAIN
- PostgreSQL Exercises: https://pgexercises.com/
- explain.dalibo.com: https://explain.dalibo.com/
- pgtune: https://pgtune.leopard.in.ua/
- PgBouncer: https://www.pgbouncer.org/
- pg_repack: https://reorg.github.io/pg_repack/
