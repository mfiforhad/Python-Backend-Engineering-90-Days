# PROGRESS.md — Guided Course Tracker

| Resource | Link |
|---|---|
| Plan | [PLAN.md](PLAN.md) |
| Book index | [book/README.md](book/README.md) |
| Roadmap & reference | [Python-Backend-Engineering-90-Days.md](Python-Backend-Engineering-90-Days.md) |

## Current status

| Field | Value |
|---|---|
| Phase | Phase 2 — Core backend |
| Status | Review |
| Next action | Review `book/00-setup.md` through `book/04-postgresql-engineering.md`; then write `book/05-python-sqlalchemy-alembic.md` |
| Blockers | Docker runtime test pending (Docker Desktop not running in this session); 04 SQL was tested on a native PostgreSQL 18 cluster, not through Docker |

## Status legend

| Status | Meaning |
|---|---|
| Planned | Not started |
| Draft | Being written |
| Testing | Commands/exercises being verified |
| Review | Ready for user review |
| Done | Passed the definition of done |

## Phase 0 — Planning files

| Item | File | Status | Notes |
|---|---|---|---|
| Plan | `PLAN.md` | Done | Writing contract and phase plan |
| Tracker | `PROGRESS.md` | Done | This file |
| Book index | `book/README.md` | Done | Master index and conventions |
| Roadmap banner | `Python-Backend-Engineering-90-Days.md` | Done | One-line link to the guided course |

## Chapter status

| Phase | Chapter | File | Status | Words | Last updated | Notes |
|---|---|---|---|---|---|---|
| 1 | Setup | `book/00-setup.md` | Review | 6,401 | 2026-11-22 | Install and verify everything; Docker runtime check pending |
| 1 | Web Fundamentals | `book/01-web-fundamentals.md` | Review | 7,203 | 2026-11-22 | Internet, DNS, HTTP, REST; curl and local-server labs |
| 1 | Git & First Deployment | `book/02-git-and-first-deployment.md` | Review | 7,901 | 2026-11-22 | Git, GitHub PR, Render deploy, rollback; commands tested locally |
| 1 | SQL & Database Design | `book/03-sql-and-database-design.md` | Review | 8,798 | 2026-11-22 | ERD, DDL, constraints, joins, transactions, soft delete |
| 2 | PostgreSQL Engineering | `book/04-postgresql-engineering.md` | Review | 17,690 | 2026-11-23 | Types, advanced SQL, indexes, EXPLAIN, transactions, locks, operations, RLS |
| 2 | Python, SQLAlchemy, Alembic | `book/05-python-sqlalchemy-alembic.md` | Planned | 0 | — | Sync-first models and migrations |
| 2 | FastAPI Fundamentals | `book/06-fastapi-fundamentals.md` | Planned | 0 | — | CRUD, validation, sync sessions |
| 3 | Professional FastAPI | `book/07-professional-fastapi.md` | Planned | 0 | — | Structure, middleware, errors |
| 3 | Auth, Authorization, Security | `book/08-auth-authorization-security.md` | Planned | 0 | — | Passwords, JWT, RBAC, OWASP |
| 3 | Async Python & Concurrency | `book/09-async-python-concurrency.md` | Planned | 0 | — | Event loop, AsyncSession upgrade |
| 4 | Caching, Jobs, Messaging | `book/10-caching-jobs-messaging.md` | Planned | 0 | — | Redis, Celery, queues |
| 4 | Files, Email, Integrations, Search | `book/11-files-email-integrations-search.md` | Planned | 0 | — | Uploads, S3, webhooks, search |
| 4 | Testing & Code Quality | `book/12-testing-code-quality.md` | Planned | 0 | — | pytest, Playwright, CI checks |
| 4 | Deployment & DevOps | `book/13-deployment-devops.md` | Planned | 0 | — | Docker, Nginx, CI/CD |
| 4 | Observability | `book/14-observability.md` | Planned | 0 | — | Logs, metrics, traces, SLOs |
| 5 | Performance & Load Testing | `book/15-performance-load-testing.md` | Planned | 0 | — | Locust, k6, profiling |
| 5 | Database Scaling & HA | `book/16-database-scaling-ha.md` | Planned | 0 | — | Pools, replicas, partitioning |
| 5 | Disaster Recovery | `book/17-disaster-recovery.md` | Planned | 0 | — | Backups, PITR, drills |
| 5 | Advanced Architecture | `book/18-advanced-architecture.md` | Planned | 0 | — | Clean architecture, DDD |
| 5 | System Design & Distributed Systems | `book/19-system-design-distributed-systems.md` | Planned | 0 | — | CAP, sagas, trade-offs |
| 5 | Capstone Projects | `book/20-capstone-projects.md` | Planned | 0 | — | Projects 0–7 |
| 5 | Appendices | `book/appendices/` | Planned | 0 | — | Cheat sheet, glossary, deck |

## Phase 1 detailed checklists

### 00 — Setup

