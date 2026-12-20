# 03.4 — Data Integrity and Task API Design

Prove that constraints work and make deliberate schema decisions for a production-minded Task API.

## Part F — Prove the constraints work

Constraints are not decoration. Test them.

### F.1 Duplicate email

`RUN IN: psql`

```sql
INSERT INTO users (email, display_name)
VALUES ('ada@example.com', 'Duplicate Ada');
```

`EXPECTED:`

```text
ERROR:  duplicate key value violates unique constraint "users_email_key"
DETAIL:  Key (email)=(ada@example.com) already exists.
```

The database refused the duplicate even though the application did not check first.

### F.2 Orphan task

```sql
INSERT INTO tasks (project_id, owner_id, title)
VALUES (
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    '99999999-9999-4999-8999-999999999999',
    'Orphan task'
);
```

`EXPECTED:`

```text
ERROR:  insert or update on table "tasks" violates foreign key constraint "tasks_owner_id_fkey"
DETAIL:  Key (owner_id)=(99999999-9999-4999-8999-999999999999) is not present in table "users".
```

A task cannot point to a user who does not exist.

### F.3 Blank title

```sql
INSERT INTO tasks (project_id, owner_id, title)
VALUES (
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    '11111111-1111-4111-8111-111111111111',
    '   '
);
```

`EXPECTED:`

```text
ERROR:  new row for relation "tasks" violates check constraint "tasks_title_not_blank"
DETAIL:  Failing row contains (...)
```

The `CHECK` rejects whitespace-only titles.

### F.4 Invalid enum value

```sql
INSERT INTO tasks (project_id, owner_id, title, status)
VALUES (
    'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
    '11111111-1111-4111-8111-111111111111',
    'Blocked task',
    'blocked'
);
```

`EXPECTED:`

```text
ERROR:  invalid input value for enum task_status: "blocked"
LINE 1: ... 'Blocked task', 'blocked');
```

Only `todo`, `in_progress`, `done`, and `cancelled` are allowed.

### F.5 A transaction you can undo

`RUN IN: psql`

```sql
BEGIN;
UPDATE tasks
SET status = 'archived', updated_at = now()
WHERE status = 'todo' AND created_at < now() - interval '4 days'
RETURNING title, status;
```

`EXPECTED:`

```text
         title          |  status
------------------------+----------
 Draft launch checklist | archived
(1 row)

UPDATE 1
```

Now roll back:

```sql
ROLLBACK;
```

`EXPECTED:`

```text
ROLLBACK
```

Check that the change is gone:

```sql
SELECT title, status
FROM tasks
WHERE id = 'c0000001-0000-4000-8000-000000000001';
```

`EXPECTED:`

```text
         title          | status
------------------------+--------
 Draft launch checklist | todo
(1 row)
```

> **Transactions are your safety net.** `BEGIN` starts a transaction, `COMMIT` saves it, and `ROLLBACK` undoes it. Use `ROLLBACK` while practicing destructive statements.

### F.6 Soft delete

Soft delete means marking a row as deleted instead of removing it.

`RUN IN: psql`

```sql
BEGIN;
UPDATE tasks
SET deleted_at = now()
WHERE id = 'c0000002-0000-4000-8000-000000000002'
RETURNING title, deleted_at IS NOT NULL AS is_deleted;

SELECT count(*) AS active_tasks
FROM tasks
WHERE deleted_at IS NULL;

ROLLBACK;
```

`EXPECTED:`

```text
        title        | is_deleted
---------------------+------------
 Review pricing page | t
(1 row)

UPDATE 1
 active_tasks
--------------
            4
(1 row)

ROLLBACK
```

Normal queries must include `deleted_at IS NULL`. If you forget, deleted rows reappear.

> **Soft delete trade-offs:** easy restore and audit history, but every query must filter, unique constraints get tricky, and GDPR eventually requires a real purge. Use a partial unique index for active rows when needed.

### F.7 Delete cascade in a transaction

`RUN IN: psql`

```sql
BEGIN;
DELETE FROM users
WHERE id = '22222222-2222-4222-8222-222222222222';

SELECT count(*) AS remaining_tasks
FROM tasks
WHERE owner_id = '22222222-2222-4222-8222-222222222222';

ROLLBACK;
```

`EXPECTED:` the delete cascades to Grace's projects and tasks, then the rollback restores everything.

