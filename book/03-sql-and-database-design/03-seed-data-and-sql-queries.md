# 03.3 — Seed Data and SQL Queries

Populate reproducible sample data and query it using filtering, joins, aggregation, and related SQL techniques.

## Part D — Insert seed data

Seed data makes queries concrete. Use fixed UUIDs so the outputs are reproducible.

### D.1 Users

`RUN IN: psql`

```sql
INSERT INTO users (id, email, display_name) VALUES
('11111111-1111-4111-8111-111111111111', 'ada@example.com', 'Ada Lovelace'),
('22222222-2222-4222-8222-222222222222', 'grace@example.com', 'Grace Hopper'),
('33333333-3333-4333-8333-333333333333', 'alan@example.com', 'Alan Turing'),
('44444444-4444-4444-8444-444444444444', 'katherine@example.com', 'Katherine Johnson');
```

`EXPECTED:`

```text
INSERT 0 4
```

Check:

```sql
SELECT id, email, display_name FROM users ORDER BY email;
```

`EXPECTED:`

```text
                  id                  |         email         |   display_name
--------------------------------------+-----------------------+-------------------
 11111111-1111-4111-8111-111111111111 | ada@example.com       | Ada Lovelace
 33333333-3333-4333-8333-333333333333 | alan@example.com      | Alan Turing
 22222222-2222-4222-8222-222222222222 | grace@example.com     | Grace Hopper
 44444444-4444-4444-8444-444444444444 | katherine@example.com | Katherine Johnson
(4 rows)
```

> **UUID format:** A UUID has five groups of hexadecimal digits. The version and variant digits (`4` and `8`) are part of the standard format. You do not need to generate these by hand; `gen_random_uuid()` does it for you.

### D.2 Projects

`RUN IN: psql`

```sql
INSERT INTO projects (id, owner_id, name) VALUES
('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', '11111111-1111-4111-8111-111111111111', 'Launch plan'),
('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', '22222222-2222-4222-8222-222222222222', 'Compiler rewrite');
```

`EXPECTED:`

```text
INSERT 0 2
```

### D.3 Tasks

`RUN IN: psql`

```sql
INSERT INTO tasks (id, project_id, owner_id, title, status, priority, due_at, created_at) VALUES
('c0000001-0000-4000-8000-000000000001', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', '11111111-1111-4111-8111-111111111111', 'Draft launch checklist', 'todo', 'high', now() + interval '3 days', now() - interval '5 days'),
('c0000002-0000-4000-8000-000000000002', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', '11111111-1111-4111-8111-111111111111', 'Review pricing page', 'in_progress', 'medium', now() + interval '2 days', now() - interval '3 days'),
('c0000003-0000-4000-8000-000000000003', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', '22222222-2222-4222-8222-222222222222', 'Write release notes', 'done', 'low', now() - interval '1 day', now() - interval '2 days'),
('c0000004-0000-4000-8000-000000000004', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', '22222222-2222-4222-8222-222222222222', 'Parse expressions', 'in_progress', 'urgent', now() + interval '1 day', now() - interval '1 day'),
('c0000005-0000-4000-8000-000000000005', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', '33333333-3333-4333-8333-333333333333', 'Add error messages', 'todo', 'medium', now() + interval '5 days', now());
```

`EXPECTED:`

```text
INSERT 0 5
```

### D.4 Tags and tag links

`RUN IN: psql`

```sql
INSERT INTO tags (id, name) VALUES
('d0000001-0000-4000-8000-000000000001', 'urgent'),
('d0000002-0000-4000-8000-000000000002', 'frontend'),
('d0000003-0000-4000-8000-000000000003', 'docs');

INSERT INTO task_tags (task_id, tag_id) VALUES
('c0000001-0000-4000-8000-000000000001', 'd0000001-0000-4000-8000-000000000001'),
('c0000002-0000-4000-8000-000000000002', 'd0000002-0000-4000-8000-000000000002'),
('c0000003-0000-4000-8000-000000000003', 'd0000003-0000-4000-8000-000000000003'),
('c0000004-0000-4000-8000-000000000004', 'd0000001-0000-4000-8000-000000000001'),
('c0000004-0000-4000-8000-000000000004', 'd0000003-0000-4000-8000-000000000003');
```

