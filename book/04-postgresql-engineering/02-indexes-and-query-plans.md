# 04/02 — Indexes and Query Plans

> **You are here:** [04 overview](README.md) → [01 Data types and advanced SQL](01-data-types-and-advanced-sql.md) → **02 Indexes and query plans** → [03 Transactions and concurrency](03-transactions-and-concurrency.md)

The queries work. Now you make them fast, and you learn to prove it with a plan instead of a hunch.

## What you will build

- B-tree, partial, composite, covering, expression, GIN, and BRIN indexes.
- Full-text search with `tsvector`, `ts_rank`, and `pg_trgm`.
- A before/after `EXPLAIN (ANALYZE, BUFFERS)` comparison for the same query.
- A checklist for reading any plan and choosing the next fix.

## Why it matters

At 1,000 rows almost every query is fast. At 10 million rows the same query can take seconds because the planner chose a different plan. You cannot fix what you cannot see, and `EXPLAIN` is how you see.

Two analogies:

- **An index is a book index.** It lets you jump to the pages you need instead of reading the whole book.
- **`EXPLAIN` is the recipe, not the meal.** It shows the steps PostgreSQL chose and, with `ANALYZE`, how long each step actually took.

## New terms

| Term | Meaning |
|---|---|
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
| **Heap fetch** | A visit to the table to check row visibility or fetch a column. |
| **Visibility map** | A map that records which pages contain only visible rows; `VACUUM` updates it. |
| **`work_mem`** | Memory available to a sort or hash operation before it spills to disk. |
| **`CREATE INDEX CONCURRENTLY`** | Build an index without blocking reads and writes for the whole build. |
| **Skip scan** | PostgreSQL 18+ B-tree optimization that can use a trailing column when the leading column has few distinct values. |
| **`pg_trgm`** | Extension for fuzzy and substring matching with trigram GIN or GiST indexes. |

## Before you start

The lab from [00 Mental model and lab](00-mental-model-and-lab.md) must exist, including the 100,000 seed rows and `ANALYZE`.

SQL blocks run at the `psql` prompt (**RUN IN: psql**). Connect first:

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi
```

When a plan says "on the test database," it means the reference run recorded while writing this chapter. Your timings and exact plans will differ; compare structure, not milliseconds.

---

## Part E — Indexes: make the planner choose you

An index is a separate data structure that lets PostgreSQL find rows without reading the whole table.

The cost is real: every index must be updated on insert, update, and delete. Index the queries you run, not every column.

> **Analogy:** An index is the index at the back of a textbook. It gets you to the right page fast, but every new page means updating the index too.

### E1. B-tree basics

The default index type is **B-tree**. It supports:

- Equality: `WHERE status = 'todo'`
- Ranges: `WHERE created_at >= ...`
- Sorting: `ORDER BY created_at DESC`
- Prefix matching: `WHERE title LIKE 'Seed%'` in the right collation

A composite index is ordered by its columns:

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_owner_status_created_idx
ON tasks (owner_id, status, created_at DESC);
```

This index can help:

- `WHERE owner_id = ...`
- `WHERE owner_id = ... AND status = ...`
- `WHERE owner_id = ... AND status = ... ORDER BY created_at DESC`

It cannot efficiently help a query that filters only on `status` or only on `created_at`. The leading column matters.

### E2. Measure a slow query

This query returns the 20 newest open tasks.

**RUN IN: psql**

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

On the test database, before adding an index, the plan is a scan plus a sort. The exact numbers depend on your PostgreSQL version and statistics; the shape is what matters:

```text
Limit
  ->  Sort
        Sort Key: created_at DESC
        Sort Method: top-N heapsort  Memory: ...
        ->  Bitmap Heap Scan on tasks
              Recheck Cond: (status = 'todo'::task_status)
              Filter: (deleted_at IS NULL)
              ->  Bitmap Index Scan on tasks_project_status_idx
                    Index Cond: (status = 'todo'::task_status)
```

