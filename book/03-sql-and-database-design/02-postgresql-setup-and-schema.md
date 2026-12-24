# 03.2 — PostgreSQL Setup and Schema

Start PostgreSQL, connect with psql, and create the Task API schema with tables, types, constraints, and indexes.

## Part B — Start PostgreSQL and connect

### B.1 Open `psql`

`RUN IN: PowerShell` from `backend-journey`

```powershell
docker compose exec db psql -U app -d app
```

`EXPECTED:` a prompt like:

```text
app=#
```

You are connected as the `app` user to the `app` database. The `#` means superuser; `=>` means a normal user.

### B.2 Useful `psql` commands

`RUN IN: psql`

| Command | What it does |
|---|---|
| `\l` | List databases |
| `\dt` | List tables |
| `\d table_name` | Describe a table |
| `\dT` | List data types |
| `\dn` | List schemas |
| `\x` | Toggle expanded output |
| `\?` | Help for `psql` commands |
| `\q` | Quit |

Try:

```sql
\l
```

`EXPECTED:` a table of databases including `app`, `postgres`, and `template1`.

### B.3 Create the `taskapi` database

`RUN IN: psql`

```sql
CREATE DATABASE taskapi;
```

`EXPECTED:`

```text
CREATE DATABASE
```

Switch to it:

```sql
\c taskapi
```

`EXPECTED:`

```text
You are now connected to database "taskapi" as user "app".
```

Check:

```sql
SELECT current_database(), current_user;
```

`EXPECTED:`

```text
 current_database | current_user
------------------+--------------
 taskapi          | app
(1 row)
```

> **Starting over?** If `taskapi` already exists, connect to `app` and run `DROP DATABASE taskapi;`, then create it again. You cannot drop the database you are currently connected to. `DROP DATABASE` permanently deletes it; use it only for your learning database.

### Checkpoint B

- [ ] `psql` opens with `app=#`.
- [ ] `\l` shows `taskapi`.
- [ ] `\c taskapi` switches databases.
- [ ] `current_database()` returns `taskapi`.

### Active recall — Part B

Answer with the book closed.

**Basic (5)**
1. What command lists databases in `psql`?
2. What command connects to a database in `psql`?
3. What does `\dt` do?
4. What does `\d table_name` do?
5. How do you quit `psql`?

**Conceptual (5)**
6. What is the relationship between a PostgreSQL server, a database, and a schema?
7. Why must you connect to a different database (e.g., `app`) to drop `taskapi`?
8. What is the difference between a database and a schema?
9. Why does PostgreSQL use `TIMESTAMPTZ` instead of `TIMESTAMP`?
10. What does `current_database()` return?

**Coding (3)**
11. Write the `psql` commands to: list databases, connect to `taskapi`, list tables, describe the `users` table.
12. Write a SQL query to show the current database and current user.
13. Write the command to create a new database called `myapp` from the `app` database.

**Real-world scenario (2)**
14. You're on a team where each developer has their own database. How would you name them to avoid conflicts?
15. In production, you don't drop databases. What do you do instead when you need a fresh schema?

**Explain it to a child (1)**
16. How would you explain what a database is to a 10-year-old?

---

## Part C — Create the schema

Run every statement in this part inside `psql` connected to `taskapi`.

### C.1 Users

`RUN IN: psql`

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

`EXPECTED:`

```text
CREATE TABLE
```

Line by line:

| Line | Meaning |
|---|---|
| `id UUID` | A 128-bit identifier |
| `PRIMARY KEY` | Unique and not null |
| `DEFAULT gen_random_uuid()` | Generate an ID when none is supplied |
| `email TEXT NOT NULL UNIQUE` | Required and no duplicates |
| `display_name TEXT NOT NULL` | Required |
| `created_at TIMESTAMPTZ NOT NULL DEFAULT now()` | Timestamp with time zone, set automatically |

> **Why `TIMESTAMPTZ`?** It stores an absolute point in time and displays it in the session timezone. `TIMESTAMP` without time zone is ambiguous across regions. Store UTC; let the client format it.
>
> Email uniqueness is case-sensitive by default. For real systems, use `citext` or a unique index on `lower(email)`.

