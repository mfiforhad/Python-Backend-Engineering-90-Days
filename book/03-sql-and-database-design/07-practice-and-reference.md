# 03.7 — Practice and Reference

Review production and security guidance, solve SQL exercises, and consolidate learning with recall and reference material.

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| **PostgreSQL** | Transactional data, relationships, constraints, reporting | You need a specialized search, time-series, or blob store |
| **Relational schema** | Data has clear entities and relationships | Data is truly document-shaped and schema-free |
| **UUID PK** | Public IDs, distributed systems, non-guessable IDs | Every byte of index size matters and IDs are internal |
| **BIGINT PK** | High-volume internal tables, sequential locality | IDs are exposed publicly and enumeration is a risk |
| **Enum** | Small, stable list of states | Values change often or need metadata |
| **Lookup table** | States need labels, ordering, or metadata | The list is tiny and fixed |
| **Soft delete** | Restore, audit, compliance | Data must be truly erased immediately |
| **Hard delete** | Temporary data, privacy purge | You need history or recovery |
| **`ON DELETE CASCADE`** | Child rows have no meaning without the parent | Deleting a parent would destroy business-critical records |
| **`JSONB`** | Truly dynamic attributes | Core fields that need constraints and joins |
| **Denormalization** | Measured read bottleneck | You are guessing about performance |

---

## Production considerations

- **Migrations are code.** Use versioned migrations (Alembic in Part 5), review them, and run them in staging before production. Prefer expand–contract changes over destructive rewrites.
- **Back up before you change.** Test restores, not just backups. Know your RPO/RTO and keep backups encrypted.
- **Connection pooling.** Use a pool (PgBouncer, SQLAlchemy pool) and set limits; unbounded connections exhaust PostgreSQL.
- **Constraints belong in the database.** Do not rely only on application validation; enforce `NOT NULL`, `UNIQUE`, `CHECK`, and foreign keys.
- **Index deliberately.** Add indexes for real query patterns, check `EXPLAIN (ANALYZE, BUFFERS)`, and watch write cost.
- **Monitor the database.** Track slow queries, locks, bloat, replication lag, disk, and connection saturation.
- **Separate environments.** Never seed production with development data; use migrations and controlled reference data.
- **Tenant isolation.** Scope every query by `tenant_id`; consider RLS as defense in depth.

## Security notes

- **Least privilege.** The application role is not a superuser. Grant only the DML/DDL it needs; keep admin roles separate.
- **Parameterized queries.** Never interpolate user input into SQL. Use driver parameters or an ORM that binds values.
- **Protect secrets.** Database passwords belong in a secrets manager or environment variables, never in Git.
- **Encrypt in transit and at rest.** Require TLS for remote connections; encrypt backups and disks.
- **Minimize PII.** Store only what you need, restrict access, and define retention and deletion rules.
- **Audit access.** Log privileged changes and failed authentication; alert on unusual access patterns.
- **Test tenant boundaries.** Add tests that prove one tenant cannot read or mutate another tenant’s rows.

---

## Common errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `psql: error: connection to server ... failed` | PostgreSQL is not running | `docker compose up -d`; check `docker compose ps` |
| `password authentication failed` | Wrong user, database, or password | Use `-U app -d app`; check `docker-compose.yml` |
| `database "taskapi" does not exist` | You have not created it | `CREATE DATABASE taskapi;` |
| `relation "users" does not exist` | Wrong database or schema | `\c taskapi`; `\dt` |
| `duplicate key value violates unique constraint` | Duplicate email or tag | Use a different value or handle the conflict |
| `violates foreign key constraint` | Referenced row does not exist | Insert the parent first; check the ID |
| `violates check constraint` | Business rule failed | Fix the value, e.g. non-blank title |
| `invalid input value for enum` | Typo or unsupported status | Use an allowed enum value |
| `null value in column ... violates not-null constraint` | Required value missing | Supply a value or add a default |
| `column "..." does not exist` | Typo or wrong table | Check `\d table_name` |
| `syntax error at or near` | Missing comma, quote, or parenthesis | Read the caret position; fix the statement |
| `permission denied for schema public` | Role lacks `CREATE` | Grant privileges or use the database owner |
| `cannot drop database ... because it is being accessed by other users` | Open connections | `\q` other sessions; reconnect to `app` |
| `cannot drop table ... because other objects depend on it` | Foreign keys depend on it | Drop dependents first, or `CASCADE` carefully |
| `psql: command not found` | `psql` is not on PATH | Use `docker compose exec db psql ...` |
| `docker compose` not found | Docker Desktop not running or not installed | Start Docker Desktop; reinstall if needed |
| `port is already allocated` | Another service uses the port | Change the host port in `docker-compose.yml` |
| `could not connect to server: Connection refused` | Wrong host or port | Inside Docker use the service; from the host use `localhost:5433` |

