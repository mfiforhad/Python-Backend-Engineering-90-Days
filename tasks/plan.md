# Implementation Plan: Chapter 05 — Python, SQLAlchemy, and Alembic

## Overview

Write `book/05-python-sqlalchemy-alembic.md` using Template v2 from the start. This is a Tier 🟢 Core chapter in Stage 2 — Core backend. The chapter teaches sync-first SQLAlchemy 2.0, sessions, relationships, eager loading, connection pooling, and Alembic migrations with the expand–contract pattern.

## Architecture Decisions

- **Sync-first:** Chapter uses `create_engine`, `Session`, `sessionmaker`, `def` endpoints. Async upgrade is Chapter 09.
- **Project structure:** Single `sqlalchemy-lab` demo project throughout the chapter (not the full Task API project from roadmap — that's Chapter 06).
- **Alembic init:** Use `-t async` template for future-proofing, but configure for sync in this chapter.
- **Repository pattern:** Include a minimal `TaskRepository` as a "Preview" section (formal layer in Chapter 07).
- **Pydantic schemas:** Include a preview in `schemas/` marked "Used in Chapter 06".
- **Testing:** Just-in-time pytest basics for verification, not a full testing chapter.
- **Shell matrix:** Every command labeled for PowerShell, CMD, Git Bash, WSL2, or Any shell.

## Task List

### Phase 1: Foundation — Project Setup and Configuration

- [ ] **Task 1: Create demo project structure and configuration files**
  - Description: Set up the `sqlalchemy-lab` uv project with all dependencies, config, and Alembic initialization.
  - Acceptance criteria:
    - [ ] `uv init sqlalchemy-lab --vcs none` creates project
    - [ ] All dependencies added: `sqlalchemy`, `alembic`, `psycopg`, `pydantic[email]`, `pydantic-settings`, `python-dotenv`, `pytest`, `pytest-asyncio`, `ruff`, `mypy`
    - [ ] `alembic init -t async migrations` runs successfully
    - [ ] `alembic.ini` and `migrations/env.py` configured for sync SQLAlchemy
    - [ ] `.env.example` and `.env` template with `DATABASE_URL`
    - [ ] `pyproject.toml` has correct `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]`
  - Verification:
    - [ ] `uv run python -c "import sqlalchemy, alembic, psycopg, pydantic; print('Imports OK')"`
    - [ ] `uv run alembic current` shows no migrations yet
    - [ ] `uv run ruff check .` passes
    - [ ] `uv run mypy app/` passes (after app/ created)
  - Dependencies: None
  - Files: `sqlalchemy-lab/` (new project), `pyproject.toml`, `alembic.ini`, `migrations/env.py`, `.env.example`
  - Estimated scope: M (3-5 files)

- [ ] **Task 2: Write core configuration and database modules**
  - Description: Create `app/core/config.py` (pydantic-settings), `app/db/base.py` (DeclarativeBase), `app/db/session.py` (engine + SessionLocal with production pool settings).
  - Acceptance criteria:
    - [ ] `config.py` loads `DATABASE_URL` from `.env` with validation
    - [ ] `base.py` defines `Base = DeclarativeBase()`
    - [ ] `session.py` creates engine with `pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`, `pool_recycle=1800`
    - [ ] `SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)`
    - [ ] All imports work without circular dependencies
  - Verification:
    - [ ] `uv run python -c "from app.core.config import settings; from app.db.session import engine, SessionLocal; print('Config OK')"`
    - [ ] `uv run mypy app/core/ app/db/` passes
  - Dependencies: Task 1
  - Files: `app/core/config.py`, `app/core/__init__.py`, `app/db/base.py`, `app/db/session.py`, `app/db/__init__.py`
  - Estimated scope: S (1-2 files each)

### Checkpoint: Foundation
- [ ] All imports work, ruff/mypy clean, Alembic configured
- [ ] Ready for model definitions

### Phase 2: Core — Models, Relationships, and Queries

- [ ] **Task 3: Define User, Task, Comment models with relationships**
  - Description: Create SQLAlchemy 2.0 models with `Mapped`/`mapped_column`, proper types, foreign keys, indexes, and bidirectional relationships.
  - Acceptance criteria:
    - [ ] `User` model: `id` (UUID), `email` (unique, indexed), `hashed_password`, `full_name`, `is_active`, `created_at`, `tasks` relationship
    - [ ] `Task` model: `id` (UUID), `owner_id` (FK → users, CASCADE), `title`, `description`, `status` (indexed), `created_at`, `updated_at`, `deleted_at` (for soft delete), `owner` + `comments` relationships, composite index on `(owner_id, status)`
    - [ ] `Comment` model: `id` (UUID), `task_id` (FK → tasks, CASCADE), `author_id` (FK → users), `content`, `created_at`, `task` + `author` relationships
    - [ ] All models use `UUID(as_uuid=True)`, `TIMESTAMPTZ` via `func.now()`, `NUMERIC` for any money fields
    - [ ] `__table_args__` with indexes where appropriate
  - Verification:
    - [ ] `uv run python -c "from app.models import User, Task, Comment; print('Models OK')"`
    - [ ] `uv run mypy app/models/` passes
  - Dependencies: Task 2
  - Files: `app/models/__init__.py`, `app/models/user.py`, `app/models/task.py`, `app/models/comment.py`
  - Estimated scope: M (3-5 files)

- [ ] **Task 4: Create first Alembic migration (create tables)**
  - Description: Generate and review the initial migration from models, then apply it to the database.
  - Acceptance criteria:
    - [ ] `alembic revision --autogenerate -m "create users tasks comments tables"` generates migration
    - [ ] Migration reviewed: correct types, nullability, defaults, indexes, FK constraints, CASCADE
    - [ ] `alembic upgrade head` applies successfully
    - [ ] `psql` verification: tables exist with correct columns, indexes, constraints
    - [ ] `alembic downgrade -1` rolls back cleanly
    - [ ] `alembic upgrade head` re-applies cleanly
  - Verification:
    - [ ] `uv run alembic history` shows the migration
    - [ ] `psql -c "\dt"` lists three tables
    - [ ] `psql -c "\d users"` shows correct schema
  - Dependencies: Task 3
  - Files: `migrations/versions/xxxx_create_tables.py`
  - Estimated scope: S (1-2 files)

- [ ] **Task 5: Write 2.0-style queries with eager loading**
  - Description: Demonstrate `select()`, `selectinload`, `joinedload`, and repository pattern preview.
  - Acceptance criteria:
    - [ ] Basic CRUD queries: create, read, update, soft delete (set `deleted_at`)
    - [ ] `selectinload(Task.comments)` for collections, `joinedload(Task.owner)` for many-to-one
    - [ ] `TaskRepository` class with context manager (`__enter__`/`__exit__`) for session management
    - [ ] Cursor pagination example (keyset pagination using `created_at` + `id`)
    - [ ] N+1 demonstration: show SQL echo with lazy load vs. eager load
  - Verification:
    - [ ] `uv run python app/main.py` runs demo queries and prints expected output
    - [ ] SQL echo shows correct number of queries (1 for eager, N+1 for lazy)
  - Dependencies: Task 4
  - Files: `app/repositories/__init__.py`, `app/repositories/task.py`, `app/main.py`
  - Estimated scope: M (3-5 files)

- [ ] **Task 6: Add Pydantic schemas preview**
  - Description: Create `schemas/` with `TaskCreate`, `TaskUpdate`, `TaskRead` for Chapter 06 preview.
  - Acceptance criteria:
    - [ ] `TaskCreate`: `title`, `description` (optional)
    - [ ] `TaskUpdate`: all fields optional
    - [ ] `TaskRead`: all fields including `id`, `owner_id`, `created_at`, `updated_at`, `status`
    - [ ] `Config.from_attributes = True` for ORM mode
    - [ ] Marked with callout: "Used in Chapter 06 (FastAPI Fundamentals)"
  - Verification:
    - [ ] `uv run python -c "from app.schemas.task import TaskCreate; print(TaskCreate(title='test').model_dump())"`
    - [ ] `uv run mypy app/schemas/` passes
  - Dependencies: Task 3
  - Files: `app/schemas/__init__.py`, `app/schemas/user.py`, `app/schemas/task.py`
  - Estimated scope: S (1-2 files)

### Checkpoint: Core Features
- [ ] Models, migrations, queries, and schemas all working
- [ ] Ready for advanced migration patterns

### Phase 3: Advanced — Migration Patterns and Exercises

- [ ] **Task 7: Demonstrate expand–contract migration pattern**
  - Description: Add a nullable column, backfill data, make it NOT NULL, then drop old column in subsequent migrations.
  - Acceptance criteria:
    - [ ] Migration 1: `add display_name nullable` + dual-write logic in app
    - [ ] Migration 2: backfill `display_name` from `email` in batches (10k rows)
    - [ ] Migration 3: `alter_column display_name nullable=False` + drop old column
    - [ ] Each migration reviewed for locking impact on large tables
    - [ ] `alembic upgrade head` and `downgrade -1` work at each step
  - Verification:
    - [ ] `uv run alembic history` shows 4 total migrations
    - [ ] `psql` verifies column transitions at each step
  - Dependencies: Task 4
  - Files: `migrations/versions/xxxx_add_display_name.py`, `xxxx_backfill_display_name.py`, `xxxx_make_display_name_not_null.py`
  - Estimated scope: M (3-5 files)

- [ ] **Task 8: Write all 10 exercises with hint ladders and full solutions**
  - Description: Create exercises matching the roadmap Part 5 exercises, each with hint ladder (Hint 1 → Hint 2 → Full solution).
  - Acceptance criteria:
    - [ ] Exercise 1: Add `deleted_at` column via migration + partial unique index
    - [ ] Exercise 2: Query tasks with comment counts in one round trip (subquery/join)
    - [ ] Exercise 3: Demonstrate N+1 with SQL echo, fix with `selectinload`
    - [ ] Exercise 4: Add `pool_pre_ping=True` and explain the problem it solves
    - [ ] Exercise 5: Data migration backfilling `slug` from `title`
    - [ ] Exercise 6: Create `CHECK` constraint via Alembic and verify in DB
    - [ ] Exercise 7: Repository method with cursor pagination
    - [ ] Exercise 8: Explain why `expire_on_commit=False` is useful in async web apps
    - [ ] Exercise 9: Add `version_id` column for optimistic locking
    - [ ] Exercise 10: Test that rolls back transaction after each test
    - [ ] Each exercise: Problem + acceptance criteria → Hint 1 (direction) → Hint 2 (specific approach) → Full solution (code + explanation + expected output + common wrong turns)
  - Verification:
    - [ ] All 10 exercises present in chapter
    - [ ] Solutions tested and produce expected output
  - Dependencies: Tasks 3-7
  - Files: Chapter content (exercises section)
  - Estimated scope: L (8+ files — will break into subtasks)

- [ ] **Task 9: Add Template v2 pedagogy sections**
  - Description: Write all required Template v2 sections beyond the step-by-step build.
  - Acceptance criteria:
    - [ ] **You are here** — assumptions and prerequisites
    - [ ] **What you will build** — concrete outcome
    - [ ] **Why it matters** — problem, explanation, analogy (real-estate agent for SQLAlchemy, renovation log for Alembic)
    - [ ] **New terms** — table of 15-20 terms with plain English + example
    - [ ] **Before you start** — installs, files, versions, shell to use
    - [ ] **Step-by-step build** — numbered actions with Mermaid diagram (project setup → models → migration → queries → repo)
    - [ ] **What just happened** — code/command explanation and internals
    - [ ] **Expected output** — real success signals
    - [ ] **Checkpoint** — verify before moving on (after each major section)
    - [ ] **When to use / when not to** — decision guide (sync vs async, repository pattern, raw SQL)
    - [ ] **Production considerations** — pool sizing, migration review, connection lifecycle
    - [ ] **Security notes** — SQL injection via raw SQL, password hashing preview, least privilege DB roles
    - [ ] **Common errors** — at least 3 with exact message, cause, fix
    - [ ] **Active recall** — 5 Basic, 5 Conceptual, 3 Coding, 2 Real-world, 1 Explain-to-child (16 total)
    - [ ] **Flashcards** — 12-15 cards exported to TSV
    - [ ] **Spaced repetition** — day 1/3/7/14/30/60 schedule
    - [ ] **Further resources** — official docs + 2-3 tutorials with difficulty tags
    - [ ] **Quick reference** — tables for pool settings, loader strategies, migration commands, model patterns
  - Verification:
    - [ ] All 19 Template v2 sections present
    - [ ] Markdown validation: balanced `details`, even fences, valid anchors, Mermaid renders
  - Dependencies: Tasks 1-8
  - Files: Chapter content
  - Estimated scope: L (will break into subtasks)

### Checkpoint: Complete
- [ ] Chapter passes all Definition of Done criteria (PLAN.md §14)
- [ ] PROGRESS.md updated with chapter status → Done

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Docker PostgreSQL not running | High | Verify `docker compose up -d` and `psql` connectivity before starting; documented in Chapter 00 |
| Alembic autogenerate misses changes | Medium | Explicitly require manual review step; show examples of what it misses (renames, CHECK constraints) |
| Shell command variants incomplete | Medium | Test every command in PowerShell, CMD, Git Bash; use matrix format |
| Chapter exceeds word count | Low | Split into sub-files if >9k words (but Chapter 05 is typically ~8k) |
| Markdown validation failures | Low | Run validation script after each major edit |

## Open Questions

None — all resolved in spec approval.