On PostgreSQL 18+, a B-tree **skip scan** can use the trailing `status` column even though `project_id` leads the index, because `project_id` has only a few distinct values. Older versions may show a `Seq Scan` instead. Either way, the query reads about 40,000 rows and sorts them.

Read the story:

- PostgreSQL found about 40,000 matching rows.
- It used `tasks_project_status_idx` (or a sequential scan on older versions), but the index does not provide `created_at DESC` order.
- It sorted all matching rows to get the top 20.
- It read the heap because no index matched both the predicate and the required order.
- Total time: tens of milliseconds on this machine.

The existing `(project_id, status)` index does not provide the `created_at DESC` order this query needs. PostgreSQL still has to sort.

Now add an index that matches the query exactly.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_status_created_idx
ON tasks (status, created_at DESC)
WHERE deleted_at IS NULL;
```

Run the same `EXPLAIN`.

**RUN IN: psql**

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
Limit  (cost=0.42..5.50 rows=20 width=39)
       (actual time=0.038..0.044 rows=20.00 loops=1)
  Buffers: shared hit=2 read=3
  ->  Index Scan using tasks_status_created_idx on tasks
      (cost=0.42..10204.98 rows=40195 width=39)
      (actual time=0.036..0.041 rows=20.00 loops=1)
        Index Cond: (status = 'todo'::task_status)
Execution Time: 0.067 ms
```

What changed:

- No `Sort`. The index already stores rows in `created_at DESC` order.
- No `Bitmap Heap Scan` over 2,326 blocks. PostgreSQL reads only the rows it needs.
- Execution time dropped from about 17 ms to about 0.07 ms on this machine.

The `WHERE deleted_at IS NULL` makes this a **partial index**. It is smaller than a full index and only covers rows the query can use.

The partial index is used only when the query includes a predicate that matches the index predicate. If you query deleted rows too, you need a different index.

### E3. Composite index for a filtered list

Now filter by owner as well.

> **Analogy:** A composite index is a phone book sorted by last name and then first name. It helps when you search both columns in that order; it is awkward when you know only the first name.

**RUN IN: psql**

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

Add the composite index.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_owner_status_created_idx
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

> **Analogy:** A covering index is an index card with the answer written on the back. PostgreSQL does not need to walk to the shelf (the table) at all.

Add `title` to the index as an included column.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_status_covering_idx
ON tasks (status, created_at DESC)
INCLUDE (title)
WHERE deleted_at IS NULL;

VACUUM (ANALYZE, INDEX_CLEANUP ON) tasks;
```

Run:

**RUN IN: psql**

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

Why run `VACUUM` first? An index-only scan still needs to know whether each row version is visible. The visibility map tracks that. `VACUUM` updates it. `INDEX_CLEANUP ON` matters after updates: dead index entries can keep pages from becoming all-visible, leaving `Heap Fetches` above zero even after a plain `VACUUM`. If `Heap Fetches` is still high, run `VACUUM (ANALYZE, INDEX_CLEANUP ON) tasks` and try again.

Covering indexes are not free. They are wider, use more disk, and slow down writes. Use them for hot read queries, not every query.

### E5. Expression indexes

This query cannot use a normal index on `title`.

**RUN IN: psql**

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

Create an index on the expression.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_title_lower_idx ON tasks (lower(title));
```

Run the query again.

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

A partial index covers only rows that match a predicate.

> **Analogy:** A partial index is the VIP list at a club. It is small and fast, but only useful when the query asks for people on that list.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_open_created_idx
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

A GIN example on `jsonb`.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_metadata_gin_idx ON tasks USING GIN (metadata);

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

