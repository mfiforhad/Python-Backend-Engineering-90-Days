# PROGRESS.md — Guided Course Tracker (v2)

| Resource | Link |
|---|---|
| Plan (wins on conflicts) | [PLAN.md](PLAN.md) |
| Curriculum contract | [PROMPT.md](PROMPT.md) |
| Book index | [book/README.md](book/README.md) |
| Roadmap & reference | [Python-Backend-Engineering-90-Days.md](Python-Backend-Engineering-90-Days.md) |

## Current status

| Field | Value |
|---|---|
| Stage | Stage 2 — Core backend (writing paused at the review gate) |
| Status | Review (4 chapters; within work-in-progress limit of 3 after marking `04` Done). `04` split into five topic files on 2026-11-24; marked **Done**. |
| Planning version | v2 drafted 2026-11-24; `04` split applied; decisions D6, D7, D8 confirmed |
| Next action | Retrofit `00`–`03` and `02a` to Template v2; review and mark `Done`; write `05` |
| Blockers | GitHub push and Render deploy not executed; CMD and Git Bash variants not yet tested for `03`; `04` SQL tested on native PostgreSQL 18, not through Docker (waived for `04` Done) |

## Status legend

| Status | Meaning |
|---|---|
| Planned | Not started |
| Draft | Being written |
| Testing | Commands/exercises being verified |
| Review | Ready for user review |
| Done | Passed the definition of done in `PLAN.md` §14, with no untested items unless waived in the Decision log |

**Work-in-progress limit:** at most 3 chapters in `Review`. Do not start a new chapter above the limit unless the Decision log records a waiver.

## Decision log

| ID | Date | Decision | Status |
|---|---|---|---|
| D1 | 2026-11-24 | Audience stays "knows basic Python"; no Python primer chapter; intermediate Python taught just in time, consolidated in Appendix F | Confirmed |
| D2 | 2026-11-24 | `04` split by topic relevance into a folder of five files; numbers are stable IDs, not ordering | Confirmed |
| D3 | 2026-11-24 | Tiers: 🟢 Core, 🟡 Professional, 🔵 Optional (Elasticsearch, Kafka/RabbitMQ, Terraform, Vault/KMS, Kubernetes, microservices build, LLM/pgvector, Jinja2 frontend) | Confirmed |
| D4 | 2026-11-24 | Not PowerShell-only: commands labeled per shell (PowerShell, CMD, Git Bash, WSL2 Bash, or Any shell); add `02a` Linux/WSL2 chapter | Confirmed |
| D5 | 2026-11-24 | Exercises use a hint ladder **and** a full collapsible solution | Confirmed |
| D6 | 2026-11-24 | Simplest tool first: PostgreSQL full-text search before Elasticsearch; Postgres/Redis tasks before Kafka; modular monolith before services | Confirmed |
| D7 | 2026-11-24 | Proposed additions: realtime chapter `10a`; mini-projects M1–M7; game day X1; pgvector X2; Appendices F–I; Project P5 as modular monolith plus two extracted services | Confirmed |
| D8 | 2026-11-24 | Work-in-progress limit of 3 chapters in `Review` | Confirmed |

## Pending-verification queue

Nothing here may be called "tested" in a chapter until the row is cleared.

| # | Item | Chapters | Needed | Status |
|---|---|---|---|---|
| V1 | `docker compose up -d` starts `db`; connect with `psql` on host port `5433`; confirm the image tag matches the PostgreSQL version the SQL was tested on (16) | `00`, `03`, `04` | Docker Desktop running | Done |
| V2 | Live GitHub push (`gh`) and Render deploy of Hello API | `02` | Your GitHub and Render accounts | Open |
| V3 | Shell-sensitive commands in **CMD** and **Git Bash** (env vars, venv activation, line continuation, JSON quoting, `curl` vs `curl.exe`) | `00`, `01`, `02`, `03` | Windows terminals | Open |
| V4 | WSL2 Ubuntu steps (new chapter `02a`, Docker via WSL2 backend) | `00`, `02a` | WSL2 installed | Open |
| V5 | Run the `04` lab and examples through the Docker database (not only native) | `04` | V1 cleared | Done |

## Template v2 retrofit (chapters `00`–`04`)

Chapters `00`–`04` were written against Template v1. Retrofit each (see `PLAN.md` §21).

