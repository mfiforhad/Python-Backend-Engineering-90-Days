# PROGRESS.md — Guided Course Tracker (v2)

| Resource | Link |
|---|---|
| Plan (wins on conflicts) | [PLAN.md](PLAN.md) |
| Curriculum contract | [PROMPT.md](PROMPT.md) |
| Book index | [book/README.md](book/README.md) |
| Archival roadmap (not canonical) | [Python-Backend-Engineering-90-Days.md](Python-Backend-Engineering-90-Days.md) |

## Current status

| Field | Value |
|---|---|
| Stage | Stage 2 — Core backend |
| Status | **Review** for `00`, `01`, `02`, `02a`, `03`, `04`. V7 and V8 passed on PostgreSQL 19.0; `04` is ready for user sign-off and remains Review until then. Do **not** start `06` until review is signed off. |
| Planning version | v2; `04` remediation tracked in `TODO.md` Phase 7 (2026-11-27) |
| Next action | Request user verification of the six Review chapters. V7/V8 are done; do not re-run the destructive reset unless the schema changes. |
| Blockers | User sign-off on the six Review chapters. |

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
| D9 | 2026-11-25 | Audit remediation: hard Template v2 failures + polish; trim `00` Part F–H to install/verify; move `02` CI and trim `01` advanced frontend; status Review then Done | Completed (Review) |
| D10 | 2026-11-25 | Temporary waiver of the 3-chapter Review limit: `00`, `01`, `02`, `02a`, `03` enter Review together after audit remediation, pending user sign-off | Active |
| D11 | 2026-11-27 | PostgreSQL 19 is the primary baseline. Docker Compose uses `postgres:19`. PostgreSQL 16 compatibility is documented separately; it is not the baseline. Native installation uses 19 only when a reliable Windows `winget` package exists, otherwise 17 is an explicitly labeled fallback. | Confirmed |
| D12 | 2026-11-27 | `04` moves from Done to Review for a full audit: part labels, correctness, promised labs (exclusion constraints, M3/M4), Template v2 gaps, and PG19 re-verification. | Active |
| D13 | 2026-11-27 | `Python-Backend-Engineering-90-Days.md` is archival. Its PostgreSQL 16 references are not updated; the chapter files are canonical. | Confirmed |

## Pending-verification queue

Nothing here may be called "tested" in a chapter until the row is cleared.

| # | Item | Chapters | Needed | Status |
|---|---|---|---|---|
| V1 | `docker compose up -d` starts `db`; connect with `psql` on host port `5433`; confirm the image tag matches the PostgreSQL version the SQL was tested on (19) | `00`, `03`, `04`, `05` | Docker Desktop running | Done (historical 16 run); PG19 re-check in V7 |
| V2 | Live GitHub push (`gh`) and Render deploy of Hello API | `02` | Your GitHub and Render accounts | Done |
| V3 | Shell-sensitive commands in **CMD** and **Git Bash** (env vars, venv activation, line continuation, JSON quoting, `curl` vs `curl.exe`) | `00`, `01`, `02`, `03` | Windows terminals | Done |
| V4 | WSL2 Ubuntu steps (new chapter `02a`, Docker via WSL2 backend) | `00`, `02a` | WSL2 installed | Done |
| V5 | Run the `04` lab and examples through the Docker database (not only native) | `04` | V1 cleared | Done (PostgreSQL 16); superseded by V7 on PostgreSQL 19 |
| V6 | Re-run commands changed during audit remediation (WSL2/shell, curl, SQL, Git/deploy) | `00`, `01`, `02`, `02a`, `03` | Windows terminals, WSL2, Docker, GitHub/Render | Pending — NOT YET RUN |
| V7 | Re-run the `04` lab on `postgres:19`: recreate the volume, create `taskapi` and load the chapter 03 schema/seed, run `sql/04-lab.sql` twice, verify D1/D5/E2/E8/E9/J2/J3, C8, M3, M4 | `04` | Docker Desktop, PostgreSQL 19 image | Done (PostgreSQL 19.0) — lab idempotent; all listed checks passed; E2/J2 text corrected |
| V8 | Recompute hard-coded counts and run all 25 `04` exercises on PostgreSQL 19 | `04` | V7 cleared | Done (2026-12-01) — D3/D4/D6/D7/D8 and G3/G4 matched; all 25 exercises run; fixed E4 `Heap Fetches`, Ex2 repeatability, J2 no-setting wording, and Git Bash path handling |