### Fixing a syntax error

PostgreSQL shows a caret under the problem:

```text
ERROR:  syntax error at or near "WHERE"
LINE 3: WHERE status = 'todo';
        ^
```

Check the line before the caret first. A missing comma or closing parenthesis often reports the next keyword.

---

## Practice

Do the exercises before opening the solutions. Use `ROLLBACK` for destructive experiments. Each exercise includes a time-box and a hint ladder — attempt the problem for the stated time before opening any hint.

### Exercise 1 — Create the schema from scratch (time-box: 10 minutes)

Drop and recreate `taskapi`, then create all six tables, two enums, and three indexes.

<details>
<summary>Hint 1 — direction</summary>
Connect to the `app` database first, then drop and create `taskapi`, then connect to it. Order of table creation matters because of foreign keys.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Run `\c app` then the DROP/CREATE DATABASE commands, then `\c taskapi`. Create enums first (`task_status`, `task_priority`), then tables in dependency order: `users`, `projects`, `tags`, `tasks`, `task_tags`, `comments`. Finally create the three indexes from Part C.
</details>

<details>
<summary>Full solution</summary>

```sql
-- From the app database:
\c app
DROP DATABASE taskapi;
CREATE DATABASE taskapi;
\c taskapi
```

Then run the `CREATE TYPE`, `CREATE TABLE`, and `CREATE INDEX` statements from Part C in order: users, projects, enums, tasks, tags, task_tags, comments, indexes.

**Expected output:** Each command returns `CREATE TABLE`, `CREATE INDEX`, etc. No errors.
**Common wrong turns:** Creating `tasks` before `projects` or `users` (foreign key failure); forgetting to create enums before tables that reference them.
</details>

### Exercise 2 — Insert seed data (time-box: 5 minutes)

Insert 4 users, 2 projects, 5 tasks, 3 tags, 5 tag links, and 3 comments.

<details>
<summary>Hint 1 — direction</summary>
Use the exact INSERT statements from Part D. Order matters: users → projects → tasks → tags → task_tags → comments.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Run each INSERT block from Part D.1 through D.5. Verify with the count query from D.6.
</details>

<details>
<summary>Full solution</summary>

Run the `INSERT` statements from Part D. Verify:

```sql
SELECT
    (SELECT count(*) FROM users) AS users,
    (SELECT count(*) FROM projects) AS projects,
    (SELECT count(*) FROM tasks) AS tasks,
    (SELECT count(*) FROM tags) AS tags,
    (SELECT count(*) FROM comments) AS comments;
```

Expected: `4 | 2 | 5 | 3 | 3`.
**Common wrong turns:** Inserting tasks before projects (FK error); inserting task_tags before tasks or tags (FK error); UUID typos in foreign key columns.
</details>

### Exercise 3 — Newest tasks (time-box: 3 minutes)

List active tasks newest first, showing title, status, and created time.

<details>
<summary>Hint 1 — direction</summary>
Filter with `deleted_at IS NULL` and sort by `created_at DESC`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT title, status, created_at FROM tasks WHERE deleted_at IS NULL ORDER BY created_at DESC;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT title, status, created_at
FROM tasks
WHERE deleted_at IS NULL
ORDER BY created_at DESC;
```

**Expected output:** Five tasks, newest first (Add error messages, Parse expressions, Write release notes, Review pricing page, Draft launch checklist).
**Common wrong turns:** Using `deleted_at = NULL` instead of `IS NULL`; forgetting the `WHERE` clause entirely (includes soft-deleted rows).
</details>

### Exercise 4 — Count by status (time-box: 3 minutes)

Count active tasks per status, most common first.

<details>
<summary>Hint 1 — direction</summary>
Use `GROUP BY status` and `count(*)`. Order by the count.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT status, count(*) AS task_count FROM tasks WHERE deleted_at IS NULL GROUP BY status ORDER BY task_count DESC, status;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT status, count(*) AS task_count
FROM tasks
WHERE deleted_at IS NULL
GROUP BY status
ORDER BY task_count DESC, status;
```

