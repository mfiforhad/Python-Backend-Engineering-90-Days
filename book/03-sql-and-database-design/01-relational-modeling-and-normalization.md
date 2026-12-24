# 03.1 — Relational Modeling and Normalization

> **You are here:** Stage 1 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → **03 SQL & Database Design** → 04 PostgreSQL Engineering
>
> **Roadmap reference:** [Part 3 — SQL and Relational Database Design](../../archive/Python-Backend-Engineering-90-Days.md#part-3-sql-and-relational-database-design)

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

- Completed [00 Setup](../00-setup.md), including PostgreSQL with Docker Compose.
- Completed [02 Git & First Deployment](../02-git-and-first-deployment.md).
- Completed [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) for the shell and permissions vocabulary.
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
