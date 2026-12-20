# 05.1 — Python Project Setup and Database Connection

> **You are here:** Stage 2 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → **05 Python, SQLAlchemy & Alembic** → 06 FastAPI Fundamentals
>
> **Roadmap reference:** [Part 5 — Python, SQLAlchemy and Alembic](../../archive/Python-Backend-Engineering-90-Days.md#part-5-python-sqlalchemy-and-alembic)
>
> **Tier:** 🟢 Core · **Time:** 3–5 hours · **Prerequisite chapters:** `00`, `03`

## What you will build

A small Python project called `sqlalchemy-lab` that talks to the same PostgreSQL server you used in Chapter 03, but uses a fresh `app` database so the Chapter 03 `taskapi` lab stays intact. It talks to PostgreSQL through **SQLAlchemy** (Python's most-used ORM) and **Alembic** (its migration tool):

```text
sqlalchemy-lab/
├── .env                  # DATABASE_URL (local secret)
├── .env.example          # template you can commit
├── pyproject.toml
├── alembic.ini
├── migrations/           # versioned schema changes
│   ├── env.py
│   └── versions/
├── app/
│   ├── core/config.py    # settings from .env
│   ├── db/base.py        # DeclarativeBase
│   ├── db/session.py     # engine + session factory
│   ├── models/           # User, Task, Comment
│   ├── repositories/     # query layer
│   ├── schemas/          # Pydantic preview (used in Ch 06)
│   ├── seed.py           # deterministic demo data
│   └── main.py           # runnable demo
└── tests/
    ├── conftest.py       # per-test transaction rollback
    └── test_models.py
```

By the end you will:

- Define models with **SQLAlchemy 2.0 `Mapped` / `mapped_column`** syntax.
- Configure an engine with **production-ready connection pool** settings.
- Write **2.0-style queries** with `select()` and fix **N+1** problems using eager loading.
- Generate, review, and roll back **Alembic migrations**, and merge multiple heads safely.
- Understand the **expand → migrate → contract** pattern for zero-downtime schema changes.

## Why it matters

You can already write SQL by hand. So why add an ORM?

Think of an ORM as a **real-estate agent** for your database. You do not stop understanding houses (tables); the agent just handles the paperwork (INSERT/SELECT/UPDATE boilerplate), remembers the legal relationships (foreign keys as Python objects), and warns you when a deal is unsafe. A bad agent is worse than no agent — but a good one saves hours every day and prevents entire classes of bugs (SQL injection, forgotten `WHERE` clauses, mismatched types).

Alembic is the **renovation log** for that house. Every structural change — add a room (column), knock down a wall (drop a column), rewire (change a type) — is recorded as a numbered, replayable step. You can rewind to any prior state and rebuild a fresh copy of the house exactly. Without it, two developers' databases drift apart and "works on my machine" is born.

> **The database is the source of truth; the ORM is a convenience.** Keep model and schema in sync, and review every migration as code — never blindly trust `--autogenerate`.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **ORM** | Object-Relational Mapper: Python objects ↔ database rows | SQLAlchemy |
| **Engine** | The object that owns connections to the database | `create_engine(...)` |
| **Connection pool** | A cache of reusable connections | `pool_size=10` |
| **Session** | A unit-of-work / transaction scope | `SessionLocal()` |
| **Declarative base** | Parent class that registers models as tables | `class Base(DeclarativeBase)` |
| **Model / entity** | A Python class mapped to a table | `class Task(Base)` |
| **Mapped** | Type annotation that declares a column | `id: Mapped[uuid.UUID]` |
| **mapped_column** | Configures the column behind a `Mapped` field | `mapped_column(String(200))` |
| **Relationship** | Python link between two models | `Task.owner` / `User.tasks` |
| **Back-populates** | Syncs both sides of a relationship | `back_populates="tasks"` |
| **Foreign key** | DB-level link to another table's PK | `ForeignKey("users.id")` |
| **Flush** | Send pending changes to DB inside a transaction | `session.flush()` |
| **Commit** | Permanently save the transaction | `session.commit()` |
| **Rollback** | Discard the transaction | `session.rollback()` |
| **`expire_on_commit`** | Whether objects are refreshed after commit | `False` in web apps |
| **Eager loading** | Load related rows up front | `selectinload(...)` |
| **Lazy loading** | Load related rows on first access | the default, N+1 risk |
| **N+1 problem** | 1 query for parents + N for children | 5 tasks → 6 queries |
| **`select()`** | 2.0-style query builder | `select(Task)` |
| **`scalars()`** | Return ORM objects, not rows | `session.scalars(stmt)` |
| **Keyset / cursor pagination** | Page by `(created_at, id)` not `OFFSET` | stable paging |
| **Alembic** | Migration tool for SQLAlchemy | `alembic upgrade head` |
| **Revision** | One versioned migration script | `0b293180dcaf` |
| **`--autogenerate`** | Draft a migration from model diffs | **must review** |
| **Upgrade / downgrade** | Apply / revert a revision | `upgrade head` |
| **Expand–contract** | 3-step safe schema change | add → backfill → enforce |
| **Partial index** | Index only rows matching a condition | `WHERE deleted_at IS NULL` |
| **Optimistic locking** | Detect conflicting concurrent writes | `version_id_col` |
| **CHECK constraint** | DB rule every row must satisfy | `status IN (...)` |

## Analogies

- **Engine vs session** — the engine is the water main; a session is one glass you fill, use, and put down. Do not pass the glass between threads.
- **Alembic** — a version-control system for the database schema. Each revision is a commit, and `upgrade head` is a checkout of the latest state.
- **Expand–contract** — widening a bridge one lane at a time instead of closing it. Add the new lane, move traffic, then remove the old one.
- **N+1 queries** — fetching one box at a time from a warehouse instead of sending one truck with a list.

## Before you start

You need:

- Completed [00 Setup](../00-setup.md) (Python 3.12+, `uv`, Docker) and [03 SQL & Database Design](../03-sql-and-database-design/README.md).
- Docker Desktop running with the PostgreSQL container from Chapter 00.
- A terminal. Commands are labeled for **PowerShell**, **CMD**, **Git Bash**, **WSL2**, or **Any shell**. Pick one and stay consistent — do not mix CMD syntax into PowerShell.
- About 3–5 hours.

### Start PostgreSQL

`RUN IN: Any shell` from your `backend-journey` folder (where `docker-compose.yml` lives):

```bash
docker compose up -d
docker compose ps
```

`EXPECTED:` the `db` service is `running` and `healthy`.

### Confirm the database is reachable

`RUN IN: Any shell`:

```bash
docker compose exec db psql -U app -d app -c "SELECT version();"
```

`EXPECTED:` a `PostgreSQL 19.x` version string. You will connect to this database on host port **5433**.

> **Where do chapters live?** We create a new folder `sqlalchemy-lab` next to `backend-journey`. The database is shared; the code is separate.

---

## Part A — Set up the project and connect

### A.0 Shell audit

The same logical command looks different across shells. This chapter uses:

| Task | PowerShell | CMD | Git Bash / WSL2 |
|---|---|---|---|
| Activate venv | `.venv\Scripts\Activate.ps1` | `.venv\Scripts\activate.bat` | `source .venv/bin/activate` |
| Run a module | `uv run python -m app.main` | same | same |
| Set env var (temp) | `$env:FOO="bar"` | `set FOO=bar` | `export FOO=bar` |
| Line continuation | `` ` `` (backtick) | `^` | `\` |

Most commands here are **Any shell** because `uv` and `docker` behave identically. Where shell matters, the label says so.

### A.1 Create the project

`RUN IN: Any shell` from the parent folder:

```bash
uv init sqlalchemy-lab --bare
cd sqlalchemy-lab
```

`--bare` creates a minimal `pyproject.toml` with **no** `src/` package layout and no build backend. That keeps the folder flat and easy to import from (`app/` sits at the project root). We add our own config next.

`EXPECTED:` a new `sqlalchemy-lab/` folder containing `pyproject.toml` and `.python-version`.

### A.2 Add dependencies

`RUN IN: Any shell` from inside `sqlalchemy-lab`:

```bash
uv add sqlalchemy alembic "psycopg[binary]" "pydantic[email]" pydantic-settings python-dotenv
uv add --dev pytest ruff mypy
```

`EXPECTED:` `uv` resolves packages and writes `uv.lock`. Example tail:

```text
Resolved 29 packages in 1.03s
Installed 29 packages in 210ms
```

Verify the key imports:

```bash
uv run python -c "import sqlalchemy, alembic, psycopg, pydantic; print('imports ok', sqlalchemy.__version__)"
```

`EXPECTED:`

```text
imports ok 2.x.x
```

### A.3 Configure the project file

Replace `pyproject.toml` with this. It keeps dependencies, adds the dev group, and configures Ruff, mypy, and pytest:

```toml
[project]
name = "sqlalchemy-lab"
version = "0.1.0"
description = "Chapter 05 lab: SQLAlchemy 2.0 and Alembic"
requires-python = ">=3.12"
dependencies = [
    "alembic>=1.13",
    "psycopg[binary]>=3.1",
    "pydantic-settings>=2.0",
    "pydantic[email]>=2.0",
    "python-dotenv>=1.0",
    "sqlalchemy>=2.0",
]

[dependency-groups]
dev = ["mypy>=1.10", "pytest>=8.0", "ruff>=0.5"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.mypy]
python_version = "3.12"
plugins = ["pydantic.mypy"]
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`RUN IN: Any shell`:

```bash
uv sync
```

`EXPECTED:` `Resolved ... packages` and a `.venv/` folder appears.

### A.4 Environment variables

Create `.env.example` (safe to commit) and `.env` (secret, never commit):

`.env.example`:

```dotenv
# SQLAlchemy driver URL. Note the +psycopg suffix selects the psycopg 3 driver.
DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/app
```

`.env` (same content for local dev):

```dotenv
DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/app
```

Add a `.gitignore` so secrets and caches never get committed:

```gitignore
.venv/
__pycache__/
*.pyc
.env
.pytest_cache/
.mypy_cache/
.ruff_cache/
```

Now: `.env` holds the connection string; `.env.example` documents it. This is the standard pattern — commit the example, ignore the real one.

### A.5 Settings, engine, and session

Create the package folders:

`RUN IN: PowerShell`

```powershell
New-Item -ItemType Directory -Force app, app/core, app/db, app/models, app/repositories, app/schemas, tests | Out-Null
New-Item -ItemType File -Force app/__init__.py, app/core/__init__.py, app/db/__init__.py, app/models/__init__.py, app/repositories/__init__.py, app/schemas/__init__.py, tests/__init__.py | Out-Null
```

`RUN IN: Git Bash / WSL2` (equivalent):

```bash
mkdir -p app/{core,db,models,repositories,schemas} tests
touch app/__init__.py app/core/__init__.py app/db/__init__.py app/models/__init__.py app/repositories/__init__.py app/schemas/__init__.py tests/__init__.py
```

`app/core/config.py`:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://app:app@localhost:5433/app"


settings = Settings()
```

`app/db/base.py`:

```python
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

`app/db/session.py`:

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    pool_size=10,        # keep this many connections open
    max_overflow=20,     # allow this many extra under load
    pool_pre_ping=True,  # test a connection before using it
    pool_recycle=1800,   # recycle connections older than 30 min
    echo=False,          # True prints SQL — great while learning
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

Verify the wiring:

```bash
uv run python -c "from app.core.config import settings; from app.db.session import engine, SessionLocal; print('config ok', engine.pool.size())"
```

`EXPECTED:`

```text
config ok 10
```

### Checkpoint A

- [ ] `uv run python -c "import sqlalchemy; print(sqlalchemy.__version__)"` prints `2.x`.
- [ ] `app/core/config.py`, `app/db/base.py`, `app/db/session.py` exist.
- [ ] The "config ok 10" command succeeds.
- [ ] `.env` exists and is ignored by git.

### Active recall — Part A

**Basic (5)**
1. What does an ORM map Python objects to?
2. What is an engine responsible for?
3. What is a session?
4. What is a connection pool?
5. What is `DeclarativeBase` for?

**Conceptual (5)**
6. Why keep `.env` out of git but commit `.env.example`?
7. Why does the URL start with `postgresql+psycopg://` instead of `postgresql://`?
8. What problem does `pool_pre_ping=True` solve?
9. Why set `pool_recycle`?
10. What does `expire_on_commit=False` change?

**Coding (3)**
11. Write a `create_engine` call with a pool of 5 and overflow of 10.
12. Write a `sessionmaker` bound to an engine with `autoflush=False`.
13. Load `DATABASE_URL` from `.env` into a settings object.

**Real-world scenario (2)**
14. Your API is slow under load and the DB shows "too many clients." Which pool setting do you adjust first, and why?
15. A connection sits idle over a network firewall for 40 minutes, then the first query fails with "server closed the connection unexpectedly." Which setting prevents this?

**Explain it to a child (1)**
16. How would you explain a connection pool to a 10-year-old?

### Production considerations — Part A

- Size the pool to the **database's** connection limit, not just the app's. Total connections = `(pool_size + max_overflow) × number_of_app_instances`. With `10 + 20 = 30` per instance and 4 instances, that is 120 connections — make sure PostgreSQL's `max_connections` covers it.
- Use a pooler (PgBouncer) in front of PostgreSQL when you run many small instances.
- `pool_recycle` must be shorter than any idle timeout in the path (firewall, load balancer, database).
- Never hardcode credentials in code; read them from the environment.

### Security notes — Part A

- `.env` contains credentials. Add it to `.gitignore` **before** the first commit.
- Use a **least-privilege** database role for the app (no `SUPERUSER`, no rights to other schemas).
- In production, prefer TLS: `postgresql+psycopg://user:pass@host:5432/db?sslmode=require`.
- Rotate passwords; do not reuse the dev `app/app` credentials anywhere real.

---