**Expected output:** `todo: 2`, `in_progress: 2`, `done: 1`.
**Common wrong turns:** Putting `deleted_at IS NULL` in `HAVING` instead of `WHERE`; using `count(status)` instead of `count(*)` (same result here but different semantics).
</details>

### Exercise 5 — Users with zero tasks (time-box: 4 minutes)

Find users who own no active tasks.

<details>
<summary>Hint 1 — direction</summary>
Use `NOT EXISTS` with a correlated subquery, or a `LEFT JOIN` with `WHERE tasks.id IS NULL`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT u.email FROM users u WHERE NOT EXISTS (SELECT 1 FROM tasks t WHERE t.owner_id = u.id AND t.deleted_at IS NULL) ORDER BY u.email;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT u.email
FROM users u
WHERE NOT EXISTS (
    SELECT 1 FROM tasks t
    WHERE t.owner_id = u.id AND t.deleted_at IS NULL
)
ORDER BY u.email;
```

Expected: `katherine@example.com`.
**Common wrong turns:** Using `NOT IN` with a subquery that could return NULL (unsafe); forgetting `deleted_at IS NULL` in the subquery (counts soft-deleted tasks as active).
</details>

### Exercise 6 — Busy projects (time-box: 4 minutes)

Find projects with more than one active task.

<details>
<summary>Hint 1 — direction</summary>
Left join tasks to projects, group by project, filter groups with `HAVING count(*) > 1`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT p.name, count(t.id) AS task_count FROM projects p LEFT JOIN tasks t ON t.project_id = p.id AND t.deleted_at IS NULL GROUP BY p.id, p.name HAVING count(t.id) > 1 ORDER BY task_count DESC, p.name;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT p.name, count(t.id) AS task_count
FROM projects p
LEFT JOIN tasks t ON t.project_id = p.id AND t.deleted_at IS NULL
GROUP BY p.id, p.name
HAVING count(t.id) > 1
ORDER BY task_count DESC, p.name;
```

Expected: `Launch plan` with 3, `Compiler rewrite` with 2.
**Common wrong turns:** Using `INNER JOIN` (excludes projects with zero tasks); putting the `deleted_at` filter in `WHERE` instead of the `ON` clause (turns left join into inner join); using `count(*)` in `HAVING` instead of `count(t.id)` (would count the NULL row from the left join).
</details>

### Exercise 7 — Task details (time-box: 3 minutes)

List each active task with its owner email and project name.

<details>
<summary>Hint 1 — direction</summary>
Join tasks → users and tasks → projects. Filter active tasks.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT t.title, u.email AS owner_email, p.name AS project_name FROM tasks t JOIN users u ON u.id = t.owner_id JOIN projects p ON p.id = t.project_id WHERE t.deleted_at IS NULL ORDER BY t.created_at DESC;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT t.title, u.email AS owner_email, p.name AS project_name
FROM tasks t
JOIN users u ON u.id = t.owner_id
JOIN projects p ON p.id = t.project_id
WHERE t.deleted_at IS NULL
ORDER BY t.created_at DESC;
```

**Expected output:** Five rows with title, owner_email, project_name columns.
**Common wrong turns:** Forgetting `deleted_at IS NULL`; using `LEFT JOIN` when `INNER JOIN` is correct (every task has an owner and project); column name typos (`owner_email` vs `email`).
</details>

### Exercise 8 — Urgent tasks (time-box: 4 minutes)

List active tasks tagged `urgent`.

<details>
<summary>Hint 1 — direction</summary>
Join tasks → task_tags → tags. Filter by tag name and `deleted_at IS NULL`. Use `DISTINCT` to avoid duplicates if a task has multiple urgent tags (impossible here but safe).
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT DISTINCT t.title FROM tasks t JOIN task_tags tt ON tt.task_id = t.id JOIN tags tag ON tag.id = tt.tag_id WHERE tag.name = 'urgent' AND t.deleted_at IS NULL ORDER BY t.title;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT DISTINCT t.title
FROM tasks t
JOIN task_tags tt ON tt.task_id = t.id
JOIN tags tag ON tag.id = tt.tag_id
WHERE tag.name = 'urgent' AND t.deleted_at IS NULL
ORDER BY t.title;
```

