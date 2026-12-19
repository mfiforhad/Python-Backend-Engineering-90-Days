# 03 — SQL and Relational Database Design

> **You are here:** Stage 1 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → **03 SQL & Database Design** → 04 PostgreSQL Engineering
>
> **Roadmap reference:** [Part 3 — SQL and Relational Database Design](../archive/Python-Backend-Engineering-90-Days.md#part-3-sql-and-relational-database-design)

## What you will build

A real PostgreSQL database for the Task API, designed and queried by hand:

```text
taskapi
├── users
├── projects
├── tasks
├── tags
├── task_tags
└── comments
```

Part I adds a second `shop` database for Project P2:

```text
shop
├── customers / addresses
├── products / categories / inventory
├── orders / order_items / reviews
└── payments
```

You will:

- Draw the ERD before writing SQL.
- Create tables, keys, constraints, and indexes.
- Insert realistic seed data.
- Run CRUD queries, joins, aggregates, and anti-joins.
- Prove the constraints reject bad data.
- Practice a transaction and a soft delete.
- Design an e-commerce schema with customers, categories, products, inventory, orders, payments, and product reviews.
- Design the schema from requirements, not from an ORM.

## Why it matters

An ORM is a convenience layer. It does not fix a bad schema.

If your tables allow:

- an order with no customer,
- a task owned by a deleted user,
- a negative quantity,
- a status typo,
- duplicate emails,

then your application is already broken, even if the Python code looks clean.

The database is the last line of defense. It is also the source of truth for relationships. Learn to model data first; the ORM becomes much easier in Part 5.

> **Design before ORM.** You cannot let SQLAlchemy think for you until you can model relationships on paper. ORMs hide SQL; they do not hide bad design.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Database server** | The running PostgreSQL process | `postgres` container |
| **Database** | A named collection of schemas and objects | `taskapi` |
| **Schema** | A namespace inside a database | `public` |
| **Table** | A named set of rows with the same columns | `users` |
| **Row / record** | One item in a table | one user |
| **Column / field** | One fact about each row | `email` |
| **Data type** | The kind of value a column accepts | `UUID`, `TEXT`, `TIMESTAMPTZ` |
| **Primary key (PK)** | Unique, non-null row identifier | `users.id` |
| **Foreign key (FK)** | A column that references another table's PK | `tasks.owner_id` |
| **Natural key** | A real-world unique value | `email` |
| **Surrogate key** | A generated identifier with no business meaning | `UUID` |
| **Composite key** | A key made of multiple columns | `(task_id, tag_id)` |
| **Unique constraint** | No duplicate values allowed | `UNIQUE (email)` |
| **NOT NULL** | A value is required | `title TEXT NOT NULL` |
| **CHECK constraint** | A rule every row must satisfy | `quantity > 0` |
| **DEFAULT** | Value used when none is supplied | `DEFAULT now()` |
| **Index** | A lookup structure that speeds up reads | `tasks_owner_created_idx` |
| **DDL** | Data definition language: create/alter/drop | `CREATE TABLE` |
| **DML** | Data manipulation language: insert/update/delete | `INSERT`, `UPDATE` |
| **DQL** | Data query language: read data | `SELECT` |
| **`NULL`** | “Unknown or absent,” not zero and not empty string | `deleted_at IS NULL` |
| **Cardinality** | How many rows relate to how many | 1:N, M:N |
| **ERD** | Entity-relationship diagram | boxes and crow's feet |
| **Normalization** | Removing redundancy and update anomalies | 1NF, 2NF, 3NF |
| **Denormalization** | Deliberately duplicating data for speed | cached counter |
| **Transaction** | A group of statements that succeed or fail together | `BEGIN` … `COMMIT` |
| **ACID** | Atomicity, consistency, isolation, durability | money transfers |
| **Cascade** | Automatically apply an action to child rows | `ON DELETE CASCADE` |
| **Soft delete** | Mark a row deleted instead of removing it | `deleted_at` |
| **Enum** | A fixed list of allowed values | `todo`, `done` |
| **`psql`** | PostgreSQL's command-line client | `psql -U app -d taskapi` |
| **Connection string** | The address and credentials for a database | `postgresql://app:app@localhost:5433/app` |
| **Seed data** | Sample rows used for development and tests | 4 users, 5 tasks |

## Analogies

| Concept | Analogy |
|---|---|
| **Table** | A spreadsheet tab: columns are fields, rows are records. |
| **Primary key** | A student ID that identifies exactly one student. |
| **Foreign key** | A reference on a form that says “this row belongs to student ID 42.” |
| **Junction table** | An attendance sheet that records one student-and-class pair per row. |
| **Normalization** | Sorting a messy closet into labeled bins so each item lives in one place. |
| **Index** | The index at the back of a book: a shortcut to the page you need. |
| **Transaction** | A bank transfer: debit and credit either both happen or neither does. |
| **Soft delete** | A recycle bin: the row is hidden from normal queries but can be restored. |

## Before you start

You need:

- Completed [00 Setup](00-setup.md), including PostgreSQL with Docker Compose.
- Completed [02 Git & First Deployment](02-git-and-first-deployment.md).
- Completed [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) for the shell and permissions vocabulary.
- Docker Desktop running.
- The `backend-journey` folder with `docker-compose.yml`.
- PowerShell open.
- About 2–3 hours.

Verify Docker:

`RUN IN: PowerShell`

```powershell
docker info --format "{{.ServerVersion}}"
```

`EXPECTED:` a version number. If you see an error, start Docker Desktop and wait until it says **Engine running**.

Go to the project folder:

```powershell
cd C:\Users\<your-name>\projects\backend-journey
```

Start PostgreSQL:

```powershell
docker compose up -d
docker compose ps
```

`EXPECTED:` the `db` service is `running` and, after a few seconds, `healthy`.

If it says `starting`, wait 10 seconds and run `docker compose ps` again.

> **Already running?** `docker compose up -d` is safe to run again. It starts the existing service or leaves it running.

---

## Part A — Think in tables before you type SQL

### A.0 Shell audit / variants

This chapter uses `psql` (PostgreSQL interactive terminal) inside the Docker container. Commands are run from PowerShell on Windows, but the same `docker compose exec` pattern works in Git Bash, WSL2, CMD, and Linux/macOS.

| Shell | How to run the commands in this chapter |
|---|---|
| **PowerShell** | `docker compose exec db psql -U app -d app` |
| **Git Bash / WSL2 / Linux / macOS** | Same command works identically |
| **CMD** | `docker compose exec db psql -U app -d app` |

All SQL in this chapter runs inside the `psql` prompt (`taskapi=#`). Exit with `\q`.

### A.1 The relational model in one page

A relational database stores data in **tables**.

- A table has named **columns** with types.
- Each **row** is one entity.
- A **primary key** identifies each row.
- A **foreign key** points to a row in another table.
- **Constraints** reject invalid data.
- **Indexes** make some reads faster.

Rows in a table have no inherent order. If order matters, use `ORDER BY`.

### A.2 Three levels of design

| Level | Question | Artifact |
|---|---|---|
| **Conceptual** | What things exist, and how do they relate? | ERD with names and cardinalities |
| **Logical** | What tables, columns, keys, and constraints? | Normalized schema |
| **Physical** | What PostgreSQL types, indexes, and storage? | `CREATE TABLE` statements |

Do not start with `CREATE TABLE`. Start with nouns, verbs, and questions.

**Process:**

1. List nouns → candidate entities (`user`, `project`, `task`, `tag`, `comment`).
2. List verbs → relationships (`user owns project`, `project contains task`, `task has tags`).
3. Decide cardinality (1:1, 1:N, M:N).
4. Assign keys.
5. Add constraints.
6. Normalize.
7. Add indexes for real queries.
8. Test with sample data and real queries.

### A.3 The Task API ERD

```mermaid
erDiagram
    USERS ||--o{ PROJECTS : owns
    USERS ||--o{ TASKS : owns
    PROJECTS ||--o{ TASKS : contains
    TASKS ||--o{ COMMENTS : has
    USERS ||--o{ COMMENTS : writes
    TASKS }o--o{ TAGS : labeled_with
    USERS {
        uuid id PK
        text email UK
        text display_name
        timestamptz created_at
    }
    PROJECTS {
        uuid id PK
        uuid owner_id FK
        text name
        timestamptz created_at
    }
    TASKS {
        uuid id PK
        uuid project_id FK
        uuid owner_id FK
        text title
        task_status status
        task_priority priority
        timestamptz due_at
        timestamptz created_at
        timestamptz updated_at
        timestamptz deleted_at
    }
    TAGS {
        uuid id PK
        text name UK
    }
    TASK_TAGS {
        uuid task_id FK
        uuid tag_id FK
    }
    COMMENTS {
        uuid id PK
        uuid task_id FK
        uuid author_id FK
        text body
        timestamptz created_at
    }
```

Read the crow's feet:

- One user owns many projects.
- One user owns many tasks.
- One project contains many tasks.
- One task has many comments.
- One user writes many comments.
- Many tasks have many tags, through `task_tags`.

### A.4 Cardinality

| Notation | Meaning | Example |
|---|---|---|
| `1:1` | One row relates to exactly one row | `users` ↔ `user_profiles` |
| `1:N` | One row relates to many rows | `users` → `tasks` |
| `M:N` | Many rows relate to many rows | `tasks` ↔ `tags` via `task_tags` |

**Rule of thumb:** the foreign key lives on the **many** side. A user has many tasks, so `tasks.owner_id` points to `users.id`.

### A.5 Keys

| Key type | What it is | Example |
|---|---|---|
| **Primary key** | Unique, non-null identifier | `id UUID PRIMARY KEY` |
| **Foreign key** | Reference to another table's PK | `owner_id REFERENCES users(id)` |
| **Composite PK** | PK made of multiple columns | `(task_id, tag_id)` |
| **Natural key** | Real-world unique value | `email` |
| **Surrogate key** | Generated value with no business meaning | `UUID` |
| **Unique key** | Uniqueness constraint, not necessarily PK | `UNIQUE (email)` |

**Natural vs surrogate:**

- Natural keys are meaningful but can change (people change emails).
- Surrogate keys are stable and compact but require extra lookups.
- Common practice: surrogate PK (`UUID` or `BIGINT`) plus a unique constraint on the natural key.

**UUID vs BIGINT:**

| | UUID | BIGINT identity |
|---|---|---|
| Unique across systems | Yes | No (needs coordination) |
| Guessability | Low | High (enumerable) |
| Index size | Larger | Smaller |
| Sort locality | Random (unless UUIDv7) | Sequential |

We use UUIDs because public IDs should not be easy to enumerate.

### A.6 Normalization without the textbook fog

Normalization removes redundancy and update anomalies.

| Form | Rule | Fix |
|---|---|---|
| **1NF** | Atomic values, no repeating groups | Split `tags = "a,b,c"` into a tag table |
| **2NF** | 1NF + no partial dependency on part of a composite key | Move attributes that depend on only one key column |
| **3NF** | 2NF + no transitive dependency (non-key → non-key) | Move `city → country` into its own table |
| **BCNF** | Every determinant is a candidate key | Split so every column that determines another is a key |

**BCNF in plain English.** A determinant is a column (or set of columns) whose value determines another column. BCNF says every such determinant must be a candidate key. Most 3NF schemas in this course are already BCNF. BCNF matters when a non-key column determines part of a candidate key.

Example: suppose `(student_id, subject)` is a candidate key, but `teacher_id` determines `subject`. Then `teacher_id` is a determinant that is not a candidate key, so the table is in 3NF but not BCNF. Split it:

```text
teacher_subjects(teacher_id, subject)
student_teachers(student_id, teacher_id)
```

Do not chase BCNF for its own sake. Normalize until update anomalies disappear, then stop and measure.

**Unnormalized example:**

| order_id | customer_name | customer_email | products |
|---|---|---|---|
| 1 | Ada | ada@example.com | "pen, notebook" |

Problems:

- Customer data is duplicated for every order.
- A product list in one cell cannot be joined or indexed cleanly.
- Updating an email means updating many rows.

**Normalized:**

```text
customers(id, name, email)
orders(id, customer_id, created_at)
products(id, name, price_cents)
order_items(order_id, product_id, quantity, unit_price_cents)
```

> **Over-normalization** can turn every read into a seven-table join. Normalize for correctness first; denormalize only for a measured performance need.

### Checkpoint A

- [ ] I can explain table, row, column, PK, FK, and index.
- [ ] I can read the Task API ERD.
- [ ] I know where the foreign key goes in a 1:N relationship.
- [ ] I can explain why `task_tags` exists.
- [ ] I can explain 1NF, 2NF, 3NF, and BCNF in one sentence each.

### Active recall — Part A

Answer with the book closed.

**Basic (5)**
1. What is a primary key?
2. What is a foreign key?
3. What does 1NF require?
4. What is a many-to-many relationship?
5. What does `NULL` mean in SQL?

**Conceptual (5)**
6. Why does a many-to-many relationship need a junction table?
7. What is the difference between a natural key and a surrogate key?
8. Why is 3NF important, and when do you need BCNF?
9. When might you choose `BIGINT` over `UUID` for a primary key?
10. What is the difference between `INNER JOIN` and `LEFT JOIN`?

**Coding (3)**
11. Write the SQL to create a `users` table with `id` (UUID, PK), `email` (TEXT, UNIQUE, NOT NULL), and `created_at` (TIMESTAMPTZ, DEFAULT now()).
12. Write the SQL to create a `posts` table with a foreign key to `users`.
13. Write a query that joins `users` to `posts` and shows user email with post title.

**Real-world scenario (2)**
14. You're designing a schema for a blog. A user can have many posts. Where does the foreign key go?
15. A tag can be on many posts, and a post can have many tags. How do you model this?

**Explain it to a child (1)**
16. How would you explain a foreign key to a 10-year-old?

---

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

## Part H — Schema evolution

Schemas change. Treat every change as a migration.

### H.1 Add a column

`RUN IN: psql`

```sql
ALTER TABLE tasks
ADD COLUMN estimate_minutes INTEGER CHECK (estimate_minutes >= 0);
```

`EXPECTED:`

```text
ALTER TABLE
```

Check:

```sql
\d tasks
```

`EXPECTED:` a new `estimate_minutes` column and a check constraint.

### H.2 Add an index

```sql
CREATE INDEX tasks_due_at_idx
ON tasks (due_at)
WHERE deleted_at IS NULL;
```

This is a partial index: it indexes only active tasks. It is smaller and matches queries that filter `deleted_at IS NULL`.

### H.3 Expand → migrate → contract

For a live system, do not rename or drop a column in one step:

1. **Expand:** add the new column, nullable or with a safe default.
2. **Migrate:** backfill in batches and dual-write from the application.
3. **Switch reads:** change the application to read the new column.
4. **Contract:** remove the old column in a later release.

This avoids breaking running instances during a deploy.

### H.4 Migrations are code

In Part 5 you will use **Alembic** to version schema changes. Until then, keep every SQL change in a file:

```text
sql/
├── 001_schema.sql
├── 002_add_estimate_minutes.sql
└── 003_add_due_index.sql
```

Never make an undocumented change in production and hope you remember it.

### Checkpoint H

- [ ] I added `estimate_minutes` with a check constraint.
- [ ] I added a partial index.
- [ ] I can explain expand → migrate → contract.
- [ ] I know migrations are versioned files, not ad-hoc clicks.

### Active recall — Part H

Answer with the book closed.

**Basic (5)**
1. What does `ALTER TABLE ... ADD COLUMN` do?
2. What is a partial index?
3. What is the expand → migrate → contract pattern?
4. Why version migrations as files?
5. What does `CHECK (estimate_minutes >= 0)` do?

**Conceptual (5)**
6. Why add a nullable column first, then backfill, then add NOT NULL?
7. What is the risk of running `ALTER TABLE` on a large table in production?
8. When would you use a partial index?
9. How does `expand → migrate → contract` prevent downtime?
10. What is the difference between a migration and a schema dump?

**Coding (3)**
11. Write the SQL to add a nullable `priority` column to `tasks`.
12. Write the SQL to create a partial index on `tasks(status)` where `deleted_at IS NULL`.
13. Write the three-step expand → migrate → contract to make `priority` NOT NULL.

**Real-world scenario (2)**
14. You need to rename a column in production. What's the safe process?
15. A migration fails halfway through. What do you do?

**Explain it to a child (1)**
16. How would you explain a database migration to a 10-year-old?

---

## Part I — Design an e-commerce schema

The Task API taught you relationships, constraints, and queries. This part applies the same method to a domain with money, inventory, and audit pressure. You will design the schema that Project P2 uses. The full spec is [P2 — Secure E-commerce Backend](projects/P2-secure-ecommerce.md).

### I.1 Requirements

A small store needs:

- Customers with one or more addresses.
- Categories that group products; a product may belong to more than one category.
- Products with a unique SKU and a price in integer cents.
- Inventory per product, never negative.
- Orders with one or more line items.
- A line item stores the price at purchase time, not today's price.
- Payments recorded separately from orders.
- Product reviews with a rating, moderation state, and one review per customer/product in this starter design.
- An order total that matches its line items.
- A history that can answer: what did this customer buy, what did we sell, and what is low on stock?

Write these requirements down before typing SQL. A schema is a set of invariants, not a pile of tables.

### I.2 ERD

```text
customers 1---* addresses
customers 1---* orders 1---* order_items *---1 products
orders    1---* payments
products  *---* categories (product_categories)
customers 1---* reviews *---1 products
products  1---1 inventory
```

`order_items` is the join table with payload: quantity and the unit price captured at purchase time. Do not read the current product price when displaying an old order.

### I.3 Create the database

RUN IN: PowerShell

```powershell
psql -h localhost -p 5433 -U app -d postgres -c "CREATE DATABASE shop;"
psql -h localhost -p 5433 -U app -d shop
```

| Shell | Command |
|---|---|
| PowerShell | `psql -h localhost -p 5433 -U app -d shop` |
| CMD | `psql -h localhost -p 5433 -U app -d shop` |
| Git Bash | `psql -h localhost -p 5433 -U app -d shop` |

`EXPECTED:` the `shop=#` prompt.

> **Starting over?** If `shop` already exists, connect to `app` and run `DROP DATABASE shop;`, then create it again. You cannot drop the database you are currently connected to. `DROP DATABASE` permanently deletes it; use it only for your learning database. Steps I.4–I.8 are one-time setup; re-running them without a reset fails on the existing objects.

### I.4 Types and enums

RUN IN: psql

```sql
CREATE TYPE order_status AS ENUM ('pending', 'paid', 'shipped', 'cancelled', 'refunded');
CREATE TYPE payment_status AS ENUM ('authorized', 'captured', 'failed', 'refunded');
```

Enums are good for small, stable state machines. If the business adds states often, use a lookup table instead.

### I.5 Customers and addresses

RUN IN: psql

```sql
CREATE TABLE customers (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email       text NOT NULL UNIQUE,
  full_name   text NOT NULL CHECK (length(trim(full_name)) > 0),
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE addresses (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id  uuid NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
  line1        text NOT NULL,
  line2        text,
  city         text NOT NULL,
  postal_code  text NOT NULL,
  country      char(2) NOT NULL,
  is_default   boolean NOT NULL DEFAULT false,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX one_default_address_per_customer
ON addresses (customer_id)
WHERE is_default;
```

The partial unique index enforces “at most one default address per customer” without a trigger. Email uniqueness is case-sensitive here; production often uses `citext` or a normalized lower-case column.

### I.6 Products and inventory

RUN IN: psql

```sql
CREATE TABLE products (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sku          text NOT NULL UNIQUE,
  name         text NOT NULL CHECK (length(trim(name)) > 0),
  price_cents  integer NOT NULL CHECK (price_cents > 0),
  currency     char(3) NOT NULL DEFAULT 'USD',
  active       boolean NOT NULL DEFAULT true,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE categories (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  slug        text NOT NULL UNIQUE,
  name        text NOT NULL CHECK (length(trim(name)) > 0)
);

CREATE TABLE product_categories (
  product_id  uuid NOT NULL REFERENCES products(id),
  category_id uuid NOT NULL REFERENCES categories(id),
  PRIMARY KEY (product_id, category_id)
);

CREATE TABLE reviews (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id  uuid NOT NULL REFERENCES customers(id),
  product_id   uuid NOT NULL REFERENCES products(id),
  rating       smallint NOT NULL CHECK (rating BETWEEN 1 AND 5),
  body         text NOT NULL CHECK (length(trim(body)) > 0),
  status       text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'published', 'rejected')),
  created_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (customer_id, product_id)
);

CREATE TABLE inventory (
  product_id  uuid PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
  quantity    integer NOT NULL DEFAULT 0 CHECK (quantity >= 0),
  updated_at  timestamptz NOT NULL DEFAULT now()
);

```

A category is reusable across products, so the many-to-many join table has a composite primary key. The starter review rule allows one review per customer/product; the service should additionally verify a completed purchase before accepting a review. Only moderated `published` reviews belong in public catalog responses. Keep rejected/pending rows for moderation audit.

Money is stored in integer cents. Floating point is not a currency type. The `CHECK (quantity >= 0)` is the last line of defense; the application still needs a conditional update so two buyers cannot both take the last unit.

### I.7 Orders and line items

RUN IN: psql

```sql
CREATE TABLE orders (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id          uuid NOT NULL REFERENCES customers(id),
  shipping_address_id  uuid NOT NULL REFERENCES addresses(id),
  status               order_status NOT NULL DEFAULT 'pending',
  currency             char(3) NOT NULL DEFAULT 'USD',
  idempotency_key      text NOT NULL,
  request_hash         text NOT NULL,
  placed_at            timestamptz NOT NULL DEFAULT now(),
  UNIQUE (customer_id, idempotency_key)
);

CREATE TABLE order_items (
  order_id          uuid NOT NULL REFERENCES orders(id),
  product_id        uuid NOT NULL REFERENCES products(id),
  quantity          integer NOT NULL CHECK (quantity > 0),
  unit_price_cents  integer NOT NULL CHECK (unit_price_cents > 0),
  PRIMARY KEY (order_id, product_id)
);

CREATE TABLE payments (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id       uuid NOT NULL REFERENCES orders(id),
  provider       text NOT NULL,
  provider_ref   text NOT NULL,
  amount_cents   integer NOT NULL CHECK (amount_cents > 0),
  status         payment_status NOT NULL DEFAULT 'authorized',
  created_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (provider, provider_ref)
);
```

`order_items` uses a composite primary key because a product appears at most once per order. If the business allows the same product with different options, add an `options` column to the key or introduce a line-item id.

Both foreign keys deliberately have **no** `ON DELETE CASCADE`. Orders, line items, and payments are financial history; deleting an order would silently erase revenue and audit evidence. Correct orders instead of deleting them: use a `cancelled`/`refunded` status and keep the rows. The `order_items` and `payments` rows also block deleting a `products` or `customers` row that still has history.

The order total is **derived**, not stored: `sum(order_items.quantity * order_items.unit_price_cents)` for the order. The checkout transaction must write a `payments` row whose `amount_cents` equals that sum, and reconciliation should flag any order where the two disagree.

The `shipping_address_id` foreign key does not prove the address belongs to the order's customer. Enforce that in the checkout service, or add a unique constraint on `addresses (customer_id, id)` plus a composite foreign key `(customer_id, shipping_address_id)` to `addresses(customer_id, id)`.

### I.8 Indexes for the real queries

RUN IN: psql

```sql
CREATE INDEX orders_customer_placed_idx
ON orders (customer_id, placed_at DESC);

CREATE INDEX orders_status_placed_idx
ON orders (status, placed_at DESC);

CREATE INDEX order_items_product_idx
ON order_items (product_id);

CREATE INDEX payments_order_idx
ON payments (order_id);
```

Index for the queries you actually run:

- Customer order history: `(customer_id, placed_at DESC)`.
- Operations queue: `(status, placed_at DESC)`.
- Product sales report: `(product_id)` on `order_items`.
- Payment reconciliation: `(order_id)` on `payments`.

Do not index every column. Every index costs writes and disk.

### I.9 Place an order atomically

The critical invariant is: stock is decremented and the order is created, or neither happens.

RUN IN: psql

```sql
INSERT INTO customers (id, email, full_name)
VALUES ('00000000-0000-0000-0000-000000000001', 'ada@example.com', 'Ada Lovelace')
ON CONFLICT DO NOTHING;

INSERT INTO addresses (id, customer_id, line1, city, postal_code, country, is_default)
VALUES ('00000000-0000-0000-0000-000000000101',
        '00000000-0000-0000-0000-000000000001',
        '1 Analytical Engine Way', 'London', 'N1 1AA', 'GB', true)
ON CONFLICT DO NOTHING;

INSERT INTO products (id, sku, name, price_cents)
VALUES ('00000000-0000-0000-0000-000000000301', 'NOTEBOOK-001', 'Notebook', 1999)
ON CONFLICT DO NOTHING;

INSERT INTO inventory (product_id, quantity)
VALUES ('00000000-0000-0000-0000-000000000301', 10)
ON CONFLICT (product_id) DO NOTHING;

BEGIN;

-- Fixed IDs make this lab repeatable. In a real API, claim an idempotency
-- key plus request hash before doing work; a key reused with a different
-- request body must return 409.
DO $$
DECLARE
    reserved_product uuid;
    existing_request_hash text;
BEGIN
    -- The unique (customer_id, idempotency_key) constraint arbitrates races.
    SELECT request_hash INTO existing_request_hash
    FROM orders
    WHERE customer_id = '00000000-0000-0000-0000-000000000001'
      AND idempotency_key = 'checkout-ada-001';

    IF FOUND THEN
        IF existing_request_hash <> 'sha256:example-normalized-request-hash' THEN
            RAISE EXCEPTION 'idempotency key reused with a different request body';
        END IF;
        RAISE NOTICE 'matching idempotent replay; return the stored order';
    ELSE
        -- Claim the idempotency key BEFORE reserving inventory. A concurrent
        -- duplicate blocks on the unique constraint and fails here, before stock changes.
        INSERT INTO orders (id, customer_id, shipping_address_id, status, idempotency_key, request_hash)
        VALUES ('00000000-0000-0000-0000-000000000201',
                '00000000-0000-0000-0000-000000000001',
                '00000000-0000-0000-0000-000000000101', 'pending',
                'checkout-ada-001', 'sha256:example-normalized-request-hash');

        -- UPDATE locks the inventory row and succeeds only when stock exists.
        UPDATE inventory
        SET quantity = quantity - 2, updated_at = now()
        WHERE product_id = '00000000-0000-0000-0000-000000000301'
          AND quantity >= 2
        RETURNING product_id INTO reserved_product;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'insufficient inventory; checkout rolled back';
        END IF;

        INSERT INTO order_items (order_id, product_id, quantity, unit_price_cents)
        VALUES ('00000000-0000-0000-0000-000000000201', reserved_product, 2, 1999);

        INSERT INTO payments (id, order_id, provider, provider_ref, amount_cents, status)
        VALUES ('00000000-0000-0000-0000-000000000401',
                '00000000-0000-0000-0000-000000000201',
                'stub', 'stub-000000000201', 3998, 'authorized');
    END IF;
END $$;

COMMIT;
```

If the conditional inventory update finds no row, `RAISE EXCEPTION` aborts the transaction: neither order, item, nor payment commits. Two buyers competing for the last units serialize on the inventory row; only the request whose predicate still holds can proceed. An existing idempotency key with the same request hash is treated as a replay. The order row claims the key before inventory is touched. Two simultaneous submissions can both pass the initial lookup, but the unique constraint on `(customer_id, idempotency_key)` makes the second insert wait and then fail before its inventory update. The application must catch that conflict after rollback, fetch by `(customer_id, idempotency_key)`, compare the stored hash of the normalized request, and return the stored result; mismatched requests return `409`. The unique constraint on `(customer_id, idempotency_key)` is the concurrency gate; production must persist both the key and normalized-request hash before returning success. The order is pending and the payment is only authorized in this local transaction. Do not mark an order paid or a payment captured until a verified provider response/webhook confirms capture; process that event idempotently in a separate transaction and reconcile provider state. Keep real payment-provider calls outside this transaction; use an outbox or payment-intent workflow and reconciliation for external side effects.

**Executable PostgreSQL 19 regression harness:** the self-contained fixture in `sql/03-ecommerce-checkout.sql` and tests in `tests/test_ecommerce_checkout.py` cover same-key replay, concurrent same-key requests, body mismatch, insufficient stock rollback, last-unit contention, idempotent capture, and failed-payment stock release. Run with PostgreSQL 19 and `DATABASE_URL` set; `.github/workflows/checkout-integrity.yml` runs the same suite on every push and pull request. Provider webhook signature verification remains an application-layer responsibility and must happen before calling the payment transition functions.

### I.10 Report queries

RUN IN: psql

Revenue by day:

```sql
SELECT date_trunc('day', o.placed_at) AS day,
       sum(oi.quantity * oi.unit_price_cents) AS revenue_cents
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
WHERE o.status IN ('paid', 'shipped')
GROUP BY day
ORDER BY day;
```

Top products by units sold:

```sql
SELECT p.sku, p.name, sum(oi.quantity) AS units
FROM order_items oi
JOIN products p ON p.id = oi.product_id
JOIN orders o ON o.id = oi.order_id
WHERE o.status IN ('paid', 'shipped')
GROUP BY p.id, p.sku, p.name
ORDER BY units DESC
LIMIT 10;
```

Low stock:

```sql
SELECT p.sku, p.name, i.quantity
FROM inventory i
JOIN products p ON p.id = i.product_id
WHERE i.quantity < 10
ORDER BY i.quantity, p.sku;
```

### I.11 Write the schema document

Create `docs/ecommerce-schema.md` with:

- The ERD and the meaning of each relationship.
- The invariants: non-negative stock, one default address, unique SKU, captured unit price.
- The index rationale for each index.
- The transaction boundary for placing an order.
- The reporting queries and their expected filters.

`EXPECTED:` a document a new engineer can read before changing the schema. If an invariant is not written down, it will be broken.

### I.12 Business rules the schema must survive

The `shop` schema is a starting point. Production commerce adds rules that a demo usually skips. Write each rule down before you change the DDL; if it is not enforced by a constraint, it must be enforced by a transaction and tested.

- **Reservation is not deduction.** `inventory.quantity` is physical stock on hand; `quantity_reserved` is stock promised to open checkouts; **available-to-promise** (ATP) is `quantity - quantity_reserved`; committed stock is allocated to orders, and deducted stock has been removed from on-hand because the sale is final. The point at which stock is deducted — authorization, capture, order confirmation, or fulfillment — is a **business decision**; document which one this system uses and why. Implement reservations with a counter (`quantity_reserved`) or a `reservations` table with an expiry; either way, create the reservation with an atomic conditional operation that cannot oversell, then convert it to a deduction or release it when the cart expires, payment fails, or the order is cancelled. Make reserve, confirm, deduct, and release **idempotent**: a retried webhook or job must not reserve or deduct twice. Payment state lives with an external provider while inventory lives in PostgreSQL, so the two cannot be assumed to commit atomically; use an outbox, reconciliation job, or compensating action, and test the crash between the two writes. Never let a reservation silently reduce `quantity`, or abandoned carts will look like sales.
- **Cancellation and refunds preserve history.** Cancel by changing `orders.status`; refund by inserting a `refunds` row tied to the captured payment. Do not delete or edit the original order, item, or payment rows. A refund must not exceed the captured amount, and a partial refund is a new row, not an overwrite.
- **Partial payments and multiple attempts are normal.** One order can have several `payments` rows: failed attempts, a deposit now, the balance later. Derive paid state from the sum of captured amounts, and keep `UNIQUE (provider, provider_ref)` so a repeated webhook cannot double-count a charge.
- **Snapshot price and name at purchase time.** `order_items.unit_price_cents` already freezes price. Also store `product_name` (and currency) on the line so an old receipt does not change when the catalog is renamed. The order must never depend on `products.price_cents` at read time.
- **Addresses can change after checkout.** `orders.shipping_address_id` points at a mutable address row. Either make addresses append-only (edit creates a new row) or snapshot the shipping fields onto the order. A history report must show where the parcel actually went.
- **Soft delete and retain financial records.** Add `deleted_at` to `customers` and `products`; hide them from normal reads but keep their rows. Anonymize PII when retention expires, but keep the order and payment rows needed for accounting and tax. Do not put `ON DELETE CASCADE` on financial or audit relationships: a customer deletion must not erase revenue.

### I.13 Practice

Extend the schema and prove each choice:

1. **Carts.** Add `carts` (one per customer) and `cart_items` (one row per product per cart, positive quantity with a cap). Decide whether a cart line stores a price snapshot and justify the answer against checkout behavior.
2. **Audit.** Add `audit_events (id, actor_id, action, entity, entity_id, before jsonb, after jsonb, created_at)` and index the lookups you would actually run. Write one `INSERT` for a price change.
3. **Refunds.** Add a `refunds` table tied to a captured payment. Write the two statements that record a full refund without deleting or editing the original payment row.
4. **Active products.** Add a partial index that serves `WHERE active` catalog listings, and explain why a full index is worse.
5. **Reconciliation.** Write a query that returns orders whose captured payment total differs from `sum(quantity * unit_price_cents)`.
6. **Reservations.** Add `quantity_reserved` to `inventory` and a conditional `UPDATE` that reserves stock. Write the release statement for an expired reservation or failed payment, and the statement that converts a reservation into a deduction under your chosen policy. Explain why the same row lock must cover reservation, deduction, and release, and how you make a replayed reserve or release idempotent.
7. **Order snapshots.** Add `product_name` to `order_items`, backfill it from `products`, and write the checkout `INSERT` that copies it. Then rename a product and prove the old order total and name do not change.
8. **Partial payments.** Record a 50% deposit and a later balance for one order. Write the query that decides the order is fully paid, and explain why the check is not `SELECT status FROM payments LIMIT 1`.
9. **Address change.** Change a customer's default address after an order. Show that the order still reports the address used at checkout, using either an append-only address table or snapshot columns on `orders`.
10. **Retention.** Add `deleted_at` to `customers`. Write the soft-delete statement, the anonymization statement that clears `email` and `full_name` after the retention period, and a query proving the order and payment rows still exist.
11. **Cascade audit.** List every `ON DELETE CASCADE` in the schema and classify it as safe (owned child data) or unsafe (financial/audit history). Replace the unsafe ones with `RESTRICT` or a soft-delete policy.

Acceptance: each change has a written invariant, the DDL enforces what it can, and the queries run on PostgreSQL 19.

### Checkpoint I

You can explain why `order_items` stores `unit_price_cents`, why inventory needs a conditional update, why money is not a float, which index serves customer order history, why reservation differs from deduction and why the deduction point is a policy decision, and why financial history must survive a customer deletion.

## Active recall — Part I

Answer with the book closed.

**Basic (5)**
1. Why store money in integer cents?
2. What does the composite primary key on `order_items` prevent?
3. Which table holds current stock?
4. What does the partial unique index on `addresses` enforce?
5. Why is `payments` separate from `orders`?

**Conceptual (5)**
6. Why capture `unit_price_cents` at purchase time?
7. Why is `CHECK (quantity >= 0)` not enough by itself?
8. When would you use a lookup table instead of an enum for order status?
9. Why index `(customer_id, placed_at DESC)` instead of `customer_id` alone?
10. What transaction boundary protects order creation and stock decrement?

**Coding (3)**
11. Write the conditional `UPDATE` that decrements stock safely.
12. Write a query for revenue by day for paid and shipped orders.
13. Write a query for the top 10 products by units sold.

**Real-world scenario (2)**
14. Two customers buy the last unit at the same time. Walk through what your transaction does.
15. A refund is issued. Which rows change, and which rows must not be deleted?

**Explain it to a child (1)**
16. How would you explain why an old receipt must keep its old price?

<details>
<summary>Show answers</summary>

1. Integer cents avoid floating-point rounding errors and make totals exact.
2. The same product appearing twice in one order, which would make quantity ambiguous.
3. `inventory`.
4. At most one default address per customer.
5. An order can have multiple payment attempts, and payment state changes independently of order state.
6. The product price can change later; the order must preserve what the customer agreed to pay.
7. Two concurrent transactions can both pass a check and then write; the conditional update and row lock make the check atomic.
8. When states change frequently, need metadata, or are managed by business users rather than code.
9. The composite index supports both the customer filter and the newest-first order without a sort.
10. A single transaction that inserts the order and items and conditionally decrements inventory, with rollback on a zero-row update.
11. `UPDATE inventory SET quantity = quantity - :qty WHERE product_id = :id AND quantity >= :qty;`
12. `SELECT date_trunc('day', o.placed_at) AS day, sum(oi.quantity * oi.unit_price_cents) AS revenue_cents FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE o.status IN ('paid','shipped') GROUP BY day ORDER BY day;`
13. `SELECT p.sku, p.name, sum(oi.quantity) AS units FROM order_items oi JOIN products p ON p.id = oi.product_id JOIN orders o ON o.id = oi.order_id WHERE o.status IN ('paid','shipped') GROUP BY p.id, p.sku, p.name ORDER BY units DESC LIMIT 10;`
14. Both transactions try the conditional update. The first locks the row and decrements; the second waits, then rechecks `quantity >= :qty` and updates zero rows, so the application rolls back its order.
15. Insert a refund payment or update the payment status; update the order status to `refunded` when appropriate. Do not delete the order, items, or captured payment history.

</details>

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

Deck export: [`book/revision/00-03-foundations.tsv`](revision/00-03-foundations.tsv), cards `03-001` to `03-012`.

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

Next chapter: [04 PostgreSQL Engineering](04-postgresql-engineering/README.md). You will go deeper into data types, advanced SQL, indexes, `EXPLAIN`, transactions, isolation levels, locks, operations, and security.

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
