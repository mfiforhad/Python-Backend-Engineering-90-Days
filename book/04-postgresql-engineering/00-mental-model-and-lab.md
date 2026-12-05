# 04/00 — The Mental Model and the Lab

> **You are here:** [04 overview](README.md) → **00 Mental model and lab** → [01 Data types and advanced SQL](01-data-types-and-advanced-sql.md)

This file gives you the four ideas that explain most PostgreSQL behavior, then builds the lab database the rest of chapter 04 uses. Do not skip the lab: every later file assumes these tables, columns, and rows exist.

## What you will build

- A mental model of ACID, MVCC, WAL, the planner, and autovacuum.
- Lab-only columns and tables on top of the `taskapi` database from chapter 03.
- About 100,000 task rows.
- An audit table, a category tree, and a job queue.

## Why it matters

PostgreSQL is not magic, and it is not a black box. Four mechanisms explain why it stays correct and where it gets slow:

- `ACID` decides what a transaction guarantees.
- `MVCC` lets readers and writers work at the same time.
- `WAL` makes committed data survive a crash.
- The planner and autovacuum decide whether queries stay fast over time.

If you understand these four, most surprises become predictable.

## New terms

| Term | Meaning |
|---|---|
| **Planner** | PostgreSQL component that chooses how to execute a query. |
| **Cost** | The planner's estimate of work. It is not milliseconds. |
| **Statistics** | Summaries PostgreSQL keeps about column values. The planner uses them to estimate rows. |
| **`ANALYZE`** | Refresh table statistics. |
| **`VACUUM`** | Reclaim space from dead row versions. |
| **Autovacuum** | Background process that runs `VACUUM` and `ANALYZE` automatically. |
| **Bloat** | Space used by dead rows or old index entries that has not been reclaimed. |
| **WAL** | Write-ahead log. PostgreSQL writes changes there before changing data files. |
| **MVCC** | Multi-version concurrency control. Readers see a snapshot and do not block writers. |
| **Snapshot** | The set of row versions visible to one statement or transaction. |
| **Dead tuple** | An old row version that is no longer visible but still occupies space. |
| **Transaction** | A group of statements that commit or roll back together. |
| **`pg_stat_activity`** | Live view of sessions and queries. |
| **`pg_stat_statements`** | Aggregated query performance statistics. Requires configuration. |

Index, lock, and security terms are defined in the file that first uses them.

## Before you start

You need:

- Chapter 03 completed.
- The `taskapi` database with the six tables from chapter 03.
- Docker Desktop running, or a local PostgreSQL 19 installation.
- About 2 GB of free disk space. The lab uses roughly 50–100 MB, but indexes and backups need room.
- Two terminal windows for the later concurrency labs.
- A text editor for `sql/04-lab.sql`.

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

> **Analogy:** A transaction is a bank-transfer envelope. Either the debit and the credit both go through, or the envelope is shredded; it never mails only half.

### A2. MVCC: readers do not block writers

PostgreSQL uses **MVCC** (multi-version concurrency control).

When you update a row, PostgreSQL does not overwrite it in place. It writes a new row version and marks the old version as no longer visible to new transactions.

That means:

- A reader sees a consistent snapshot.
- A reader does not block a writer.
- A writer does not block a reader.
- Two writers updating the same row still conflict; one waits for the other.

> **Analogy:** MVCC is a library that hands each reader a photocopy of the shelf as it looked when they arrived. A writer adds a new page instead of erasing the old one, so readers never see a torn page or wait for the writer.

The old row versions are called **dead tuples**. They still occupy disk space until `VACUUM` reclaims them.

This is why:

- `DELETE` does not immediately shrink the table file.
- `UPDATE` can make a table grow.
- `VACUUM` matters for both space and performance.
- A long-running transaction can hold back cleanup and cause bloat.

### A3. WAL: durability and crash recovery

PostgreSQL writes changes to the **write-ahead log** (WAL) before it writes the data files.

On commit, the WAL record is flushed to disk (with `fsync`). If the server crashes, PostgreSQL replays the WAL to recover committed transactions.