## Template v2 retrofit (chapters `00`–`04` + `02a`)

> **Audit note (2026-11-27):** The "Done" cells below are **stale and under correction**. A direct audit found missing sections/topics, part-label drift, incorrect expected outputs, recall-format drift, missing day 60, and flashcard/TSV mismatches in `00`–`04`/`02a`. The `04` column is being corrected under `TODO.md` Phase 7. Treat `TODO.md` as the active worklist; do not cite this table as verified until the audit is complete.

Chapters `00`–`04` were written against Template v1. Retrofit each (see `PLAN.md` §21). `02a` was partial v1, now expanded to full v2.

| Task | `00` | `01` | `02` | `03` | `02a` | `04` (under remediation) |
|---|---|---|---|---|---|---|
| Split into topic files | — | — | — | — | — | Done |
| Shell audit and CMD/Git Bash variants | Done | Done | Done | Done | Done | **Done (Any shell + CMD/Git Bash)** |
| Analogies | Done | Done | Done | Done | Done | **Done (5/6/6/7/7)** |
| Production considerations | Done | Done | Done | Done | Done | **Done (5 files + README)** |
| Security notes | Done | Done | Done | Done | Done | **Done (5 files + README)** |
| Mermaid diagrams where useful | Done (setup flow) | Done (request sequence) | Done (commit graph) | Done (ERD) | Done (WSL2 arch, FS, SSH, psql-manager) | **Done (5 files + README)** |
| Hint-ladder exercises (keep existing solutions) | Done | Done | Done | Done | Done | **Done (5th `00` exercise; idempotent SQL)** |
| Recall set per section (5/5/3/2/1) | Done (Parts A–E) | Done | Done | Done | Done | **Done (per-file sets)** |
| Flashcards + TSV export | Done (12 cards) | Done (20 cards) | Done (12 cards) | Done (16 cards) | Done (12 cards) | **Done (63 cards; TSV synced)** |
| Spaced repetition extended to day 60 | Done (Day 60) | Done | Done | Done | Done | **Done (Day 60)** |
| Further resources (difficulty, URL check) | Done (tagged) | Done (tagged) | Done (tagged) | Done (tagged) | Done (tagged) | **Done (38 URLs HTTP 200)** |
| What just happened | Done | Done | Done | Done | Done | **Done (README)** |
| When to use / when not to | Done | Done | Done | Done | Done | **Done (README)** |
| Common errors and fixes | Done | Done | Done | Done | Done | **In progress** |
| Active recall (per-part + chapter) | Done | Done | Done | Done | Done | **In progress** |
| Quick reference | Done | Done | Done | Done | Done | **Done (5 files + README)** |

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
| 1 | Setup | `book/00-setup.md` | 🟢 | **Review** | v2 | ~9,600 | 2026-11-25 | Audit-remediation commands; see V6 | Setup + verification; toolchain primers moved to `book/optional/`; 12 cards |
| 1 | Web Fundamentals | `book/01-web-fundamentals.md` | 🟢 | **Review** | v2 | ~10,700 | 2026-11-25 | Audit-remediation commands; see V6 | Internet, DNS, HTTP, REST, caching, rate limits, RFC 9457, real-time choices; labs |
| 1 | Git & First Deployment | `book/02-git-and-first-deployment.md` | 🟢 | **Review** | v2 | ~16,600 | 2026-11-25 | Audit-remediation commands; see V6 | Git, PR, deploy, rollback; CI lab moved to `book/optional/`; 20 cards |
| 1 | Linux, WSL2 & Shells | `book/02a-linux-wsl2-and-shells.md` | 🟢 | **Review** | v2 | ~6,500 | 2026-11-25 | Audit-remediation commands; see V6 | Users/groups, processes/signals, networking, env/`PATH`, pipes, CRLF/`.gitattributes`, Docker permissions; 16 cards |
| 1 | SQL & Database Design | `book/03-sql-and-database-design.md` | 🟢 | **Review** | **v2** | ~13,100 | 2026-11-25 | Audit-remediation commands; see V6 | ERD, DDL, joins, transactions, BCNF, audit columns, production/security; 12 cards |
| 2 | PostgreSQL Engineering | `book/04-postgresql-engineering/` (README + 5 topic files) | 🟢 | **Review** | **v2** | 38,710 | 2026-12-01 | V7/V8 done; ready for sign-off | PostgreSQL 19 baseline; structure, correctness, C8/M3/M4 labs, production/security, recall, analogies, 63-card deck, hard-coded counts, and 25-exercise sweep updated |
| 2 | Python, SQLAlchemy, Alembic | `book/05-python-sqlalchemy-alembic.md` | 🟢 | **Done** | v2 | ~10,800 | 2026-11-25 | — | Sync-first 2.0 models, eager loading (N+1 6→2), pool settings, Alembic expand–contract (4 migrations), repository + keyset pagination, Pydantic preview, pytest rollback; lab `sqlalchemy-lab/` verified end-to-end |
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
- [x] Practice: 5 setup exercises with hint ladders and full solutions
- [x] Active recall questions per part (16-question sets)
- [x] Spaced repetition schedule (day 1/3/7/14/30/60)
- [x] Quick reference (terminal, Python/uv, Git, Docker/PostgreSQL, psql, curl)
- [x] Tested on Windows (Docker runtime commands pending Docker Desktop)
- [x] Markdown validated
- [x] Template v2: shell variants (PowerShell, CMD, Git Bash) for all tools
- [x] Template v2: analogies for core setup concepts
- [x] Template v2: production considerations per Part (A–D)
- [x] Template v2: security notes per Part (A–D)
- [x] Template v2: Mermaid diagram (setup flow)
- [x] Template v2: hint-ladder exercises (5 setup exercises)
- [x] Template v2: recall sets per section (Parts A–E)
- [x] Flashcards + TSV export (12 cards, synced with `book/revision/00-03-foundations.tsv`)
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
- [x] Per-file recall sets (5 Basic + 5 Conceptual + 3 Coding + 2 Real-world + 1 Explain-to-child)
- [x] Tested on Windows (Docker via WSL2 backend; native PostgreSQL 18 verified)
- [x] Markdown validated
- [x] Re-baseline on PostgreSQL 19 (Docker `postgres:19`; native 19 only if a reliable winget package exists, otherwise 17 as an explicitly labeled fallback)
- [x] Fix Part labels: `00` C→B; `01` B→C; rename subsections and checkpoints
- [x] Remove `00` duplicate tail; consolidate common errors; add a 5th exercise
- [x] Fix correctness: `-U taskapi`→`-U app`; D1/D5; E2/E8/E9/E10; H1/H7; J2 counts/reset/superuser; `pgaudit`
- [x] Add promised labs: `01` exclusion constraints; `03` M3 double-booking and M4 ledger
- [x] Add `## Production considerations` and `## Security notes` to all five files
- [x] Rewrite `00` recall set around ACID/MVCC/WAL/planner/autovacuum; add Day 60 to all files
- [x] Sync flashcards/TSV counts and README claims
- [x] Re-run the `04` lab on PostgreSQL 19 and update expected outputs; see V7
- [x] Recompute hard-coded counts and run all 25 `04` exercises; see V8
- [x] Markdown/link/URL validation after edits
- [ ] Reviewed / signed off

