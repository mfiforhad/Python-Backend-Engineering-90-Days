# 05 — Python, SQLAlchemy, and Alembic

> **You are here:** Stage 2 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → **05 Python, SQLAlchemy & Alembic** → 06 FastAPI Fundamentals
>
> **Roadmap reference:** [Part 5 — Python, SQLAlchemy and Alembic](../archive/Python-Backend-Engineering-90-Days.md#part-5-python-sqlalchemy-and-alembic)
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

- Completed [00 Setup](00-setup.md) (Python 3.12+, `uv`, Docker) and [03 SQL & Database Design](03-sql-and-database-design.md).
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

## Part B — Model the data

### B.1 The mental model

A model class **is** a table. Each `Mapped[...]` attribute **is** a column. Relationships are Python conveniences layered on foreign keys. SQLAlchemy 2.0 uses type annotations so your editor and `mypy` can catch mistakes.

### B.2 The `User` model

`app/models/user.py`:

```python
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.task import Task


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    tasks: Mapped[list["Task"]] = relationship(back_populates="owner", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"
```

Why these choices:

- **`UUID(as_uuid=True)`** — non-guessable public IDs, generated in Python (`default=uuid.uuid4`).
- **`server_default=func.now()`** — the *database* stamps the timestamp, so clocks across app servers cannot disagree.
- **`unique=True, index=True`** on email — enforces one account per email and makes lookups fast.
- **`TYPE_CHECKING`** import of `Task` — lets type checkers see `Task` without a circular import at runtime.

### B.3 The `Task` model

`app/models/task.py`:

```python
import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.user import User


class TaskStatus(str, PyEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        Index("ix_tasks_owner_status", "owner_id", "status"),
        Index("ix_tasks_deleted_at", "deleted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(
            TaskStatus,
            native_enum=False,
            create_constraint=True,
            name="ck_tasks_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=TaskStatus.TODO,
        index=True,
        nullable=False,
    )
    # Canonical values shared with Chapter 03's task_status enum and Chapter 06's TaskStatus:
    # todo, in_progress, done, cancelled. Never introduce archived in one layer only.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)

    owner: Mapped["User"] = relationship(back_populates="tasks")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title={self.title!r}, status={self.status})>"
```

Why these choices:

- **`ondelete="CASCADE"`** — at the database level, deleting a user removes their tasks. This is a schema guarantee, not just ORM behavior.
- **Composite index `(owner_id, status)`** — matches the real query "this user's tasks with this status."
- **`deleted_at`** — supports **soft delete** (mark, do not erase), so history survives.
- **`onupdate=func.now()`** — the database bumps `updated_at` on every change.

### B.4 The `Comment` model

`app/models/comment.py`:

```python
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.task import Task
    from app.models.user import User


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    task: Mapped["Task"] = relationship(back_populates="comments")
    author: Mapped["User"] = relationship()

    def __repr__(self) -> str:
        return f"<Comment(id={self.id}, task_id={self.task_id})>"
```

### B.5 Register the models

`app/models/__init__.py`:

```python
from app.models.comment import Comment
from app.models.task import Task
from app.models.user import User

__all__ = ["Comment", "Task", "User"]
```

Importing the package now registers all three tables on `Base.metadata`. That metadata is what Alembic compares against the database.

Verify:

```bash
uv run python -c "from app.models import User, Task, Comment; from app.db.base import Base; print('tables:', sorted(Base.metadata.tables))"
```

`EXPECTED:`

```text
tables: ['comments', 'tasks', 'users']
```

### Checkpoint B

- [ ] The three model files exist.
- [ ] `import app.models` prints `['comments', 'tasks', 'users']`.
- [ ] `uv run mypy app` passes.
- [ ] You can explain why `TYPE_CHECKING` is used for relationship imports.

### Active recall — Part B

**Basic (5)**
1. What does `__tablename__` do?
2. What does `Mapped[int]` mean?
3. What is `mapped_column` for?
4. What does `ForeignKey("users.id")` create?
5. What does `back_populates` synchronize?

**Conceptual (5)**
6. Why use `server_default=func.now()` instead of `default=datetime.utcnow`?
7. Why does deleting a user cascade to tasks?
8. Why is `(owner_id, status)` a better index than two separate indexes for "user's tasks by status"?
9. What is the difference between `cascade="all, delete-orphan"` and `ondelete="CASCADE"`?
10. Why generate UUIDs in Python rather than in the database?

**Coding (3)**
11. Add a `priority: Mapped[int]` column with a default of `0` to `Task`.
12. Add a `due_at: Mapped[datetime | None]` column.
13. Write a `Project` model with a foreign key to `users.id`.

**Real-world scenario (2)**
14. A task belongs to a user who is deleted. What happens to the task, and where is that rule enforced?
15. You need "tasks for user X that are still open." Which index supports it, and which columns does it contain?

**Explain it to a child (1)**
16. How would you explain a foreign key to a 10-year-old?

### Production considerations — Part B

- Prefer `server_default` for timestamps so all rows share the database clock.
- Add indexes for your **real** query patterns, not speculatively; each index slows writes and costs disk.
- Keep models and migrations in sync — a column in the DB that is missing from the model (or vice-versa) causes confusing errors.
- Use a `Numeric`/`NUMERIC` type for money, never `Float`.

### Security notes — Part B

- Never store plaintext passwords in `hashed_password`. Hashing arrives in Chapter 08.
- `email` is personally identifiable information (PII): limit who can read it and log it.
- `ondelete="CASCADE"` is powerful — a mistaken `DELETE` can erase related data. Consider soft deletes for anything audit-sensitive.

---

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

## Part D — Query like it's 2.0

### D.1 Seed deterministic data

`app/seed.py` inserts a fixed dataset (3 users, 5 tasks, 4 comments) with stable UUIDs so every run produces the same output:

```python
from uuid import UUID

from sqlalchemy import text

from app.db.session import SessionLocal
from app.models import Comment, Task, User

USERS = [
    ("11111111-1111-1111-1111-111111111111", "alice@example.com", "Alice Johnson"),
    ("22222222-2222-2222-2222-222222222222", "bob@example.com", "Bob Smith"),
    ("33333333-3333-3333-3333-333333333333", "carol@example.com", "Carol Lee"),
]

TASKS = [
    ("a0000000-0000-0000-0000-000000000001", "11111111-1111-1111-1111-111111111111", "Write release notes", "Draft the v1.0 notes", "todo"),
    ("a0000000-0000-0000-0000-000000000002", "11111111-1111-1111-1111-111111111111", "Fix login bug", "Session expires too early", "in_progress"),
    ("a0000000-0000-0000-0000-000000000003", "22222222-2222-2222-2222-222222222222", "Review pricing page", "Check copy and layout", "todo"),
    ("a0000000-0000-0000-0000-000000000004", "22222222-2222-2222-2222-222222222222", "Deploy staging", "Push build to staging", "done"),
    ("a0000000-0000-0000-0000-000000000005", "33333333-3333-3333-3333-333333333333", "Plan Q3 roadmap", "Collect team input", "todo"),
]

COMMENTS = [
    ("c0000000-0000-0000-0000-000000000001", "a0000000-0000-0000-0000-000000000001", "22222222-2222-2222-2222-222222222222", "Add the migration section."),
    ("c0000000-0000-0000-0000-000000000002", "a0000000-0000-0000-0000-000000000001", "33333333-3333-3333-3333-333333333333", "Mention the rollback plan."),
    ("c0000000-0000-0000-0000-000000000003", "a0000000-0000-0000-0000-000000000002", "11111111-1111-1111-1111-111111111111", "Repro: token TTL is 5m."),
    ("c0000000-0000-0000-0000-000000000004", "a0000000-0000-0000-0000-000000000004", "22222222-2222-2222-2222-222222222222", "Staging looks good."),
]


def seed() -> None:
    with SessionLocal() as session:
        session.execute(text("TRUNCATE comments, tasks, users RESTART IDENTITY CASCADE"))
        for uid, email, name in USERS:
            session.add(User(id=UUID(uid), email=email, hashed_password="x" * 10,
                             full_name=name, is_active=True))
        session.flush()
        for tid, owner, title, desc, status in TASKS:
            session.add(Task(id=UUID(tid), owner_id=UUID(owner), title=title,
                             description=desc, status=status))
        session.flush()
        for cid, tid, author, content in COMMENTS:
            session.add(Comment(id=UUID(cid), task_id=UUID(tid), author_id=UUID(author), content=content))
        session.commit()


if __name__ == "__main__":
    seed()
    print("Seeded 3 users, 5 tasks, 4 comments.")
```

Run it:

```bash
uv run python -m app.seed
```

`EXPECTED:`

```text
Seeded 3 users, 5 tasks, 4 comments.
```

### D.2 Your first 2.0 query

SQLAlchemy 1.x used `session.query(Task)`. The modern style builds a `select()` statement and executes it:

```python
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Task

with SessionLocal() as session:
    stmt = select(Task).where(Task.deleted_at.is_(None)).order_by(Task.created_at.desc())
    tasks = session.scalars(stmt).all()
    for t in tasks:
        print(t.title, t.status)
```

Key ideas:

- `select(Task)` selects whole model rows.
- `.where(...)` filters; `.is_(None)` is the correct `IS NULL` (not `== None`).
- `session.scalars(stmt)` returns **model objects**, not `(row,)` tuples.
- `with SessionLocal() as session:` closes the session automatically.

### D.3 The N+1 problem

The single most common performance bug with ORMs. Suppose you list 5 tasks and print each one's comments:

```python
tasks = session.scalars(select(Task)).all()
for t in tasks:
    print(len(t.comments))   # each access fires a NEW query
```

That is **1 query for the tasks + 1 query per task for comments = 6 queries** for 5 tasks. With 1,000 tasks it is 1,001 queries. This is the N+1 problem.

Measure it yourself with an event listener:

```python
from sqlalchemy import event, select
from app.db.session import engine, SessionLocal
from app.models import Task

count = {"n": 0}
def before(conn, cursor, statement, params, context, executemany):
    count["n"] += 1
event.listen(engine, "before_cursor_execute", before)

with SessionLocal() as session:
    tasks = session.scalars(select(Task).where(Task.deleted_at.is_(None))).all()
    for t in tasks:
        _ = len(t.comments)
print("queries:", count["n"])
```

`EXPECTED` (with the 5 seeded tasks):

```text
queries: 6
```

### D.4 Fix it with eager loading

`selectinload` loads the whole collection in **one extra query** (an `IN (...)`), regardless of how many parents there are.

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload

with SessionLocal() as session:
    stmt = (
        select(Task)
        .options(selectinload(Task.comments))
        .where(Task.deleted_at.is_(None))
    )
    tasks = session.scalars(stmt).all()
    for t in tasks:
        _ = len(t.comments)   # already loaded — no new query
```

`EXPECTED` (same counter):

```text
queries: 2
```

Two loader strategies you will use constantly:

| Strategy | Use for | Queries (for N parents) |
|---|---|---|
| `selectinload(Task.comments)` | one-to-many / collections | 2 (parents + one `IN`) |
| `joinedload(Task.owner)` | many-to-one / a single related row | 1 (a JOIN) |

> **Rule of thumb:** never access a relationship inside a loop unless it was eagerly loaded before the loop.

### D.5 The repository pattern (preview)

A **repository** wraps query logic behind methods, so callers do not touch sessions directly. This is a *preview* — the formal layer is Chapter 07.

`app/repositories/task.py`:

```python
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.session import SessionLocal
from app.models.comment import Comment
from app.models.task import Task


class TaskRepository:
    def __init__(self, session: Session | None = None):
        self._session = session or SessionLocal()
        self._owns_session = session is None

    def get_with_relations(self, task_id: UUID) -> Task | None:
        stmt = (
            select(Task)
            .options(selectinload(Task.comments), joinedload(Task.owner))
            .where(Task.id == task_id)
        )
        return self._session.scalars(stmt).first()

    def list_for_owner(self, owner_id: UUID, limit: int = 20, offset: int = 0) -> list[Task]:
        stmt = (
            select(Task)
            .where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
            .order_by(Task.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(stmt).all())

    def create(self, owner_id: UUID, title: str, description: str | None = None) -> Task:
        task = Task(owner_id=owner_id, title=title, description=description)
        self._session.add(task)
        self._session.flush()
        return task

    def soft_delete(self, task_id: UUID) -> Task | None:
        task = self._session.get(Task, task_id)
        if task:
            task.deleted_at = datetime.now(UTC)
            self._session.flush()
        return task

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._owns_session:
            if exc_type:
                self._session.rollback()
            else:
                self._session.commit()
            self._session.close()
```

The `__enter__`/`__exit__` pair makes it a **context manager**: exiting commits on success and rolls back on an exception, then closes the session. You never leak a connection.

### D.6 Cursor (keyset) pagination

`OFFSET` gets slower as pages grow deep and can skip/duplicate rows when data changes. **Keyset** pagination pages by the last row you saw:

```python
def list_for_owner_cursor(
    self,
    owner_id: UUID,
    limit: int = 20,
    cursor_created_at: datetime | None = None,
    cursor_id: UUID | None = None,
) -> list[Task]:
    stmt = select(Task).where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
    if cursor_created_at and cursor_id:
        stmt = stmt.where(
            (Task.created_at < cursor_created_at)
            | ((Task.created_at == cursor_created_at) & (Task.id < cursor_id))
        )
    stmt = stmt.order_by(Task.created_at.desc(), Task.id.desc()).limit(limit)
    return list(self._session.scalars(stmt).all())
```

The `(created_at, id)` tuple is the cursor. `id` breaks ties when timestamps collide, guaranteeing a stable total order.

### Checkpoint D

- [ ] `uv run python -m app.seed` prints "Seeded 3 users, 5 tasks, 4 comments."
- [ ] Your N+1 counter shows **6** with lazy loading and **2** with `selectinload`.
- [ ] `TaskRepository` works as a context manager.
- [ ] You can explain why keyset pagination beats `OFFSET` for deep pages.

### Active recall — Part D

**Basic (5)**
1. What does `select(Task)` return?
2. What does `session.scalars(...)` return?
3. How do you filter `NULL` in SQLAlchemy?
4. What does `selectinload` do?
5. What does `joinedload` do?

**Conceptual (5)**
6. What is the N+1 problem?
7. Why is `selectinload` usually better than `joinedload` for collections?
8. Why does keyset pagination avoid the deep-`OFFSET` slowdown?
9. Why does the `(created_at, id)` cursor need the `id` tiebreaker?
10. What does the repository pattern protect callers from?

**Coding (3)**
11. Write a query that returns tasks for one owner ordered newest first, limited to 10.
12. Write a query that eagerly loads `Task.comments`.
13. Write a query with `joinedload(Task.owner)` and `selectinload(Task.comments)`.

**Real-world scenario (2)**
14. A list endpoint is slow and the logs show 1,001 queries for 1,000 rows. What is happening and how do you fix it?
15. An infinite-scroll feed sometimes shows duplicate items across pages. Which pagination approach fixes it, and why?

**Explain it to a child (1)**
16. How would you explain the N+1 problem to a 10-year-old?

### Production considerations — Part D

- Treat N+1 as a bug: eager-load relationships that will be displayed.
- Prefer keyset pagination for user-facing feeds.
- Return `.limit()` on every list query — never load an unbounded table.
- Use `session.scalars()` for model queries and `session.execute()` when you need raw columns/aggregates.
- Enable `echo` only while debugging; it logs every statement.

### Security notes — Part D

- Build queries with the ORM or bound parameters; **never** format user input into SQL strings (SQL injection).
- Scope every query by owner/tenant (`Task.owner_id == current_user.id`) to prevent horizontal privilege escalation.
- Do not log full row data; it may contain secrets or PII.

---

## Part E — Expand → migrate → contract

This is how professionals change a schema on a **live** table without downtime. We add `users.display_name` alongside `full_name` in three safe steps; the old column is retired in a later release, after no code reads it.

```mermaid
flowchart LR
    E[1. EXPAND<br/>add nullable column<br/>app writes to old + new] --> M[2. MIGRATE<br/>backfill in batches<br/>old data copied to new]
    M --> C[3. CONTRACT<br/>enforce NOT NULL<br/>app reads new; drop old later]
```

### E.1 Expand — add a nullable column

A new `NOT NULL` column on a populated table fails (existing rows have no value). So add it **nullable** first:

`migrations/versions/…_add_display_name_nullable.py`:

```python
def upgrade() -> None:
    op.add_column("users", sa.Column("display_name", sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "display_name")
```

```bash
uv run alembic upgrade head
```

`EXPECTED:`

```text
INFO  [alembic.runtime.migration] Running upgrade 0b293180dcaf -> 1586ffbcff99, add display_name nullable
```

Between deploy and backfill, the app should write **both** `full_name` and `display_name` (dual-write), so new rows are never missed.

### E.2 Migrate — backfill in batches

Do not backfill millions of rows in one statement (long locks, huge transactions). Update in **batches** until none remain. A migration runs inside one transaction by default, which would hold every row lock until the end, so wrap the loop in `autocommit_block()`. Each batch then commits on its own. If the migration stops halfway, run it again: it only touches rows that are still `NULL`.

`migrations/versions/…_backfill_display_name.py`:

```python
def upgrade() -> None:
    """Backfill display_name from email in batches to avoid long locks."""
    # autocommit_block() commits each batch, so row locks are released between batches.
    with op.get_context().autocommit_block():
        conn = op.get_bind()
        batch_size = 10000
        while True:
            result = conn.execute(
                sa.text(
                    """
                    UPDATE users
                    SET display_name = COALESCE(full_name, split_part(email, '@', 1))
                    WHERE id IN (
                        SELECT id FROM users
                        WHERE display_name IS NULL
                        ORDER BY id
                        LIMIT :batch_size
                    )
                    """
                ).bindparams(batch_size=batch_size)
            )
            if result.rowcount == 0:
                break


def downgrade() -> None:
    """Nothing to undo: clearing display_name would also erase values the app wrote."""
```

```bash
uv run alembic upgrade head
```

`EXPECTED:`

```text
INFO  [alembic.runtime.migration] Running upgrade 1586ffbcff99 -> 40fbcc91d2de, backfill display_name
```

Verify the data was copied correctly:

```bash
docker compose exec db psql -U app -d app -c "SELECT email, display_name FROM users ORDER BY email;"
```

`EXPECTED` (the seed has `full_name`, so it is copied; only a row with a `NULL` `full_name` falls back to the email prefix):

```text
        email         |  display_name
----------------------+----------------
 alice@example.com    | Alice Johnson
 bob@example.com      | Bob Smith
 carol@example.com    | Carol Lee
```

### E.3 Contract — enforce `NOT NULL`

Only when every row has a value can you make the column `NOT NULL`. Dropping `full_name` is deliberately a later deploy, after every code path reads `display_name`:

`migrations/versions/…_make_display_name_not_null.py`:

```python
def upgrade() -> None:
    conn = op.get_bind()
    null_count = conn.execute(
        sa.text("SELECT COUNT(*) FROM users WHERE display_name IS NULL")
    ).scalar()
    if null_count > 0:
        raise RuntimeError(f"{null_count} rows still NULL — backfill incomplete")
    op.alter_column("users", "display_name", nullable=False)


def downgrade() -> None:
    op.alter_column("users", "display_name", nullable=True)
```

```bash
uv run alembic upgrade head
```

`EXPECTED:`

```text
INFO  [alembic.runtime.migration] Running upgrade 40fbcc91d2de -> 2f4c78e13aeb, make display_name not null
```

Confirm the constraint and the chain:

```bash
docker compose exec db psql -U app -d app -c "\d users" | grep display_name
uv run alembic history
```

`EXPECTED`:

```text
 display_name     | character varying(100) |           | not null |
```

```text
40fbcc91d2de -> 2f4c78e13aeb (head), make display_name not null
1586ffbcff99 -> 40fbcc91d2de, backfill display_name
0b293180dcaf -> 1586ffbcff99, add display_name nullable
<base> -> 0b293180dcaf, create users tasks comments tables
```

Finally, update the model so it matches the database by adding `display_name: Mapped[str] = mapped_column(String(100), nullable=False)` to `User` next to the existing `full_name`. This sync step matters: **the model must reflect reality** or you get confusing runtime errors. Drop `full_name` from the model and database in a later release, once no code reads it.

### E.4 Why review for locks

| Step | Lock risk | Mitigation |
|---|---|---|
| `ADD COLUMN ... NULL` | brief metadata lock (fast in Postgres ≥ 11) | safe as-is |
| `UPDATE` all rows | long row locks, huge WAL, blocks writes | batch it |
| `ALTER COLUMN SET NOT NULL` | full-table scan and `ACCESS EXCLUSIVE` lock | only on a fully backfilled table; consider a `NOT VALID` CHECK then validate |
| `DROP COLUMN` | brief lock | safe after code no longer reads the column |

### Checkpoint E

- [ ] The three expand–contract migrations are applied (`alembic history` shows the full chain).
- [ ] `display_name` is `NOT NULL` in `psql`.
- [ ] Old rows got backfilled correctly.
- [ ] You can explain why the column was added nullable first, and why dropping `full_name` waits for a later deploy.

### Active recall — Part E

**Basic (5)**
1. What are the three phases of expand–contract?
2. Why add a new column as nullable first?
3. What does "backfill" mean?
4. Why backfill in batches?
5. When is it safe to drop the old column?

**Conceptual (5)**
6. Why does a single giant `UPDATE` hurt a live database?
7. Why dual-write during the expand phase?
8. What lock does `ALTER COLUMN SET NOT NULL` take?
9. Why must the model be updated to match the final schema?
10. Why can a migration not simply drop the old column first?

**Coding (3)**
11. Write an `op.add_column` that adds `nickname VARCHAR(50)` nullable.
12. Write a batched `UPDATE` loop with a 5,000-row batch bound.
13. Write the guard that raises if any rows are still `NULL` before setting `NOT NULL`.

**Real-world scenario (2)**
14. A 50-million-row table needs a new required column. Outline the deploy steps so no request ever sees a broken state.
15. You must rename `full_name` to `display_name` with zero downtime. Why is a plain `ALTER TABLE RENAME` risky for a rolling deploy?

**Explain it to a child (1)**
16. How would you explain changing a column on a live system safely to a 10-year-old?

### Production considerations — Part E

- Spread expand–contract over **multiple deploys** so each step is independently safe and reversible.
- Use `NOT VALID` + `VALIDATE CONSTRAINT` for `CHECK`/`FK` constraints on big tables to avoid long exclusive locks.
- Keep migrations idempotent-ish where possible and observable.
- Test the full sequence against a production-sized copy, not an empty DB.

### Security notes — Part E

- Schema changes can expose data (e.g., a new column that copies PII). Treat backfills as data-handling events.
- Restrict who can run migrations in production; audit every change.
- Never log row contents during a backfill.

---

## Part F — Pydantic schemas and just-in-time tests

### F.1 Schemas (preview for Chapter 06)

Pydantic models validate and shape data at the API edge. Chapter 05 only needs a preview; Chapter 06 uses them heavily.

`app/schemas/task.py`:

```python
"""Pydantic schemas for Task. Used in Chapter 06 (FastAPI Fundamentals)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TaskBase(BaseModel):
    title: str | None = None
    description: str | None = None


class TaskCreate(TaskBase):
    title: str


class TaskUpdate(TaskBase):
    status: str | None = None


class TaskRead(TaskBase):
    id: UUID
    owner_id: UUID
    title: str
    status: str
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
```

`model_config = ConfigDict(from_attributes=True)` lets Pydantic read a SQLAlchemy object's attributes directly. Try it:

```bash
uv run python -c "from app.schemas.task import TaskCreate; print(TaskCreate(title='test').model_dump())"
```

`EXPECTED:`

```text
{'title': 'test', 'description': None}
```

### F.2 pytest basics — verify the database layer

A just-in-time introduction: enough `pytest` to prove models and migrations behave. The key trick is **one transaction per test, rolled back at the end**, so tests never pollute each other.

`tests/conftest.py`:

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(settings.database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def db_session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
```

`tests/test_models.py`:

```python
from uuid import uuid4

from sqlalchemy import func, select

from app.models import User


def test_create_user_rolls_back(db_session):
    user = User(id=uuid4(), email="rollback@example.com", hashed_password="x",
                display_name="Rollback", is_active=True)
    db_session.add(user)
    db_session.flush()
    assert db_session.get(User, user.id) is not None


def test_user_from_previous_test_is_gone(db_session):
    count = db_session.execute(
        select(func.count()).select_from(User).where(User.email == "rollback@example.com")
    ).scalar_one()
    assert count == 0
```

Run them:

```bash
uv run pytest tests/ -v
```

`EXPECTED` — the second test passes because the first was rolled back:

```text
tests/test_models.py::test_create_user_rolls_back PASSED                 [ 50%]
tests/test_models.py::test_user_from_previous_test_is_gone PASSED        [100%]
```

That second test passing is the proof that the rollback fixture works.

### Checkpoint F

- [ ] `TaskCreate(title='test')` round-trips through `model_dump()`.
- [ ] `uv run pytest tests/ -v` shows 2 passed.
- [ ] You can explain why the second test sees zero rows.
- [ ] `uv run ruff check app tests` and `uv run mypy app` both pass.

### Active recall — Part F

**Basic (5)**
1. What does Pydantic do?
2. What does `from_attributes=True` enable?
3. What is a pytest fixture?
4. What does `yield` inside a fixture let you do?
5. Why roll back after each test?

**Conceptual (5)**
6. Why use separate `Create`/`Update`/`Read` schemas instead of one?
7. Why is a per-test transaction rollback better than recreating the DB each test?
8. Why preview schemas in this chapter instead of teaching them fully?
9. What is the difference between a schema and a model?
10. Why is a passing "previous test is gone" test meaningful?

**Coding (3)**
11. Write a `UserRead` schema with `id`, `email`, `created_at`.
12. Write a fixture that yields a session and rolls back on teardown.
13. Write a test asserting a freshly created task has a `status` of `"todo"`.

**Real-world scenario (2)**
14. Tests pass locally but fail on CI because they share a database. What fixture design fixes it?
15. An API returns `500` when a field is missing. How do Pydantic schemas move that to a clean `422`?

**Explain it to a child (1)**
16. How would you explain what a test fixture does to a 10-year-old?

### Production considerations — Part F

- Validate all input at the boundary with Pydantic; trust nothing from the network.
- Keep test databases isolated; never run tests against production.
- Prefer transactional tests (fast, isolated) over truncate-and-recreate for unit/integration scope.

### Security notes — Part F

- Never return `hashed_password` in a `Read` schema — expose only safe fields.
- Validate and constrain lengths/types to reject malformed input early.
- Tests should use fake data; never commit real user data.

---

## When to use / when not to

| Decision | Use it when… | Avoid it when… |
|---|---|---|
| **ORM (SQLAlchemy)** | CRUD, relationships, portability across DBs matter | you need extreme bulk performance or exotic SQL — drop to Core/raw |
| **Sync engine/session** | most web apps, this whole course's Stage 2 | you need high concurrency per process → Chapter 09 async |
| **Repository pattern** | multiple callers reuse the same queries; you want testability | a tiny script with one query — overkill |
| **Alembic** | any schema you will evolve | a throwaway in-memory-only prototype |
| **Eager loading** | related data will be displayed | you truly only need the parent row |
| **Keyset pagination** | user-facing feeds, large tables | tiny tables where `OFFSET` is fine |
| **`--autogenerate`** | a first draft of a simple change | renames/enums/checks — write by hand |
| **Expand–contract** | changing a live, populated table | brand-new tables in dev with no rows |

---

## Common errors and fixes

### 1. `ModuleNotFoundError: No module named 'app'`

You ran `python app/main.py` instead of `python -m app.main`. Running a file sets `sys.path` to the file's folder, so `from app...` fails.

**Fix:** run modules from the project root:

```bash
uv run python -m app.main
```

### 2. `Target database is not up to date` (autogenerate)

Autogenerate compares your models with the live database, and the database is not at `head` — or its `alembic_version` row points at a revision file you deleted.

**Fix:** apply the pending migrations first:

```bash
uv run alembic upgrade head
```

If you deleted a revision file that the database still records, repair it deliberately: inspect `SELECT * FROM alembic_version;`, then restore the file or `alembic stamp <known-good-revision>`. Do not edit `alembic_version` by hand without a backup.

### 3. Empty autogenerate migration (only `pass`)

Alembic could not see your models because `env.py` imported `Base` but not the model modules, so `Base.metadata` was empty.

**Fix:** import the models package in `env.py`:

```python
import app.models  # registers all tables on Base.metadata
```

### 4. `null value in column "display_name" ... violates not-null constraint`

You created a row (or ran the demo) without setting a now-required column.

**Fix:** set the field, or finish the expand–contract sequence before enforcing `NOT NULL`:

```python
User(..., display_name="Demo User")
```

### 5. `StaleDataError: UPDATE statement ... expected to update 1 row(s); 0 were matched`

Optimistic locking detected a concurrent update (see Exercise 9). Two sessions edited the same row; the second commit is rejected.

**Fix:** re-read the row and retry the change against fresh data.

### 6. `duplicate key value violates unique constraint`

You inserted a value that must be unique (e.g., the same `email`). With a **partial** unique index, this only triggers for non-deleted rows.

**Fix:** use a different value, or soft-delete the old row first (see Exercise 1).

---

## Practice

Attempt each exercise for the time-box before opening any hint. Solutions assume you completed Parts A–F and ran `uv run python -m app.seed`.

### Exercise 1 — Soft-delete-aware unique email (time-box: 12 minutes)

**Problem:** Currently `users.email` is globally unique, so a deleted user's email can never be reused. Add `deleted_at` to `users` and replace the global unique index with a **partial** unique index that only enforces uniqueness for active rows. Prove a soft-deleted email can be re-registered while two active duplicates are still blocked.

<details>
<summary>Hint 1 — direction</summary>
A partial index has a `WHERE` clause. Drop the existing `ix_users_email` unique index, create a new unique index `... WHERE deleted_at IS NULL`, and set `deleted_at` to mark a row deleted.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
In a migration: `op.add_column("users", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))`, `op.drop_index("ix_users_email", table_name="users")`, then `op.create_index("uq_users_email_active", "users", ["email"], unique=True, postgresql_where=sa.text("deleted_at IS NULL"))`.
</details>

<details>
<summary>Full solution</summary>

Verify directly in SQL first (rollback so the real schema is untouched):

```python
import psycopg
conn = psycopg.connect("postgresql://app:app@localhost:5433/app")
cur = conn.cursor()
cur.execute("ALTER TABLE users ADD COLUMN deleted_at TIMESTAMP NULL")
cur.execute("DROP INDEX ix_users_email")
cur.execute("CREATE UNIQUE INDEX uq_users_email_active ON users (email) WHERE deleted_at IS NULL")
cur.execute("UPDATE users SET deleted_at = now() WHERE email='alice@example.com'")
cur.execute("INSERT INTO users (id,email,hashed_password,display_name,is_active) VALUES (gen_random_uuid(),'alice@example.com','x','AliceNew',true)")
print("re-registration ok")
conn.rollback()
```

**Expected output:**

```text
re-registration ok
```

A second active `alice@example.com` then fails with:

```text
duplicate key value violates unique constraint "uq_users_email_active"
```

**Common wrong turns:** keeping the global unique index (re-registration still fails); forgetting `unique=True`; putting the `WHERE` in application code instead of the index.
</details>

### Exercise 2 — Tasks with comment counts in one round trip (time-box: 8 minutes)

**Problem:** Return every active task with its number of comments — including tasks with **zero** comments — in a single query.

<details>
<summary>Hint 1 — direction</summary>
You need an aggregate over a join, but a plain `JOIN` drops tasks with no comments. Use an **outer** join and `GROUP BY`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`select(Task.title, func.count(Comment.id)).outerjoin(Comment, Comment.task_id == Task.id).group_by(Task.id, Task.title)` and order by the count descending.
</details>

<details>
<summary>Full solution</summary>

```python
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models import Comment, Task

with SessionLocal() as s:
    stmt = (
        select(Task.title, func.count(Comment.id).label("n"))
        .outerjoin(Comment, Comment.task_id == Task.id)
        .where(Task.deleted_at.is_(None))
        .group_by(Task.id, Task.title)
        .order_by(func.count(Comment.id).desc(), Task.title)
    )
    for title, n in s.execute(stmt).all():
        print(f"{title:22} {n}")
```

**Expected output:**

```text
Write release notes    2
Deploy staging         1
Fix login bug          1
Plan Q3 roadmap        0
Review pricing page    0
```

**Common wrong turns:** using `join` (drops zero-comment tasks); `count(*)` (counts the task row even with no comments — use `count(Comment.id)`); grouping by `title` only (merges distinct tasks that share a title).
</details>

### Exercise 3 — Prove and fix N+1 (time-box: 8 minutes)

**Problem:** Count the queries for "list 5 tasks and read each one's comments" with lazy loading, then reduce it with `selectinload`.

<details>
<summary>Hint 1 — direction</summary>
Attach a `before_cursor_execute` event listener to the engine and increment a counter. Run the lazy version, reset, run the eager version.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Lazy: `select(Task)` then loop `len(t.comments)`. Eager: add `.options(selectinload(Task.comments))` before the loop.
</details>

<details>
<summary>Full solution</summary>

```python
from sqlalchemy import event, select
from sqlalchemy.orm import selectinload

from app.db.session import engine, SessionLocal
from app.models import Task

count = {"n": 0}
def before(conn, cursor, statement, params, context, executemany):
    count["n"] += 1
event.listen(engine, "before_cursor_execute", before)

def run(label, eager):
    count["n"] = 0
    with SessionLocal() as s:
        stmt = select(Task).where(Task.deleted_at.is_(None))
        if eager:
            stmt = stmt.options(selectinload(Task.comments))
        tasks = s.scalars(stmt).all()
        for t in tasks:
            _ = len(t.comments)
    print(f"{label}: {count['n']} queries for {len(tasks)} tasks")

run("lazy (N+1)", False)
run("selectinload", True)
```

**Expected output:**

```text
lazy (N+1): 6 queries for 5 tasks
selectinload: 2 queries for 5 tasks
```

**Common wrong turns:** counting inside the loop after the session closed; using `joinedload` for a collection (works but can explode row counts); forgetting to reset the counter between runs.
</details>

### Exercise 4 — Harden the pool with `pool_pre_ping` (time-box: 6 minutes)

**Problem:** Explain what `pool_pre_ping=True` solves, then show the engine reports it. Then reason about what happens if a firewall drops an idle connection after 30 minutes.

<details>
<summary>Hint 1 — direction</summary>
`pool_pre_ping` issues a tiny `SELECT 1` on checkout. If it fails, SQLAlchemy discards that connection and opens a new one instead of handing a dead socket to your code.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Inspect `engine.pool._pre_ping`. Pair it with `pool_recycle` shorter than the firewall timeout.
</details>

<details>
<summary>Full solution</summary>

```python
from app.db.session import engine
print("pool size:", engine.pool.size())
print("max overflow:", engine.pool._max_overflow)
print("pre-ping:", engine.pool._pre_ping)
print("recycle:", engine.pool._recycle)
```

**Expected output:**

```text
pool size: 10
max overflow: 20
pre-ping: True
recycle: 1800
```

**Explanation:** without `pool_pre_ping`, the first query after a firewall/NAT drops an idle connection raises `server closed the connection unexpectedly`. Pre-ping validates each connection on checkout; `pool_recycle=1800` proactively retires connections older than 30 minutes, before the firewall's 30-minute idle cutoff bites.

**Common wrong turns:** thinking pre-ping adds a query to every business query (it adds only a cheap ping on *checkout*); relying on pre-ping alone without `pool_recycle`.
</details>

### Exercise 5 — Backfill a `slug` from `title` (time-box: 10 minutes)

**Problem:** Add a `slug` column to `tasks` and backfill it from `title` (lowercase, non-alphanumerics → hyphens, trimmed).

<details>
<summary>Hint 1 — direction</summary>
Add the column nullable, then `UPDATE ... SET slug = lower(regexp_replace(...))` where `slug IS NULL`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`regexp_replace(title, '[^a-zA-Z0-9]+', '-', 'g')` then trim leading/trailing hyphens with a second `regexp_replace(..., '(^-|-$)', '', 'g')`.
</details>

<details>
<summary>Full solution</summary>

```python
import psycopg
conn = psycopg.connect("postgresql://app:app@localhost:5433/app")
cur = conn.cursor()
cur.execute("ALTER TABLE tasks ADD COLUMN slug VARCHAR(255)")
cur.execute(
    "UPDATE tasks SET slug = lower(regexp_replace(regexp_replace(title, '[^a-zA-Z0-9]+', '-', 'g'), '(^-|-$)', '', 'g')) WHERE slug IS NULL"
)
cur.execute("SELECT title, slug FROM tasks ORDER BY title")
for t, s in cur.fetchall():
    print(f"{t} | {s}")
conn.rollback(); cur.close(); conn.close()
```

**Expected output:**

```text
Deploy staging | deploy-staging
Fix login bug | fix-login-bug
Plan Q3 roadmap | plan-q3-roadmap
Review pricing page | review-pricing-page
Write release notes | write-release-notes
```

**Common wrong turns:** forgetting to lowercase; leaving trailing hyphens; running the `UPDATE` in one shot on a huge table (batch it — see Part E).
</details>

### Exercise 6 — Enforce status values with a CHECK constraint (time-box: 8 minutes)

**Problem:** Add a `CHECK` so `tasks.status` can only be `todo`, `in_progress`, `done`, or `cancelled`. Prove an invalid value is rejected.

<details>
<summary>Hint 1 — direction</summary>
Use `op.create_check_constraint` in a migration, or test the raw SQL first with `ALTER TABLE ... ADD CONSTRAINT`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`CHECK (status IN ('todo','in_progress','done','cancelled'))`.
</details>

<details>
<summary>Full solution</summary>

```python
import psycopg
conn = psycopg.connect("postgresql://app:app@localhost:5433/app")
cur = conn.cursor()
cur.execute("ALTER TABLE tasks ADD CONSTRAINT ck_tasks_status CHECK (status IN ('todo','in_progress','done','cancelled'))")
try:
    cur.execute("INSERT INTO tasks (id,owner_id,title,status) VALUES (gen_random_uuid(),'11111111-1111-1111-1111-111111111111','Bad','urgent')")
except psycopg.errors.CheckViolation as e:
    print("blocked:", str(e).splitlines()[0])
conn.rollback(); cur.close(); conn.close()
```

**Expected output:**

```text
blocked: new row for relation "tasks" violates check constraint "ck_tasks_status"
```

**Common wrong turns:** using an `Enum` type instead of a `CHECK` (harder to alter); forgetting the constraint in `downgrade()` (`op.drop_constraint`).
</details>

### Exercise 7 — Keyset pagination method (time-box: 10 minutes)

**Problem:** Implement a repository method that pages a user's tasks by `(created_at, id)` with a stable ordering, and show pages 1–3 don't overlap.

<details>
<summary>Hint 1 — direction</summary>
Order by `created_at DESC, id DESC`. The cursor condition is `created_at < c OR (created_at = c AND id < i)`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Pass the last row's `created_at` and `id` as the cursor for the next page.
</details>

<details>
<summary>Full solution</summary>

```python
from datetime import datetime
from uuid import UUID

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Task

def page(owner_id: UUID, limit: int, c_at: datetime | None = None, c_id: UUID | None = None):
    with SessionLocal() as s:
        stmt = select(Task).where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
        if c_at and c_id:
            stmt = stmt.where((Task.created_at < c_at) | ((Task.created_at == c_at) & (Task.id < c_id)))
        stmt = stmt.order_by(Task.created_at.desc(), Task.id.desc()).limit(limit)
        return list(s.scalars(stmt).all())
```

**Expected behaviour:** the union of pages has no duplicates and no gaps; the last row of page 1 supplies page 2's cursor.

**Common wrong turns:** ordering only by `created_at` (ties produce unstable pages); forgetting the `id` tiebreaker; using `OFFSET` (skips/duplicates under concurrent inserts).
</details>

### Exercise 8 — Why `expire_on_commit=False` (time-box: 5 minutes)

**Problem:** Explain, and demonstrate, what `expire_on_commit=False` changes for a web app.

<details>
<summary>Hint 1 — direction</summary>
By default, committing expires all attributes. Accessing them afterward triggers a reload (a new query) — or fails if the session is closed (`DetachedInstanceError`).
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Commit, close the session, then read an attribute. With the default it fails; with `expire_on_commit=False` the in-memory value is still there.
</details>

<details>
<summary>Full solution</summary>

**Explanation:** In a request handler you often `commit()`, then serialize the object to a response. With the default (`expire_on_commit=True`), every attribute access after commit needs the session to fetch fresh data — an extra query, and a `DetachedInstanceError` if the session already closed. Setting `expire_on_commit=False` keeps the loaded values usable after commit, which is exactly what web responses want. Fresh reads remain one `session.refresh(obj)` away when you truly need them.

**Common wrong turns:** believing it disables transactions (it does not); assuming it prevents all stale reads (it keeps possibly-stale values; refresh when correctness demands it).
</details>

### Exercise 9 — Optimistic locking with `version_id` (time-box: 10 minutes)

**Problem:** Add a `version` column and `version_id_col` so two concurrent edits cannot silently overwrite each other; show the stale write is rejected.

<details>
<summary>Hint 1 — direction</summary>
Declare `version: Mapped[int]` and set `__mapper_args__ = {"version_id_col": version}`. SQLAlchemy adds `WHERE version = ?` to updates and bumps it.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Open two sessions, read the same row in both, commit in the first, then commit in the second and catch `StaleDataError` from `sqlalchemy.orm.exc`.
</details>

<details>
<summary>Full solution</summary>

```python
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.orm.exc import StaleDataError

from app.core.config import settings

class B(DeclarativeBase):
    pass

class Doc(B):
    __tablename__ = "ex9_docs"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(50))
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    __mapper_args__ = {"version_id_col": version}

eng = create_engine(settings.database_url)
B.metadata.drop_all(eng); B.metadata.create_all(eng)
s1, s2 = Session(eng), Session(eng)
s1.add(Doc(id=1, title="v1")); s1.commit()
a, b = s1.get(Doc, 1), s2.get(Doc, 1)
a.title = "edit-A"; s1.commit()
try:
    b.title = "edit-B"; s2.commit()
    print("UNEXPECTED: second write succeeded")
except StaleDataError as e:
    print("caught:", str(e).splitlines()[0])
s1.close(); s2.close(); B.metadata.drop_all(eng)
```

**Expected output:**

```text
caught: UPDATE statement on table 'ex9_docs' expected to update 1 row(s); 0 were matched.
```

**Common wrong turns:** putting the column in `__mapper_args__` but not as a real column; forgetting `default=1` (first insert fails `NOT NULL`); treating optimistic locking as a substitute for a transaction.
</details>

### Exercise 10 — Tests that roll back after each test (time-box: 10 minutes)

**Problem:** Build a `db_session` fixture where each test runs in its own transaction, rolled back on teardown, so tests cannot see each other's data.

<details>
<summary>Hint 1 — direction</summary>
Bind the session to a **connection** with an active transaction, and roll back that outer transaction in the fixture's `finally`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`connection = engine.connect(); transaction = connection.begin(); Session = sessionmaker(bind=connection)`. In teardown: `session.close(); transaction.rollback(); connection.close()`.
</details>

<details>
<summary>Full solution</summary>

See `tests/conftest.py` and `tests/test_models.py` in Part F. Run:

```bash
uv run pytest tests/ -v
```

**Expected output:**

```text
tests/test_models.py::test_create_user_rolls_back PASSED                 [ 50%]
tests/test_models.py::test_user_from_previous_test_is_gone PASSED        [100%]
```

The second test passes because the first test's row was rolled back — proof of isolation.

**Common wrong turns:** calling `commit()` inside the test (escapes the outer transaction); recreating the schema per test (slow); sharing one session across tests (state leaks).
</details>

---

## Active recall

Answer with the book closed.

**Basic (5)**
1. What is an ORM?
2. What is the difference between `flush()` and `commit()`?
3. What does `alembic upgrade head` do?
4. What does `Mapped[uuid.UUID]` declare?
5. What is a foreign key?

**Conceptual (5)**
6. Why is the N+1 problem dangerous, and how do eager loaders fix it?
7. Why is `--autogenerate` only a first draft?
8. Why add a new `NOT NULL` column in three expand–contract steps?
9. Why does keyset pagination beat `OFFSET` for large, changing datasets?
10. Why set `expire_on_commit=False` in a web app?

**Coding (3)**
11. Write a `select()` that loads tasks with their comments eagerly, newest first.
12. Write an Alembic `upgrade()` that adds a nullable `due_at` column.
13. Write a batched backfill loop with a 10,000-row batch.

**Real-world scenario (2)**
14. You must add a required column to a 50-million-row live table with zero downtime. Outline the deploy.
15. Two users edit the same task at once and one change vanishes. What technique prevents this, and what error signals it?

**Explain it to a child (1)**
16. How would you explain what a database migration is to a 10-year-old?

<details>
<summary>Show answers</summary>

1. An Object-Relational Mapper maps Python classes/objects to database tables/rows.
2. `flush()` sends pending changes to the DB within the current transaction; `commit()` makes the transaction permanent.
3. Applies every pending migration up to the latest revision.
4. It declares a column whose Python type is `uuid.UUID`; the actual SQL type comes from `mapped_column(UUID(as_uuid=True), ...)`.
5. A column whose values reference another table's primary key, enforcing referential integrity.
6. It issues 1 query for parents plus N for children (e.g., 6 for 5 tasks), exploding with scale. Eager loaders (`selectinload`/`joinedload`) load related rows in one or two queries up front.
7. It compares models to the DB but misses renames, enum changes, and some constraints; producing a migration that silently drops data would be catastrophic.
8. A direct `NOT NULL` add fails on existing rows; you add nullable, backfill, then enforce — each step is independently safe and reversible.
9. `OFFSET` scans and discards rows (slower with depth) and can skip/duplicate rows when data changes; keyset seeks directly from the last cursor and is stable.
10. After a commit, default expiry forces reloads and can raise `DetachedInstanceError`; keeping values usable post-commit suits building responses.
11. `select(Task).options(selectinload(Task.comments)).order_by(Task.created_at.desc())`.
12. `op.add_column("tasks", sa.Column("due_at", sa.DateTime(timezone=True), nullable=True))`.
13. Loop `conn.execute(text("UPDATE ... WHERE id IN (SELECT ... LIMIT :b)").bindparams(b=10000))` until `rowcount == 0`.
14. Deploy 1: add nullable column + dual-write. Deploy 2: batched backfill. Deploy 3: enforce `NOT NULL`. Deploy 4 (later): drop the old column once no code reads it. Review each for locks.
15. Optimistic locking via a `version` column (`version_id_col`); the losing write raises `StaleDataError`.
16. It is a numbered list of changes to the database's structure, so anyone can replay them to get the same structure — like instructions to rebuild a LEGO model step by step.

</details>

---

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Recreate `User`, `Task`, `Comment` models from memory and generate their first migration. |
| Day 3 | Write five queries: filter, eager load, aggregate, keyset page, soft delete. |
| Day 7 | Explain the N+1 problem and fix it; show the query counts. |
| Day 14 | Walk through expand–contract for renaming a column on a live table. |
| Day 21 | Build the pytest rollback fixture and explain why the second test sees no data. |
| Day 30 | Revisit when you write FastAPI endpoints in Chapter 06. |
| Day 60 | Review Alembic review checklists before your first production migration. |

---

## Flashcards

Deck export: [`book/revision/05-python-sqlalchemy-alembic.tsv`](revision/05-python-sqlalchemy-alembic.tsv), cards `05-001` to `05-014`.

| # | Front | Back |
|---|---|---|
| 1 | What is an ORM? | A layer mapping Python objects to database rows. |
| 2 | Engine vs session? | The engine owns the connection pool; a session is a unit-of-work transaction scope. |
| 3 | `Mapped` vs `mapped_column`? | `Mapped[T]` declares the field type; `mapped_column(...)` configures the actual column. |
| 4 | `flush` vs `commit`? | `flush` sends changes within the transaction; `commit` makes them permanent. |
| 5 | What is the N+1 problem? | 1 query for parents plus N for their children. |
| 6 | `selectinload` vs `joinedload`? | `selectinload` = extra `IN` query for collections; `joinedload` = a JOIN for single related rows. |
| 7 | How do you filter NULL? | `column.is_(None)`. |
| 8 | What does Alembic track? | Applied migrations in the `alembic_version` table. |
| 9 | Why review `--autogenerate`? | It is a draft and misses renames/enums/some constraints. |
| 10 | Three phases of expand–contract? | Expand (nullable add), migrate (backfill), contract (enforce `NOT NULL`; drop the old column in a later release). |
| 11 | Why backfill in batches? | To avoid long locks and huge transactions on large tables. |
| 12 | What is keyset pagination? | Paging by the last `(created_at, id)` cursor instead of `OFFSET`. |
| 13 | What does `expire_on_commit=False` do? | Keeps loaded values usable after commit; avoids reloads/`DetachedInstanceError`. |
| 14 | What is optimistic locking? | A `version` column that rejects a write if the row changed since it was read (`StaleDataError`). |

---

## Quick reference

### Alembic commands

| Command | What it does |
|---|---|
| `alembic init -t async migrations` | Create the migrations folder |
| `alembic revision --autogenerate -m "msg"` | Draft a migration from model diffs |
| `alembic revision -m "msg"` | Create an empty migration by hand |
| `alembic upgrade head` | Apply all pending migrations |
| `alembic upgrade +1` | Apply the next one |
| `alembic downgrade -1` | Revert the last one |
| `alembic downgrade base` | Revert everything |
| `alembic current` | Show the applied revision |
| `alembic history` | Show the revision chain |
| `alembic heads` | Show the latest revision(s) |
| `alembic merge -m "msg" a b` | Merge two heads |

### Pool settings

| Setting | Meaning | Typical |
|---|---|---|
| `pool_size` | Persistent connections kept open | `10` |
| `max_overflow` | Extra connections allowed under load | `20` |
| `pool_pre_ping` | Validate a connection on checkout | `True` |
| `pool_recycle` | Recycle connections older than N seconds | `1800` |
| `pool_timeout` | Seconds to wait for a connection | `30` |

### Loader strategies

| Need | Strategy | Queries |
|---|---|---|
| Collection (one-to-many) | `selectinload(Task.comments)` | 2 |
| Single related row (many-to-one) | `joinedload(Task.owner)` | 1 |
| Nested | `.options(selectinload(Task.comments), joinedload(Task.owner))` | 2 |
| No loading (default) | lazy | 1 + N |

### Session lifecycle

| Action | Method |
|---|---|
| Begin | open `SessionLocal()` |
| Add | `session.add(obj)` |
| Send pending | `session.flush()` |
| Save | `session.commit()` |
| Discard | `session.rollback()` |
| Get by PK | `session.get(Task, id)` |
| Query | `session.scalars(select(Task))` |
| Close | `session.close()` or `with` |

### Query patterns

```text
Filter:        select(Task).where(Task.status == "todo")
NULL:          .where(Task.deleted_at.is_(None))
Order:         .order_by(Task.created_at.desc())
Limit page:    .limit(n).offset(m)
Eager load:    .options(selectinload(Task.comments))
Aggregate:     select(func.count(Comment.id))...
Join:          .outerjoin(Comment, Comment.task_id == Task.id)
```

### Model pattern

```python
class Thing(Base):
    __tablename__ = "things"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

### Migration pattern

```python
def upgrade() -> None:
    op.add_column("things", sa.Column("note", sa.String(255), nullable=True))

def downgrade() -> None:
    op.drop_column("things", "note")
```

---

## What just happened

You built a complete Python data layer:

- Configured a `uv` project with SQLAlchemy 2.0, Alembic, and a production-ready connection pool.
- Modeled `User`, `Task`, and `Comment` with `Mapped`/`mapped_column`, real foreign keys, indexes, and soft delete.
- Generated, **reviewed**, applied, and rolled back Alembic migrations.
- Can explain how multiple migration heads arise and the `alembic merge` path that joins them.
- Wrote 2.0-style `select()` queries and fixed the N+1 problem with eager loading.
- Wrapped queries in a repository with a context manager and added keyset pagination.
- Executed a three-step **expand → migrate → contract** change on a live-style table.
- Previewed Pydantic schemas and proved transactional test isolation with `pytest`.

The key lesson: **the ORM and migrations are tools for keeping Python and PostgreSQL honest with each other.** Model the data deliberately, review every migration, and never access a relationship in a loop that wasn't eagerly loaded.

## Next

Next chapter: [06 FastAPI Fundamentals](06-fastapi-fundamentals.md). You will turn this data layer into a real HTTP API: routes, request/response with the Pydantic schemas you previewed here, dependency-injected database sessions, error handling, and your first project — the Task Management API.

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [SQLAlchemy 2.0 ORM — Unified Tutorial](https://docs.sqlalchemy.org/en/20/tutorial/) | The official end-to-end ORM guide | Beginner–Intermediate |
| [SQLAlchemy 2.0 — ORM Querying Guide](https://docs.sqlalchemy.org/en/20/orm/queryguide/) | `select()`, loader strategies, relationships | Intermediate |
| [SQLAlchemy — Connection Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html) | Pool sizing, pre-ping, recycle | Intermediate |
| [Alembic — Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | revision, upgrade, downgrade | Beginner |
| [Alembic — Auto Generating Migrations](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) | What autogenerate can and cannot detect | Intermediate |
| [Pydantic v2 — Models](https://docs.pydantic.dev/latest/concepts/models/) | Schema validation and `from_attributes` | Beginner |
| [pytest — Fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) | Fixtures and setup/teardown | Beginner |
| [Use The Index, Luke!](https://use-the-index-luke.com/) | Why indexes and pagination strategies matter | Intermediate–Advanced |