> **Do not run this without `ROLLBACK` on data you care about.** Cascades are powerful and permanent after `COMMIT`.

### Checkpoint F

- [ ] Duplicate email is rejected.
- [ ] Orphan task is rejected.
- [ ] Blank title is rejected.
- [ ] Invalid status is rejected.
- [ ] I can use `BEGIN` and `ROLLBACK`.
- [ ] I can soft-delete and filter with `deleted_at IS NULL`.

### Active recall — Part F

Answer with the book closed.

**Basic (5)**
1. What error does a duplicate unique constraint produce?
2. What error does a violated foreign key produce?
3. What does `BEGIN` do?
4. What does `ROLLBACK` do?
5. What is a soft delete?

**Conceptual (5)**
6. Why test constraints if the application already validates?
7. What is the difference between `ROLLBACK` and `COMMIT`?
8. Why use soft delete instead of hard delete?
9. What happens to a transaction if the client crashes mid-transaction?
10. When would you use `ON DELETE CASCADE` vs `ON DELETE RESTRICT`?

**Coding (3)**
11. Write a transaction that soft-deletes a task and then rolls back.
12. Write an INSERT that will violate a foreign key (intentionally).
13. Write an INSERT that will violate a check constraint (intentionally).

**Real-world scenario (2)**
14. A user accidentally deletes a project. How does soft delete help recovery?
15. In production, you see "duplicate key value violates unique constraint" in logs. What do you do?

**Explain it to a child (1)**
16. How would you explain a database transaction to a 10-year-old?

---

## Part G — Design decisions for the Task API

### G.1 Requirements

From the roadmap:

- UUID primary keys.
- `tasks.status` limited to `todo | in_progress | done | cancelled`.
- `tasks.priority` limited to `low | medium | high | urgent`.
- A task belongs to one project and one owner.
- Tags are many-to-many.
- Soft-delete tasks.
- Audit columns everywhere.
- Unique project name per owner.
- Seed realistic data.

### Audit columns

Audit columns answer “when did this change, and who changed it?” Add them deliberately:

| Column | Purpose | Typical default |
|---|---|---|
| `created_at` | When the row was inserted | `TIMESTAMPTZ NOT NULL DEFAULT now()` |
| `updated_at` | When the row last changed | `TIMESTAMPTZ NOT NULL DEFAULT now()`; app or trigger updates it |
| `deleted_at` | Soft-delete marker | `TIMESTAMPTZ` nullable |
| `created_by` / `updated_by` | Who changed the row | UUID FK to `users(id)`, nullable for system actions |

`tasks` already has `created_at`, `updated_at`, and `deleted_at`. In a real system, update `updated_at` in the application or with a trigger; do not trust the client to send it. Audit columns cost storage and write time, so add them where history and debugging matter, not blindly to every table.

### G.2 Why these choices

| Decision | Reason | Trade-off |
|---|---|---|
| UUID PKs | Non-guessable public IDs; safe across systems | Larger indexes than `BIGINT` |
| `TEXT` + `CHECK` | Flexible, no arbitrary length limits | App still validates format |
| Enums for status/priority | Database rejects typos | Changing values is rigid |
| Junction table for tags | Real relationships, indexing, integrity | Extra join |
| Soft delete on tasks | Restore and audit | Every query must filter |
| `ON DELETE CASCADE` | Clean up dependent rows | Can delete too much |
| Composite unique project name | One name per owner | Two owners can reuse a name |
| `TIMESTAMPTZ` | Unambiguous across regions | Display formatting belongs to the client |

### G.3 One-to-one and optional relationships

A one-to-one relationship can share a primary key:

```sql
CREATE TABLE user_profiles (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT,
    avatar_url TEXT
);
```

The `user_id` is both the primary key and the foreign key. This guarantees at most one profile per user.

Optional relationships use a nullable foreign key:

```sql
ALTER TABLE tasks
ADD COLUMN assignee_id UUID REFERENCES users(id) ON DELETE SET NULL;
```

`ON DELETE SET NULL` keeps the task but clears the assignee when that user is deleted.

`ON UPDATE CASCADE` is the update-side counterpart. It propagates a change to a referenced key:

```sql
-- The schema above already created this foreign key. In a migration, replace it:
ALTER TABLE tasks DROP CONSTRAINT tasks_project_id_fkey;
ALTER TABLE tasks
ADD CONSTRAINT tasks_project_id_fkey
FOREIGN KEY (project_id) REFERENCES projects(id)
ON UPDATE CASCADE;
```

Dropping and re-adding a foreign key takes a lock and validates existing rows. Run it during a maintenance window or use a migration tool that handles locks deliberately.

> **Prefer immutable keys.** Surrogate UUIDs rarely change, so `ON UPDATE CASCADE` is usually unnecessary. If a natural key can change, cascade the update deliberately and test it; otherwise use `ON UPDATE RESTRICT` and force an explicit migration.

### G.4 Normalization check

Our schema is in 3NF:

- Each column is atomic (1NF).
- Non-key columns depend on the whole primary key (2NF).
- No non-key column depends on another non-key column (3NF).

`task_tags` exists because a list of tags in `tasks` would violate 1NF.

### G.5 Denormalization: only when measured

A common deliberate denormalization is a cached counter:

```sql
ALTER TABLE tasks
ADD COLUMN comment_count INTEGER NOT NULL DEFAULT 0;
```

Then update it when comments change. This makes reads faster but creates a consistency burden. Do not add it until a query is actually slow and you have measured it.

### G.6 Multi-tenancy preview

If the API serves multiple organizations, add `tenant_id` to every tenant-owned table:

```sql
ALTER TABLE projects
ADD COLUMN tenant_id UUID;

-- Replace this placeholder with a real tenant ID in production:
UPDATE projects
SET tenant_id = '00000000-0000-4000-8000-000000000000'
WHERE tenant_id IS NULL;

ALTER TABLE projects
ALTER COLUMN tenant_id SET NOT NULL;
```

> Adding a `NOT NULL` column to a populated table fails unless you provide a default. Add it nullable, backfill, then enforce `NOT NULL`.

Rules:

- Every unique constraint includes `tenant_id`.
- Every query filters by `tenant_id`.
- Derive `tenant_id` from the authenticated user, never from the request body.
- Consider PostgreSQL Row-Level Security for defense in depth.

This is a preview; Part 8 and Part 19 go deeper.

### G.7 Schema anti-patterns

| Anti-pattern | Why it hurts | Better |
|---|---|---|
| Comma-separated IDs in a column | Cannot join, index, or enforce integrity | Junction table |
| No foreign keys | Orphaned data, silent corruption | Add FKs |
| `VARCHAR(255)` everywhere | No real validation, wasted assumptions | Right-size types, `TEXT` + `CHECK` |
| Storing money as `FLOAT` | Rounding errors | `NUMERIC` or integer cents |
| Local time without time zone | Ambiguous across regions | `TIMESTAMPTZ`, store UTC |
| EAV everywhere | Unreadable queries, no type safety | Real columns or `JSONB` for truly dynamic data |
| Boolean columns for states | Combinatorial explosion | Status enum or state machine |
| Deleting rows with no audit | Impossible to investigate | Soft delete + audit log |

### Checkpoint G

- [ ] I can justify UUID vs `BIGINT`.
- [ ] I can justify enum vs lookup table.
- [ ] I can explain the soft-delete trade-off.
- [ ] I can name three schema anti-patterns.
- [ ] I can explain why `task_tags` is in 3NF.

### Active recall — Part G

Answer with the book closed.

**Basic (5)**
1. What is the main advantage of UUID over BIGINT for primary keys?
2. What is a PostgreSQL enum type?
3. What is a lookup table?
4. What is soft delete?
5. Name one schema anti-pattern.

**Conceptual (5)**
6. When would you choose a lookup table over an enum?
7. What is the trade-off of soft delete (storage vs. audit)?
8. Why is `VARCHAR(255)` everywhere an anti-pattern?
9. Why store money as integer cents instead of FLOAT?
10. What is Row-Level Security?

**Coding (3)**
11. Write the SQL to add a `tenant_id` column to `projects` and backfill it.
12. Write the SQL to create an enum type for task status.
13. Write the SQL to add a partial unique index: unique email per tenant.

**Real-world scenario (2)**
14. Your team wants to add "archived" as a task status. Enum or lookup table?
15. A new requirement: "support multi-tenancy." What's the first schema change?

**Explain it to a child (1)**
16. How would you explain multi-tenancy to a 10-year-old?

---