> **Analogy:** WAL is a ship's log written before cargo is moved. If the ship sinks, the log lets the crew replay exactly what was committed.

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

> **Analogy:** The planner is a travel agent comparing routes by cost, not by stopwatch. It may pick a longer route when the map (statistics) is stale.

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

You will learn to read its choices with `EXPLAIN` in [02 Indexes and query plans](02-indexes-and-query-plans.md).

### A5. Autovacuum is part of correctness

**Autovacuum** is a background process that:

- Reclaims dead tuples.
- Updates statistics.
- Helps prevent transaction ID wraparound.

It is not optional. Do not disable it. For large or busy tables, tune it.

> **Analogy:** Autovacuum is the building's janitor and inspector. It clears old versions and updates the floor plan; skip it and the building fills with obsolete furniture and wrong signage.

A useful monitoring query:

**RUN IN: psql**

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

## Part B — Build the lab

The lab adds columns and tables to the `taskapi` database. It does not replace chapter 03.

### B1. Create `sql/04-lab.sql`

From the project root, in the shell you use:

**RUN IN: PowerShell**

```powershell
New-Item -ItemType Directory -Force sql
```

**RUN IN: CMD**

```cmd
if not exist sql mkdir sql
```

**RUN IN: Git Bash**

```bash
mkdir -p sql
```

Create `sql/04-lab.sql` in VS Code and paste this:

**FILE: sql/04-lab.sql**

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

CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE IF NOT EXISTS rooms (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL
);

INSERT INTO rooms (id, name) VALUES
('aaaaaaaa-0000-4000-8000-000000000001', 'Room 1')
ON CONFLICT (id) DO NOTHING;

CREATE TABLE IF NOT EXISTS bookings (
    id BIGSERIAL PRIMARY KEY,
    room_id UUID NOT NULL,
    during TSTZRANGE NOT NULL,
    EXCLUDE USING gist (room_id WITH =, during WITH &&)
);

CREATE TABLE IF NOT EXISTS accounts (
    id BIGINT PRIMARY KEY,
    name TEXT NOT NULL,
    balance NUMERIC(14,2) NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id BIGSERIAL PRIMARY KEY,
    entry_group UUID NOT NULL,
    account_id BIGINT NOT NULL REFERENCES accounts(id),
    amount NUMERIC(14,2) NOT NULL CHECK (amount <> 0)
);

ANALYZE;
```

What each part does:

- `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` adds lab columns without failing if you re-run.
- `tenant_id` is added nullable, backfilled, then made `NOT NULL`. This is the safe migration pattern from chapter 03.
- The `DO` block loads 100,000 rows only once.
- `task_history` supports the trigger lab.
- `categories` supports the recursive CTE lab.
- `jobs` supports the `SKIP LOCKED` lab.
- `rooms` and `bookings` support the exclusion-constraint and double-booking labs.
- `accounts` and `ledger_entries` support the ledger lab.
- `ANALYZE` refreshes statistics after the bulk load.

### B2. Run the lab setup

Copy the file into the database container.

**RUN IN: Any shell**

```bash
docker compose cp sql/04-lab.sql db:/tmp/04-lab.sql
```

Run it.

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi -f /tmp/04-lab.sql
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
CREATE EXTENSION
CREATE TABLE
INSERT 0 1
CREATE TABLE
CREATE TABLE
CREATE TABLE
ANALYZE
```

The exact `UPDATE` count depends on how many tasks you had. The important part is that every statement succeeds. You will also see `CREATE TABLE` lines for `rooms`, `bookings`, `accounts`, and `ledger_entries`.

If you re-run the file later, you will see notices such as:

```text
NOTICE:  column "description" of relation "tasks" already exists, skipping
```

That is normal. The `IF NOT EXISTS` clauses make the script safe to repeat.

### B3. Verify the lab

**RUN IN: psql**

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

Check the size.

**RUN IN: psql**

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

### Checkpoint B