BRIN is worth knowing for append-only data.

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_created_brin_idx ON tasks USING BRIN (created_at);
```

A BRIN index stores min/max summaries for blocks. It is tiny compared with a B-tree. It works when values correlate with physical row order, such as `created_at` in an append-only table. It is a poor fit for random updates.

### E7a. Full-text search

`LIKE '%term%'` cannot use a normal B-tree index and does not rank results. PostgreSQL has built-in full-text search with `tsvector`, `tsquery`, and GIN.

Add a generated search column:

**RUN IN: psql**

```sql
ALTER TABLE tasks
ADD COLUMN IF NOT EXISTS search tsvector
GENERATED ALWAYS AS (
  to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))
) STORED;

CREATE INDEX IF NOT EXISTS tasks_search_gin_idx ON tasks USING GIN (search);
```

Query with `websearch_to_tsquery`:

```sql
SELECT id, title,
       ts_rank(search, query) AS rank
FROM tasks,
     websearch_to_tsquery('english', 'postgres index') AS query
WHERE search @@ query
ORDER BY rank DESC, id
LIMIT 20;
```

`to_tsvector` normalizes words (stemming, stop words). `@@` tests a match. `ts_rank` scores relevance. `websearch_to_tsquery` accepts user-friendly input such as quoted phrases and `OR`.

For typo-tolerant search, add `pg_trgm`:

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX IF NOT EXISTS tasks_title_trgm_idx ON tasks USING GIN (title gin_trgm_ops);

SELECT id, title
FROM tasks
WHERE title ILIKE '%postgre%'
ORDER BY similarity(title, 'postgres') DESC
LIMIT 20;
```

Rules:

- Use full-text search for word matching and ranking; use `pg_trgm` for fuzzy or substring matching.
- Keep the generated column expression immutable; `to_tsvector('english', ...)` with an explicit configuration is immutable.
- Rebuild or reindex after changing the text configuration.
- A GIN index speeds reads but slows writes; measure before adding it to a hot table.

### E8. Creating indexes safely

On a production table, `CREATE INDEX` takes a lock that blocks writes for the whole build. Use `CREATE INDEX CONCURRENTLY` instead.

**RUN IN: psql**

```sql
CREATE INDEX CONCURRENTLY IF NOT EXISTS tasks_priority_score_idx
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

Test the transaction rule.

**RUN IN: psql**

```sql
BEGIN;
CREATE INDEX CONCURRENTLY IF NOT EXISTS tasks_bad_idx ON tasks (priority);
```

Expected error:

```text
ERROR:  CREATE INDEX CONCURRENTLY cannot run inside a transaction block
```

End the aborted transaction.

**RUN IN: psql**

```sql
ROLLBACK;
```

If a concurrent build fails, check for invalid indexes. The failed in-transaction attempt above created no index, so `tasks_bad_idx` will not appear.

**RUN IN: psql**

```sql
SELECT indexrelid::regclass AS index_name, indisvalid
FROM pg_index
WHERE indrelid = 'tasks'::regclass
ORDER BY indexrelid::regclass::text;
```

A build that is canceled or fails outside a transaction can leave an invalid index. Find it with:

**RUN IN: psql**

```sql
SELECT indexrelid::regclass AS index_name
FROM pg_index
WHERE indrelid = 'tasks'::regclass AND NOT indisvalid;
```

Drop any invalid index before rebuilding. `IF EXISTS` keeps this safe when the earlier failed attempt created nothing.

**RUN IN: psql**

```sql
DROP INDEX CONCURRENTLY IF EXISTS tasks_bad_idx;
```

`REINDEX CONCURRENTLY` rebuilds an existing index without blocking writes.

**RUN IN: psql**

```sql
REINDEX INDEX CONCURRENTLY tasks_status_created_idx;
```

### E9. Index hygiene

Indexes cost write performance. Find indexes that are not earning their keep.

**RUN IN: psql**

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

Check table and index sizes.

**RUN IN: psql**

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

> **Analogy:** Using an index on a four-row table is like taking a train one block. Walking (a sequential scan) is simply faster.

The lab already has `users_email_lower_key` from 01 C2. Use it to see the tiny-table trap.

**RUN IN: psql**

```sql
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

> **Analogy:** `EXPLAIN` is the route preview on a GPS. `EXPLAIN ANALYZE` is the drive itself, including traffic and every wrong turn.