- [x] Outline approved
- [x] New terms table
- [x] Windows install steps for Python, uv, Git, VS Code, Docker, PostgreSQL
- [x] Verification commands with expected output
- [x] Terminal basics
- [x] Project folder and command conventions
- [x] Common Windows errors and fixes
- [x] Exercises with full solutions
- [x] Active recall questions
- [x] Spaced repetition schedule
- [x] Quick reference
- [x] Tested on Windows (Docker runtime commands pending Docker Desktop)
- [x] Markdown validated
- [ ] Reviewed

### 01 — Web Fundamentals

- [x] Outline approved
- [x] New terms table
- [x] “What happens when you type a URL” walkthrough
- [x] DNS, IP, TCP/UDP, HTTP, TLS explanations
- [x] Hands-on `curl` exercises with expected output
- [x] REST design walkthrough
- [x] Common errors and fixes
- [x] Exercises with full solutions
- [x] Active recall questions
- [x] Spaced repetition schedule
- [x] Quick reference
- [x] Tested on Windows (curl, DNS, TCP checks, local HTTP server)
- [x] Markdown validated
- [ ] Reviewed

### 02 — Git & First Deployment

- [x] Outline approved
- [x] New terms table
- [x] Install Git and configure identity
- [x] Create GitHub account and authenticate
- [x] First repo, commit, branch, push
- [x] Deploy Hello API with exact provider steps
- [x] Verify deployment with browser and `curl`
- [x] Common errors and fixes
- [x] Exercises with full solutions
- [x] Active recall questions
- [x] Spaced repetition schedule
- [x] Quick reference
- [x] Tested on Windows (local Git/uv/FastAPI; live GitHub push and Render deploy not executed)
- [x] Markdown validated
- [ ] Reviewed

### 03 — SQL & Database Design

- [x] Outline approved
- [x] New terms table
- [x] Start PostgreSQL with Docker Compose
- [x] Connect with `psql`
- [x] Create database, user, and first table
- [x] Explain every SQL clause used
- [x] CRUD and join walkthroughs with expected output
- [x] Schema design exercise for Task API
- [x] Common errors and fixes
- [x] Exercises with full solutions
- [x] Active recall questions
- [x] Spaced repetition schedule
- [x] Quick reference
- [x] Tested on Windows (SQL against PostgreSQL 18; Docker runtime not executed)
- [x] Markdown validated
- [ ] Reviewed

### 04 — PostgreSQL Engineering

- [x] Outline approved
- [x] New terms table
- [x] Mental model: ACID, MVCC, WAL, planner, autovacuum
- [x] Data type choices and when to use them
- [x] Lab setup with additive, idempotent SQL
- [x] Advanced SQL: CTEs, recursive CTEs, window functions, LATERAL, FILTER, GROUPING SETS
- [x] Views, materialized views, triggers, upsert
- [x] Index types, partial, composite, covering, expression, GIN, BRIN
- [x] `EXPLAIN (ANALYZE, BUFFERS)` walkthroughs
- [x] Transactions, savepoints, isolation levels, lost updates
- [x] Row locks, `SKIP LOCKED`, advisory locks, deadlocks
- [x] Vacuum, bloat, autovacuum, transaction ID wraparound
- [x] Backups, restores, PITR, connection pooling
- [x] Roles, least privilege, RLS, SQL injection
- [x] Common errors and fixes
- [x] Exercises with full solutions
- [x] Active recall questions
- [x] Spaced repetition schedule
- [x] Quick reference
- [x] Tested on Windows (native PostgreSQL 18; Docker runtime not executed)
- [x] Markdown validated
- [ ] Reviewed

## Verification log