`EXPECTED:`

```text
INSERT 0 3
INSERT 0 5
```

### D.5 Comments

`RUN IN: psql`

```sql
INSERT INTO comments (id, task_id, author_id, body) VALUES
('e0000001-0000-4000-8000-000000000001', 'c0000001-0000-4000-8000-000000000001', '11111111-1111-4111-8111-111111111111', 'Looks good.'),
('e0000002-0000-4000-8000-000000000002', 'c0000001-0000-4000-8000-000000000001', '22222222-2222-4222-8222-222222222222', 'Add a rollback step.'),
('e0000003-0000-4000-8000-000000000003', 'c0000004-0000-4000-8000-000000000004', '33333333-3333-4333-8333-333333333333', 'Parser handles nested calls.');
```

`EXPECTED:`

```text
INSERT 0 3
```

### D.6 Verify counts

`RUN IN: psql`

```sql
SELECT
    (SELECT count(*) FROM users) AS users,
    (SELECT count(*) FROM projects) AS projects,
    (SELECT count(*) FROM tasks) AS tasks,
    (SELECT count(*) FROM tags) AS tags,
    (SELECT count(*) FROM comments) AS comments;
```

`EXPECTED:`

```text
 users | projects | tasks | tags | comments
-------+----------+-------+------+----------
     4 |        2 |     5 |    3 |        3
(1 row)
```

### Checkpoint D

- [ ] 4 users, 2 projects, 5 tasks, 3 tags, 3 comments.
- [ ] `SELECT count(*)` returns those numbers.
- [ ] I can explain what `INSERT 0 5` means (0 is the OID, 5 rows inserted).
- [ ] I can find a task by its UUID.

### Active recall — Part D

Answer with the book closed.

**Basic (5)**
1. What does `INSERT 0 5` mean in PostgreSQL output?
2. What is the order of INSERT statements when tables have foreign keys?
3. What happens if you insert a UUID that doesn't match the referenced table?
4. How do you insert multiple rows in one statement?
5. What does `DEFAULT` do in an INSERT?

**Conceptual (5)**
6. Why use fixed UUIDs in seed data instead of `gen_random_uuid()`?
7. What is the difference between a single-row INSERT and a multi-row INSERT?
8. Why must you insert parent rows before child rows?
9. What does `ON CONFLICT DO NOTHING` do?
10. How does PostgreSQL handle UUID generation?

**Coding (3)**
11. Write an INSERT that adds a user with email 'test@example.com' and lets PostgreSQL generate the UUID.
12. Write a multi-row INSERT for three tags: 'bug', 'feature', 'docs'.
13. Write an INSERT for a task that references existing project and owner UUIDs.

**Real-world scenario (2)**
14. You're loading production data and hit a duplicate key error. What's your first step?
15. In CI, you need fresh seed data for every test run. How do you ensure isolation?

**Explain it to a child (1)**
16. How would you explain what an INSERT does to a 10-year-old?

---

## Part E — Query the data

### E.1 Read all rows

`RUN IN: psql`

```sql
SELECT * FROM users;
```

`EXPECTED:` all columns for all users. `SELECT *` is fine for exploration, but list columns in application code so a schema change does not silently change the response shape.

### E.2 Choose columns and sort

```sql
SELECT title, status, priority, created_at
FROM tasks
WHERE deleted_at IS NULL
ORDER BY created_at DESC;
```

`EXPECTED:` something like:

```text
         title          |   status    | priority |          created_at
------------------------+-------------+----------+-------------------------------
 Add error messages     | todo        | medium   | 2026-11-23 04:14:18.709719+06
 Parse expressions      | in_progress | urgent   | 2026-11-22 04:14:18.709719+06
 Write release notes    | done        | low      | 2026-11-21 04:14:18.709719+06
 Review pricing page    | in_progress | medium   | 2026-11-20 04:14:18.709719+06
 Draft launch checklist | todo        | high     | 2026-11-18 04:14:18.709719+06
(5 rows)
```

Your timestamps will differ. The order should not.

### E.3 Filter with `WHERE`

```sql
SELECT title, priority
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL
ORDER BY priority DESC;
```