`EXPLAIN ANALYZE` executes the statement. On an `UPDATE` or `DELETE`, that changes data. Wrap it in a transaction and roll back.

**RUN IN: psql**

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

**RUN IN: psql**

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

**RUN IN: psql**

```sql
ANALYZE tasks;
```

Then run `EXPLAIN` again.

For correlated columns, PostgreSQL assumes independence. If `city` and `postal_code` are correlated, estimates can be wrong. `CREATE STATISTICS` can help:

**RUN IN: psql**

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

## What just happened

You learned to make queries fast on purpose:

- You measured a slow status query and found the sort.
- You added a partial index that removed the sort and cut the time.
- You added a composite index so the index does the filtering.
- You built a covering index and got `Heap Fetches: 0`.
- You used expression, GIN, and BRIN indexes for the right shapes.
- You built indexes concurrently and checked for invalid builds.
- You reviewed index usage instead of dropping blindly.
- You read plans: cost, rows, actual time, loops, buffers, scan types, joins, and sorts.

## Production considerations

- Index the queries you actually run. Every index adds write cost, cache pressure, and vacuum work.
- Build indexes on live tables with `CREATE INDEX CONCURRENTLY`, then check `pg_index.indisvalid`.
- Set `work_mem` per query or session for large sorts and hash joins; a global value that is too high multiplies across connections.
- Keep statistics fresh with `ANALYZE`. Consider extended statistics for correlated columns that the planner misestimates.
- Use BRIN for large append-only or time-ordered data, GIN for `JSONB`/arrays/full-text, and partial indexes for skewed predicates.
- Plans change as data changes. Track regressions with `pg_stat_statements` and keep a baseline for important queries.
- Remove unused indexes only after a representative workload window, and check for constraints that depend on them.

## Security notes

- Indexes and query plans can expose schema and data distribution. Restrict access to `EXPLAIN` output and slow-query logs.
- Do not index secrets or tokens unless you need equality lookups; even then, consider hashing the value.
- Row-level security policies need supporting indexes, or every query becomes a scan.
- `pg_stat_statements` can contain sensitive query text and literals. Protect it like application logs.
- Monitor index creation privileges. Creating an index is a write operation and can be used to consume resources.

## Common errors

### 1. `CREATE INDEX CONCURRENTLY cannot run inside a transaction block`

```text
ERROR:  CREATE INDEX CONCURRENTLY cannot run inside a transaction block
```

**Cause:** You ran it inside `BEGIN` or a migration transaction.

**Fix:** Run it outside a transaction. Check for an invalid index afterward with the `pg_index` query in E8.

### 2. `canceling statement due to lock timeout`

```text
ERROR:  canceling statement due to lock timeout
```

**Cause:** The statement waited longer than `lock_timeout` for a lock. An index build or a query waited behind another session.

**Fix:** Find the blocking session with `pg_blocking_pids`, shorten the transaction, or retry later. Do not simply remove the timeout.

### 3. `canceling statement due to statement timeout`

```text
ERROR:  canceling statement due to statement timeout
```

**Cause:** A statement exceeded `statement_timeout`.

**Fix:** Optimize the query, add an index, or raise the timeout for the specific role. Do not raise it globally without investigating.

### More errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `operator does not exist: uuid = text` | Comparing UUID to text literal | Cast literal: `'...'::uuid` or use parameter |
| `index "..." does not exist` | Typo or index not created | Check \d table_name, verify index name |
| `plan shows Seq Scan on large table` | Missing or unusable index | Add index matching filter; check expression match |
| `Rows Removed by Filter is huge` | Index not selective enough | Composite or partial index |
| `Sort before LIMIT` | No index provides the order | Index sort columns in same order |
| `Nested Loop with high loops` | Missing index on inner side | Add index on join key |
| `external merge Disk` | work_mem too low for sort | Raise work_mem for query or add index |
| `Heap Fetches high on index-only scan` | Visibility map stale | VACUUM the table |
| `Estimated rows 100x actual` | Stale or insufficient statistics | ANALYZE; consider CREATE STATISTICS |
| `Filter on indexed column` | Expression mismatch or wrong column order | Match index expression and leading columns |