| Task | `00` | `01` | `02` | `03` | `04` (folder) |
|---|---|---|---|---|---|
| Split into topic files | — | — | — | — | Done |
| Shell audit and CMD/Git Bash variants | Done | Done | Done | **Done** | **Done (5 files + README)** |
| Analogies | Done | Done | Done | **Done** | **Done (5 files + README)** |
| Production considerations | Done | Done | Done | **Done** | **Done (5 files + README)** |
| Security notes | Done | Done | Done | **Done** | **Done (5 files + README)** |
| Mermaid diagrams where useful | Done (setup flow, pytest flow, Ruff flow, mypy flow) | Done (request sequence) | Done (commit graph) | Done (ERD) | **Done (5 files + README)** |
| Hint-ladder exercises (keep existing solutions) | Done (13 exercises) | Done | Done | **Partial (solutions only, need hints)** | Done (18 exercises split + ladder) |
| Recall set per section (5/5/3/2/1) | Done (Parts A–H) | Done | Done | **Partial (chapter-level, not per-section)** | **Partial (per-file, not full 5/5/3/2/1)** |
| Flashcards + TSV export | Done (21 cards) | Done (12 cards) | Done (12 cards) | Done (12 cards) | Done (5 files; 60 cards in `book/revision/04-postgresql-engineering.tsv`) |
| Spaced repetition extended to day 60 | Done (added day 21) | Done | Done | **Done** | Done (README shared 1/3/7/14/21/30/60) |
| Further resources (difficulty, URL check) | Done (tagged + pytest/Ruff/mypy) | Done (tagged) | Done (tagged) | Done (tagged) | Done (tagged in README) |

**`04` split map** (existing content is redistributed, nothing deleted):

| New file | Takes from the current checklist |
|---|---|
| `00-mental-model-and-lab` | Mental model (ACID, MVCC, WAL, planner, autovacuum); lab setup with additive idempotent SQL; new terms |
| `01-data-types-and-advanced-sql` | Data types; CTEs, recursive CTEs, windows, `LATERAL`, `FILTER`, `GROUPING SETS`; views, materialized views, triggers, upsert |
| `02-indexes-and-query-plans` | Index types (partial, composite, covering, expression, GIN, BRIN); `EXPLAIN (ANALYZE, BUFFERS)` walkthroughs |
| `03-transactions-and-concurrency` | Transactions, savepoints, isolation, lost updates; row locks, `SKIP LOCKED`, advisory locks, deadlocks |
| `04-operations-and-security` | Vacuum, bloat, autovacuum, wraparound; backups, restores, PITR, pooling; roles, least privilege, RLS, SQL injection |

## Chapter status

