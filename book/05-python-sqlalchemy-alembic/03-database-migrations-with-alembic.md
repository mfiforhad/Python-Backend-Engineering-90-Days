# 05.3 — Database Migrations with Alembic

Create, review, apply, and recover database migrations, including the multiple-head scenario.

## Part C — Migrations with Alembic

### C.1 Initialize Alembic

`RUN IN: Any shell` from inside `sqlalchemy-lab`:

```bash
uv run alembic init -t async migrations
```

`EXPECTED:`

```text
Creating directory .../migrations ...  done
Creating directory .../migrations/versions ...  done
Generating .../migrations/env.py ...  done
Generating .../alembic.ini ...  done
```

> The `-t async` template is chosen so the project is ready for the async upgrade in Chapter 09. In this chapter we run it in **sync** mode by editing `env.py` below.

### C.2 Point Alembic at your models

Open `migrations/env.py` and replace its import/metadata block with this. Alembic needs (a) the database URL from `.env`, and (b) `Base.metadata` with all models imported:

```python
import os
import sys
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

load_dotenv()

config = context.config
database_url = os.getenv("DATABASE_URL")
if database_url:
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from app.db.base import Base  # noqa: E402

import app.models  # noqa: E402,F401  (registers all models on Base.metadata)

target_metadata = Base.metadata
```

Keep the rest of `env.py` (the `run_migrations_offline/online` functions) as generated. Because the template is async, also simplify the online runner to the **sync** version:

```python
def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()
```

Also edit `alembic.ini` and blank the hardcoded URL (it is overridden from `.env`):

```ini
sqlalchemy.url =
```

Verify Alembic can see the database:

```bash
uv run alembic current
```

`EXPECTED:` no revision printed yet (the database has no `alembic_version` table):

```text
(no output, or an empty line)
```

### C.3 Generate the first migration

`RUN IN: Any shell`:

```bash
uv run alembic revision --autogenerate -m "create users tasks comments tables"
```

`EXPECTED:` Alembic inspects the models and reports what it will create:

```text
INFO  [alembic.autogenerate.compare.tables] Detected added table 'users'
INFO  [alembic.autogenerate.compare.constraints] Detected added index 'ix_users_email' on '('email',)'
INFO  [alembic.autogenerate.compare.tables] Detected added table 'tasks'
...
INFO  [alembic.autogenerate.compare.tables] Detected added table 'comments'
Generating .../migrations/versions/0b293180dcaf_create_users_tasks_comments_tables.py ...  done
```

Your revision id (the `0b293180dcaf` prefix) is generated from a hash of the migration contents and time; the ids in the rest of this chapter come from the reference run. Compare file names and `down_revision` links by role, not by exact id.

### C.4 Review the migration — never skip this

`--autogenerate` is a **draft**, not gospel. Open the new file in `migrations/versions/` and read it. A correct one looks like:

```python
def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    # ... tasks and comments tables, plus their indexes ...
```

Checklist before applying:

- [ ] Column types match your intent (`UUID`, `String(255)`, `Text`, `Boolean`, `DateTime(timezone=True)`).
- [ ] Nullability is right (`nullable=False` where required).
- [ ] Defaults are present (`server_default=sa.text('now()')`).
- [ ] Indexes and unique constraints are there.
- [ ] Foreign keys include `ondelete="CASCADE"`.
- [ ] `downgrade()` reverses each step (drop indexes then tables, child tables first).

> **Known autogenerate limits:** it does not always detect renamed columns (it sees drop + add), changes to `Enum`s, or some `CHECK` constraints. Always read the diff.

### C.5 Apply it

```bash
uv run alembic upgrade head
```

`EXPECTED:`

```text
INFO  [alembic.runtime.migration] Running upgrade  -> 0b293180dcaf, create users tasks comments tables
```

Verify in `psql`:

```bash
docker compose exec db psql -U app -d app -c "\dt"
```

`EXPECTED:` the three tables plus `alembic_version`:

```text
             List of relations
 Schema |      Name       | Type  | Owner
--------+-----------------+-------+-------
 public | alembic_version | table | app
 public | comments        | table | app
 public | tasks           | table | app
 public | users           | table | app
```

### C.6 Roll back and re-apply

`DOWNGRADE` proves your `downgrade()` is correct — a migration you cannot reverse is a migration you cannot safely ship.