- `tasks` has about 100,000 rows.
- `task_history`, `categories`, and `jobs` exist.
- `tenant_id` has two values.
- `ANALYZE` has run.

Do not continue until this is true.

---

## What just happened

You built a mental model and a lab:

- ACID tells you what a transaction guarantees.
- MVCC explains why readers do not block writers and why dead tuples accumulate.
- WAL explains durability and crash recovery.
- The planner chooses plans from statistics and cost.
- Autovacuum keeps space and statistics healthy.
- The `taskapi` database now has 100,000 rows, a `task_history` table, a `categories` tree, and a `jobs` queue.

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| **ACID transactions** | Data integrity matters; money, inventory, bookings | Read-only analytics or append-only logs where eventual consistency is fine |
| **MVCC (default)** | Almost all OLTP workloads | You need lock-free reads on stale data; consider read replicas instead |
| **WAL archiving + PITR** | RPO < 1 minute; compliance requires point-in-time recovery | RPO is hours and you can tolerate full backup restore |
| **Autovacuum (default)** | Every production database | Never; only tune the thresholds for large/busy tables |
| **`EXPLAIN ANALYZE`** | Debugging a slow query or verifying an index | Every query in production; use `pg_stat_statements` for ongoing monitoring |
| **Lab database with seed data** | Learning, prototyping, CI tests | Production; the schema and data are intentionally synthetic |

## Production considerations

- Treat this compose stack as a disposable development lab. Do not reuse its seed data, passwords, or `app` superuser in production.
- Pin the PostgreSQL image and keep the data directory version-specific. Moving a 16 volume to 19 requires a dump/restore or `pg_upgrade`, not just a new image.
- Size `shared_buffers`, `work_mem`, and `maintenance_work_mem` for the host. Defaults are a starting point, not a production configuration.
- Run `ANALYZE` after bulk loads. Autovacuum handles ongoing churn; tune it per table instead of disabling it.
- Put a connection pooler in front of PostgreSQL and cap connections. Each connection has real memory and process cost.
- Monitor disk, connections, replication lag, and long-running transactions before users report them.

## Security notes

- The compose file makes `app` a superuser for convenience. In production, create a least-privilege application role and keep superuser access for migrations only.
- Do not expose port `5433` to the public internet. Bind it to localhost or a private network.
- Load passwords from environment variables or a secret manager. Never commit real credentials.
- Use separate databases and roles for development, test, and production.
- Require TLS for remote connections and use `scram-sha-256` password authentication.
- Back up the role and grant configuration along with the data.

## Common errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `relation "tasks" does not exist` | Wrong database or schema | Check `\conninfo`, `\dt`, `SHOW search_path;` |
| `column "tenant_id" does not exist` | Migration not applied | Run `\d tasks`, apply migrations, verify database |
| `duplicate key value violates unique constraint` | Row already exists | Use `ON CONFLICT` for idempotent writes or check first |
| `could not connect to server: Connection refused` | PostgreSQL not running or wrong port | `docker compose up -d db`; verify port 5433 |
| `password authentication failed` | Wrong user/database | Use `-U app -d taskapi`; check compose.yaml |
| `permission denied for schema public` | Role lacks `CREATE` | Grant privileges or use the database owner |
| `canceling statement due to statement_timeout` | Query exceeded `statement_timeout` | Optimize query, add index, or increase timeout for that session |
| `deadlock detected` | Two transactions locked rows in opposite order | Use consistent lock ordering; retry with exponential backoff |
| `could not serialize access due to concurrent update` | Serializable transaction conflicted | Retry the transaction; it is a feature, not a bug |
| `out of memory` | `work_mem` too high for concurrent sorts | Lower `work_mem` or rewrite query to avoid large sorts |

## Practice

Do the exercises before opening the solutions. Use the lab database.

### Exercise 1 — Verify the lab

Write one query that returns:
- Total tasks.
- Open tasks (`todo`, not deleted).
- Number of distinct tenants.

<details>
<summary>Hint 1 — direction</summary>

