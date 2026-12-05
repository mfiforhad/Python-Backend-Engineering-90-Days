# 04/01 — Data Types and Advanced SQL

> **You are here:** [04 overview](README.md) → [00 Mental model and lab](00-mental-model-and-lab.md) → **01 Data types and advanced SQL** → [02 Indexes and query plans](02-indexes-and-query-plans.md)

The lab exists. Now you choose types deliberately and replace application loops with SQL features that are faster and easier to review.

## What you will build

- Correct type choices for IDs, text, time, money, JSON, arrays, ranges, and enums.
- Queries that use CTEs, recursive CTEs, window functions, `LATERAL`, `FILTER`, and `GROUPING SETS`.
- A view, a materialized view, two triggers, an idempotent upsert, and functions/procedures.

## Why it matters

Most schema bugs are type bugs. A `float` column loses a cent on every invoice. A `TIMESTAMP` without a time zone drifts when the server moves. A `VARCHAR(255)` gives you a length limit without the rule you actually meant.

The same is true for query shape. A loop in Python that runs one query per row is a hundred network round trips. A window function answers the same question in one pass.

Two analogies help:

- **Data types are labeled containers.** Pick the container that matches what you are storing, or the contents leak or distort.
- **A CTE is a named scratch pad.** You write an intermediate result once, name it, and use it in the main query.

## New terms

| Term | Meaning |
|---|---|
| **UUID** | A 128-bit identifier, often generated with `gen_random_uuid()` or `uuidv7()`. |
| **`TIMESTAMPTZ`** | A timestamp that stores an instant in UTC and displays in the session time zone. |
| **`NUMERIC`** | An exact decimal type. Use it for money. |
| **`JSONB`** | Binary JSON that supports indexing and operators. |
| **Range type** | A type such as `tstzrange` that represents an interval with bounds. |
| **Enum** | A named type with a fixed, small set of allowed values. |
| **CTE** | Common table expression. A named subquery written with `WITH`. |
| **Recursive CTE** | A CTE that refers to itself to walk a hierarchy. |
| **Window function** | A calculation across a set of rows related to the current row, without collapsing them. |
| **`LATERAL`** | Lets a subquery reference columns from an earlier table in the same query. |
| **`FILTER`** | A clause that limits an aggregate to rows matching a condition. |
| **`GROUPING SETS`** | Returns several groupings in one query. |
| **View** | A saved query that runs each time you select from it. |
| **Materialized view** | A stored query result that you refresh on demand. |
| **Trigger** | A function that PostgreSQL runs automatically before or after a table change. |
| **Upsert** | `INSERT ... ON CONFLICT`, an atomic insert-or-update. |
| **Keyset pagination** | Pagination with `WHERE (created_at, id) < (...)`, faster than large `OFFSET`. |

## Before you start

The lab from [00 Mental model and lab](00-mental-model-and-lab.md) must exist: `tasks` has 100,000 rows, and `task_history`, `categories`, and `jobs` exist.