> **UUID keys use a default, not an identity column.** `GENERATED ALWAYS AS IDENTITY` is only valid for sequence-backed integer types such as `SMALLINT`, `INTEGER`, and `BIGINT`. A `UUID` column cannot use it. For a UUID primary key, generate the value with `DEFAULT gen_random_uuid()`:
>
> ```sql
> CREATE TABLE users (
>     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
>     email TEXT NOT NULL UNIQUE
> );
> ```
>
> For an integer key, use an identity column:
>
> ```sql
> CREATE TABLE products (
>     id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
>     name TEXT NOT NULL
> );
> ```
>
> An identity column draws from a database sequence, so the database assigns the next number. `gen_random_uuid()` generates a random 128-bit UUID in the default expression. The two mechanisms solve different problems: sequences give compact, ordered integers; UUIDs give non-guessable identifiers that are safe to generate across systems. See the PostgreSQL documentation on [identity columns](https://www.postgresql.org/docs/current/ddl-identity-columns.html) and [UUID functions](https://www.postgresql.org/docs/current/functions-uuid.html).

### C.2 Projects

`RUN IN: psql`

```sql
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT projects_name_not_blank CHECK (length(trim(name)) > 0),
    CONSTRAINT projects_owner_name_unique UNIQUE (owner_id, name)
);
```

`EXPECTED:`

```text
CREATE TABLE
```

Key ideas:

- `owner_id` is a foreign key to `users(id)`.
- `ON DELETE CASCADE` means deleting a user deletes their projects.
- `UNIQUE (owner_id, name)` allows two users to have a project with the same name, but not the same user twice.
- `CHECK` rejects blank or whitespace-only names.

> **Cascade danger:** `ON DELETE CASCADE` is convenient, but it can silently destroy a lot of data. Use `RESTRICT` for business-critical records where deletion should be blocked instead.

### C.3 Task status and priority enums

`RUN IN: psql`

```sql
CREATE TYPE task_status AS ENUM ('todo', 'in_progress', 'done', 'cancelled');
CREATE TYPE task_priority AS ENUM ('low', 'medium', 'high', 'urgent');
```

`EXPECTED:`

```text
CREATE TYPE
CREATE TYPE
```

An enum is a named list of allowed values. The database rejects anything else.

Check:

```sql
SELECT enum_range(NULL::task_status) AS statuses;
```

`EXPECTED:`

```text
             statuses
----------------------------------
 {todo,in_progress,done,cancelled}
(1 row)
```

> **Enum trade-off:** adding a value is easy (`ALTER TYPE ... ADD VALUE`), but removing or renaming values is awkward. If the list changes often, use a lookup table instead.
>
> Enums sort in declaration order, not alphabetically. `todo` comes before `in_progress`.

### C.4 Tasks

`RUN IN: psql`

```sql
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    status task_status NOT NULL DEFAULT 'todo',
    priority task_priority NOT NULL DEFAULT 'medium',
    due_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT tasks_title_not_blank CHECK (length(trim(title)) > 0)
);
```

`EXPECTED:`

```text
CREATE TABLE
```

Notes:

- `project_id` and `owner_id` are required foreign keys.
- `status` and `priority` use the enums.
- `due_at` and `deleted_at` are nullable; a task may have no due date and is not deleted by default.
- `updated_at` is not updated automatically. Your app or a trigger must set it.
- `deleted_at` enables soft delete.

### C.5 Tags and the many-to-many link

`RUN IN: psql`

```sql
CREATE TABLE tags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    CONSTRAINT tags_name_not_blank CHECK (length(trim(name)) > 0)
);

CREATE TABLE task_tags (
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
);
```

`EXPECTED:`

```text
CREATE TABLE
CREATE TABLE
```

Why a junction table:

- A task can have many tags.
- A tag can belong to many tasks.
- A relational column cannot hold a list cleanly.
- `task_tags` stores one pair per row and enforces both foreign keys.
- The composite primary key prevents duplicate pairs.

### C.6 Comments

`RUN IN: psql`

```sql
CREATE TABLE comments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    author_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT comments_body_not_blank CHECK (length(trim(body)) > 0)
);
```

`EXPECTED:`

```text
CREATE TABLE
```

### C.7 Indexes for real queries

`RUN IN: psql`

```sql
CREATE INDEX tasks_owner_created_idx ON tasks (owner_id, created_at DESC);
CREATE INDEX tasks_project_status_idx ON tasks (project_id, status);
CREATE INDEX comments_task_created_idx ON comments (task_id, created_at);
```

`EXPECTED:`

```text
CREATE INDEX
CREATE INDEX
CREATE INDEX
```

Why these indexes:

| Index | Speeds up |
|---|---|
| `tasks_owner_created_idx` | “My tasks, newest first” |
| `tasks_project_status_idx` | “Tasks in this project with this status” |
| `comments_task_created_idx` | “Comments for this task, oldest first” |

> **Indexes are not free.** They speed up reads and slow down writes. Add them for real query patterns, not “just in case.” Part 4 goes deeper.

### C.8 Inspect the schema

`RUN IN: psql`

```sql
\dt
```

`EXPECTED:` something like:

```text
            List of tables
 Schema |   Name    | Type  |  Owner
--------+-----------+-------+----------
 public | comments  | table | app
 public | projects  | table | app
 public | tags      | table | app
 public | task_tags | table | app
 public | tasks     | table | app
 public | users     | table | app
(6 rows)
```

Describe one table:

```sql
\d users
```

`EXPECTED:` something like:

```text
                                Table "public.users"
    Column    |           Type           | Collation | Nullable |      Default
--------------+--------------------------+-----------+----------+-------------------
 id           | uuid                     |           | not null | gen_random_uuid()
 email        | text                     |           | not null |
 display_name | text                     |           | not null |
 created_at   | timestamp with time zone |           | not null | now()
Indexes:
    "users_pkey" PRIMARY KEY, btree (id)
    "users_email_key" UNIQUE CONSTRAINT, btree (email)
Referenced by:
    TABLE "comments" CONSTRAINT "comments_author_id_fkey" FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE CASCADE
    TABLE "projects" CONSTRAINT "projects_owner_id_fkey" FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
    TABLE "tasks" CONSTRAINT "tasks_owner_id_fkey" FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
```

Describe tasks:

```sql
\d tasks
```

`EXPECTED:` the columns, indexes, check constraints, and foreign keys you created.

### Checkpoint C

- [ ] Six tables exist: `users`, `projects`, `tasks`, `tags`, `task_tags`, `comments`.
- [ ] `\dt` lists them.
- [ ] `\d users` shows the primary key and unique email.
- [ ] `\d tasks` shows the check constraint and foreign keys.
- [ ] I can explain why `task_tags` has a composite primary key.

### Active recall — Part C

Answer with the book closed.

**Basic (5)**
1. What does `SERIAL` do in PostgreSQL?
2. What is the difference between `TIMESTAMP` and `TIMESTAMPTZ`?
3. Why is `UUID GENERATED ALWAYS AS IDENTITY` invalid, and what should a UUID primary key use instead?
4. What is a check constraint?
5. What does `ON DELETE CASCADE` do?

**Conceptual (5)**
6. Why use UUID over SERIAL for primary keys in a distributed system?
7. Why does `task_tags` use a composite primary key instead of a surrogate key?
8. What is the difference between `ON DELETE CASCADE` and `ON DELETE SET NULL`?
9. Why store `created_at` with a default instead of setting it in application code?
10. What does `DEFAULT gen_random_uuid()` require?

**Coding (3)**
11. Write the SQL to create a `tasks` table with: UUID PK, title (TEXT NOT NULL), status (TEXT with CHECK constraint), owner_id (FK to users), project_id (FK to projects), created_at (TIMESTAMPTZ DEFAULT now()).
12. Write the SQL to create a junction table `post_tags` with FKs to `posts` and `tags`, composite PK, and ON DELETE CASCADE.
13. Write the SQL to add a check constraint that `priority` must be 'low', 'medium', or 'high'.

**Real-world scenario (2)**
14. You're building a multi-tenant app. How would you modify the `tasks` table to support tenant isolation?
15. A requirement says "tasks can be reassigned between projects." What FK option handles this?

**Explain it to a child (1)**
16. How would you explain a composite primary key to a 10-year-old?

---