You need three aggregates in one `SELECT`. Two are `count(*)` variants; one uses `count(DISTINCT ...)`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `count(*)` for the total and `count(*) FILTER (WHERE ...)` for the open count. Count tenants with `count(DISTINCT tenant_id)`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
SELECT count(*) AS tasks,
       count(*) FILTER (WHERE status = 'todo' AND deleted_at IS NULL) AS open_tasks,
       count(DISTINCT tenant_id) AS tenants
FROM tasks;
```

Expected: about `100005`, `40002`, `2`. Your exact numbers may differ because of chapter 03 rows and later updates.

</details>

### Exercise 2 — Check autovacuum status

Query `pg_stat_user_tables` for `tasks` and check if `n_dead_tup` is high and `last_autovacuum` is recent.

<details>
<summary>Hint 1 — direction</summary>

The statistics view is `pg_stat_user_tables`. Filter it by `relname`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Select `n_live_tup`, `n_dead_tup`, `last_autovacuum`, and `last_autoanalyze` for `tasks`. A large `n_dead_tup` with an old `last_autovacuum` means cleanup is behind.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
SELECT relname,
       n_live_tup,
       n_dead_tup,
       last_autovacuum,
       last_autoanalyze
FROM pg_stat_user_tables
WHERE relname = 'tasks';
```

If `n_dead_tup` is large and `last_autovacuum` is old, autovacuum may not be keeping up.

</details>

### Exercise 3 — Explain a simple query

Run `EXPLAIN` on `SELECT * FROM tasks WHERE tenant_id = '99999999-9999-4999-8999-999999999999' LIMIT 10;` and identify the scan type.

<details>
<summary>Hint 1 — direction</summary>

`EXPLAIN` without `ANALYZE` shows the plan without running the query. Read the top node first.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Look for `Seq Scan`, `Index Scan`, `Index Only Scan`, or `Bitmap Heap Scan`. There is no index on `tenant_id` yet, and the filter matches about half the table, so expect a sequential scan.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
EXPLAIN SELECT * FROM tasks WHERE tenant_id = '99999999-9999-4999-8999-999999999999' LIMIT 10;
```

Expected: `Seq Scan`. There is no index on `tenant_id` yet, and the filter is not selective enough for an index to win. In [02 Indexes and query plans](02-indexes-and-query-plans.md) you will add one.

</details>

### Exercise 4 — Mental model check

Answer with the book closed:
1. What does MVCC let readers do?
2. Why does `DELETE` not shrink the table file?
3. Why is autovacuum part of correctness, not just maintenance?
4. Why is planner cost not measured in milliseconds?

<details>
<summary>Hint 1 — direction</summary>

Say each answer aloud before checking. If you can explain it without the terms, you understand it.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

For each question, name the mechanism first (MVCC, dead tuples, autovacuum, planner cost), then give one consequence for readers, disk space, correctness, or plan choice.

</details>

<details>
<summary>Full solution</summary>

1. Readers see a consistent snapshot and do not block writers. Writers create new row versions instead of overwriting rows in place.
2. It marks row versions dead. `VACUUM` reclaims the space for reuse, but the file does not shrink. `VACUUM FULL` rewrites the table and can shrink it, but it locks the table.
3. Dead tuples accumulate, statistics go stale, and transaction IDs advance toward wraparound. Autovacuum reclaims space, refreshes statistics, and prevents wraparound problems.
4. Cost is an abstract estimate built from statistics and settings such as `random_page_cost`. It is useful for comparing plans, not for predicting wall-clock time.

</details>

### Exercise 5 — Count rows without guessing

Run `EXPLAIN (ANALYZE, BUFFERS) SELECT count(*) FROM tasks;` and explain why PostgreSQL may choose a sequential scan even when an index exists.

<details>
<summary>Hint 1 — direction</summary>

`count(*)` has to know which rows are visible. An index-only scan can help, but only if the visibility map is fresh.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Run `VACUUM (ANALYZE) tasks;` first, then compare the plan and look for `Heap Fetches` in an index-only scan. A sequential scan is often cheaper for a whole-table count.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
VACUUM (ANALYZE) tasks;

EXPLAIN (ANALYZE, BUFFERS)
SELECT count(*) FROM tasks;
```