SQL blocks in this file run at the `psql` prompt (**RUN IN: psql**). Connect first:

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi
```

---

## Part C — Data types that matter

The schema from chapter 03 used `UUID`, `TEXT`, `TIMESTAMPTZ`, and enums. Here is the reasoning behind those choices, plus the types you will meet next.

### C1. IDs: UUID vs bigint

| Choice | Use when | Trade-off |
|---|---|---|
| `BIGINT GENERATED ALWAYS AS IDENTITY` | Internal IDs, single database, you want small and sequential. | Reveals row counts; harder to merge across systems. |
| `UUID` with `gen_random_uuid()` | Public IDs, distributed systems, IDs generated before insert. | Larger; random UUIDs have poor index locality. |
| `UUIDv7` with `uuidv7()` | You want time-ordered UUIDs. Available since PostgreSQL 18; the book baseline is 19. | Newer; on PostgreSQL 16 use `gen_random_uuid()`. |

Chapter 03 used UUIDs because the API exposes task IDs and because UUIDs are easy to generate in application code.

Test the built-in generators.

**RUN IN: psql**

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

`uuidv7()` is available in PostgreSQL 18+. The book baseline is PostgreSQL 19. On PostgreSQL 16 (the documented compatibility floor), use `gen_random_uuid()`.

Random UUIDs are fine for primary keys at moderate scale. If you insert millions of rows per day and index locality matters, consider UUIDv7 or a `bigint` internal key.

> **Analogy:** A `bigint` key is a numbered ticket at a bakery: short, sequential, and easy to file. A UUID is a passport number: unique across every bakery in the world, but longer and harder to sort locally.

### C2. Text

Use `TEXT` for strings. In PostgreSQL, `TEXT` and `VARCHAR(n)` have the same performance. `VARCHAR(n)` only adds a length check.

These are column definitions, not standalone commands.

Prefer:

```sql
title TEXT NOT NULL CHECK (length(trim(title)) > 0)
```

over:

```sql
title VARCHAR(255) NOT NULL
```

The `CHECK` expresses the real rule: the title must not be blank.

For case-insensitive email uniqueness, index the normalized expression:

**RUN IN: psql**

```sql
CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_key ON users (lower(email));
```

Then query with the same expression (the `$1` is a parameter placeholder, not literal `psql` syntax):

**ILLUSTRATIVE — parameter placeholder**

```sql
SELECT id, email FROM users WHERE lower(email) = lower($1);
```

The expression must match the index expression exactly.

### C3. Time

Use `TIMESTAMPTZ` for timestamps that represent an instant in time.

- `TIMESTAMPTZ` stores UTC.
- It displays in the session time zone.
- `TIMESTAMP` (without time zone) stores a wall-clock value with no zone. It is easy to misuse.

Check your session.

**RUN IN: psql**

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

> **Analogy:** `TIMESTAMPTZ` is a shipping label with a time zone; `TIMESTAMP` is a handwritten wall-clock note that means different things in different ports.

### C4. Numbers

| Type | Use for | Avoid for |
|---|---|---|
| `INTEGER` | Counts up to about 2.1 billion. | Large IDs, money. |
| `BIGINT` | Large counts and IDs. | Money with decimals. |
| `NUMERIC(precision, scale)` | Money and exact decimals. | High-volume scientific calculations. |
| `DOUBLE PRECISION` | Measurements, approximate math. | Money. |

Test the difference.

**RUN IN: psql**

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

> **Analogy:** `NUMERIC` is a ledger that keeps every cent; `float` is a measuring cup with a rounded mark. Close is fine for soup, not for money.

### C5. JSONB

Use `JSONB` when the shape is genuinely flexible: webhook payloads, feature flags, unstructured metadata.

- `JSONB` is binary, supports indexing, and removes duplicate keys.
- `JSON` preserves the original text and key order, but is less useful for querying.

Test the operators.

**RUN IN: psql**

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

> **Analogy:** `JSONB` is a labeled backpack: great for carrying an unpredictable mix of gear, but a poor place to store the passport you need to show at every checkpoint.

### C6. Arrays, ranges, and enums

**Arrays** are useful for small lists such as tags.

**RUN IN: psql**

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

**Ranges** are useful for bookings and time windows.

**RUN IN: psql**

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

An exclusion constraint can prevent overlapping bookings. You will build one in C8; the range type is available now.

> **Analogy:** A range is a booked meeting room slot. Two bookings overlap if their time ranges intersect; an exclusion constraint is the receptionist who refuses the second key.

**Enums** are good for a small, stable set of values: `todo`, `in_progress`, `done`, `archived`.

- Adding a value is easy: `ALTER TYPE task_status ADD VALUE 'blocked';`
- Removing or renaming values is harder.
- If users can edit the list, use a lookup table instead.

### C7. NULL and constraints

`NULL` means "unknown," not "empty string" and not "zero."

**RUN IN: psql**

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

### C8. Exclusion constraints

An exclusion constraint says: no two rows may have values that conflict under a given operator. For bookings, the rule is "the same room cannot have overlapping time ranges."

It needs `btree_gist` so GiST can combine equality on `room_id` with overlap on `during`.

**RUN IN: psql**

```sql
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
```

Insert two back-to-back bookings. Half-open ranges `[)` do not overlap at the boundary.

**RUN IN: psql**

```sql
INSERT INTO bookings (room_id, during) VALUES
('aaaaaaaa-0000-4000-8000-000000000001',
 tstzrange('2026-01-01 09:00+00', '2026-01-01 10:00+00')),
('aaaaaaaa-0000-4000-8000-000000000001',
 tstzrange('2026-01-01 10:00+00', '2026-01-01 11:00+00'));
```

Now try an overlapping booking.

**RUN IN: psql**

```sql
INSERT INTO bookings (room_id, during) VALUES
('aaaaaaaa-0000-4000-8000-000000000001',
 tstzrange('2026-01-01 09:30+00', '2026-01-01 10:30+00'));