## Verification log

| Date | Check | Expected | Actual | Status |
|---|---|---|---|---|
| 2026-11-22 | Phase 0 files created | `PLAN.md`, `PROGRESS.md`, `book/README.md` exist | All three files exist | Done |
| 2026-11-22 | Roadmap banner added | One-line link to `book/README.md` | Banner present before "The promise of this book" | Done |
| 2026-11-22 | Markdown structure | Balanced details/fences; valid anchors | Details 173/173; fences 526; local links valid | Done |
| 2026-11-22 | `book/00-setup.md` structure | Balanced details/fences; no TODOs | Details 18/18; fences 172; H2 18; H3 47; no TODO | Done |
| 2026-11-22 | Setup commands (non-Docker) | Versions and outputs match | Python 3.13.7, uv 0.12.7, Git 2.50.1, VS Code 1.147.0, psql 18.1, curl 8.14.1, winget 1.29.380 | Done |
| 2026-11-22 | `uv init --vcs none` and starter command | Project created; `uv run hello-backend` prints greeting | `Hello from hello-backend!` | Done |
| 2026-11-22 | Docker Compose file | Valid Compose syntax | `docker compose config` valid; host `5433` → container `5432` | Done |
| 2026-11-22 | Docker runtime | `docker compose up -d` starts `db` | Not run; Docker Desktop engine unavailable in this session | Partial |
| 2026-11-24 | Docker runtime (WSL2 backend) | `docker compose up -d` starts `db`; `psql` on port 5433 | Container healthy; PostgreSQL 16; gateway IP 172.18.48.1 works | Done |
| 2026-11-22 | `book/00-setup.md` local links | No missing files or anchors | 0 problems | Done |
| 2026-11-22 | `book/01-web-fundamentals.md` structure | Balanced details/fences; no TODOs | Details 14/14; fences balanced; 1,561 lines; 7,203 words | Done |
| 2026-11-22 | Web fundamentals commands | DNS, TCP, HTTP, JSON, redirects, timing, local server | All tested; outputs match the chapter | Done |
| 2026-11-22 | `book/01-web-fundamentals.md` local links | No missing files or anchors | 0 problems | Done |
| 2026-11-22 | `book/02-git-and-first-deployment.md` structure | Balanced details/fences; no TODOs | Details 13/13; fences balanced; 1,947 lines; 7,901 words | Done |
| 2026-11-22 | Git, uv, and FastAPI commands | Init, pin, add, run, endpoints, env vars, `.gitignore`, tag, revert | All tested locally; outputs match the chapter | Done |
| 2026-11-24 | GitHub and Render deployment | `gh repo create`, push, Render dashboard deploy | https://github.com/mfiforhad/task-api; /health returns 200 | Done |
| 2026-11-24 | Shell variant audit (V3) | CMD and Git Bash equivalents for env vars, venv, line continuation, JSON, curl | All 00–03 commands documented with shell variants | Done |
| 2026-11-24 | WSL2 Ubuntu + Docker backend (V4) | Ubuntu 24.04 on WSL2 v2; Docker Desktop WSL2 backend; psql via gateway IP | Kernel 6.18.58.1; v3.0.5.0; psql 172.18.48.1:5433 verified | Done |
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
| 2026-11-25 | `book/05-python-sqlalchemy-alembic.md` structure | Balanced details/fences; no TODOs; all Template v2 sections | Details 31/31; fences 202 (even); 2,248 lines; 10,807 words; all 18 section types present | Done |
| 2026-11-25 | `sqlalchemy-lab` lab end-to-end | seed, demo, Alembic chain, pytest, ruff, mypy all pass | Seed 3/5/4; `alembic current` = 2f4c78e13aeb (head); 4 migrations; pytest 2 passed; ruff clean; mypy clean (18 files) | Done |
| 2026-11-25 | Chapter 05 exercises | All 10 produce verified output | N+1 6→2 queries; partial unique index blocks dup active email; CHECK rejects `urgent`; slug backfill; optimistic lock `StaleDataError`; pytest rollback isolation | Done |
| 2026-11-27 | PostgreSQL baseline decision | Primary baseline is PostgreSQL 19; PostgreSQL 16 compatibility documented separately | `PLAN.md` §14/§15/§16 updated; `PROGRESS.md` D11 recorded; Docker image update pending | Done |
| 2026-11-27 | `04` audit intake | `04` moved from Done to Review; remediation worklist created | `TODO.md` Phase 7 added; V7 added; `04` chapter row and checklist updated | Done |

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
| 2026-11-24 | Added Template v2 flashcards to the `04` folder and exported a TSV deck | 63 cards total (00 12, 01 13, 02 12, 03 14, 04 12) in `book/revision/04-postgresql-engineering.tsv`; structure and links revalidated | Done |
| 2026-11-24 | Added Template v2 flashcards to `00`–`03` and exported a combined TSV deck | 48 cards (12 per chapter) in `book/revision/00-03-foundations.tsv`; word counts and trackers updated |
| 2026-11-24 | Added pytest, Ruff, and mypy to Chapter 00 (Parts F, G, H) with full Template v2 elements | Shell variants, analogies, production/security, Mermaid diagrams, hint-ladder exercises, recall sets, flashcards, quick reference, updated security habits, macOS/Linux notes, further resources | Done |
| 2026-11-25 | Verified V2: GitHub push via gh CLI; Render dashboard deploy with /health check | Repo: https://github.com/mfiforhad/task-api; health endpoint returns 200 | Done |
| 2026-11-25 | Verified V3: Shell variant testing in Git Bash (uv, pytest, ruff, mypy, git, curl, docker, psql); CMD equivalents documented | All 00–03 commands tested with shell-specific syntax | Done |
| 2026-11-25 | Verified V4: Ubuntu WSL2 v2 installed; Docker Desktop WSL2 backend; psql via gateway IP 172.18.48.1:5433 | Kernel 6.18.58.1; v3.0.5.0; PostgreSQL connectivity confirmed | Done |
| 2026-11-25 | Added per-file recall sets (5 Basic + 5 Conceptual + 3 Coding + 2 Real-world + 1 Explain-to-child) to all 5 topic files in 04-postgresql-engineering/ | 00-mental-model, 01-data-types, 02-indexes, 03-transactions, 04-operations all have 16 recall questions; `01` and `03` have 17 after section-specific additions | Done |
| 2026-11-25 | Updated PROGRESS.md: all chapters 00-04 + 02a marked Done (Template v2); pending-verification queue cleared; Next action set to write 05 | Tracker reflects complete Stage 1 | Done |
| 2026-11-25 | Wrote `book/05-python-sqlalchemy-alembic.md` (Template v2) and built the `sqlalchemy-lab` lab project | 10,807 words; all v2 sections; 10 hint-ladder exercises; 14 flashcards + TSV; expand–contract migrations; lab verified (seed, Alembic, pytest, ruff, mypy) | Done |
| 2026-11-25 | Audited `00`–`03` + `02a` against `PLAN.md` §14 and `PROMPT.md` Modules 1–3 | Found hard gaps: `03` production/security, `01` Module 1 topics, `01`/`02` recall format, day 60, flashcard/TSV mismatches, `02a` Module 2 gaps, shell labels. Remediation started; `TODO.md` created | In progress |
| 2026-11-25 | Phase 0: archived `00` toolchain primers, `02` first-CI lab, and `01` advanced frontend notes | `book/optional/toolchain-primers.md`, `first-ci.md`, `frontend-debugging.md` created; core chapters point to them | Done |
| 2026-11-25 | Phase 1a: `03` compliance fixes | Added `02a` nav/prereq, analogies, BCNF, audit columns, `ON UPDATE CASCADE`, production/security sections, day 60 | Done |
| 2026-11-25 | Phase 1b: `02a` compliance fixes | Added users/groups, processes/signals, networking, env/`PATH`, cross-shell matrix, pipes, packages, CRLF/`.gitattributes`, Docker permission notes; changed default DB to `app`; softened I/O claims; labeled code blocks; 16 flashcards/TSV; day 60 | Done |
| 2026-11-25 | Phase 2: `01` compliance fixes | Added caching/ETag lab, rate limiting, RFC 9457, SSE/WebSockets/long polling, NAT/firewall/proxy coverage, Part A recall, Part B 5/5/3/2/1 recall, chapter When-to-use, fixed shell labels and CMD/curl examples, day 60 | Done |
| 2026-11-25 | Phase 3: `02` compliance fixes | Removed CI lab/tree/exercise/flashcard/spaced/resource refs; added `02a` nav/Next; converted Parts A–H to 5/5/3/2/1 recall; added 12-question chapter recall; exported 20 flashcards/TSV; labeled code blocks; day 60 | Done |
| 2026-11-25 | Phase 4: `00` compliance fixes | Removed duplicate `A.2`/`Checkpoint A`; kept short toolchain install/verify; removed pytest/Ruff/mypy primers, stale cards, quick-ref sections, and Day +21; kept 12 cards/TSV; moved When-to-use before Common errors; added Day 60 and labels | Done |
| 2026-11-25 | Phase 5: tracker/TSV/README updates | TSV counts: `00` 12, `01` 12, `02` 20, `02a` 16, `03` 12; `book/README.md` links `02a` as Review; current status set to Review; V6 added for audit-remediation commands | Done |
| 2026-11-25 | Phase 6: audit remediation verification | TSV counts match (00 12, 01 12, 02 20, 02a 16, 03 12); Day 60 in all five; fences/details balanced (00 320/15, 01 122/22, 02 166/39, 02a 56/24, 03 248/49); local links valid; no stale `RFC 7807`/`RUN IN: Shell`/CMD PowerShell-only labels; `00` has 5 hint-ladder exercises | Done (V6 pending) |
| 2026-11-27 | Re-baselined planning docs on PostgreSQL 19; moved `04` to Review; added `TODO.md` Phase 7 and V7 | `PLAN.md` §14/§15/§16/§21/§22 updated; `PROGRESS.md` status/decisions/checklist updated | Done (edits completed 2026-11-28) |
| 2026-11-28 | Completed `04` Phase 7b–7e edits | Part B/C swap; duplicate tail removed; 5th `00` exercise; `-U app`; D1/D5/E2/E8/E10/H1/H7/J2/pgaudit fixes; C8 exclusion constraint; H8 double-booking; H9 ledger; production/security sections; 16-question `00` recall; Day 60; 63-card TSV sync; details/fences balanced | Done (V7 pending) |
| 2026-11-28 | `04` Markdown and resource validation | Details/fences balanced; local links and anchors resolve; Mermaid starts valid; no TODO markers; all 38 resource URLs return HTTP 200 | Done |
| 2026-11-29 | Authorized and prepared V7 PostgreSQL 19 verification | `PLAN.md` §21/§22, `PROGRESS.md`, and `TODO.md` Phase 8 record approval for the destructive reset and the chapter 03 schema/seed prerequisite; changes committed and pushed before the run | In progress |
| 2026-11-29 | Ran V7 on PostgreSQL 19.0 | Lab ran twice (`UPDATE 5`, then `UPDATE 0`; notices only). D1 13,334 each; D5 33,335/33,336/33,334; E2 pre-index skip scan 17 ms, post-index 0.067 ms; E8/E9 passed; J2 50,004/50,001 and fresh-session 0; J3 passed; C8/H8 raised `23P01`; H9 rejected the unbalanced commit. Fixed PG18+ volume mount (`/var/lib/postgresql`), duplicate `container_name`, E2 skip-scan explanation, and J2 `RESET`/fresh-session behavior. | Done |
| 2026-11-29 | Completed `04` analogies and shell audit | Added 31 labeled analogies (`00` 5, `01` 6, `02` 6, `03` 7, `04` 7); converted Docker blocks to `RUN IN: Any shell`; added CMD/Git Bash variants for `New-Item`; labeled the `00` coding answers and `01` runnable SQL examples; Markdown fences/details/local links pass | Done |
| 2026-12-01 | Ran V8 count and exercise sweep on PostgreSQL 19.0 | D3/D4/D6/D7/D8 and G3/G4 matched; all 25 exercises ran. Fixed E4 to use `VACUUM (ANALYZE, INDEX_CLEANUP ON)` for `Heap Fetches: 0`; made the `01` audit trigger exercise repeatable; clarified fresh-session RLS behavior in `04`; added Git Bash path handling for `pg_dump`. | Done |

## Next action

1. Phase 7 and V8 are complete: hard-coded counts and all 25 `04` exercises were checked on PostgreSQL 19.
2. User verifies the six **Review** chapters (`00`, `01`, `02`, `02a`, `03`, `04`) and clears V6.
3. Mark them **Done** after sign-off.
4. Only then write `06-fastapi-fundamentals.md` using Template v2.