Expected: `Draft launch checklist` and `Parse expressions`.
**Common wrong turns:** Forgetting `DISTINCT` (not an issue with current data but incorrect pattern); joining in wrong order; filtering `deleted_at` on the wrong table.
</details>

### Exercise 9 — Tag usage (time-box: 3 minutes)

List every tag with its usage count, most used first.

<details>
<summary>Hint 1 — direction</summary>
Left join tags to task_tags so tags with zero usage appear. Group by tag and count.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT tag.name, count(tt.task_id) AS usage_count FROM tags tag LEFT JOIN task_tags tt ON tt.tag_id = tag.id GROUP BY tag.id, tag.name ORDER BY usage_count DESC, tag.name;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT tag.name, count(tt.task_id) AS usage_count
FROM tags tag
LEFT JOIN task_tags tt ON tt.tag_id = tag.id
GROUP BY tag.id, tag.name
ORDER BY usage_count DESC, tag.name;
```

**Expected output:** `docs: 2`, `urgent: 2`, `frontend: 1`.
**Common wrong turns:** Using `INNER JOIN` (excludes unused tags); `count(*)` instead of `count(tt.task_id)` (would count the NULL row as 1); not grouping by both `tag.id` and `tag.name`.
</details>

### Exercise 10 — Top users by completed tasks (time-box: 4 minutes)

Show the top three users by completed task count.

<details>
<summary>Hint 1 — direction</summary>
Join users to tasks, filter `status = 'done'` and `deleted_at IS NULL`, group by user, order by count, limit 3.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT u.email, count(t.id) AS completed FROM users u JOIN tasks t ON t.owner_id = u.id WHERE t.status = 'done' AND t.deleted_at IS NULL GROUP BY u.id, u.email ORDER BY completed DESC, u.email LIMIT 3;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT u.email, count(t.id) AS completed
FROM users u
JOIN tasks t ON t.owner_id = u.id
WHERE t.status = 'done' AND t.deleted_at IS NULL
GROUP BY u.id, u.email
ORDER BY completed DESC, u.email
LIMIT 3;
```

Expected: `grace@example.com` with 1.
**Common wrong turns:** Forgetting `deleted_at IS NULL`; using `LEFT JOIN` with `WHERE` on tasks (turns into inner join); not including `u.id` in GROUP BY (required in strict SQL mode).
</details>

### Exercise 11 — Prove unique email (time-box: 2 minutes)

Try to insert a duplicate email and explain the error.

<details>
<summary>Hint 1 — direction</summary>
Insert a row into `users` with an email that already exists in the seed data.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`INSERT INTO users (email, display_name) VALUES ('ada@example.com', 'Duplicate Ada');`
</details>

<details>
<summary>Full solution</summary>

```sql
INSERT INTO users (email, display_name)
VALUES ('ada@example.com', 'Duplicate Ada');
```

PostgreSQL rejects it with `duplicate key value violates unique constraint "users_email_key"`. The `UNIQUE` constraint on `users.email` protects the data even if the application forgets to check.
**Common wrong turns:** None — this is a straightforward constraint demo.
</details>

### Exercise 12 — Prove foreign keys (time-box: 2 minutes)

Try to insert a task with a non-existent owner and explain the error.

<details>
<summary>Hint 1 — direction</summary>
Insert into `tasks` with an `owner_id` that does not exist in `users`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Use a made-up UUID like `'99999999-9999-4999-8999-999999999999'` for the owner_id.
</details>

<details>
<summary>Full solution</summary>

```sql
INSERT INTO tasks (project_id, owner_id, title)
VALUES (
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    '99999999-9999-4999-8999-999999999999',
    'Orphan task'
);
```

The foreign key `tasks_owner_id_fkey` rejects the row because the owner does not exist in `users`.
**Common wrong turns:** Using a valid project_id but invalid owner_id (correct); using an invalid project_id instead (also works but tests different FK).
</details>

### Exercise 13 — Soft delete safely (time-box: 3 minutes)

Soft-delete one task inside a transaction, prove it disappears from a normal query, then roll back.

<details>
<summary>Hint 1 — direction</summary>
Use `BEGIN`, then `UPDATE` with `deleted_at = now()`, then a `SELECT count(*)` with `deleted_at IS NULL`, then `ROLLBACK`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Target the task with ID `'c0000002-0000-4000-8000-000000000002'` (Review pricing page).
</details>