| Date | Check | Expected | Actual | Status |
|---|---|---|---|---|
| 2026-11-22 | Phase 0 files created | `PLAN.md`, `PROGRESS.md`, `book/README.md` exist | All three files exist | Done |
| 2026-11-22 | Roadmap banner added | One-line link to `book/README.md` | Banner present before “The promise of this book” | Done |
| 2026-11-22 | Markdown structure | Balanced details/fences; valid anchors | Details 173/173; fences 526; local links valid | Done |
| 2026-11-22 | `book/00-setup.md` structure | Balanced details/fences; no TODOs | Details 18/18; fences 172; H2 18; H3 47; no TODO | Done |
| 2026-11-22 | Setup commands (non-Docker) | Versions and outputs match | Python 3.13.7, uv 0.12.7, Git 2.50.1, VS Code 1.147.0, psql 18.1, curl 8.14.1, winget 1.29.380 | Done |
| 2026-11-22 | `uv init --vcs none` and starter command | Project created; `uv run hello-backend` prints greeting | `Hello from hello-backend!` | Done |
| 2026-11-22 | Docker Compose file | Valid Compose syntax | `docker compose config` valid; host `5433` → container `5432` | Done |
| 2026-11-22 | Docker runtime | `docker compose up -d` starts `db` | Not run; Docker Desktop engine unavailable in this session | Partial |
| 2026-11-22 | `book/00-setup.md` local links | No missing files or anchors | 0 problems | Done |
| 2026-11-22 | `book/01-web-fundamentals.md` structure | Balanced details/fences; no TODOs | Details 14/14; fences balanced; 1,561 lines; 7,203 words | Done |
| 2026-11-22 | Web fundamentals commands | DNS, TCP, HTTP, JSON, redirects, timing, local server | All tested; outputs match the chapter | Done |
| 2026-11-22 | `book/01-web-fundamentals.md` local links | No missing files or anchors | 0 problems | Done |
| 2026-11-22 | `book/02-git-and-first-deployment.md` structure | Balanced details/fences; no TODOs | Details 13/13; fences balanced; 1,947 lines; 7,901 words | Done |
| 2026-11-22 | Git, uv, and FastAPI commands | Init, pin, add, run, endpoints, env vars, `.gitignore`, tag, revert | All tested locally; outputs match the chapter | Done |
| 2026-11-22 | GitHub and Render deployment | `gh` commands, Render build/start settings, health check | Syntax and docs verified; live push/deploy not executed to avoid creating a repo | Partial |
| 2026-11-22 | `book/02-git-and-first-deployment.md` local links | No missing files or anchors | 0 problems | Done |
| 2026-11-22 | `book/03-sql-and-database-design.md` structure | Balanced details/fences; no TODOs | Details 17/17; fences balanced; 2,128 lines; 8,798 words | Done |
| 2026-11-22 | SQL schema and queries | DDL, seed data, joins, aggregates, constraints, transactions | All tested against PostgreSQL 18; outputs match | Done |
| 2026-11-22 | `book/03-sql-and-database-design.md` local links | No missing files or anchors | 0 problems | Done |
| 2026-11-23 | `book/04-postgresql-engineering.md` structure | Balanced details/fences; no TODOs | Details 30/30; fences 508 balanced; 4,195 lines; 17,690 words | Done |
| 2026-11-23 | PostgreSQL lab and examples | Types, advanced SQL, indexes, EXPLAIN, transactions, locks, operations, RLS | All tested against PostgreSQL 18; outputs match | Done |
| 2026-11-23 | `book/04-postgresql-engineering.md` local links | No missing files or anchors | 0 problems | Done |

## Session log

| Date | Work | Result |
|---|---|---|
| 2026-11-22 | Created planning files, book index, and roadmap banner | Phase 0 complete; awaiting review |
| 2026-11-22 | Validated Markdown and local links | Details 173/173, fences 526, links valid |
| 2026-11-22 | Wrote `book/00-setup.md` | 6,401 words; setup, verification, exercises, recall, reference |
| 2026-11-22 | Tested setup commands on Windows | All non-Docker checks pass; Compose syntax valid; runtime blocked by Docker Desktop |
| 2026-11-22 | Refined setup chapter | `uv init --vcs none`, host port `5433`, clearer errors and notes |
| 2026-11-22 | Wrote `book/01-web-fundamentals.md` | 7,203 words; URL journey, HTTP labs, REST contract, exercises, recall |
| 2026-11-22 | Tested web fundamentals labs | DNS, TCP, curl, JSON, redirects, timing, local server all verified |
| 2026-11-22 | Wrote `book/02-git-and-first-deployment.md` | 7,901 words; Git model, repo, PR, Render deploy, rollback, optional CI |
| 2026-11-22 | Tested Git/uv/FastAPI/deployment commands | Local endpoints, env vars, `.gitignore`, `uv sync --frozen --no-dev`, Render settings verified; live GitHub/Render steps not executed |
| 2026-11-22 | Wrote `book/03-sql-and-database-design.md` | 8,798 words; ERD, schema, seed data, joins, transactions, soft delete |
| 2026-11-22 | Tested SQL schema and queries | PostgreSQL 18 temp cluster; all DDL, queries, constraint errors, and rollbacks match |
| 2026-11-23 | Wrote `book/04-postgresql-engineering.md` | 17,690 words; mental model, advanced SQL, indexes, EXPLAIN, transactions, locks, operations, security |
| 2026-11-23 | Tested PostgreSQL lab and examples | Additive lab SQL, 100k seed, plans, isolation demos, deadlocks, roles, RLS, backups all verified |

## Next action

1. Review `book/00-setup.md`; run the Docker/PostgreSQL section with Docker Desktop open.
2. Review `book/01-web-fundamentals.md`; run the `curl` labs and the local server.
3. Review `book/02-git-and-first-deployment.md`; run the GitHub and Render steps with your own accounts.
4. Review `book/03-sql-and-database-design.md`; run the schema and queries in your Docker database.
5. Review `book/04-postgresql-engineering.md`; run the lab and examples in your Docker database.
6. Mark chapters as `Done` after review.
7. Write `book/05-python-sqlalchemy-alembic.md` following the same template.
8. Update this tracker before moving to `book/06-fastapi-fundamentals.md`.