```

Expected error:

```text
ERROR:  conflicting key value violates exclusion constraint "bookings_room_id_during_excl"
DETAIL:  Key (room_id, during)=(aaaaaaaa-0000-4000-8000-000000000001, ["2026-01-01 09:30:00+00","2026-01-01 10:30:00+00")) conflicts with existing key (room_id, during)=(aaaaaaaa-0000-4000-8000-000000000001, ["2026-01-01 09:00:00+00","2026-01-01 10:00:00+00")).
```

The database enforces the rule, not the application. That matters when two requests race.

### Checkpoint C

You can choose:

- `UUID` vs `bigint` for a new table.
- `TIMESTAMPTZ` vs `TIMESTAMP` for an event.
- `NUMERIC` vs `float` for money.
- `JSONB` vs a real column for a field you filter often.
- `NOT NULL` and `CHECK` for a business rule.
- Add an exclusion constraint for overlapping ranges.

---

## Part D — Advanced SQL you will actually use

These features are not academic. They replace loops, extra round trips, and application code.

### D1. CTEs

A **CTE** is a named subquery.

**RUN IN: psql**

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
 Ada Lovelace |      13334
 Grace Hopper |      13334
 Alan Turing  |      13334
(3 rows)
```

CTEs make complex queries readable. In modern PostgreSQL, a CTE that is used once is usually inlined into the main query. If you need to force materialization, use this pattern (the `...` is the CTE body):

**ILLUSTRATIVE — replace the ellipsis**

```sql
WITH todo AS MATERIALIZED (
    ...
)
SELECT ...
```

Do not use `MATERIALIZED` by default. It can make queries slower.

### D2. Recursive CTEs

A **recursive CTE** walks a hierarchy. The `categories` table has `parent_id`.

**RUN IN: psql**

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

> **Analogy:** A window function is a stadium scoreboard: each seat keeps its own row, while the board also shows the running total for the whole section.

Top three open tasks per owner.

**RUN IN: psql**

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

`LATERAL` lets a subquery reference columns from the table before it. This is perfect for "top N per group."

**RUN IN: psql**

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
-------------------+-------------------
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

`FILTER` makes conditional aggregates readable.

**RUN IN: psql**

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
 11111111-1111-4111-8111-111111111111 | 33335 | 13334 | 3333
 22222222-2222-4222-8222-222222222222 | 33336 | 13334 | 3335
 33333333-3333-4333-8333-333333333333 | 33334 | 13334 | 3333
(3 rows)
```

`GROUPING SETS` returns several groupings in one pass.

**RUN IN: psql**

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

A **view** is a saved query. It runs every time you select from it.

**RUN IN: psql**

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

A **materialized view** stores the result. It is fast to read but stale until you refresh.

**RUN IN: psql**

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS task_status_counts AS
SELECT status, count(*) AS total
FROM tasks
GROUP BY status;

CREATE UNIQUE INDEX IF NOT EXISTS task_status_counts_status_idx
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

Keep `updated_at` correct.

**RUN IN: psql**

```sql
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS tasks_set_updated_at ON tasks;

CREATE TRIGGER tasks_set_updated_at
BEFORE UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

Test it.

**RUN IN: psql**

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

Write an audit row when status changes.

**RUN IN: psql**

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

DROP TRIGGER IF EXISTS tasks_log_status ON tasks;

CREATE TRIGGER tasks_log_status
AFTER UPDATE OF status ON tasks
FOR EACH ROW EXECUTE FUNCTION log_task_status_change();
```

Test it.

**RUN IN: psql**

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

### D7a. Functions and procedures

A function returns a value and runs inside the caller's statement. A procedure is invoked with `CALL` and can manage its own transaction boundaries.

**RUN IN: psql**

```sql
CREATE OR REPLACE FUNCTION open_task_count(p_project_id uuid)
RETURNS integer
LANGUAGE sql
STABLE
AS $$
  SELECT count(*)
  FROM tasks
  WHERE project_id = p_project_id
    AND status <> 'done';
$$;

SELECT open_task_count('00000000-0000-0000-0000-000000000001');
```

A procedure for a maintenance task:

```sql
CREATE TABLE IF NOT EXISTS tasks_archive (
  id uuid PRIMARY KEY,
  title text NOT NULL,
  status task_status NOT NULL,
  completed_at timestamptz NOT NULL
);

CREATE OR REPLACE PROCEDURE archive_done_tasks(p_before timestamptz)
LANGUAGE plpgsql
AS $$
BEGIN
  INSERT INTO tasks_archive (id, title, status, completed_at)
  SELECT id, title, status, updated_at
  FROM tasks
  WHERE status = 'done' AND updated_at < p_before;

  DELETE FROM tasks
  WHERE status = 'done' AND updated_at < p_before;

  COMMIT;
END;
$$;

