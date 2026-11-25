# Task List: Chapter 05 — Python, SQLAlchemy, and Alembic

## Phase 1: Foundation — Project Setup and Configuration

- [x] **Task 1: Create demo project structure and configuration files**
  - Acceptance criteria:
    - [x] `uv init sqlalchemy-lab --vcs none` creates project
    - [x] All dependencies added: `sqlalchemy`, `alembic`, `psycopg`, `pydantic[email]`, `pydantic-settings`, `python-dotenv`, `pytest`, `pytest-asyncio`, `ruff`, `mypy`
    - [x] `alembic init -t async migrations` runs successfully
    - [x] `alembic.ini` and `migrations/env.py` configured for sync SQLAlchemy
    - [x] `.env.example` and `.env` template with `DATABASE_URL`
    - [x] `pyproject.toml` has correct `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]`
  - Verification:
    - [x] `uv run python -c "import sqlalchemy, alembic, psycopg, pydantic; print('Imports OK')"`
    - [x] `uv run alembic current` shows no migrations yet
    - [x] `uv run ruff check .` passes
    - [x] `uv run mypy app/` passes (after app/ created)
  - Dependencies: None
  - Files: `sqlalchemy-lab/` (new project), `pyproject.toml`, `alembic.ini`, `migrations/env.py`, `.env.example`
  - Estimated scope: M

- [x] **Task 2: Write core configuration and database modules**
  - Acceptance criteria:
    - [x] `config.py` loads `DATABASE_URL` from `.env` with validation
    - [x] `base.py` defines `Base = DeclarativeBase()`
    - [x] `session.py` creates engine with `pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`, `pool_recycle=1800`
    - [x] `SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)`
    - [x] All imports work without circular dependencies
  - Verification:
    - [x] `uv run python -c "from app.core.config import settings; from app.db.session import engine, SessionLocal; print('Config OK')"`
    - [x] `uv run mypy app/core/ app/db/` passes
  - Dependencies: Task 1
  - Files: `app/core/config.py`, `app/core/__init__.py`, `app/db/base.py`, `app/db/session.py`, `app/db/__init__.py`
  - Estimated scope: S

## Checkpoint: Foundation
- [x] All imports work, ruff/mypy clean, Alembic configured
- [x] Ready for model definitions

## Phase 2: Core — Models, Relationships, and Queries

- [x] **Task 3: Define User, Task, Comment models with relationships**
  - Acceptance criteria:
    - [x] `User` model: `id` (UUID), `email` (unique, indexed), `hashed_password`, `full_name`, `is_active`, `created_at`, `tasks` relationship
    - [x] `Task` model: `id` (UUID), `owner_id` (FK → users, CASCADE), `title`, `description`, `status` (indexed), `created_at`, `updated_at`, `deleted_at` (for soft delete), `owner` + `comments` relationships, composite index on `(owner_id, status)`
    - [x] `Comment` model: `id` (UUID), `task_id` (FK → tasks, CASCADE), `author_id` (FK → users), `content`, `created_at`, `task` + `author` relationships
    - [x] All models use `UUID(as_uuid=True)`, `TIMESTAMPTZ` via `func.now()`, `NUMERIC` for any money fields
    - [x] `__table_args__` with indexes where appropriate
  - Verification:
    - [x] `uv run python -c "from app.models import User, Task, Comment; print('Models OK')"`
    - [x] `uv run mypy app/models/` passes
  - Dependencies: Task 2
  - Files: `app/models/__init__.py`, `app/models/user.py`, `app/models/task.py`, `app/models/comment.py`
  - Estimated scope: M

- [x] **Task 4: Create first Alembic migration (create tables)**
  - Acceptance criteria:
    - [x] `alembic revision --autogenerate -m "create users tasks comments tables"` generates migration
    - [x] Migration reviewed: correct types, nullability, defaults, indexes, FK constraints, CASCADE
    - [x] `alembic upgrade head` applies successfully
    - [x] `psql` verification: tables exist with correct columns, indexes, constraints
    - [x] `alembic downgrade -1` rolls back cleanly
    - [x] `alembic upgrade head` re-applies cleanly
  - Verification:
    - [x] `uv run alembic history` shows the migration
    - [x] `psql -c "\dt"` lists three tables
    - [x] `psql -c "\d users"` shows correct schema
  - Dependencies: Task 3
  - Files: `migrations/versions/0b293180dcaf_create_users_tasks_comments_tables.py`
  - Estimated scope: S

- [x] **Task 5: Write 2.0-style queries with eager loading**
  - Acceptance criteria:
    - [x] Basic CRUD queries: create, read, update, soft delete (set `deleted_at`)
    - [x] `selectinload(Task.comments)` for collections, `joinedload(Task.owner)` for many-to-one
    - [x] `TaskRepository` class with context manager (`__enter__`/`__exit__`) for session management
    - [x] Cursor pagination example (keyset pagination using `created_at` + `id`)
    - [x] N+1 demonstration: show SQL echo with lazy load vs. eager load
  - Verification:
    - [x] `uv run python src/sqlalchemy_lab/app/main.py` runs demo queries and prints expected output
    - [x] SQL echo shows correct number of queries (1 for eager, N+1 for lazy)
  - Dependencies: Task 4
  - Files: `src/sqlalchemy_lab/app/repositories/__init__.py`, `src/sqlalchemy_lab/app/repositories/task.py`, `src/sqlalchemy_lab/app/main.py`
  - Estimated scope: M