```bash
uv run alembic downgrade -1
docker compose exec db psql -U app -d app -c "\dt"
uv run alembic upgrade head
```

`EXPECTED:` after downgrade, only `alembic_version` remains; after upgrade, all three tables return.

Useful commands:

```bash
uv run alembic current     # which revision is applied
uv run alembic history     # the revision chain
uv run alembic heads       # latest revision(s)
```

`EXPECTED` (history):

```text
<base> -> 0b293180dcaf (head), create users tasks comments tables
```

### C.7 Two developers, two heads (scenario)

A migration branch happens when two branches both create a migration from the same parent. Alembic now has two heads, and `alembic upgrade head` fails because “head” is ambiguous.

The `sqlalchemy-lab` chain is linear, so you will not see two heads by running the lab as written. This section is a **scenario you must recognize**, not a lab step. To practise, use a throwaway copy of the repo: create a revision on a branch, then create a second revision from the same parent (or copy the migration file and point its `down_revision` at the shared parent with a new `revision` id).

Diagnose from the project root (`sqlalchemy-lab`):

RUN IN: Any shell (from `sqlalchemy-lab`)

```bash
uv run alembic heads
uv run alembic history --verbose
```

`EXPECTED` (the shape, not these exact ids): two lines that each end in `(head)`. Compare them with `alembic history` and find their common ancestor.

Merge the branches with a merge revision:

RUN IN: Any shell (from `sqlalchemy-lab`)

```bash
uv run alembic merge -m "merge parallel task migrations" <rev_a> <rev_b>
```

`EXPECTED:` a new revision whose `down_revision` is a tuple of both parents. Review the generated file; a merge revision normally has empty `upgrade()` and `downgrade()` because it only joins the graph.

Rules:

- Merge migrations in a dedicated commit before deploying either branch.
- Run `alembic upgrade head` and `alembic downgrade -1` on a scratch database after the merge.
- Never delete one branch's migration to make the error disappear; you will lose schema changes.
- If both branches changed the same column, resolve the data conflict by hand and document it.
- In CI, run `alembic heads` and fail if it prints more than one head.

### Checkpoint C

- [ ] `alembic upgrade head` created the tables.
- [ ] `psql \dt` shows `users`, `tasks`, `comments`, `alembic_version`.
- [ ] `alembic downgrade -1` then `upgrade head` works cleanly.
- [ ] You inspected the migration file before applying it.
- [ ] You can explain why the `downgrade()` order is the reverse of `upgrade()`.
- [ ] You can explain how to diagnose two heads and merge them with `alembic merge`.

### Active recall — Part C

**Basic (5)**
1. What is a migration?
2. What does `alembic upgrade head` do?
3. What does `alembic downgrade -1` do?
4. What does `--autogenerate` compare?
5. What table tracks applied migrations?

**Conceptual (5)**
6. Why is `--autogenerate` a draft rather than the final word?
7. Why must `downgrade()` reverse the exact steps of `upgrade()`?
8. Why is a migration that cannot be reversed risky?
9. Why does Alembic need `Base.metadata` (with models imported) rather than the live DB alone?
10. What happens if you edit a migration that has already been applied in production?

**Coding (3)**
11. Write an Alembic operation that adds a `priority INTEGER` column with default `0`.
12. Write an Alembic operation that creates an index on `tasks(title)`.
13. Write the `downgrade()` for "add a column."

**Real-world scenario (2)**
14. Two teammates both run `alembic revision --autogenerate` on the same day and get two "heads." What is the problem and how do you resolve it?
15. A teammate hand-edits an already-merged migration to add a column. Why is that a production incident waiting to happen?

**Explain it to a child (1)**
16. How would you explain a database migration to a 10-year-old?

### Production considerations — Part C

- **Review every migration** before merge, exactly like code. Autogenerate misses renames and some constraints.
- Test both `upgrade` and `downgrade` in CI against a real database.
- Migrations run inside the deploy pipeline, not by hand on production.
- One migration = one logical change. Small, reviewable steps.
- Never edit a migration that has already shipped to production; add a new one.

### Security notes — Part C

- Never put production credentials in `alembic.ini`. Keep them in the environment.
- The migration role needs DDL rights (`CREATE`, `ALTER`); the runtime app role should not.
- Review generated SQL for accidentally dropped columns or data-destroying operations before applying.

---