CALL archive_done_tasks(now() - interval '90 days');
```

Call this procedure outside an explicit transaction. Its internal `COMMIT` cannot run inside a `BEGIN` block that you opened yourself.

Rules:

- Use `LANGUAGE sql` for a simple query; use `plpgsql` when you need control flow.
- Mark a function `STABLE` when it reads but does not write; `VOLATILE` is the default.
- Do not put `COMMIT` in a function. Use a procedure when you need transaction control.
- Set `search_path` explicitly in `SECURITY DEFINER` functions, and grant execute narrowly.
- A function called per row can hide an N+1 pattern. Prefer set-based SQL.

### D8. Upsert and RETURNING

`INSERT ... ON CONFLICT` is an atomic upsert.

**RUN IN: psql**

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

## What just happened

You turned type choices into rules and replaced loops with set-based SQL:

- `UUID`, `TEXT`, `TIMESTAMPTZ`, `NUMERIC`, `JSONB`, arrays, ranges, and enums now have reasons behind them.
- `NULL` handling and constraints are explicit.
- Exclusion constraints let the database reject overlapping ranges.
- CTEs, recursive CTEs, window functions, `LATERAL`, `FILTER`, and `GROUPING SETS` answer questions in one pass.
- Views and materialized views separate live reads from expensive reports.
- Triggers keep `updated_at` and audit history correct.
- `ON CONFLICT` makes retries and webhooks idempotent.

## Production considerations

- Choose types for the lifetime of the data. Changing a column type on a large table can rewrite the table and hold locks.
- Use `NUMERIC` for money, `TIMESTAMPTZ` for instants, and `TEXT` plus a `CHECK` instead of arbitrary `varchar(n)` limits.
- Use `JSONB` for flexible attributes, not for fields you join, filter, or constrain often.
- Every expression and partial index costs writes. Add them for measured queries, and build them with `CREATE INDEX CONCURRENTLY` on live tables.
- Materialized views need a refresh strategy. `REFRESH ... CONCURRENTLY` requires a unique index and still does work.
- Keep triggers small. They run inside the writing transaction and their failures abort the write.

## Security notes

- Constraints enforce data rules, not authorization. Use grants and row-level security for access control.
- Do not store secrets in `JSONB` or log full row values from triggers.
- Validate the size and shape of untrusted `JSONB`. Large documents can bloat rows and indexes.
- Prefer `SECURITY INVOKER` functions. If you need `SECURITY DEFINER`, pin `search_path` and grant execute narrowly.
- Build dynamic SQL with `format('%I', ...)` and `format('%L', ...)` or `USING` parameters; never concatenate user input.
- Treat exclusion constraints as a correctness control, not a substitute for application-level validation and clear error messages.

## Common errors

### 1. `could not create unique index`

```text
ERROR:  could not create unique index "users_email_key"
DETAIL:  Key (email)=(ada@example.com) is duplicated.
```

**Cause:** Duplicate data violates the uniqueness rule.

**Fix:** Find and resolve duplicates before creating the unique index.

**RUN IN: psql**

```sql
SELECT email, count(*)
FROM users
GROUP BY email
HAVING count(*) > 1;
```

### 2. `refresh materialized view ... concurrently requires a unique index`

```text
ERROR:  cannot refresh materialized view "task_status_counts" concurrently
DETAIL:  A unique index is required.
```

**Cause:** `REFRESH MATERIALIZED VIEW CONCURRENTLY` needs a unique index on the materialized view.

**Fix:** Create a unique index on a column set that uniquely identifies each row.

### 3. `invalid input syntax for type uuid`

```text
ERROR:  invalid input syntax for type uuid: "abc"
```

**Cause:** The value is not a UUID, or it contains whitespace or quotes.

**Fix:** Use a valid UUID and let the driver bind it as a parameter. Do not build UUID literals with string concatenation.

### 4. `duplicate key value violates unique constraint`

```text
ERROR:  duplicate key value violates unique constraint "users_email_key"
```

**Cause:** The row already exists.

**Fix:** Use `ON CONFLICT` for an idempotent write, or check first. Do not catch and ignore the error without understanding it.

### 5. `there is no unique or exclusion constraint matching the ON CONFLICT specification`

```text
ERROR:  there is no unique or exclusion constraint matching the ON CONFLICT specification
```

**Cause:** `ON CONFLICT (email)` has no matching unique constraint or index.

**Fix:** Add the unique constraint or index, or use the correct conflict target.

### More errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `column "..." does not exist` | Typo or migration not applied | Check `\d table_name`, apply migrations, verify database |
| `operator does not exist: uuid = text` | Comparing UUID to text literal | Cast the literal: `'...'::uuid` or use a parameter |
| `value too long for type character varying(n)` | Input exceeds `VARCHAR(n)` limit | Use `TEXT` with a `CHECK` constraint instead |
| `ERROR: recursive query ... infinite loop` | Cycle in hierarchy data | Add a cycle detection column or `LIMIT` in the recursive CTE |
| `trigger for relation ... already exists` | Re-running trigger creation without `OR REPLACE` | Use `CREATE OR REPLACE FUNCTION` and `DROP TRIGGER IF EXISTS` before create |

## Practice

Do the exercises before opening any hint. Use the lab database.

### Exercise 1 — Choose the right type

For each field, name the PostgreSQL type you would use and why:

1. A public API identifier for an order.
2. An invoice total in dollars and cents.
3. The instant a webhook was received.
4. A flexible `settings` object that is occasionally filtered by key.
5. A lifecycle state with four fixed values.

<details>
<summary>Hint 1 — direction</summary>

Match each field to the type whose guarantees match its rules. Money and time have strict rules; flexible metadata does not.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Public identifier: UUID. Money: `NUMERIC` (or integer cents). Instant: `TIMESTAMPTZ`. Flexible metadata: `JSONB`. Fixed lifecycle state: an enum or a lookup table.

</details>

<details>
<summary>Solution</summary>

1. **Order API identifier:** `UUID` with `gen_random_uuid()` (or `uuidv7()` on PostgreSQL 18+; baseline 19). It can be generated before insert and does not reveal row counts.
2. **Invoice total:** `NUMERIC(12, 2)`, or store integer cents. Never `float`.
3. **Webhook received time:** `TIMESTAMPTZ`. It stores the instant in UTC.
4. **`settings` object:** `JSONB`. Index it with GIN if you filter by key.
5. **Lifecycle state:** an enum if the set is small and stable; a lookup table if users can edit it.

Common wrong turns: `VARCHAR(255)` for money, `TIMESTAMP` for events, and a free-text `status` column with no constraint.

</details>

### Exercise 2 — Add an audit trigger

Create a trigger that writes a `task_history` row when `tasks.status` changes.

<details>
<summary>Hint 1 — direction</summary>

You need a trigger function that compares `OLD.status` and `NEW.status`, then an `AFTER UPDATE OF status` trigger.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `IS DISTINCT FROM` so a `NULL` status does not cause a false change. Insert into `task_history (task_id, old_status, new_status)`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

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

DROP TRIGGER IF EXISTS tasks_log_status ON tasks;

CREATE TRIGGER tasks_log_status
AFTER UPDATE OF status ON tasks
FOR EACH ROW EXECUTE FUNCTION log_task_status_change();
```