## Practice

Do the exercises before opening any hint. Use the lab database.

### Exercise 1 — Make the status query fast

Run `EXPLAIN (ANALYZE, BUFFERS)` for the 20 newest open tasks. Add an index that removes the sort. Run it again.

<details>
<summary>Hint 1 — direction</summary>

Look at the `Sort` node and its `Sort Key`. The index should store rows in that order.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

The query filters `status = 'todo'` and orders by `created_at DESC`, only for non-deleted rows. Index `(status, created_at DESC)` with a `WHERE deleted_at IS NULL` predicate.

</details>

<details>
<summary>Solution</summary>

Before:

**RUN IN: psql**

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

Add:

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_status_created_idx
ON tasks (status, created_at DESC)
WHERE deleted_at IS NULL;
```

After, the plan should use `Index Scan using tasks_status_created_idx` and should not contain a `Sort` node. On the test machine, execution time dropped from about 88 ms to about 0.2 ms.

</details>

### Exercise 2 — Add a covering index

Make the status query return `title` and `created_at` from the index alone. Prove it with `Heap Fetches: 0`.

<details>
<summary>Hint 1 — direction</summary>

The index needs every column the query returns, not just the filter and sort columns.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Add `INCLUDE (title)` to the status index, run `VACUUM (ANALYZE) tasks`, then `EXPLAIN`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_status_covering_idx
ON tasks (status, created_at DESC)
INCLUDE (title)
WHERE deleted_at IS NULL;

VACUUM (ANALYZE, INDEX_CLEANUP ON) tasks;

EXPLAIN (ANALYZE, BUFFERS)
SELECT title, created_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY created_at DESC
LIMIT 20;
```

Look for `Index Only Scan` and `Heap Fetches: 0`. If `Heap Fetches` is above zero after updates, `INDEX_CLEANUP ON` is the missing piece.

</details>

### Exercise 3 — Index `lower(title)`

Find the task with title `Seed task 99997` case-insensitively. Compare the plan before and after an expression index.

<details>
<summary>Hint 1 — direction</summary>

A normal `title` index cannot help a `lower(title)` predicate.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Create `CREATE INDEX IF NOT EXISTS tasks_title_lower_idx ON tasks (lower(title));` and query with the same `lower(title)` expression.

</details>

<details>
<summary>Solution</summary>

Before:

**RUN IN: psql**

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title FROM tasks WHERE lower(title) = 'seed task 99997';
```

It uses a sequential scan.

Add:

**RUN IN: psql**

```sql
CREATE INDEX IF NOT EXISTS tasks_title_lower_idx ON tasks (lower(title));
```

Run the query again. It should use `Bitmap Index Scan on tasks_title_lower_idx`.

</details>

### Exercise 4 — Find unused indexes

List indexes on `tasks` with `idx_scan` and size. Which ones are candidates for review?

<details>
<summary>Hint 1 — direction</summary>

Sort by `idx_scan` so the least-used indexes appear first.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Query `pg_stat_user_indexes`, filter `relname = 'tasks'`, and show `pg_relation_size(indexrelid)`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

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

### Exercise 5 — Explain a plan

Run `EXPLAIN (ANALYZE, BUFFERS)` on the status query and answer:

1. Which node takes the most time?
2. How many rows does it estimate vs return?
3. Is there a sort?
4. Is it reading from cache or disk?
5. What would you change?

<details>
<summary>Hint 1 — direction</summary>

Read the most indented node first. Compare `rows=` in the estimate line with `rows=` in the `actual` line.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Check `Buffers: shared hit` for cache and `read` for disk. If a `Sort` appears, add an index matching `ORDER BY`. If `Rows Removed by Filter` is high, add a composite index.

</details>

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
<summary>1. What does `EXPLAIN ANALYZE` do that `EXPLAIN` does not?</summary>

It executes the statement and shows actual time and row counts. `EXPLAIN` only shows estimates and does not run the query.

</details>

<details>
<summary>2. What is the difference between an index scan and a bitmap heap scan?</summary>

An index scan walks the index and fetches rows in index order. A bitmap scan builds a bitmap of matching rows, then fetches heap pages in physical order. Bitmap scans lose ordering but can reduce random I/O for many rows.

</details>

<details>
<summary>3. What does `Heap Fetches: 0` mean?</summary>

The index-only scan answered the query without visiting the table. The visibility map says all needed rows are visible.

</details>

<details>
<summary>4. When does PostgreSQL use a partial index?</summary>

When the query's `WHERE` clause implies the index predicate. If the query can return rows outside the partial set, the index cannot be used.

</details>

<details>
<summary>5. What does `CREATE INDEX CONCURRENTLY` avoid?</summary>

It avoids blocking writes for the whole index build. It is slower, cannot run inside a transaction, and can leave an invalid index if it fails.

</details>

<details>
<summary>6. Why can the planner ignore an index on a tiny table?</summary>

Reading a few rows sequentially is cheaper than walking an index. The planner chooses cost, not rules, so an index is not always the fastest path.

</details>

<details>
<summary>7. What is a B-tree skip scan?</summary>

A PostgreSQL 18+ optimization that can use a non-leading column when the leading column has few distinct values, instead of scanning every combination or falling back to a sequential scan. It is not a guarantee; check the plan.

</details>

<details>
<summary>8. When do you use `pg_trgm` instead of full-text search?</summary>

Use `pg_trgm` for substring and typo-tolerant matching (`ILIKE '%postgre%'`, similarity ranking). Use full-text search for word matching, stemming, and relevance ranking.

</details>

## Flashcards

Deck export: [`book/revision/04-postgresql-engineering.tsv`](../revision/04-postgresql-engineering.tsv), cards `04-02-001` to `04-02-014`.

| # | Front | Back |
|---|---|---|
| 1 | What is the default PostgreSQL index type? | B-tree, used for equality, ranges, and ordering. |
| 2 | When should you use a partial index? | When queries consistently filter on a fixed condition, so the index stays small. |
| 3 | How does column order affect a composite index? | The leftmost columns must match the query; use equality columns before range columns. |
| 4 | What does `INCLUDE` do in an index? | Adds payload columns so an index-only scan can avoid visiting the heap. |
| 5 | When does an expression index help? | When queries filter or sort by an expression such as `lower(email)`. |
| 6 | When should you use GIN? | For arrays, `jsonb`, and full-text search, where one row contains many values. |
| 7 | When should you use BRIN? | On very large, naturally ordered tables where block-range summaries are enough. |
| 8 | What does `EXPLAIN ANALYZE` add? | It runs the query and reports actual rows, loops, and timing. |
| 9 | What does `BUFFERS` show? | Shared-buffer cache hits and disk reads for each plan node. |
| 10 | Is a `Seq Scan` always bad? | No. It is often correct for small tables or when most rows are needed. |
| 11 | What does a high `Rows Removed by Filter` suggest? | The index or statistics are not selective enough for the predicate. |
| 12 | Why does an index-only scan show `Heap Fetches`? | The visibility map is incomplete, so PostgreSQL must check the heap for visibility. |

## Quick reference

### Commands

| Task | Command |
|---|---|
| Explain without running | `EXPLAIN SELECT ...;` |
| Explain with actual time | `EXPLAIN (ANALYZE, BUFFERS) SELECT ...;` |
| Refresh statistics | `ANALYZE tasks;` |
| Build an index online | `CREATE INDEX CONCURRENTLY ...;` |
| Rebuild an index online | `REINDEX INDEX CONCURRENTLY index_name;` |
| Drop an index online | `DROP INDEX CONCURRENTLY index_name;` |
| Check invalid indexes | `SELECT indexrelid::regclass, indisvalid FROM pg_index WHERE indrelid = 'tasks'::regclass;` |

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

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| B-tree index | Equality, range, sort, most queries | No useful order in values |
| Partial index | Queries consistently filter on fixed condition | Query predicate varies or does not include the index predicate |
| Composite index | Multiple equality/range columns in same query | Single-column queries; wrong column order |
| Covering index (INCLUDE) | Hot read queries where all columns are in index | Write-heavy tables; every query |
| Expression index | Queries filter/sort by expression (lower(email)) | Direct column equality |
| GIN index | jsonb, arrays, full-text search, containment | Simple scalar equality; range queries |
| GiST index | Geometry, ranges, exclusion constraints, nearest-neighbor | Simple scalar equality |
| BRIN index | Huge append-only tables with natural physical order | Random point lookups; heavily updated tables |
| Hash index | Equality only | Range, sort; B-tree is usually better |
| CREATE INDEX CONCURRENTLY | Production tables with write traffic | Inside a transaction block |
| REINDEX CONCURRENTLY | Rebuilding index without blocking writes | When downtime is acceptable |
| EXPLAIN ANALYZE | You need actual timing and row counts | Just checking plan structure |
| EXPLAIN (ANALYZE, BUFFERS) | You need to see cache vs disk reads | Not needed |
| ANALYZE table | Estimates far from actual; after bulk load | After every insert |
| CREATE STATISTICS | Correlated columns cause misestimates | No evidence of misestimate |
| work_mem increase | Sort spills to disk (external merge) | Global setting; use SET LOCAL |

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Add a partial index for `status='todo' ORDER BY created_at DESC`. Verify the sort disappears. |
| Day 3 | Add a covering index with INCLUDE, run VACUUM, prove Heap Fetches: 0. |
| Day 7 | Create an expression index for lower(email). Compare before/after plans. |
| Day 14 | Run pg_stat_user_indexes on a real table. Identify idx_scan = 0 candidates. |
| Day 30 | On a slow query, run EXPLAIN (ANALYZE, BUFFERS), find the largest actual-time node, and fix one thing. |
| Day 60 | Take a production-like query, propose two indexes, and defend one using a plan and write-cost trade-off. |

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [PostgreSQL documentation — Indexes](https://www.postgresql.org/docs/current/indexes.html) | Complete index reference | Beginner–Intermediate |
| [PostgreSQL documentation — EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) | EXPLAIN options and output | Intermediate |
| [PostgreSQL documentation — Planner Statistics](https://www.postgresql.org/docs/current/planner-stats.html) | Statistics, ANALYZE, CREATE STATISTICS | Intermediate |
| [Use The Index, Luke](https://use-the-index-luke.com/) | Index design and query tuning | Intermediate |
| [PostgreSQL Wiki — Slow Query Questions](https://wiki.postgresql.org/wiki/Slow_Query_Questions) | Checklist for debugging slow queries | Intermediate |
| [PostgreSQL documentation — CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html) | Index patterns and pitfalls | Intermediate |
| [PostgreSQL documentation — Concurrent Index Creation](https://www.postgresql.org/docs/current/sql-createindex.html#SQL-CREATEINDEX-CONCURRENTLY) | CONCURRENTLY rules and caveats | Advanced |

## Per-File Recall Sets

### Basic (5)

1. **What is the default PostgreSQL index type?**
   - Answer: B-tree.

2. **What does `EXPLAIN (ANALYZE, BUFFERS)` show that `EXPLAIN` does not?**
   - Answer: Actual execution time, actual row counts, loops, and shared buffer hits/reads per plan node.

3. **What does a partial index do?**
   - Answer: Indexes only rows matching a `WHERE` predicate, making it smaller and faster for queries that match that predicate.

4. **What does `INCLUDE` do in a B-tree index?**
   - Answer: Adds non-key columns to the index so an index-only scan can answer the query without visiting the heap.

5. **What does `Heap Fetches: 0` mean in an index-only scan?**
   - Answer: The visibility map indicates all needed rows are visible, so the scan never visits the heap.

### Conceptual (5)

1. **Why does PostgreSQL sometimes choose a sequential scan over an index scan on a large table?**
   - Answer: If the query needs a large fraction of rows (low selectivity), scanning the table sequentially is cheaper than random index lookups. Cost model prefers the lower estimated cost.

2. **What is the difference between a Bitmap Index Scan and a regular Index Scan?**
   - Answer: Index Scan walks the index in order and fetches rows one by one (preserves ordering). Bitmap Index Scan builds a bitmap of matching tuples, then fetches heap pages in physical order (loses ordering, but reduces random I/O for many matches).

3. **When does a composite index help a query with `WHERE a = 1 AND b = 2`?**
   - Answer: When the index starts with the equality columns (`a`, then `b` or `b`, then `a`). The leading column(s) must match the query's equality conditions.

4. **Why can `CREATE INDEX CONCURRENTLY` leave an invalid index, and how do you detect it?**
   - Answer: If the build is canceled or fails after it starts, PostgreSQL cannot always finish the index. The index remains but is marked invalid. Detect it with: `SELECT indexrelid::regclass FROM pg_index WHERE indrelid = 'table'::regclass AND NOT indisvalid;`

5. **What does `correlation` in `pg_stats` tell you, and how does it relate to BRIN indexes?**
   - Answer: Correlation near 1 or -1 means physical row order matches the column order. BRIN indexes work best when correlation is high because they summarize blocks of physically adjacent rows.

### Coding (3)

1. **Write a partial index for finding the 20 newest open tasks (status='todo', not deleted) ordered by created_at DESC.**
   ```sql
   CREATE INDEX IF NOT EXISTS tasks_status_created_idx
   ON tasks (status, created_at DESC)
   WHERE deleted_at IS NULL;
   ```

2. **Write a covering index that lets the query `SELECT title, created_at FROM tasks WHERE status = 'todo' AND deleted_at IS NULL ORDER BY created_at DESC LIMIT 20` return results with `Heap Fetches: 0`.**
   ```sql
   CREATE INDEX IF NOT EXISTS tasks_status_covering_idx
   ON tasks (status, created_at DESC)
   INCLUDE (title)
   WHERE deleted_at IS NULL;
   ```

3. **Write an expression index to make `WHERE lower(email) = 'ada@example.com'` use an index.**
   ```sql
   CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_key ON users (lower(email));
   ```

### Real-World (2)

1. **Your dashboard query on a 50M-row table does a `Sort` before `LIMIT 10` and takes 4 seconds. You add an index matching the `ORDER BY` and it drops to 2 ms. What changed in the plan?**
   - Answer: The `Sort` node disappeared. The `Index Scan` (or `Index Only Scan`) now reads rows in the required order directly from the index and stops after 10 rows (top-N heapsort or no sort at all).

2. **After a bulk load of 10M rows, all queries on that table show wildly wrong row estimates. You run `ANALYZE` and estimates are fixed. Why did this happen?**
   - Answer: `pg_stats` still had old statistics from before the bulk load. The planner used those stale stats to estimate rows. `ANALYZE` (or autovacuum) refreshes the statistics.

### Explain-to-Child (1)

1. **Explain a database index like you're talking to a 10-year-old who knows what a textbook index is.**
   - Answer: A database index is just like the index at the back of a textbook. If you want to find "photosynthesis," you don't read every page—you look in the index, it says "page 47," and you jump straight there. A B-tree index keeps the topics in alphabetical order. A partial index is like an index that only lists the bold words. A covering index is like an index that also writes the definition right next to the page number so you don't even need to open the book.

## Next

Next file: [03 Transactions and concurrency](03-transactions-and-concurrency.md). Fast queries are not enough: you also need correct results when two requests touch the same rows at the same time.