<details>
<summary>Full solution</summary>

```sql
BEGIN;
UPDATE tasks
SET deleted_at = now()
WHERE id = 'c0000002-0000-4000-8000-000000000002';

SELECT count(*) AS active_tasks
FROM tasks
WHERE deleted_at IS NULL;

ROLLBACK;
```

Expected: `active_tasks` becomes 4 inside the transaction, then returns to 5 after the rollback.
**Common wrong turns:** Forgetting `BEGIN`/`ROLLBACK` (makes the change permanent); using `DELETE` instead of `UPDATE` (hard delete, not soft delete); forgetting `WHERE deleted_at IS NULL` in the count query.
</details>

### Exercise 14 — Comment counts (time-box: 3 minutes)

List every active task with its comment count, including tasks with zero comments.

<details>
<summary>Hint 1 — direction</summary>
Left join tasks to comments. Group by task. Use `count(c.id)` not `count(*)`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT t.title, count(c.id) AS comment_count FROM tasks t LEFT JOIN comments c ON c.task_id = t.id WHERE t.deleted_at IS NULL GROUP BY t.id, t.title ORDER BY comment_count DESC, t.title;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT t.title, count(c.id) AS comment_count
FROM tasks t
LEFT JOIN comments c ON c.task_id = t.id
WHERE t.deleted_at IS NULL
GROUP BY t.id, t.title
ORDER BY comment_count DESC, t.title;
```

**Expected output:** Draft launch checklist: 2, Parse expressions: 1, others: 0.
**Common wrong turns:** Using `count(*)` (would show 1 for tasks with zero comments); inner join (excludes tasks with zero comments); not grouping by both `t.id` and `t.title`.
</details>

### Exercise 15 — Tasks with no tags (time-box: 3 minutes)

Find active tasks that have no tags.

<details>
<summary>Hint 1 — direction</summary>
Use `NOT EXISTS` with a subquery on `task_tags`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT t.title FROM tasks t WHERE t.deleted_at IS NULL AND NOT EXISTS (SELECT 1 FROM task_tags tt WHERE tt.task_id = t.id) ORDER BY t.title;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT t.title
FROM tasks t
WHERE t.deleted_at IS NULL
  AND NOT EXISTS (
      SELECT 1 FROM task_tags tt WHERE tt.task_id = t.id
  )
ORDER BY t.title;
```

Expected: `Add error messages`.
**Common wrong turns:** Using `NOT IN` with a subquery (unsafe with NULLs); forgetting `deleted_at IS NULL`; checking `tags` table instead of `task_tags`.
</details>

### Exercise 16 — `WHERE` vs `HAVING` (time-box: 3 minutes)

Explain the difference with a query that uses both.

<details>
<summary>Hint 1 — direction</summary>
`WHERE` filters rows before grouping. `HAVING` filters groups after aggregation. Show a query that filters out soft-deleted rows first, then groups, then keeps only groups with count > 1.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`SELECT status, count(*) AS task_count FROM tasks WHERE deleted_at IS NULL GROUP BY status HAVING count(*) > 1 ORDER BY task_count DESC, status;`
</details>

<details>
<summary>Full solution</summary>

```sql
SELECT status, count(*) AS task_count
FROM tasks
WHERE deleted_at IS NULL
GROUP BY status
HAVING count(*) > 1
ORDER BY task_count DESC, status;
```

`WHERE deleted_at IS NULL` filters rows before grouping. `HAVING count(*) > 1` filters groups after aggregation. You cannot use `count(*)` in `WHERE`.
**Common wrong turns:** Putting `deleted_at IS NULL` in `HAVING`; trying to use `count(*)` in `WHERE`; confusing `WHERE` (row filter) with `HAVING` (group filter).
</details>

---

## Active recall

Answer with the book closed.

1. What is the difference between a primary key and a unique constraint?
2. Why does a many-to-many relationship need a junction table?
3. Where does the foreign key go in a one-to-many relationship?
4. What does 3NF remove?
5. When is denormalization justified?
6. Why store money as integer cents or `NUMERIC` instead of `FLOAT`?
7. What is the difference between a natural key and a surrogate key?
8. Why is `ON DELETE CASCADE` dangerous?
9. What is the difference between `WHERE` and `HAVING`?
10. Why must soft-delete queries filter on `deleted_at IS NULL`?
11. Why use `TIMESTAMPTZ` instead of `TIMESTAMP`?
12. How do you prevent cross-tenant data leaks?