Test. Reset the row first so the exercise is repeatable:

**RUN IN: psql**

```sql
UPDATE tasks SET status = 'todo'
WHERE id = 'c0000001-0000-4000-8000-000000000001';

UPDATE tasks SET status = 'done'
WHERE id = 'c0000001-0000-4000-8000-000000000001';

SELECT task_id, old_status, new_status
FROM task_history
ORDER BY id DESC
LIMIT 1;
```

</details>

### Exercise 3 — Walk the category tree

Write a recursive CTE that shows each category with its depth.

<details>
<summary>Hint 1 — direction</summary>

Start from the rows where `parent_id IS NULL`, then join the table back to the CTE on `c.parent_id = t.id`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `WITH RECURSIVE tree AS (...)`, and add `t.depth + 1` in the recursive branch. Order by `depth, name`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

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

### Exercise 4 — Top 3 per owner

Return the three newest open tasks for each owner.

<details>
<summary>Hint 1 — direction</summary>

Rank rows inside each owner with a window function, then filter the ranked result.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `row_number() OVER (PARTITION BY owner_id ORDER BY created_at DESC)` in a subquery, then `WHERE rn <= 3`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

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

### Exercise 5 — Materialized view

Create a materialized view of task counts by status, add a unique index, and refresh it concurrently.

<details>
<summary>Hint 1 — direction</summary>

A materialized view is `CREATE MATERIALIZED VIEW ... AS SELECT ...`. A concurrent refresh needs a unique index first.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Group by `status`, add `CREATE UNIQUE INDEX ... ON task_status_counts (status)`, then `REFRESH MATERIALIZED VIEW CONCURRENTLY`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS task_status_counts AS
SELECT status, count(*) AS total
FROM tasks
GROUP BY status;

CREATE UNIQUE INDEX IF NOT EXISTS task_status_counts_status_idx
ON task_status_counts (status);