- [x] **Task 6: Add Pydantic schemas preview**
  - Acceptance criteria:
    - [x] `TaskCreate`: `title`, `description` (optional)
    - [x] `TaskUpdate`: all fields optional
    - [x] `TaskRead`: all fields including `id`, `owner_id`, `created_at`, `updated_at`, `status`
    - [x] `Config.from_attributes = True` for ORM mode
    - [x] Marked with callout: "Used in Chapter 06 (FastAPI Fundamentals)"
  - Verification:
    - [x] `uv run python -c "from sqlalchemy_lab.app.schemas.task import TaskCreate; print(TaskCreate(title='test').model_dump())"`
    - [x] `uv run mypy src/sqlalchemy_lab/app/schemas/` passes
  - Dependencies: Task 3
  - Files: `src/sqlalchemy_lab/app/schemas/__init__.py`, `src/sqlalchemy_lab/app/schemas/user.py`, `src/sqlalchemy_lab/app/schemas/task.py`, `src/sqlalchemy_lab/app/schemas/comment.py`
  - Estimated scope: S

## Checkpoint: Core Features
- [x] Models, migrations, queries, and schemas all working
- [x] Ready for advanced migration patterns

## Phase 3: Advanced — Migration Patterns and Exercises

- [x] **Task 7: Demonstrate expand–contract migration pattern**
  - Acceptance criteria:
    - [x] Migration 1: `add display_name nullable` + dual-write logic in app
    - [x] Migration 2: backfill `display_name` from `email` in batches (10k rows)
    - [x] Migration 3: `alter_column display_name nullable=False` + drop old column
    - [x] Each migration reviewed for locking impact on large tables
    - [x] `alembic upgrade head` and `downgrade -1` work at each step
  - Verification:
    - [x] `uv run alembic history` shows 4 total migrations
    - [x] `psql` verifies column transitions at each step
  - Dependencies: Task 4
  - Files: `migrations/versions/1586ffbcff99_add_display_name_nullable.py`, `40fbcc91d2de_backfill_display_name_from_email.py`, `2f4c78e13aeb_make_display_name_not_null.py`
  - Estimated scope: M

- [x] **Task 8: Write all 10 exercises with hint ladders and full solutions**
  - Acceptance criteria:
    - [x] Exercise 1: Add `deleted_at` column via migration + partial unique index
    - [x] Exercise 2: Query tasks with comment counts in one round trip (subquery/join)
    - [x] Exercise 3: Demonstrate N+1 with SQL echo, fix with `selectinload`
    - [x] Exercise 4: Add `pool_pre_ping=True` and explain the problem it solves
    - [x] Exercise 5: Data migration backfilling `slug` from `title`
    - [x] Exercise 6: Create `CHECK` constraint via Alembic and verify in DB
    - [x] Exercise 7: Repository method with cursor pagination
    - [x] Exercise 8: Explain why `expire_on_commit=False` is useful in async web apps
    - [x] Exercise 9: Add `version_id` column for optimistic locking
    - [x] Exercise 10: Test that rolls back transaction after each test
    - [x] Each exercise: Problem + acceptance criteria → Hint 1 (direction) → Hint 2 (specific approach) → Full solution (code + explanation + expected output + common wrong turns)
  - Verification:
    - [x] All 10 exercises present in chapter
    - [x] Solutions tested and produce expected output
  - Dependencies: Tasks 3-7
  - Files: Chapter content (exercises section)
  - Estimated scope: L

- [x] **Task 9: Add Template v2 pedagogy sections**
  - Acceptance criteria:
    - [x] **You are here** — assumptions and prerequisites
    - [x] **What you will build** — concrete outcome
    - [x] **Why it matters** — problem, explanation, analogy (real-estate agent for SQLAlchemy, renovation log for Alembic)
    - [x] **New terms** — table of 15-20 terms with plain English + example
    - [x] **Before you start** — installs, files, versions, shell to use
    - [x] **Step-by-step build** — numbered actions with Mermaid diagram (project setup → models → migration → queries → repo)
    - [x] **What just happened** — code/command explanation and internals
    - [x] **Expected output** — real success signals
    - [x] **Checkpoint** — verify before moving on (after each major section)
    - [x] **When to use / when not to** — decision guide (sync vs async, repository pattern, raw SQL)
    - [x] **Production considerations** — pool sizing, migration review, connection lifecycle
    - [x] **Security notes** — SQL injection via raw SQL, password hashing preview, least privilege DB roles
    - [x] **Common errors** — at least 3 with exact message, cause, fix
    - [x] **Active recall** — 5 Basic, 5 Conceptual, 3 Coding, 2 Real-world, 1 Explain-to-child (16 total)
    - [x] **Flashcards** — 12-15 cards exported to TSV
    - [x] **Spaced repetition** — day 1/3/7/14/30/60 schedule
    - [x] **Further resources** — official docs + 2-3 tutorials with difficulty tags
    - [x] **Quick reference** — tables for pool settings, loader strategies, migration commands, model patterns
  - Verification:
    - [x] All 19 Template v2 sections present
    - [x] Markdown validation: balanced `details`, even fences, valid anchors, Mermaid renders
  - Dependencies: Tasks 1-8
  - Files: Chapter content
  - Estimated scope: L

## Checkpoint: Complete
- [x] Chapter passes all Definition of Done criteria (PLAN.md §14)
- [x] PROGRESS.md updated with chapter status → Done