<details>
<summary>Show answers</summary>

1. A primary key uniquely identifies a row and cannot be null; a table has one. A unique constraint enforces uniqueness on one or more columns and a table can have many.
2. Relational columns hold atomic values. A junction table stores one pair per row, allows foreign keys, indexing, and extra attributes.
3. On the “many” side. For `users → tasks`, `tasks.owner_id` references `users.id`.
4. Transitive dependencies: non-key columns depending on other non-key columns.
5. When a measured read bottleneck outweighs the cost of keeping duplicated data consistent, such as cached counters or reporting tables.
6. Floating point cannot represent most decimal fractions exactly, so totals can drift.
7. A natural key is a real-world unique value (email, ISBN). A surrogate key is a generated identifier with no business meaning (UUID, bigint).
8. Deleting a parent can silently destroy critical child data. Prefer `RESTRICT` or soft deletes for business-critical records.
9. `WHERE` filters rows before grouping; `HAVING` filters groups after aggregation.
10. A soft-deleted row still exists. Without the filter, deleted records reappear in normal queries.
11. `TIMESTAMPTZ` stores an absolute point in time and avoids ambiguity across time zones.
12. Derive `tenant_id` from the authenticated principal, scope every query by it, include it in unique constraints, consider RLS, and test cross-tenant access explicitly.

</details>

---

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Recreate the six-table schema from memory. |
| Day 3 | Redraw the Task API ERD and explain every relationship. |
| Day 7 | Write five queries: join, left join, aggregate, anti-join, many-to-many. |
| Day 14 | Explain 1NF, 2NF, and 3NF using your own example. |
| Day 30 | Review the schema when you write SQLAlchemy models in Part 5. |
| Day 60 | Design a new schema from requirements, then compare it with the Task API schema and explain every key and constraint. |

---

## Flashcards

Deck export: [`book/revision/00-03-foundations.tsv`](../revision/00-03-foundations.tsv), cards `03-001` to `03-012`.

| # | Front | Back |
|---|---|---|
| 1 | Database server, database, schema, table? | The server hosts databases; a database contains schemas; a schema contains objects such as tables. |
| 2 | Primary key vs foreign key? | A primary key uniquely identifies a row; a foreign key references another table's key. |
| 3 | Surrogate vs natural key? | A surrogate key is generated with no business meaning; a natural key is a real-world unique value. |
| 4 | What does `NULL` mean? | Unknown or absent, not zero and not an empty string. |
| 5 | What does a `CHECK` constraint do? | Requires every row to satisfy a business rule. |
| 6 | DDL, DML, and DQL? | DDL defines objects, DML changes data, and DQL reads data. |
| 7 | What do 1NF, 2NF, and 3NF require? | Atomic values; no partial dependency on part of a composite key; no transitive dependency. |
| 8 | What is denormalization? | Deliberately duplicating data to make reads faster, accepting update complexity. |
| 9 | `INNER JOIN` vs `LEFT JOIN`? | `INNER` returns only matching rows; `LEFT` returns all left rows plus matches, with `NULL`s when none exist. |
| 10 | What does a transaction guarantee? | Its statements succeed together or fail together, with ACID properties. |
| 11 | What is a soft delete? | Marking a row as deleted, usually with `deleted_at`, instead of removing it. |
| 12 | What does an index cost? | It speeds reads but adds write and storage cost and must be maintained. |

## Quick reference

### `psql`

| Command | What it does |
|---|---|
| `docker compose exec db psql -U app -d app` | Open `psql` |
| `\l` | List databases |
| `\c taskapi` | Connect to a database |
| `\dt` | List tables |
| `\d table_name` | Describe a table |
| `\dT` | List data types |
| `\dn` | List schemas |
| `\x` | Toggle expanded output |
| `\?` | Help |
| `\q` | Quit |

### SQL clause order

```text
SELECT columns
FROM table
JOIN other ON condition
WHERE row_condition
GROUP BY columns
HAVING group_condition
ORDER BY columns
LIMIT n OFFSET m;
```

### CRUD