REFRESH MATERIALIZED VIEW CONCURRENTLY task_status_counts;

SELECT status, total FROM task_status_counts ORDER BY status;
```

`CONCURRENTLY` requires the unique index. A plain `REFRESH` is faster but blocks readers.

</details>

## Active recall

Answer with the book closed. Then check.

<details>
<summary>1. Why should money never be stored as `float`?</summary>

Floating-point types cannot represent many decimal fractions exactly. Sums drift by cents. Use `NUMERIC` or integer cents.

</details>

<details>
<summary>2. What does `TIMESTAMPTZ` store, and what does it display?</summary>

It stores an instant in UTC and displays it in the session time zone.

</details>

<details>
<summary>3. When should you use `JSONB` instead of real columns?</summary>

For genuinely flexible or sparse data such as webhook payloads and metadata. Do not use it for fields you filter and join every day.

</details>

<details>
<summary>4. What is the difference between a view and a materialized view?</summary>

A view runs its query every time you read it. A materialized view stores the result and must be refreshed, so it can be stale.

</details>

<details>
<summary>5. Why is `row_number()` often better than a self-join for "top N per group"?</summary>

It ranks rows in one pass and keeps the query readable. A self-join often needs extra comparisons and can be slower.

</details>

<details>
<summary>6. What does `ON CONFLICT DO UPDATE` give you?</summary>

An atomic insert-or-update. It is the basis of idempotent writes for retries and webhooks.

</details>

## Flashcards

Deck export: [`book/revision/04-postgresql-engineering.tsv`](../revision/04-postgresql-engineering.tsv), cards `04-01-001` to `04-01-013`.

| # | Front | Back |
|---|---|---|
| 1 | `text` vs `varchar(n)`? | Both store variable-length strings; `varchar(n)` adds a length check. Prefer `text` plus a `CHECK` when needed. |
| 2 | When should you use `timestamptz`? | For event times and any value tied to a real instant; it stores UTC and converts on display. |
| 3 | Why avoid `money`? | Its locale and rounding behavior are surprising; use `numeric` for exact money values. |
| 4 | `jsonb` vs `json`? | `jsonb` is binary, indexable, and normalizes keys; `json` preserves the original text. |
| 5 | `uuid` vs `bigint` identity? | UUIDs are globally unique and unpredictable but larger; `bigint` is compact and ordered. |
| 6 | When is an array column useful? | A small set of values per row such as tags; index it with GIN when you filter by membership. |
| 7 | When is a range type useful? | For intervals such as bookings or price windows; pair it with an exclusion constraint. |
| 8 | What is a CTE? | A named subquery introduced with `WITH`, useful for readability and reuse. |
| 9 | What is a recursive CTE used for? | Traversing trees or graphs, such as an employee or category hierarchy. |
| 10 | Window function vs `GROUP BY`? | `GROUP BY` collapses rows; a window function keeps every row and adds an aggregate over a frame. |
| 11 | What does `LATERAL` let you do? | Run a subquery per row that can reference columns from the left-hand table. |
| 12 | What does `ON CONFLICT` require? | A unique or exclusion constraint that identifies the conflicting row. |
| 13 | What does an exclusion constraint enforce? | No two rows may have conflicting values under the given operators; for bookings, the same room cannot have overlapping ranges. |

## Quick reference

### Type choices

| Need | Use | Avoid |
|---|---|---|
| Public ID | `UUID` | Sequential IDs that reveal counts |
| Internal ID | `BIGINT GENERATED ALWAYS AS IDENTITY` | Random text |
| String | `TEXT` with `CHECK` | `VARCHAR(n)` as a fake rule |
| Instant | `TIMESTAMPTZ` | `TIMESTAMP` without a zone |
| Calendar date | `DATE` | Text |
| Money | `NUMERIC(p, 2)` or integer cents | `float` |
| Flexible metadata | `JSONB` | A column per possible key |
| Small fixed set | Enum or lookup table | Free text |

### SQL feature map

| Need | Feature |
|---|---|
| Name an intermediate result | `WITH` (CTE) |
| Walk a hierarchy | `WITH RECURSIVE` |
| Rank within groups | Window functions |
| Top N per outer row | `LATERAL` |
| Conditional counts | `count(*) FILTER (WHERE ...)` |
| Several groupings at once | `GROUPING SETS` |
| Expensive report | Materialized view |
| Keep `updated_at` or audit | Trigger |
| Idempotent insert | `ON CONFLICT` |

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| `UUID` for IDs | Public APIs, distributed systems, IDs generated in app | Internal high-volume tables where index size matters |
| `BIGINT IDENTITY` for IDs | Internal tables, single database, you want compact/sequential | Public APIs where enumeration is a risk |
| `TIMESTAMPTZ` | Event times, any instant tied to a clock | Birthdays, calendar dates without time zone |
| `NUMERIC` for money | Invoices, balances, anything where cents must add up | High-volume scientific calculations where speed > exactness |
| `JSONB` | Webhook payloads, feature flags, sparse metadata | Core fields you filter/join daily; use real columns |
| Array column | Small lists (tags, labels) per row | Large lists or lists you query element-by-element frequently |
| Range type | Bookings, price windows, scheduling intervals | Single timestamps; use two columns instead |
| Enum | Small, stable value sets (status, priority) | Lists that change often or need metadata (descriptions, colors) |
| CTE | Readability, breaking up complex queries | Forcing materialization by default; use `MATERIALIZED` hint only when needed |
| Recursive CTE | Org charts, category trees, graph walks | Deep hierarchies without cycle detection; can loop forever |
| Window function | Rank, running totals, top N per group | When `GROUP BY` already collapses rows to the grain you need |
| `LATERAL` | Top N per group, per-row subqueries | Simple joins where the subquery does not reference outer columns |
| `FILTER` | Conditional aggregates in one pass | Simple unconditional aggregates; use plain `count(*)` |
| `GROUPING SETS` | Multiple groupings in one query (subtotals + grand total) | Single grouping; adds complexity for no benefit |
| View | Simple saved queries that should always be live | Expensive queries that would be too slow on every read |
| Materialized view | Expensive dashboard/report queries | Data that must be real-time; refresh latency is unacceptable |
| Trigger | `updated_at`, audit log, simple invariants | Heavy business logic, external calls, long-running work |
| `ON CONFLICT` | Idempotent writes, webhooks, retries | When you want an error on duplicate instead of an update |

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | For each of 5 fields, name the right type and why: order ID, invoice total, webhook time, settings JSON, lifecycle state. |
| Day 3 | Write a CTE, recursive CTE, window function, `LATERAL`, and `FILTER` query from memory. |
| Day 7 | Create a materialized view, add a unique index, and refresh concurrently. Explain why the index is required. |
| Day 14 | Write a trigger for `updated_at` and an audit insert. Explain `BEFORE` vs `AFTER`. |
| Day 30 | Replace a Python loop with `ON CONFLICT` upsert. Explain why it is atomic. |
| Day 60 | Model a booking table with a range and exclusion constraint. Explain why a `CHECK` cannot enforce it. |

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [PostgreSQL documentation — Data Types](https://www.postgresql.org/docs/current/datatype.html) | Complete type reference | Beginner–Intermediate |
| [PostgreSQL documentation — JSON Functions](https://www.postgresql.org/docs/current/functions-json.html) | `jsonb` operators and indexing | Intermediate |
| [PostgreSQL documentation — WITH Queries](https://www.postgresql.org/docs/current/queries-with.html) | CTEs and recursive CTEs | Intermediate |
| [PostgreSQL documentation — Window Functions](https://www.postgresql.org/docs/current/functions-window.html) | Window function syntax and frames | Intermediate |
| [PostgreSQL documentation — Triggers](https://www.postgresql.org/docs/current/triggers.html) | Trigger creation and rules | Intermediate |
| [PostgreSQL documentation — Upsert](https://www.postgresql.org/docs/current/sql-insert.html#SQL-ON-CONFLICT) | `ON CONFLICT` syntax and examples | Intermediate |
| [PostgreSQL documentation — Window Functions](https://www.postgresql.org/docs/current/tutorial-window.html) | Window function patterns | Intermediate |
| [PostgreSQL documentation — Recursive Queries](https://www.postgresql.org/docs/current/queries-with.html#QUERIES-WITH-RECURSIVE) | Recursive CTE patterns | Intermediate |

## Per-File Recall Sets

### Basic (5)

1. **Why should you never use `float` or `real` for money?**
   - Answer: Floating-point types cannot represent many decimal fractions exactly (e.g., 0.1). Sums drift by cents. Use `NUMERIC` or store integer cents.

2. **What does `TIMESTAMPTZ` actually store, and how does it display?**
   - Answer: It stores an instant in UTC and displays it converted to the session time zone.

3. **What is the difference between `json` and `jsonb`?**
   - Answer: `jsonb` is binary, indexable, normalizes keys, and strips whitespace. `json` preserves the original text formatting. Use `jsonb` for almost everything.

4. **What does `UUID` generate by default with `gen_random_uuid()`?**
   - Answer: A version 4 (random) UUID. It is globally unique and unpredictable.

5. **What does `ON CONFLICT (email) DO UPDATE` require to exist?**
   - Answer: A unique constraint or unique index on the `email` column.

### Conceptual (6)

1. **When would you choose an enum over a lookup table for a status column?**
   - Answer: Use an enum when the set is small, stable, and never needs metadata (descriptions, colors, ordering). Use a lookup table when users can edit the list or you need extra attributes per value.

2. **Why does `NULL = NULL` evaluate to false (unknown) in SQL?**
   - Answer: `NULL` means "unknown value." Two unknowns are not equal to each other. Use `IS DISTINCT FROM` or `IS NOT DISTINCT FROM` for null-safe comparison.

3. **What is the practical difference between a view and a materialized view?**
   - Answer: A view is a saved query that runs every time you select from it (always fresh). A materialized view stores the result physically and must be refreshed (can be stale but fast for expensive aggregations).

4. **When does a recursive CTE risk an infinite loop?**
   - Answer: When the data has cycles (e.g., a category that is its own ancestor). The CTE will recurse until it hits the default limit or runs out of memory. Add a `path` array and check `NOT id = ANY(path)` to detect cycles.

5. **Why is `row_number()` preferred over a correlated subquery for "top N per group"?**
   - Answer: `row_number()` computes ranks in a single pass over the data. A correlated subquery typically executes once per outer row, which is much slower on large datasets.

6. **Why can't a `CHECK` constraint prevent overlapping bookings?**
   - Answer: A `CHECK` constraint sees only the current row. Overlap depends on other rows. Use an exclusion constraint with `room_id WITH =` and `during WITH &&`, backed by `btree_gist` for the equality operator.

### Coding (3)

1. **Write a `CREATE TABLE` for a `products` table with: UUID primary key, name (text, not null), price in cents (integer, not null), tags (text array), metadata (jsonb), created_at (timestamptz default now()), updated_at (timestamptz default now()).**
   ```sql
   CREATE TABLE products (
       id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
       name TEXT NOT NULL,
       price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
       tags TEXT[] DEFAULT '{}',
       metadata JSONB DEFAULT '{}',
       created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
       updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
   );
   ```

2. **Write a recursive CTE that finds all descendants of category `id = '00000001-0000-4000-8000-000000000001'` (include depth) and stops if it detects a cycle.**
   ```sql
   WITH RECURSIVE tree AS (
       SELECT id, name, parent_id, 1 AS depth, ARRAY[id] AS path
       FROM categories
       WHERE id = '00000001-0000-4000-8000-000000000001'

       UNION ALL

       SELECT c.id, c.name, c.parent_id, t.depth + 1, t.path || c.id
       FROM categories c
       JOIN tree t ON c.parent_id = t.id
       WHERE NOT c.id = ANY(t.path)
   )
   SELECT * FROM tree ORDER BY depth;
   ```

3. **Write an `INSERT ... ON CONFLICT` that upserts a user by email and returns the final row.**
   ```sql
   INSERT INTO users (email, display_name)
   VALUES ('ada@example.com', 'Ada L.')
   ON CONFLICT (email) DO UPDATE
   SET display_name = EXCLUDED.display_name
   RETURNING id, email, display_name;
   ```

### Real-World (2)

1. **A teammate adds a `status` column as `TEXT` with no constraint. Six months later, you find `status` values: `active`, `ACTIVE`, `Active`, `pending`, `pendng`. What is the root cause and the fix?**
   - Answer: Root cause: no domain integrity. Fix: change to an enum or add a `CHECK` constraint with allowed values, then backfill/clean the dirty data.

2. **Your dashboard query joins `tasks` (10M rows) to `users` (500K rows) and groups by `users.email`. It takes 12 seconds. You change the group by to `users.id` (bigint primary key) and it drops to 0.8 seconds. Why?**
   - Answer: Grouping by a large text column (email) requires more memory for hash aggregation and more comparisons. Grouping by an integer primary key is much faster. Use the PK for grouping; join to email only in the outer select if needed.

### Explain-to-Child (1)

1. **Explain `JSONB` like you're talking to a 10-year-old who knows what a backpack is.**
   - Answer: `JSONB` is like a magical backpack. You can stuff anything in it—strings, numbers, lists, even other backpacks—and it organizes everything so you can find any item instantly by its name. Unlike a messy backpack where you have to dump everything out to find your pencil, `JSONB` keeps a secret index so `SELECT metadata->>'color'` is fast.

## Next

Next file: [02 Indexes and query plans](02-indexes-and-query-plans.md). You will make these queries fast and learn to read the planner's plan.