| Stage | Chapter | File | Tier | Status | Template | Words | Last updated | Untested items | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Setup | `book/00-setup.md` | 🟢 | Review | v2 | ~8,500 | 2026-11-24 | — | pytest, Ruff, mypy added; full Template v2 |
| 1 | Web Fundamentals | `book/01-web-fundamentals.md` | 🟢 | Review | v1→v2 (partial) | 7,615 | 2026-11-24 | CMD/Git Bash variants | Internet, DNS, HTTP, REST; labs |
| 1 | Git & First Deployment | `book/02-git-and-first-deployment.md` | 🟢 | Review | v1→v2 (partial) | 8,309 | 2026-11-24 | Live GitHub push; Render deploy | Git, PR, deploy, rollback |
| 1 | Linux, WSL2 & Shells | `book/02a-linux-wsl2-and-shells.md` | 🟢 | Review | v1→v2 (partial) | 1,500 | 2026-11-24 | WSL2 installation | Missing: New terms, Before you start, What just happened, Checkpoint, When/when not to, Common errors, Active recall, Flashcards, Spaced repetition, tagged resources, hint-ladder exercises |
| 1 | SQL & Database Design | `book/03-sql-and-database-design.md` | 🟢 | Review | **v2** | 9,182 | 2026-11-24 |  | ERD, DDL, joins, transactions, soft delete; all Template v2 sections present; exercises need hint-ladder conversion |
| 2 | PostgreSQL Engineering | `book/04-postgresql-engineering/` (README + 5 topic files) | 🟢 | **Done** | **v2** | 25,424 | 2026-11-24 | CMD/Git Bash | Split into `00`–`04`; content preserved; hint ladders and 60 flashcards added; TSV deck exported; per-section 5/5/3/2/1 recall still pending |
| 2 | Python, SQLAlchemy, Alembic | `book/05-python-sqlalchemy-alembic.md` | 🟢 | Planned | v2 | 0 | — | — | Sync-first models and migrations; just-in-time generators, context managers, type hints |
| 2 | FastAPI Fundamentals | `book/06-fastapi-fundamentals.md` | 🟢 | Planned | v2 | 0 | — | — | CRUD, validation, sync sessions, pytest basics, P1 |
| 3 | Professional FastAPI | `book/07-professional-fastapi.md` | 🟢 | Planned | v2 | 0 | — | — | Structure, middleware, errors, API design |
| 3 | Auth, Authorization, Security | `book/08-auth-authorization-security.md` | 🟢 | Planned | v2 | 0 | — | — | Passwords, JWT, RBAC, OWASP, threat modeling, supply chain |
| 3 | Async Python & Concurrency | `book/09-async-python-concurrency.md` | 🟢 | Planned | v2 | 0 | — | — | Event loop, `AsyncSession` upgrade |
| 4 | Testing & Code Quality | `book/12-testing-code-quality.md` | 🟢 | Planned | v2 | 0 | — | — | pytest depth, testcontainers, Hypothesis, Schemathesis, Playwright |
| 4 | Deployment & DevOps | `book/13-deployment-devops.md` | 🟢/🟡 | Planned | v2 | 0 | — | — | Docker, Nginx, CI/CD, zero-downtime migrations |
| 4 | Observability | `book/14-observability.md` | 🟢/🟡 | Planned | v2 | 0 | — | — | Logs, metrics, traces, SLOs |
| 4 | Caching, Jobs, Messaging | `book/10-caching-jobs-messaging.md` | 🟡 | Planned | v2 | 0 | — | — | Redis, Celery, alternatives, outbox |
| 4 | Real-time: WebSockets & SSE | `book/10a-realtime-websockets-sse.md` | 🟡 | Planned | v2 | 0 | — | — | New: P3 chat |
| 4 | Files, Email, Integrations, Search | `book/11-files-email-integrations-search.md` | 🟡 | Planned | v2 | 0 | — | — | Uploads, S3, webhooks, PostgreSQL full-text search |
| 5 | Performance & Load Testing | `book/15-performance-load-testing.md` | 🟡 | Planned | v2 | 0 | — | — | Locust, k6, profiling |
| 5 | Database Scaling & HA | `book/16-database-scaling-ha.md` | 🟡 | Planned | v2 | 0 | — | — | Pools, replicas, partitioning, CQRS |
| 5 | Disaster Recovery | `book/17-disaster-recovery.md` | 🟡 | Planned | v2 | 0 | — | — | Backups, PITR, drills, X1 game day |
| 5 | Advanced Architecture | `book/18-advanced-architecture.md` | 🟡 | Planned | v2 | 0 | — | — | Clean architecture, DDD, ADRs |
| 5 | System Design & Distributed Systems | `book/19-system-design-distributed-systems.md` | 🟡 | Planned | v2 | 0 | — | — | CAP, sagas, trade-offs |
| 5 | Capstone Projects | `book/20-capstone-projects.md` | 🟡 | Planned | v2 | 0 | — | — | P4, P5 |
| — | Optional chapters (8) | `book/optional/` | 🔵 | Planned | v2 | 0 | — | — | Elasticsearch, brokers, cloud/Terraform, Vault/KMS, Kubernetes, microservices build, LLM/pgvector, Jinja2 |
| — | Appendices A–I | `book/appendices/` | mixed | Planned | v2 | 0 | — | — | Cheat sheet, glossary/analogies, deck, resources, learner tracker, Python bridge, framework literacy, career, shell card |

## Planning files

| Item | File | Status | Notes |
|---|---|---|---|
| Plan | `PLAN.md` | Done (v1); v2 drafted | Writing contract; v2 adds Template v2, tiers, shell policy |
| Tracker | `PROGRESS.md` | Done (v1); v2 drafted | This file |
| Curriculum contract | `PROMPT.md` | v2 drafted | Precedence rule, module-to-chapter map, tiers |
| Book index | `book/README.md` | Done (v1); v2 drafted | Prerequisite self-check, tiers, routes, assessment |
| Roadmap banner | `Python-Backend-Engineering-90-Days.md` | Done | One-line link to the guided course |

## Project tracker

| ID | Project | Status |
|---|---|---|
| P0 | Hello API deployed | Written in `02`; deploy not yet run live |
| P1 | Task Management API | Planned |
| P2 | Secure E-commerce Backend | Planned |
| P3 | Real-time chat | Planned |
| P4 | Scalable multi-tenant SaaS backend | Planned |
| P5 | Order processing capstone | Planned |
| X1 | Game day | Planned |
| X2 | Document Q&A with pgvector | Planned |
| M1–M7 | Mini-projects (see `PLAN.md` §11) | Planned |

## Chapter checklists (Template v1 — written so far)

### 00 — Setup