A sequential scan reads the heap once and counts visible rows. An index-only scan can be smaller, but it still needs the visibility map, and `Heap Fetches` grows when the map is stale. For a whole-table count, the planner often prefers the sequential scan. That is a cost decision, not a bug.

</details>

## Active recall

Answer with the book closed. Then check.

### Basic

<details>
<summary>1. What does ACID stand for?</summary>

Atomicity, Consistency, Isolation, Durability.

</details>

<details>
<summary>2. What does atomicity guarantee?</summary>

All statements in a transaction commit together or none do.

</details>

<details>
<summary>3. What is a transaction?</summary>

A group of statements that PostgreSQL treats as one unit for commit, rollback, and isolation.

</details>

<details>
<summary>4. What does MVCC let readers do?</summary>

Readers see a consistent snapshot and do not block writers. Writers create new row versions instead of overwriting rows in place.

</details>

<details>
<summary>5. What is WAL?</summary>

The write-ahead log: PostgreSQL writes changes to the log before the data files, so it can recover after a crash and ship changes to replicas.

</details>

### Conceptual

<details>
<summary>6. Why does `DELETE` not shrink the table file?</summary>

It marks row versions dead. `VACUUM` reclaims the space for reuse, but the file does not shrink. `VACUUM FULL` rewrites the table and can shrink it, but it locks the table.

</details>

<details>
<summary>7. Why is autovacuum part of correctness, not just maintenance?</summary>

Dead tuples accumulate, statistics go stale, and transaction IDs advance toward wraparound. Autovacuum reclaims space, refreshes statistics, and prevents wraparound problems.

</details>

<details>
<summary>8. Why is planner cost not measured in milliseconds?</summary>

Cost is an abstract estimate built from statistics and settings such as `random_page_cost`. It is useful for comparing plans, not for predicting wall-clock time.

</details>

<details>
<summary>9. Why can the same schema be fast in development and slow in production?</summary>

Data volume, distribution, cache hit rate, concurrency, and statistics differ. The planner chooses plans from those inputs, so a plan that is fine for 100 rows can be wrong for 10 million.

</details>

<details>
<summary>10. Why run `ANALYZE` after a bulk load?</summary>

The planner uses statistics to estimate row counts and selectivity. Stale statistics produce bad estimates and bad plans until autovacuum or a manual `ANALYZE` catches up.

</details>

### Coding

<details>
<summary>11. Write a transaction that transfers 100 from account 1 to account 2.</summary>

**RUN IN: psql**

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;
```

Both updates commit together. If either fails, roll back the whole transaction.

</details>

<details>
<summary>12. Write a query that shows dead tuples and the last autovacuum for `tasks`.</summary>

**RUN IN: psql**

```sql
SELECT relname, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables
WHERE relname = 'tasks';
```

</details>

<details>
<summary>13. Write `EXPLAIN (ANALYZE, BUFFERS)` for a filtered `tasks` query and name the scan type.</summary>

**RUN IN: psql**

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM tasks WHERE status = 'todo';
```

Read the top node and its children. The scan type is `Seq Scan`, `Index Scan`, `Index Only Scan`, or `Bitmap Heap Scan`, depending on the data and indexes.

</details>

### Real-world scenarios

<details>
<summary>14. A morning report blocks checkout writes and the table bloats. What do you inspect?</summary>

The report's transaction length and isolation level. A long snapshot prevents vacuum from reclaiming dead tuples and can hold locks. Run reporting on a replica, shorten the transaction, or batch the work.

</details>

<details>
<summary>15. A table grows, `count(*)` is slow, and disk is filling. What do you check first?</summary>

Check `pg_stat_user_tables` for `n_dead_tup` and `last_autovacuum`, table and index sizes, and bloat. Then run `VACUUM (ANALYZE)`, tune autovacuum, and look for long transactions that block cleanup. Also check WAL and archive growth before assuming the table is the only cause.

</details>