`EXPECTED:`

```text
         title          | priority
------------------------+----------
 Draft launch checklist | high
 Add error messages     | medium
(2 rows)
```

> **`NULL` is not a value.** `deleted_at = NULL` is never true. Use `deleted_at IS NULL` and `deleted_at IS NOT NULL`.

### E.4 Count groups

```sql
SELECT status, count(*) AS task_count
FROM tasks
WHERE deleted_at IS NULL
GROUP BY status
ORDER BY task_count DESC, status;
```

`EXPECTED:`

```text
   status    | task_count
-------------+------------
 todo        |          2
 in_progress |          2
 done        |          1
(3 rows)
```

`GROUP BY` collapses rows with the same status. `count(*)` counts rows per group.

### E.5 Join tasks to owners and projects

```sql
SELECT t.title, u.email AS owner_email, p.name AS project_name
FROM tasks t
JOIN users u ON u.id = t.owner_id
JOIN projects p ON p.id = t.project_id
WHERE t.deleted_at IS NULL
ORDER BY t.created_at DESC;
```

`EXPECTED:`

```text
         title          |    owner_email    |   project_name
------------------------+-------------------+------------------
 Add error messages     | alan@example.com  | Compiler rewrite
 Parse expressions      | grace@example.com | Compiler rewrite
 Write release notes    | grace@example.com | Launch plan
 Review pricing page    | ada@example.com   | Launch plan
 Draft launch checklist | ada@example.com   | Launch plan
(5 rows)
```

`JOIN` (inner join) returns only rows with matches on both sides.

### E.6 Left join: include users with zero tasks

```sql
SELECT u.email, count(t.id) AS task_count
FROM users u
LEFT JOIN tasks t ON t.owner_id = u.id AND t.deleted_at IS NULL
GROUP BY u.id, u.email
ORDER BY task_count DESC, u.email;
```

`EXPECTED:`

```text
         email         | task_count
-----------------------+------------
 ada@example.com       |          2
 grace@example.com     |          2
 alan@example.com      |          1
 katherine@example.com |          0
(4 rows)
```

`LEFT JOIN` keeps every user, even Katherine with no tasks. `count(t.id)` counts only non-null task IDs, so Katherine gets `0`, not `1`.

> **`count(*)` vs `count(column)`:** `count(*)` counts rows; `count(column)` ignores `NULL`s. In a left join, this difference matters.

### E.7 Anti-join: users with zero tasks

```sql
SELECT u.email
FROM users u
WHERE NOT EXISTS (
    SELECT 1 FROM tasks t
    WHERE t.owner_id = u.id AND t.deleted_at IS NULL
)
ORDER BY u.email;
```

`EXPECTED:`

```text
         email
-----------------------
 katherine@example.com
(1 row)
```

`NOT EXISTS` is usually clearer and safer than `NOT IN` when `NULL`s are possible.

### E.8 Many-to-many: tags per task

```sql
SELECT t.title, array_agg(tag.name ORDER BY tag.name) AS tags
FROM tasks t
JOIN task_tags tt ON tt.task_id = t.id
JOIN tags tag ON tag.id = tt.tag_id
WHERE t.deleted_at IS NULL
GROUP BY t.id, t.title
ORDER BY t.title;
```

`EXPECTED:`

```text
         title          |     tags
------------------------+---------------
 Draft launch checklist | {urgent}
 Parse expressions      | {docs,urgent}
 Review pricing page    | {frontend}
 Write release notes    | {docs}
(4 rows)
```

`array_agg` collects values into a PostgreSQL array. The application can convert it to a JSON list later.

### E.9 Tasks with the `urgent` tag

```sql
SELECT DISTINCT t.title
FROM tasks t
JOIN task_tags tt ON tt.task_id = t.id
JOIN tags tag ON tag.id = tt.tag_id
WHERE tag.name = 'urgent' AND t.deleted_at IS NULL
ORDER BY t.title;
```

`EXPECTED:`

```text
         title
------------------------
 Draft launch checklist
 Parse expressions
(2 rows)
```

### E.10 Tag usage counts