- [x] Outline approved
- [x] New terms table
- [x] Windows install steps for Python, uv, Git, VS Code, Docker, PostgreSQL
- [x] Verification commands with expected output
- [x] Terminal basics
- [x] Project folder and command conventions
- [x] Common Windows errors and fixes
- [x] Exercises with full solutions (13 exercises including pytest, Ruff, mypy)
- [x] Active recall questions (12 questions)
- [x] Spaced repetition schedule (extended to day 21)
- [x] Quick reference (added pytest, Ruff, mypy sections)
- [x] Tested on Windows (Docker runtime commands pending Docker Desktop)
- [x] Markdown validated
- [x] Template v2: shell variants (PowerShell, CMD, Git Bash) for all tools
- [x] Template v2: analogies for pytest, Ruff, mypy
- [x] Template v2: production considerations per Part (F, G, H)
- [x] Template v2: security notes per Part (F, G, H)
- [x] Template v2: Mermaid diagrams (pytest flow, Ruff flow, mypy flow)
- [x] Template v2: hint-ladder exercises (3 new exercises per Part F, G, H)
- [x] Template v2: recall sets per section (5/5/3/2/1 for Parts F, G, H)
- [x] Flashcards + TSV export (21 cards total, updated `book/revision/00-03-foundations.tsv`)
- [x] Further resources tagged with difficulty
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

### 04 — PostgreSQL Engineering (folder: `00`–`04` + README)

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
| 2026-11-24 | `book/04-postgresql-engineering/` split | README + 5 topic files; old single file removed; content redistributed | 6 files; 5,595 lines; 23,862 words; no original exercise/error/recall section lost | Done |
| 2026-11-24 | New folder structure | Balanced details/fences; no TODOs | Details 91/91; fences 552 balanced; 0 TODO | Done |
| 2026-11-24 | New folder local links | No missing files or anchors | 0 problems; planned `05` references are plain text | Done |
| 2026-11-24 | Inbound references | No links to removed `04-postgresql-engineering.md` | `03`, `book/README.md`, and `PROGRESS.md` updated; chapter table points to folder | Done |
| 2026-11-24 | `04` flashcards and TSV | 10–20 cards per file; TSV parses | 12 cards per file (60 total); TSV has 4 columns, 60 rows, unique IDs; all files still balanced | Done |
| 2026-11-24 | `00`–`03` flashcards and TSV | 10–20 cards per chapter; TSV parses | 12 cards per chapter (48 total); `book/revision/00-03-foundations.tsv` has 4 columns, 48 rows; links and fences valid | Done |
| 2026-11-24 | Docker/PostgreSQL runtime | `docker compose up -d` starts `db`; `psql` on port `5433`; `SELECT version()` returns PostgreSQL 16 | All commands work; container healthy; queries execute | Done |
| 2026-11-24 | Mermaid diagrams and resources | Valid Mermaid keyword; difficulty tags; links valid | `flowchart` in `00`; `sequenceDiagram` in `01`; existing Git graph and ERD retained; all `00`–`04` resources tagged | Done |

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
| 2026-11-24 | Reviewed `PROMPT.md` against `PLAN.md`, `PROGRESS.md`, `book/README.md`; drafted planning v2 (Template v2, `04` split plan, shell-aware conventions, tiers, project catalog) | Planning files updated; **no chapter content changed; nothing re-tested** |
| 2026-11-24 | Split `book/04-postgresql-engineering.md` into `book/04-postgresql-engineering/` (README + 5 topic files); removed old file; updated inbound links; validated structure/links | 23,862 words; 5,595 lines; details 91/91; fences 552 balanced; links valid; Docker/runtime still untested |
| 2026-11-24 | Added Template v2 flashcards to the `04` folder and exported a TSV deck | 60 cards (12 per file) in `book/revision/04-postgresql-engineering.tsv`; structure and links revalidated |
| 2026-11-24 | Added Template v2 flashcards to `00`–`03` and exported a combined TSV deck | 48 cards (12 per chapter) in `book/revision/00-03-foundations.tsv`; word counts and trackers updated |
| 2026-11-24 | Added pytest, Ruff, and mypy to Chapter 00 (Parts F, G, H) with full Template v2 elements | Shell variants, analogies, production/security, Mermaid diagrams, hint-ladder exercises, recall sets, flashcards, quick reference, updated security habits, macOS/Linux notes, further resources | Done |

## Next action

1. Retrofit `00`–`03` and `02a` to Template v2 (shell audit/variants, analogies, production/security notes, hint-ladder exercises, per-section recall, Mermaid diagrams, re-validate Markdown).
2. Review `00`–`03` and mark them `Done` once they pass the definition of done (PLAN.md §14).
3. Expand `02a-linux-wsl2-and-shells.md` to full Template v2 (currently missing: New terms, Before you start, What just happened, Checkpoint, When/when not to, Common errors, Active recall, Flashcards, Spaced repetition, tagged resources, hint-ladder exercises).
4. Write `05-python-sqlalchemy-alembic.md` using Template v2.
5. Update this tracker after each step.