### Explain it to a child

<details>
<summary>16. Explain MVCC like a library.</summary>

Imagine a library where every reader gets a photocopy of the page as it looked when they arrived. Writers add a new page instead of erasing the old one. Readers never see a half-written page, and they do not have to wait for writers.

</details>

## Flashcards

Deck export: [`book/revision/04-postgresql-engineering.tsv`](../revision/04-postgresql-engineering.tsv), cards `04-00-001` to `04-00-012`.

| # | Front | Back |
|---|---|---|
| 1 | What does ACID stand for? | Atomicity, Consistency, Isolation, Durability. |
| 2 | What does atomicity guarantee? | All statements in a transaction commit together or none do. |
| 3 | What problem does MVCC solve? | Readers see a consistent snapshot without blocking writers, and writers do not block readers. |
| 4 | Why does `UPDATE` create a new row version? | MVCC keeps the old version visible to existing snapshots until it is no longer needed. |
| 5 | What is the write-ahead log (WAL)? | An append-only log of changes written before data files, used for crash recovery and replication. |
| 6 | What does the query planner use to choose a plan? | Statistics and cost estimates for access paths, joins, and sorting. |
| 7 | Why might the planner choose a sequential scan over an index? | The table is small or the query needs a large fraction of rows, so a scan is cheaper. |
| 8 | What does autovacuum do? | Removes dead tuples, updates statistics, and helps prevent transaction ID wraparound. |
| 9 | What happens to a deleted row before vacuum runs? | The tuple remains as a dead version and its space is not yet reusable. |
| 10 | What is the difference between `EXPLAIN` and `EXPLAIN ANALYZE`? | `EXPLAIN` shows the estimated plan; `EXPLAIN ANALYZE` executes the query and shows actual times and rows. |
| 11 | What does `pg_stat_activity` show? | Current sessions, their state, waits, and running queries. |
| 12 | Why should lab SQL be idempotent? | It can be re-run safely without duplicate rows or errors. |

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Explain ACID, MVCC, WAL, planner, and autovacuum in one sentence each. |
| Day 3 | Re-run the lab setup script. Verify `tasks` has ~100k rows and `ANALYZE` ran. |
| Day 7 | Query `pg_stat_user_tables` for `tasks`. Explain `n_dead_tup` and `last_autovacuum`. |
| Day 14 | Run `EXPLAIN` on a simple filter. Identify the scan type without running `ANALYZE`. |
| Day 30 | Teach the mental model to someone else without looking at the book. |
| Day 60 | Explain how MVCC, WAL, and autovacuum interact when a row is updated, and what a long transaction changes. |

## Quick reference