```sql
SELECT tag.name, count(tt.task_id) AS usage_count
FROM tags tag
LEFT JOIN task_tags tt ON tt.tag_id = tag.id
GROUP BY tag.id, tag.name
ORDER BY usage_count DESC, tag.name;
```

`EXPECTED:`

```text
   name   | usage_count
----------+-------------
 docs     |           2
 urgent   |           2
 frontend |           1
(3 rows)
```

### E.11 Top users by completed tasks

```sql
SELECT u.email, count(t.id) AS completed
FROM users u
JOIN tasks t ON t.owner_id = u.id
WHERE t.status = 'done' AND t.deleted_at IS NULL
GROUP BY u.id, u.email
ORDER BY completed DESC, u.email
LIMIT 3;
```

`EXPECTED:`

```text
       email       | completed
-------------------+-----------
 grace@example.com |         1
(1 row)
```

### E.12 Tasks from the last 7 days

```sql
SELECT title, created_at
FROM tasks
WHERE created_at >= now() - interval '7 days'
  AND deleted_at IS NULL
ORDER BY created_at DESC;
```

`EXPECTED:` all five seed tasks, newest first, because they were created within the last five days.

### E.13 Comment counts, including zero

```sql
SELECT t.title, count(c.id) AS comment_count
FROM tasks t
LEFT JOIN comments c ON c.task_id = t.id
WHERE t.deleted_at IS NULL
GROUP BY t.id, t.title
ORDER BY comment_count DESC, t.title;
```

`EXPECTED:`

```text
         title          | comment_count
------------------------+---------------
 Draft launch checklist |             2
 Parse expressions      |             1
 Add error messages     |             0
 Review pricing page    |             0
 Write release notes    |             0
(5 rows)
```

### E.14 Tasks with no tags

```sql
SELECT t.title
FROM tasks t
WHERE t.deleted_at IS NULL
  AND NOT EXISTS (
      SELECT 1 FROM task_tags tt WHERE tt.task_id = t.id
  )
ORDER BY t.title;
```

`EXPECTED:`

```text
       title
--------------------
 Add error messages
(1 row)
```

### E.15 `WHERE` vs `HAVING`

```sql
SELECT status, count(*) AS task_count
FROM tasks
WHERE deleted_at IS NULL
GROUP BY status
HAVING count(*) > 1
ORDER BY task_count DESC, status;
```

`EXPECTED:`

```text
   status    | task_count
-------------+------------
 todo        |          2
 in_progress |          2
(2 rows)
```

- `WHERE` filters **rows before grouping**.
- `HAVING` filters **groups after aggregation**.

You cannot use an aggregate such as `count(*)` in `WHERE`; use `HAVING`.

### Checkpoint E

- [ ] I can list tasks newest first.
- [ ] I can count tasks by status.
- [ ] I can join tasks to users and projects.
- [ ] I can find users with zero tasks.
- [ ] I can count tags and comments, including zero.
- [ ] I can explain `WHERE` vs `HAVING`.

### Active recall — Part E

Answer with the book closed.

**Basic (5)**
1. What does `ORDER BY created_at DESC` do?
2. What is the difference between `INNER JOIN` and `LEFT JOIN`?
3. What does `GROUP BY` do?
4. What does `HAVING` do that `WHERE` cannot?
5. How do you count rows in a group?

**Conceptual (5)**
6. When would you use `LEFT JOIN` instead of `INNER JOIN`?
7. Why use `count(c.id)` instead of `count(*)` with a LEFT JOIN?
7. What is the difference between `WHERE deleted_at IS NULL` in the `ON` clause vs `WHERE` clause?
8. When does `NOT EXISTS` perform better than `LEFT JOIN ... WHERE ... IS NULL`?
9. Why can't you use an aggregate function in `WHERE`?

**Coding (3)**
11. Write a query: list all projects with their active task count, including projects with zero tasks.
12. Write a query: find users who have more than 2 active tasks.
13. Write a query: list each tag with the number of tasks using it, sorted by count.

**Real-world scenario (2)**
14. Your dashboard query is slow. It joins 5 tables and groups by user. What's the first thing to check?
15. You need to show "tasks per user per status" in a matrix. How would you query that?

**Explain it to a child (1)**
16. How would you explain the difference between WHERE and HAVING to a 10-year-old?

---