| Operation | SQL |
|---|---|
| Create | `INSERT INTO ... VALUES ... RETURNING ...` |
| Read | `SELECT ... FROM ... WHERE ...` |
| Update | `UPDATE ... SET ... WHERE ... RETURNING ...` |
| Delete | `DELETE FROM ... WHERE ...` |
| Upsert | `INSERT ... ON CONFLICT ... DO UPDATE ...` |

### Joins

| Join | Returns |
|---|---|
| `INNER JOIN` | Rows matching in both tables |
| `LEFT JOIN` | All left rows plus matches (NULLs if none) |
| `RIGHT JOIN` | All right rows plus matches |
| `FULL JOIN` | All rows from both sides |
| `CROSS JOIN` | Cartesian product |
| `SELF JOIN` | Table joined to itself |

### Constraints

| Constraint | Purpose |
|---|---|
| `PRIMARY KEY` | Unique and not null |
| `FOREIGN KEY` | Referential integrity |
| `UNIQUE` | No duplicates |
| `NOT NULL` | Required value |
| `CHECK` | Business rule |
| `DEFAULT` | Value when omitted |

### Data types

| Type | Use for |
|---|---|
| `UUID` | Non-guessable public IDs |
| `BIGINT` / `BIGSERIAL` | Compact internal IDs |
| `TEXT` | Strings of any length |
| `INTEGER` | Whole numbers |
| `NUMERIC` | Exact decimals, money |
| `BOOLEAN` | True/false |
| `TIMESTAMPTZ` | Absolute timestamps |
| `DATE` | Calendar dates |
| `JSONB` | Dynamic document data |
| `ENUM` | Small, stable value lists |

### Normalization

| Form | Rule |
|---|---|
| 1NF | Atomic values, no repeating groups |
| 2NF | 1NF + no partial dependency on part of a composite key |
| 3NF | 2NF + no transitive dependency |
| BCNF | Every determinant is a candidate key |

### Design checklist

- [ ] Nouns and verbs listed.
- [ ] Cardinalities decided.
- [ ] Primary keys chosen.
- [ ] Foreign keys and delete behavior chosen.
- [ ] Unique constraints defined.
- [ ] Check constraints defined.
- [ ] Audit columns added.
- [ ] Soft-delete strategy decided.
- [ ] Indexes match real queries.
- [ ] Seed data and queries tested.
- [ ] ERD committed next to the schema.

---

## What just happened

You designed and queried a real relational database:

- Modeled entities, relationships, and cardinality.
- Created six tables with primary keys, foreign keys, enums, checks, and unique constraints.
- Added indexes for real query patterns.
- Inserted reproducible seed data.
- Ran filters, joins, aggregates, anti-joins, and many-to-many queries.
- Proved the database rejects bad data.
- Practiced transactions and soft deletes.
- Planned schema evolution.
- Designed an e-commerce schema with money, inventory, orders, and payments.

The key lesson: **the schema is part of the application contract**. The ORM in Part 5 will map to this design; it will not rescue a bad one.

## Next

Next chapter: [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md). You will go deeper into data types, advanced SQL, indexes, `EXPLAIN`, transactions, isolation levels, locks, operations, and security.

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [PostgreSQL Tutorial (official)](https://www.postgresql.org/docs/current/tutorial.html) | Core SQL and PostgreSQL behavior | Beginner |
| [PostgreSQL — SQL Language](https://www.postgresql.org/docs/current/sql.html) | Complete SQL command reference | Intermediate |
| [PostgreSQL — Data Types](https://www.postgresql.org/docs/current/datatype.html) | Type choices and their tradeoffs | Intermediate |
| [SQLBolt (interactive SQL)](https://sqlbolt.com/) | Interactive SELECT, JOIN, and filtering practice | Beginner |
| [PostgreSQL Exercises](https://pgexercises.com/) | Graded SQL exercises with real schemas | Beginner–Intermediate |
| [Use The Index, Luke!](https://use-the-index-luke.com/) | How indexes and query plans work | Intermediate–Advanced |
| [dbdiagram.io](https://dbdiagram.io/) | Fast ERD sketching from DBML | Beginner |
| [draw.io](https://www.drawio.com/) | General-purpose ERD and architecture diagrams | Beginner |
| [Database Normalization Guide](https://www.studytonight.com/dbms/database-normalization.php) | 1NF through BCNF with examples | Beginner |