### Connection and inspection

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi
```

**RUN IN: Any shell**

```text
psql -h localhost -p 5433 -U app -d taskapi
```

| Task | Command |
|---|---|
| List tables | `\dt` |
| Describe a table | `\d tasks` |
| List indexes | `\di` |
| Show privileges | `\dp tasks` |
| Show connection info | `\conninfo` |
| Time queries | `\timing` |
| Refresh statistics | `ANALYZE tasks;` |
| Reclaim dead tuples | `VACUUM (ANALYZE) tasks;` |

### Mental-model checklist

- [ ] I can explain ACID in one sentence per property.
- [ ] I can explain why MVCC avoids reader/writer blocking.
- [ ] I can explain what WAL is for.
- [ ] I can explain why the planner can be wrong.
- [ ] I can explain why autovacuum is not optional.

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [PostgreSQL documentation — MVCC](https://www.postgresql.org/docs/current/mvcc.html) | Multi-version concurrency control internals | Intermediate |
| [PostgreSQL documentation — WAL](https://www.postgresql.org/docs/current/wal.html) | Write-ahead log and crash recovery | Intermediate |
| [PostgreSQL documentation — Planner](https://www.postgresql.org/docs/current/planner-stats.html) | Statistics and cost estimation | Intermediate |
| [PostgreSQL documentation — Autovacuum](https://www.postgresql.org/docs/current/routine-vacuuming.html) | Autovacuum configuration and monitoring | Intermediate |
| [PostgreSQL documentation — EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) | Reading query plans | Beginner–Intermediate |
| [PostgreSQL Exercises](https://pgexercises.com/) | Practice SQL against real schemas | Beginner–Intermediate |
| [explain.dalibo.com](https://explain.dalibo.com/) | Visual plan analysis | Intermediate |
| [Use The Index, Luke!](https://use-the-index-luke.com/) | Index design across databases | Intermediate–Advanced |

## Per-File Recall Sets

### Basic (5)

1. **What is the default PostgreSQL superuser created during initialization?**
   - Answer: `postgres`

2. **Which command starts an interactive psql session as the superuser?**
   - Answer: `psql -U postgres`

3. **What does `\l` do inside psql?**
   - Answer: Lists all databases.

4. **What does `\dt` do inside psql?**
   - Answer: Lists all tables in the current database.

5. **How do you exit psql?**
   - Answer: `\q` or Ctrl+D.

### Conceptual (5)

1. **Why does PostgreSQL use a process-per-connection model instead of threads?**
   - Answer: Isolation—each backend process has its own memory space, so a crash in one connection cannot corrupt another. It also simplifies locking and avoids global interpreter lock issues.

2. **What is the relationship between a cluster, a database, a schema, and a table?**
   - Answer: Cluster (data directory) contains databases; each database contains schemas; each schema contains tables (and other objects). The default schema is `public`.

3. **Explain the purpose of the `template1` and `template0` databases.**
   - Answer: `template1` is the default template for `CREATE DATABASE` (user-modifiable). `template0` is pristine (no user objects, encoding fixed) and used for creating databases with different encodings or locale settings.

4. **What happens when you run `CREATE DATABASE` without specifying a template?**
   - Answer: PostgreSQL copies `template1` by default.

5. **Why is the `postgres` database created by initdb and when would you use it?**
   - Answer: It's a default maintenance database for administrative connections; used when you need a database to connect to before creating your own (e.g., for running `CREATE DATABASE`).

### Coding (3)

1. **Write SQL to create a new database named `lab_db` owned by the `postgres` user with UTF8 encoding.**
   ```sql
   CREATE DATABASE lab_db OWNER postgres ENCODING 'UTF8';
   ```

2. **Write the psql meta-commands to: (a) connect to `lab_db`, (b) create a schema `app`, (c) set the search path to `app,public`.**
   ```
   \c lab_db
   CREATE SCHEMA app;
   SET search_path TO app,public;
   ```

3. **Write a query that returns the current database name, current user, and server version.**
   ```sql
   SELECT current_database(), current_user, version();
   ```

### Real-World (2)

1. **You're onboarding a new developer. They run `psql` and get `psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed`. What are the three most likely causes?**
   - Answer: (1) PostgreSQL service not running (`systemctl start postgresql` or `brew services start postgresql`), (2) wrong port (check `postgresql.conf` or `psql -p 5433`), (3) `pg_hba.conf` rejecting local connections (check auth method for local/unix sockets).

2. **A CI pipeline creates a fresh database per test run using `createdb -T template1 myapp_test`. One run fails with `source database "template1" is being accessed by other users`. Why and how do you fix it?**
   - Answer: Another session is connected to `template1` (e.g., a stray psql). Fix: terminate connections to `template1` first (`SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='template1';`) or use `template0` which is never connected to.

### Explain-to-Child (1)

1. **Explain a PostgreSQL "cluster" like you're talking to a 10-year-old.**
   - Answer: Imagine a big filing cabinet (the cluster). Inside it, each drawer is a "database." Inside each drawer, you have folders called "schemas." Inside those folders, you keep your papers—those are "tables." The cabinet comes with one drawer already made called "postgres" for the librarian, and two master templates called "template0" and "template1" that get photocopied whenever you ask for a new drawer.

## Next

Next file: [01 Data types and advanced SQL](01-data-types-and-advanced-sql.md). You will choose types deliberately and replace application loops with CTEs, window functions, and triggers.
