# PLAN.md — Beginner-Friendly Guided Course (v2)

| Field | Value |
|---|---|
| Plan version | v2 — 2026-11-24 (merges `PROMPT.md`, `PLAN.md` v1, `PROGRESS.md`, `book/README.md`) |
| Status | Historical phases retain their recorded status. The 2026-12-18 end-to-end audit found P0 correctness/security defects in Chapters 03 and 08, P1 sequence/contract/production-guidance issues, and P2 learner/repository improvements. Phase 25 is open on audit/remediation-2026-12-18; findings are not fixed until code and verification evidence land. |
| Roadmap & reference | [Python-Backend-Engineering-90-Days.md](../archive/Python-Backend-Engineering-90-Days.md) |
| Curriculum contract | [PROMPT.md](PROMPT.md) |
| Live tracker | [PROGRESS.md](PROGRESS.md) |
| Book index | [book/README.md](../book/README.md) |

**Precedence:** if `PROMPT.md` and this file disagree about structure, template, conventions, order, or policy, **this file wins**. If they disagree about whether a topic belongs in the course, `PROMPT.md`'s topic list wins and this file decides where it goes and in which tier.

## 1. Goal

Turn the roadmap into a guided course that teaches **why**, **what**, **where**, **how**, **when**, and **how to verify** — not just a list of topics.

A beginner on Windows who knows basic Python should be able to start with no backend, SQL, Docker, or cloud experience and finish with deployed projects they can explain, defend, secure, test, monitor, and recover.

## 2. Audience (decision D1)

The reader:

- **Knows basic Python:** variables, types, strings/lists/tuples/sets/dicts, conditionals, loops, functions, basic exceptions, basic file handling, simple classes, modules, `pip`.
- Has used a computer but may not know the terminal.
- Has never installed PostgreSQL, Docker, or deployed an API.
- Learns best by building.

The course does **not** teach Python from scratch. Intermediate Python that backend work needs (decorators, generators, context managers, type hints, dataclasses, logging, packaging) is taught **just in time** inside the chapter that first needs it, and consolidated in Appendix F. `book/README.md` carries a prerequisite self-check.

## 3. Locked decisions

| # | Decision | Choice | Date |
|---|---|---|---|
| D0 | Existing roadmap file | Keep as roadmap/reference; do not delete content | v1 |
| D0 | New content | `book/` folder; one file per chapter, **or a folder when a chapter would exceed ~9k words** | v2 |
| D0 | OS | Windows-first, with explicit shell variants (see D4) | v2 |
| D0 | Database path | Sync SQLAlchemy first; async upgrade in chapter 09 | v1 |
| D0 | Resources | Official docs, MDN, freeCodeCamp, Real Python; no paywalled Medium | v1 |
| D0 | Deployment | Free/local first; paid services clearly marked | v1 |
| D1 | Audience | Knows basic Python; no Python primer chapter; just-in-time boxes + Appendix F | 2026-11-24 |
| D2 | Large chapters | Split by **topic relevance**, not by number. `04` becomes a folder of five topic files. File numbers are stable IDs, not ordering authority | 2026-11-24 |
| D3 | Tiers | 🟢 Core (A), 🟡 Professional (B), 🔵 Optional (C) | 2026-11-24 |
| D4 | Shells | Not PowerShell-only. Every command is labeled for PowerShell, CMD, Git Bash, or WSL2 Bash, or marked "Any shell". Add a Linux/WSL2 chapter | 2026-11-24 |
| D5 | Exercises | **Hint ladder** (problem → hint 1 → hint 2) **and** a full collapsible solution | 2026-11-24 |
| D6 | Simplest tool first | PostgreSQL full-text search before Elasticsearch; Postgres/Redis tasks before Kafka; modular monolith before services | Confirmed |

## 4. Writing principles

1. **Why before what.** Start with the problem the concept solves.
2. **Plain language and an analogy.** Define every new term at first use, then give a concrete example and a real-world analogy.
3. **Say where to do it.** Terminal (which shell), file, browser, `psql`, or Docker.
4. **One step per action.** Do not hide five commands in one block.
5. **Show real expected output.** Never invent terminal output.
6. **Explain the code and the internals.** Block by block, then "what is happening underneath".
7. **Explain when and when not to use it.** Trade-offs, not dogma.
8. **Security and production notes in every chapter.** Not only chapter 08.
9. **Show common errors.** Exact message, cause, fix.
10. **Practice with a hint ladder and a full solution.**
11. **Recall and repeat.** Active recall, flashcards, spaced repetition.
12. **Diagrams where they help.** Mermaid, always with a one-sentence text caption.
13. **Simplest tool first.** Do not introduce complexity before the reader has felt the need.
14. **Test what you publish.** Anything not run is labeled `NOT YET RUN` in the chapter and listed in `PROGRESS.md`.
15. **Keep the quick reference.** Old roadmap tables stay as review material.

## 5. Chapter template v2

Every chapter (or every sub-file of a folder chapter) follows this order:

1. **You are here** — assumptions and what came before
2. **What you will build** — concrete outcome
3. **Why it matters** — the problem, a simple explanation, and a real-world analogy
4. **New terms** — table of plain-English definitions
5. **Before you start** — installs, files, versions, shell to use
6. **Step-by-step build** — numbered actions, with a Mermaid diagram where it helps
7. **What just happened** — code/command explanation and internals
8. **Expected output** — real success signal
9. **Checkpoint** — verify before moving on
10. **When to use / when not to** — decision guide
11. **Production considerations** — what changes when real users depend on it
12. **Security notes** — what can go wrong and the safe default
13. **Common errors** — symptom, cause, fix (at least three)
14. **Practice** — at least five exercises, each with a hint ladder and a full solution
15. **Active recall** — see section 14
16. **Flashcards** — 10–20 cards, also exported as TSV to `book/revision/`
17. **Spaced repetition** — day 1 / 3 / 7 / 14 / 30 / 60 plan
18. **Further resources** — what it teaches, why it helps, difficulty
19. **Quick reference** — tables/checklists for review

Sub-files of a folder chapter each include sections 1, 4, 13, 14, 15, 16, 19; sections 11 and 12 appear where relevant; the folder `README.md` holds the shared overview.

### Exercise format (D5)

```text
### Exercise N — <title>   (time-box: X minutes)
Problem + acceptance criteria.
<details><summary>Hint 1 — direction</summary> ... </details>
<details><summary>Hint 2 — specific approach</summary> ... </details>
<details><summary>Full solution</summary> code, explanation, expected output, common wrong turns </details>
```

Instruction to the reader: attempt the exercise for the time-box **before** opening any hint.

### Project spec format

Every project (P-series, M-series, X-series) includes: problem statement, real-world scenario, functional and non-functional requirements, architecture diagram, database design, API design, implementation milestones, coding exercises, testing requirements, security requirements, deployment instructions, performance considerations, evaluation rubric, extension challenges.

Standalone mini-project specs live in `book/projects/`; any chapter labs they reuse stay in the chapters and are **linked, not duplicated**. Reference solutions follow a publish gate:

1. Publish the project spec and its acceptance tests first.
2. Give learners an independent attempt window.
3. Freeze the acceptance tests, then publish the reference solution in `book/projects/solutions/`.

Do not create a reference solution before its spec and acceptance tests exist. The solutions folder is a planned promise, not a work queue.

## 6. Book structure

```text
book/
├── README.md
├── 00-setup.md
├── 01-web-fundamentals.md
├── 02-git-and-first-deployment.md
├── 02a-linux-wsl2-and-shells.md
├── 03-sql-and-database-design.md
├── 04-postgresql-engineering/
│   ├── README.md                        (index + how the five files fit)
│   ├── 00-mental-model-and-lab.md
│   ├── 01-data-types-and-advanced-sql.md
│   ├── 02-indexes-and-query-plans.md
│   ├── 03-transactions-and-concurrency.md
│   └── 04-operations-and-security.md
├── 05-python-sqlalchemy-alembic.md
├── 06-fastapi-fundamentals.md
├── 07-professional-fastapi.md
├── 08-auth-authorization-security.md
├── 09-async-python-concurrency.md
├── 10-caching-jobs-messaging.md
├── 10a-realtime-websockets-sse.md
├── 11-files-email-integrations-search.md
├── 12-testing-code-quality.md
├── 13-deployment-devops.md
├── 14-observability.md
├── 15-performance-load-testing.md
├── 16-database-scaling-ha.md
├── 17-disaster-recovery.md
├── 18-advanced-architecture.md
├── 19-system-design-distributed-systems.md
├── 20-capstone-projects.md
├── optional/
│   ├── elasticsearch-search-engineering.md
│   ├── messaging-brokers-kafka-rabbitmq.md
│   ├── cloud-terraform-and-iac.md
│   ├── secrets-vault-and-kms.md
│   ├── kubernetes-concepts.md
│   ├── microservices-build.md
│   ├── llm-apis-and-pgvector.md
│   ├── dev-containers.md
│   └── jinja2-server-rendered-frontend.md
├── projects/
│   ├── README.md                        (catalog; see section 11)
│   └── solutions/
├── revision/                            (flashcards as TSV, weekly/monthly review sheets)
└── appendices/
    ├── A-command-cheat-sheet.md
    ├── B-glossary-and-analogies.md
    ├── C-spaced-repetition.md
    ├── D-resources.md
    ├── E-learner-tracker-and-assessments.md
    ├── F-python-bridge.md
    ├── G-framework-literacy-django-flask-fastapi.md
    ├── H-career-and-job-readiness.md
    └── I-shell-compatibility-card.md
```

Each file is created when its turn comes. `book/README.md` and `PROGRESS.md` list everything planned. Numbers are stable identifiers so links never break; the **reading order** lives in `book/README.md`.

## 7. Terminology

| Term | Meaning |
|---|---|
| **Module** | A topic block in `PROMPT.md` (formerly "Phase" there) |
| **Stage** | A grouping of chapters in this plan (formerly "Phase" here) |
| **Chapter** | A file or folder under `book/` |
| **Part** | A section of the roadmap file (`Python-Backend-Engineering-90-Days.md`) |
| **Tier** | 🟢 Core, 🟡 Professional, 🔵 Optional |
| **Planning files** | `PLAN.md`, `PROGRESS.md`, `PROMPT.md`, `book/README.md` (this was "Phase 0" in v1) |

## 8. Tiers

| Tier | Meaning | Contents |
|---|---|---|
| 🟢 **A — Core** | Employable backend developer | `00`–`09`, `12`, core sections of `13` and `14`; Projects P0, P1, P2 (core checkout) |
| 🟡 **B — Professional** | Production, scale, recovery | `10`, `10a`, `11`, `15`–`20`; extended sections of `13`/`14`; Projects P3, P4, P5, X1 |
| 🔵 **C — Optional** | Specialization | everything in `book/optional/` and Appendices F–I |

Inside chapters `13` and `14`, mark sections 🟢 or 🟡 in the heading so a learner can skip the extended parts on a first pass.

## 9. Chapter map

### Stage 1 — Foundations

| Chapter | Tier | Focus |
|---|---|---|
| `00-setup` | 🟢 | Terminal and shells, Python, uv, Git, VS Code, Docker + WSL2, PostgreSQL, Ruff/mypy/pytest installed |
| `01-web-fundamentals` | 🟢 | Internet, DNS, HTTP, TLS, REST, ETags, problem-details errors, SSE/WebSockets overview |
| `02-git-and-first-deployment` | 🟢 | Git, GitHub PR, Render deploy, rollback (Project P0); short Makefile/Taskfile section + exercise for one-command workflows (chapter `13` references it) |
| `02a-linux-wsl2-and-shells` | 🟢 | WSL2 Ubuntu, filesystem and permissions, processes and signals, Bash, SSH, env vars, line endings, differences between PowerShell/CMD/Git Bash/Bash |
| `03-sql-and-database-design` | 🟢 | ERD, DDL, constraints, joins, transactions intro, soft delete, normalization, e-commerce schema design |

### Stage 2 — Core backend

| Chapter | Tier | Focus |
|---|---|---|
| `04-postgresql-engineering/` | 🟢 | See split below |
| `05-python-sqlalchemy-alembic` | 🟢 | Sync models, sessions, relationships, loading strategies, pooling basics, migrations, expand/contract; just-in-time: generators, context managers, type hints |
| `06-fastapi-fundamentals` | 🟢 | CRUD, validation, dependencies, sync sessions, pytest basics, Project P1 |

**`04` split (D2)** — five topic files that share one lab and are read in order:

| File | Content |
|---|---|
| `00-mental-model-and-lab` | ACID, MVCC, WAL, planner, autovacuum mental model; additive idempotent lab SQL; new terms |
| `01-data-types-and-advanced-sql` | Data types (money = `NUMERIC`, time = `TIMESTAMPTZ`), CTEs, recursive CTEs, windows, `LATERAL`, `FILTER`, `GROUPING SETS`, views, materialized views, triggers, upsert, exclusion constraints |
| `02-indexes-and-query-plans` | B-tree, partial, composite, covering, expression, GIN, BRIN; `EXPLAIN (ANALYZE, BUFFERS)`; slow-query lab |
| `03-transactions-and-concurrency` | Transactions, savepoints, isolation, lost updates, row locks, `SKIP LOCKED`, advisory locks, deadlocks; labs M3 (double-booking) and M4 (ledger) |
| `04-operations-and-security` | Vacuum, bloat, wraparound, backups, restores, PITR, pooling, roles, least privilege, RLS, SQL injection |

### Stage 3 — Professional backend

| Chapter | Tier | Focus |
|---|---|---|
| `07-professional-fastapi` | 🟢 | Structure, middleware, errors (RFC 9457), settings, logging, request IDs, API design (cursor pagination, idempotency keys, long-running operations, deprecation) |
| `08-auth-authorization-security` | 🟢 | Passwords, JWT/refresh rotation, sessions, RBAC/ABAC, OWASP, threat modeling (STRIDE), supply-chain hygiene, audit logging, privacy basics; local mail catcher, in-memory rate limiter, stubbed payments |
| `09-async-python-concurrency` | 🟢 | Event loop, `AsyncSession` upgrade, HTTPX, timeouts, cancellation, GIL |

### Stage 4 — Production skills

| Chapter | Tier | Focus |
|---|---|---|
| `10-caching-jobs-messaging` | 🟡 | Redis, caching patterns, Celery, lighter alternatives, Postgres `SKIP LOCKED` queue, outbox, retries and DLQ, rate limiter (M6) |
| `10a-realtime-websockets-sse` | 🟡 | WebSockets, SSE, presence, fan-out with Redis Pub/Sub, Project P3 chat |
| `11-files-email-integrations-search` | 🟡 | Uploads, S3 and pre-signed URLs, SMTP and SPF/DKIM/DMARC, webhooks (M5), bulk import/export (M2), PostgreSQL full-text search |
| `12-testing-code-quality` | 🟢 | pytest depth, test databases, testcontainers, Hypothesis, Schemathesis, Playwright, CI checks, **code review practice** (correctness, readability, error handling/security, test coverage, constructive comments, responding to feedback, reviewing AI-generated code; guided flawed-PR exercise), inherited-codebase lab (M7) |
| `13-deployment-devops` | 🟢/🟡 | Docker, Compose, Nginx, HTTPS, CI/CD, zero-downtime migrations, Makefile/Taskfile in the pipeline; 🟡 blue-green/rolling, container security, one concrete cloud path; links to the optional dev-containers tutorial |
| `14-observability` | 🟢/🟡 | Structured logs, health checks, metrics; 🟡 traces, OpenTelemetry, SLOs, alerting, postmortems |

### Stage 5 — Scale and capstones

| Chapter | Tier | Focus |
|---|---|---|
| `15-performance-load-testing` | 🟡 | Locust, k6, profiling (`cProfile`, `py-spy`), capacity planning |
| `16-database-scaling-ha` | 🟡 | Pools and PgBouncer, replicas, partitioning, sharding awareness, CQRS |
| `17-disaster-recovery` | 🟡 | Backups, WAL archiving, PITR, RPO/RTO, drills, game day (X1) |
| `18-advanced-architecture` | 🟡 | Layered and clean architecture, DDD, modular monolith, ADRs |
| `19-system-design-distributed-systems` | 🟡 | CAP, sagas, trade-offs, system-design exercises |
| `20-capstone-projects` | 🟡 | Projects P4 and P5 plus project index |

### Optional and appendices

`book/optional/*` and Appendices A–I as listed in section 6.

## 10. Setup chapter scope (`00-setup`)

On Windows, covering:

- What a terminal is; the four shells you may meet (PowerShell, CMD, Git Bash, WSL2 Bash); opening each; `pwd`, `ls`/`dir`, `cd`, `mkdir`, `Ctrl+C`
- Python 3.12+; `py --version` and `python --version`
- `uv`; Git (identity); GitHub account and authentication (PAT or SSH); VS Code and extensions
- Docker Desktop + WSL2; `docker run hello-world`
- PostgreSQL via Docker Compose; connect with `psql`; `SELECT version();`; native PostgreSQL alternative
- `curl` verification (including the PowerShell `curl` alias trap and `curl.exe`)
- Install and verify Ruff, mypy, and pytest (used from chapter 05)
- Project folder layout; "run from project root" rule
- Windows issues: PATH, execution policy, `python` vs `py`, port conflicts, line endings
- Final checklist with expected outputs

## 11. Project catalog

| ID | Project | Chapter | Tier |
|---|---|---|---|
| P0 | Hello API deployed to a PaaS | `02` | 🟢 |
| P1 | Task Management API (CRUD, auth-ready, tests, later Dockerized) | `05`–`07`, deployed in `13` | 🟢 |
| P2 | Secure E-commerce Backend (auth, RBAC, cart, transaction-safe checkout; real email and payment webhooks arrive in `11`) | `08`, extended `10`/`11` | 🟢 → 🟡 |
| P3 | Real-time chat | `10a` | 🟡 |
| P4 | Scalable multi-tenant SaaS backend | `15`, `16`, `20` | 🟡 |
| P5 | Order processing capstone: **modular monolith plus two extracted services** (not six) | `18`, `19`, `20` | 🟡 |
| X1 | Game day: break a deployed system, diagnose from alerts and runbooks, write a postmortem | `17` | 🟡 |
| X2 | Document Q&A API with pgvector | `optional/llm-apis-and-pgvector` | 🔵 |

**Mini-projects** (each is a short project spec): M1 URL shortener with analytics (`10`); M2 bulk CSV/Excel import and export service (`11`); M3 booking system that prevents double-booking (`04/03`; standalone spec: [`book/projects/M3-booking-system.md`](../book/projects/M3-booking-system.md)); M4 wallet/ledger with idempotency keys (`04/03`, revisited in `16`; standalone spec: [`book/projects/M4-wallet-ledger.md`](../book/projects/M4-wallet-ledger.md)); M5 outgoing webhook delivery service (`11`); M6 token-bucket rate limiter in Redis (`10`); M7 inherited-codebase lab: characterization tests, then refactor (`12`).

**Standalone mini-project specs:** M3 and M4 are full project specifications in `book/projects/`. Their teaching labs stay in `04/01` (exclusion constraints) and `04/03` (double-booking, ledger invariants) and are linked from the specs, not duplicated. Reference solutions are **deferred**: publish the spec and acceptance tests, give learners an independent attempt window, then publish the solution in `book/projects/solutions/` only after the acceptance tests are frozen.

**Module projects from `PROMPT.md`:** REST contract (`01`), professional repository (`02`), e-commerce database design (`03`), slow-database optimization (`04/02`), SQLAlchemy app (`05`), concurrent API (`09`), modular-monolith refactor (`18`), product search (`11`), load test (`15`), DR simulation (`17`). The optional CLI task manager is a Python self-check, not a required project.

## 12. Sync-first database track

- **Chapter 05:** `create_engine`, `Session`, `sessionmaker`, `select`, `selectinload`
- **Chapter 06:** `def` endpoints with sync sessions; FastAPI's threadpool
- **Chapter 09:** convert the Task API to `async def`, `AsyncSession`, `asyncpg`; the event loop, `await`, blocking pitfalls
- `PROMPT.md` lists "Async SQLAlchemy" in Module 6 as a preview only; full treatment is chapter 09

## 13. Stage plan and outcomes

| Stage | Chapters | Outcome |
|---|---|---|
| 1 Foundations | `00`, `01`, `02`, `02a`, `03` | Tools installed, web fundamentals understood, Hello API deployed, Linux/WSL2 comfortable, real SQL run against PostgreSQL |
| 2 Core backend | `04`, `05`, `06` | Task API with a real schema, migrations, CRUD, validation, and pytest tests |
| 3 Professional | `07`, `08`, `09` | Structured, secure API with auth, authorization, and the async upgrade |
| 4 Production | `10`, `10a`, `11`, `12`, `13`, `14` | Caching, jobs, real time, files, email, tests, CI/CD, observability |
| 5 Scale | `15`–`20` | Load-tested, scalable, recoverable systems and portfolio capstones |

## 14. Definition of done per chapter

- A beginner on a clean Windows machine can follow it end to end.
- Every new term is defined before use; every concept has an analogy.
- Every command states **which shell** and what output to expect; shell-sensitive commands include variants.
- Every code block has a file path and an explanation.
- Production considerations and Security notes sections present.
- Version baseline and compatibility documented: PostgreSQL 19 is the primary baseline; PostgreSQL 16 compatibility is noted separately.
- Exercises that create database objects are idempotent and safe to re-run.
- At least three realistic common errors with fixes.
- At least five exercises, each with a hint ladder and a full solution.
- **Active recall per major section:** 5 basic, 5 conceptual, 3 coding, 2 real-world scenario, 1 "explain it to a child". Chapter-level floor: at least 8 recall questions in total.
- Flashcards present and exported to `book/revision/`.
- Spaced-repetition plan: day 1/3/7/14/30/60.
- Further-resources section with difficulty levels; every URL checked.
- Quick-reference section.
- Commands tested; versions and shells recorded in `PROGRESS.md`. Anything not run is labeled `NOT YET RUN` in the chapter. A chapter with untested items cannot be `Done` unless the Decision log records a waiver.
- Markdown validation passes: balanced `details`, even fences, valid anchors, Mermaid fences open with a valid diagram keyword, no TODOs.

## 15. Verification and testing

- **Primary test environment:** Windows, PowerShell, Python 3.13.7, uv 0.12.7, Git 2.50.1, Docker 29.8.2 (installed; engine not running in earlier sessions), psql 18.1.
- **Shell matrix (D4):** shell-sensitive commands (environment variables, venv activation, line continuation, quoting JSON, path separators, `curl`) are spot-tested in PowerShell, CMD, and Git Bash. Linux and Docker chapters are tested in WSL2 Ubuntu.
- The curriculum targets Python 3.12+ and PostgreSQL 19 as the primary database baseline. PostgreSQL 16 compatibility is documented separately where it affects a command or feature; do not present 16 as equivalent to the baseline.
- Do not publish invented terminal output. Run the command and paste the real output, redacting personal paths and usernames.
- For cloud UIs, describe exact clicks and expected screen text, with a note that provider UIs change.
- After each chapter, run the Markdown validation script and record the result in `PROGRESS.md`, including the shell used.

## 16. Installation conventions (Windows-first, shell-aware)

- Prefer `winget` where a reliable package exists; otherwise link the official installer.
- After installing a CLI tool, close and reopen the terminal before verifying.
- Verify with `--version` and show the expected shape of the output.
- If a command is not found, check PATH before reinstalling.
- Show virtual environment activation for PowerShell, CMD, Git Bash, and WSL2 Bash.
- PostgreSQL: Docker Compose with `postgres:19` is the primary baseline. Native installation is a fallback: use PostgreSQL 19 only when a reliable Windows `winget` package exists; otherwise use PostgreSQL 17 and label it explicitly as a fallback, not as equivalent to the baseline. **The Docker path must be verified at runtime before chapters that depend on it become `Done`.**
- Docker requires WSL2; verify with `docker run hello-world`.
- From chapter `02a` onward, tell the reader when Linux-flavored work is best done inside WSL2.

## 17. Command and code conventions

Labels (an emoji may precede a label for navigation, but the text label is always present):

| Label | Meaning |
|---|---|
| `RUN IN: Any shell` | Works identically in PowerShell, CMD, Git Bash, and WSL2 Bash (e.g., `git`, `uv`, `docker`, `psql`, `python`) |
| `RUN IN: PowerShell` | Windows PowerShell only |
| `RUN IN: CMD` | Windows Command Prompt only |
| `RUN IN: Git Bash` | Git for Windows Bash |
| `RUN IN: WSL2 (Bash)` | Ubuntu in WSL2 |
| `RUN IN: psql` | Inside the PostgreSQL shell |
| `FILE:` | Create or edit this file |
| `BROWSER:` | Open this URL |
| `DOCKER:` | Docker or Compose command |
| `EXPECTED:` | Real sample output |
| `CHECKPOINT:` | Stop and verify |
| `NOT YET RUN:` | Documented but not executed by the author |

Rules:

- **Prefer "Any shell" commands.** Where shells differ, show a matrix with one row per shell. Known differences to cover: environment variables (`$env:X`, `set X=`, `export X=`), line continuation (`` ` ``, `^`, `\`), quoting JSON for `curl`, `curl` vs `curl.exe` in PowerShell, path separators, `ls` vs `dir`, venv activation scripts, and line endings (CRLF vs LF).
- Do not prefix commands with `$`; it confuses copy-paste.
- Replace placeholders such as `<your-name>` and `<project-folder>`.
- Run commands from the project root unless the step says otherwise; show the current directory.
- Break long commands into multiple lines with explanations.
- **Money is `NUMERIC`, time is UTC `TIMESTAMPTZ`** in all examples.
- Mermaid diagrams: allowed for flowcharts, sequence, ER, architecture, and deployment; every diagram has a one-sentence caption so it still makes sense if rendering fails.

## 18. External resources

- Official documentation first; MDN for web; freeCodeCamp and Real Python for tutorials; roadmap.sh for orientation.
- No paywalled Medium links as required reading.
- "Read more" links go at the end of a section, not mid-step.
- Each resource lists what it teaches, why it is useful, which chapter it belongs to, and difficulty. The URL list in `PROMPT.md` is a starting point and must be re-verified before publication.

## 19. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Scope is book-sized | Tiers, phased work, `PROGRESS.md` updated every session |
| Review backlog; a template change forces rework on many chapters | **Work-in-progress limit:** at most 3 chapters in `Review` at once; do not start a new chapter while above the limit unless the Decision log records a waiver |
| Roadmap, PROMPT, and book drift | Precedence rule at the top; `book/README.md` explains the sync-first track |
| Docker primary path untested | Pending-verification queue in `PROGRESS.md`; test before marking dependent chapters `Done` |
| Shell differences | Shell matrix and Appendix I; spot-test in PowerShell, CMD, Git Bash |
| Cloud UI and free-tier changes | Text steps, expected screen text, "check current limits" |
| Async complexity | Sync first; upgrade in chapter 09 |
| Over-complex stack | Tiers; simplest-tool-first; optional chapters isolated in `book/optional/` |
| Broken Markdown | Validate anchors, fences, `details`, Mermaid after every chapter |
| Course length vs. the "90 days" title | Core route (Tier A) targets 13 weeks; the full route is longer. Pace estimates must be validated with a pilot reader |

## 20. Progress tracking and review gate

- `PROGRESS.md` is the live source of truth.
- Statuses: **Planned → Draft → Testing → Review → Done.**
- Update the status table, per-chapter checklist, pending-verification queue, and verification log after each session.
- Do not mark a chapter **Done** until it passes section 14.
- A post-review remediation that finds blockers returns the affected chapters to **Review**, gets its own numbered phase in `TODO.md`, and is recorded in the `PROGRESS.md` Decision log.
- Decisions are recorded in the `PROGRESS.md` Decision log.

## 21. Retrofit plan: Template v1 → v2 for chapters `00`–`04`

Chapters `00`–`04` were written against Template v1. Retrofit, in this order:

1. **Split `04`** into the folder structure in section 9 (no content is deleted; sections are redistributed and each file gets its own errors, exercises, recall, and quick reference). **Done 2026-11-24** — see `book/04-postgresql-engineering/README.md`; old single file removed.
2. **Shell audit** of `00`–`04`: confirm every command carries a shell label; add CMD and Git Bash variants where commands differ; add the `curl.exe` note.
3. **Add** to each: analogy, production considerations, security notes, flashcards, further resources, Mermaid diagrams where useful.
4. **Convert exercises** to the hint-ladder format (keep the existing full solutions as the final collapsible).
5. **Extend recall** to the per-section set in section 14.
6. **Re-validate** Markdown and links; log in `PROGRESS.md`.
7. **Re-baseline `04` on PostgreSQL 19** and complete the audit remediation in `TODO.md` Phase 7: fix part labels, correctness, promised labs (exclusion constraints, M3/M4), production/security sections, recall sets, day 60, and tracker counts. Keep PostgreSQL 16 compatibility as a separately documented note, not the baseline. **V7 done 2026-11-29** — PostgreSQL 19.0; destructive volume reset authorized and executed. Findings: PG18+ volume mount, fixed `container_name` collision, E2 skip scan, J2 `RESET` behavior.

## 22. Next action

1. **V7 done 2026-11-29** on PostgreSQL 19.0: `04` lab ran twice, D1/D5/E2/E8/E9/J2/J3/C8/H8/H9 passed, Markdown/links validated. **V8 done 2026-12-01**: hard-coded counts recomputed and all 25 exercises run. **V6 done 2026-12-02**: audit-remediation commands re-run for `00`, `01`, `02`, `02a`, `03`; fixed the `00` port-conflict exercise, `03` `ON UPDATE CASCADE` snippet, and added the `01` CMD batch `%%` note. Sign-off complete 2026-12-02; `00`–`04` and `02a` are **Done**.
2. Template v2 gaps for `00`–`03` and `02a` are closed: analogies, shell audit/variants, URL checks, and Markdown validation.
3. Sign-off complete (2026-12-02): `00`–`04` and `02a` are **Done**.
4. `02a-linux-wsl2-and-shells.md` Template v2 expansion is complete.
5. `06`–`09` are signed off and **Done** (2026-12-03). `09-async-python-concurrency.md` covers the async Task API on asyncpg, 41 pytest tests, ruff/mypy, migration `5a1c9e7d2b30`, and a live async health check; D16 records the PowerShell/tooling and format waiver. Next: write `10-caching-jobs-messaging.md`.
6. Keep `05-python-sqlalchemy-alembic.md` (Done, Template v2), `06-fastapi-fundamentals.md`, and `07-professional-fastapi.md` in sync with any cross-chapter changes.
7. Update `PROGRESS.md` tracker after each step.
8. **Curriculum additions (2026-12-01; closed 2026-12-13):** The `02` Makefile/Taskfile section and exercise, the `12` code-review section (with flawed-PR exercise and review flashcards), and the optional `dev-containers` tutorial linked from `13` are done. Deferred gates remain by design: PowerShell verification for 9a (host policy blocks external executables; V6/D16), the dev-container end-to-end test (Docker down; V21), and the M3/M4 acceptance-test freeze plus reference solutions (need an independent learner attempt). Tracked in `TODO.md` Phase 9. Write chapter prose only when that chapter's turn comes, and verify every command.
9. **Deep review (2026-12-06) — closed:** the review found blockers in `03` Part I (re-runnability), `05` migrations (`display_name` timeline, two-heads demo), and `08` MFA/OAuth2 (TOTP replay, Authlib session), plus important template/consistency gaps. `TODO.md` Phase 16a–16c landed and 16d re-verified (structural checks pass; `03` I.9 ran twice on PostgreSQL 19). `00`–`09` and `02a` are **Done**; the tracker is on **Stage 4**.
10. **Chapter 10 written (2026-12-08):** `10-caching-jobs-messaging.md` adds a Redis cache-aside stats endpoint, a durable PostgreSQL `SKIP LOCKED` queue with resumable imports, retries/dead letter, a transactional outbox, a shared Redis rate limiter (M6), and a Celery comparison lab. Initial verification: `46 passed`; migration `91c2ab7d4e10`. Review blockers were closed in item 11, and the chapter is **Done**.
11. **Chapter 10 remediation (2026-12-08) — closed and signed off:** Phase 18 added an outbox lease and terminal `dead_at`, fixed `ix_outbox_claim`, moved import stats invalidation to the worker, added `execute_job`/validation/worker settings, added M6 token-bucket Exercise 6 and the caching-pattern/lighter-alternative sections, and recategorized the cumulative recall (5/5/3/2/1). Re-verified: `49 passed`, ruff/mypy/`alembic check` clean, live Redis 6380 queue/outbox/dead/429/token-bucket checks pass. Chapter is **Done** (2026-12-08).
12. **Chapter 10a and P3 signed off (2026-12-10):** `10a-realtime-websockets-sse.md` adds durable chat history, WebSocket and SSE delivery, Redis Pub/Sub fan-out, expiring presence, `Last-Event-ID` replay, and Project P3. Verified `61 passed` (12 realtime), ruff/mypy/`alembic check` clean, migration `13d5815978dc` round-trip, a live SSE test, and a final two-instance WS smoke. Status: **Done; Phase 19 closed**.
13. **Technical accuracy remediation (complete; signed off 2026-12-10):** run the four-task remediation phase in section 23. This is a correction and production-readiness pass over existing chapters, not a new chapter.
14. **Chapters 12–16 drafted (2026-12-12):** Phase 22 wrote `12-testing-code-quality.md`, `13-deployment-devops.md`, `14-observability.md`, `15-performance-load-testing.md`, and `16-database-scaling-ha.md` to Template v2, each with a 20-card TSV deck and a `book/README.md` entry. Structural checks pass (fences even, `<details>` balanced, local links resolve, no TODOs); `pytest`/Hypothesis and `cProfile` probes ran. Docker/cloud/CI/DB-cluster steps are `NOT YET RUN` and queued as V12–V16 (D24). Next: clear V12–V16 when infrastructure is available, then promote the drafts to **Review**; Chapter `11` sign-off is still pending.
15. **Chapters 17–19 drafted (2026-12-13):** Phase 23 wrote `17-disaster-recovery.md`, `18-advanced-architecture.md`, and `19-system-design-distributed-systems.md` to Template v2, each with a 20-card TSV deck and a `book/README.md` entry. Structural checks pass (fences even, `<details>` balanced, local links resolve, no TODOs); RPO/RTO, domain/service, and capacity-estimation probes ran (the last caught a PB-vs-TB error in `19`, now fixed). Backup/restore/PITR/failover/cluster/cloud steps are `NOT YET RUN` and queued as V17–V19 (D25). Next: clear V12–V19 when infrastructure is available, then promote the drafts to **Review**.
16. **Chapter 20, optional chapters, and appendices drafted (2026-12-13):** Phase 24 wrote `20-capstone-projects.md`, P4/P5 project specs, nine optional specialization chapters, and Appendices A–I, each linked from `book/README.md` with 20-card TSV decks for chapters. Global validator passes (60 md files, 1,075 links, 29 decks, 0 issues) and a capstone/link probe passes. Docker/cloud/broker/cluster/LLM steps are `NOT YET RUN` and queued as V20–V21 (D26). Next: clear V12–V21 when infrastructure is available, then promote the drafts to **Review**.
17. **Chapter 12 V12 local proof (2026-12-18, D27):** Docker PostgreSQL 19.0 + Redis ran the full lab: `96 passed`, 77% branch coverage, `alembic check`/ruff/mypy clean; Schemathesis 50/50 operations (one real 500 fixed: NUL in register `display_name`), Playwright probe `1 passed, 1 skipped`, `.github/workflows/quality.yml` created. Chapter 12 corrected to captured versions/outputs and `SECRET_KEY`. GitHub Actions runner remains `NOT YET RUN`; Chapter 12 stays **Draft** until V12 clears.

## 23. Phase — Technical Accuracy and Production-Scenario Remediation

This phase strengthens correctness and practical depth in the existing course. It does not add a chapter. It is tracked as `TODO.md` Phase 20 and is complete only when the verification below passes.

**Status:** Complete and signed off 2026-12-10.

### Task 1 — Chapter 03: PostgreSQL UUID identity correction

- Correct the invalid `UUID GENERATED ALWAYS AS IDENTITY` question/example.
- Explain the difference between UUID defaults (`DEFAULT gen_random_uuid()`) and sequence-backed integer identity columns (`BIGINT GENERATED ALWAYS AS IDENTITY`).
- Verify every affected example against the official PostgreSQL documentation.
- Add a short active-recall question that tests the distinction.

### Task 2 — Chapter 09: Modern Python GIL and free-threading

- Clarify the behavior of the default, GIL-enabled CPython build.
- Explain free-threaded CPython support introduced in Python 3.13 and its evolution through Python 3.15, including that it is not the default execution mode.
- Explain third-party extension compatibility and that the GIL may be enabled or disabled per build.
- Distinguish async concurrency, CPU parallelism, and free-threading as different answers to different problems.

### Task 3 — Chapter 03: Realistic e-commerce database scenarios

- Add exercises and guidance for inventory reservation versus deduction, order cancellation and refunds, partial payments and multiple payment attempts, product price and name snapshots at purchase time, and customer address changes after checkout.
- Add retention, soft-deletion, and anonymization policies that preserve financial and audit history.
- Reinforce that `ON DELETE CASCADE` must not be applied blindly to financial or audit relationships.

### Task 4 — Chapters 10 and 10a: Distributed-systems failure scenarios

- Add practical exercises for Redis and PostgreSQL outages.
- Cover worker crashes during external payment processing, duplicate payment webhooks, and concurrent workers processing the same business operation.
- Cover lost acknowledgments after event delivery.
- Cover WebSocket disconnections, API process restarts, and client reconnection.

### Verification

- Validate SQL examples against the supported PostgreSQL version.
- Verify Python version-specific claims against official Python documentation.
- Run relevant exercises and tests where practical.
- Check internal links, navigation, and progress counts.
- Update `PROGRESS.md` only after the relevant work is verified.


## 24. Phase 25 — End-to-end curriculum audit and remediation (2026-12-18)

**Scope:** remediate the end-to-end static audit of main at 40182d875c65ef722147fe4b3f9dbce8b9b18fe3. Correct existing content and learner workflow; do not add unrelated subject matter. Work on a dedicated branch and submit a pull request. Do not merge automatically.

**Audit baseline:** core chapters 00–20, all five Chapter 04 files, nine optional chapters, appendices A–I, project specifications/catalog, revision decks, planning documents, SQLAlchemy lab, and available GitHub Actions configuration/results. Static review found correctness defects in Chapter 03 checkout and Chapter 08 MFA/OIDC; sequence, contract, and repository-documentation inconsistencies; and production claims requiring correction. The latest observed Actions run passed, but this does not prove every chapter or infrastructure exercise was executed.

### 25a — Planning records first
- [x] Update PLAN.md, PROGRESS.md, and TODO.md with audit scope, priorities, dependencies, acceptance criteria, and unverified checks before changing teaching content.
- [x] Preserve historical verification records; do not retroactively change prior sign-offs.
- [x] Create audit/remediation-2026-12-18 from the audited main commit; keep main untouched.

### 25b — P0: correctness and security
- [x] Chapter 08: document atomic TOTP step consumption with a conditional database update; executable app regression tests remain open.
- [x] Chapter 08: document atomic recovery-code consumption (`used_at IS NULL` plus `RETURNING`) and a persisted one-use MFA challenge; concurrent regression tests remain open.
- [x] Chapter 08: distinguish SecretStr masking from encryption; add an AES-GCM encrypted-column example and KMS/key-rotation boundary. KMS integration and executable tests remain open.
- [x] Chapter 08: remove silent email linking; use `(issuer, subject)` and document explicit recent-reauthenticated linking. The password/MFA re-auth endpoint, app integration, and provider tests remain open.
- [x] Chapter 08: separate OAuth router prefix and move sync Session creation/use/close into a worker thread. App wiring and executable callback tests remain open.
- [x] Chapter 03: replace unsafe checkout example with transaction-gated PL/pgSQL; claim idempotency key before inventory reservation, reject body mismatch, and keep payment pending until provider capture.
- [x] Add/run PostgreSQL 19 checkout tests for same-key replay/concurrency, body mismatch, insufficient stock rollback, last-unit contention, idempotent capture, and failed-payment stock release (7 passed). Full provider webhook signature/application tests remain open.
- [x] Chapter 03/P2: add categories, product_categories, reviews, moderation/uniqueness constraints, and matching P2 spec requirements.

### 25c — P1: sequence and cross-chapter contracts
- [x] Reconcile the Core route with Chapters 12/13/14: Core sections remain available; queue, real-time, integrations, and Professional deployment labs are explicit extensions.
- [x] Align Chapter 10a/P3 to Professional tier in the book index; project catalog updated with P4/P5 and M2/M5/M6/M7 statuses.
- [x] Align the four status values across Chapters 03, 05, and 06, including SQLAlchemy enum/check mapping. App integration/regression tests remain open.
- [x] Correct Chapter 00 next-chapter order for Windows learners: 00 → 01 → 02 → 02a → 03.
- [x] Reconcile book index/project catalog for P3–P5 and M2/M5/M6/M7 status claims.
- [x] Correct Chapter 01 CORS, DNSSEC/DoH/DoT, TLS termination, port, certificate-pinning, and idempotency-key wording.
- [x] Correct Chapter 18 Money/domain-invariant versus SQL-injection explanation.
- [x] Replace split `INCR`/`EXPIRE` with a Lua example and document per-endpoint fail-open/fail-closed semantics and process-local fallback limitations.
- [x] Correct Chapter 13 rollback claims; the migration pre-deploy command was already shown, and the smoke-failure step is now explicitly not described as an automatic rollback.

### 25d — P2: learner experience and repository hygiene
- [ ] Split oversized chapters according to the existing ~9,000-word threshold, by topic relevance and with stable links; prioritize 02, 08, 11, 03, 06, 01, and 12.
- [ ] Audit time estimates, tiers, prerequisites, outcomes, checkpoints, and next steps for every chapter; do not invent workload estimates without review.
- [x] Add setup/run/verify/teardown/troubleshooting instructions to sqlalchemy-lab/README.md.
- [x] Add root `.gitattributes` line-ending policy.
- [ ] Add a license only after confirming intended reuse terms with the repository owner; do not choose one by assumption.
- [x] Add a repository-wide documentation validation script and GitHub Actions workflow for links/anchors, Markdown structure, and revision TSV IDs. Catalog/status consistency validation remains a follow-up.
- [ ] Review main branch protection as a repository-owner setting; do not claim it was enabled by a content commit.

### 25e — Verification and sign-off
- [ ] Run companion Task API app-level tests; repo-local PostgreSQL 19 suites now cover 7 checkout cases and 5 MFA atomicity cases, but FastAPI/OIDC/reauth integration tests remain open.
- [ ] Validate the full Chapter 03 teaching script and all changed Python snippets against the stated runtime/dependency versions; the dedicated PostgreSQL 19 checkout/MFA atomicity fixtures passed.
- [x] Run Markdown links/anchors, structural checks, and revision TSV ID uniqueness: documentation-quality workflow passed (64 Markdown files). Ruff/mypy/Alembic and full app test suite are not applicable until the companion app project is available.
- [x] Re-run GitHub Actions and record actual results: docs, checkout, and MFA workflows passed at the recorded run URLs; continue monitoring the latest branch head.
- [ ] Follow the Core/Professional route as a new learner and verify prerequisites/links.
- [ ] Keep Docker/cloud/KMS/MinIO/multi-node/backup/cluster/browser/PowerShell checks NOT YET RUN until actually executed; record environment blockers separately from content defects.
- [x] Sync planning files and book index for landed content changes; request user sign-off only after outstanding verification gates pass.
- [x] Open draft PR #1 from audit/remediation-2026-12-18; do not merge automatically.

**Acceptance rule:** a checkbox is complete only when the change exists on the remediation branch and its stated verification evidence exists. A corrected explanation alone does not close a code/test defect. A specification does not count as a completed infrastructure drill.


## 16. Topic-based chapter architecture (Decision D7)

The course is moving from one large Markdown file per chapter to a directory per chapter, with topic/concept lesson files inside. This supersedes the earlier assumption that a chapter is normally one file and the fixed chapter-template requirement.

- The canonical structural and authoring rules are in [CURRICULUM-ARCHITECTURE.md](CURRICULUM-ARCHITECTURE.md).
- Chapter directories use a `README.md` as their learner-facing landing page and topic index.
- Lesson sections are selected by educational justification; no fixed list of headings is mandatory.
- A chapter may have different topic boundaries, lesson lengths, and supporting-file layouts from another chapter.
- Existing content must be inventoried and preserved during migration. A legacy monolithic file remains canonical until all its content has been migrated and validated.
- Pilot Chapters 01 and 03 before migrating the remaining chapters. Chapter 04's existing directory is a useful precedent, not a universal template.
- Numeric prefixes are used only when a meaningful reading order or stable identifier benefits from them. Filenames must describe their concept.
- Active recall and flashcards have distinct purposes. Exercises use hint ladders where helpful, and solutions are separated when that improves practice or prevents spoilers.

**Decision D7:** Adopt the topic-based directory model and flexible lesson composition. Keep the current chapter numbering and curriculum scope. No content is deleted as part of structural migration.


## 17. Topic migration batch 2 — Chapters 05 and 06

Following the initial Chapter 01/03 pilot, Chapters 05 and 06 have been split using the D7 architecture without changing their curriculum scope.

- Chapter 05: seven lessons covering project/database setup, ORM modeling, Alembic, querying/performance, safe schema evolution, Pydantic/database tests, and practice/reference.
- Chapter 06: five lessons covering the first FastAPI request, application structure/dependencies, Task API implementation, pytest, and practice/reference.
- All 12 lesson files were compared with their exact source line ranges before the original monolithic files were removed.
- Inbound links were updated in subsequent chapters, Chapter 04, appendices, project specifications, the course index, and the repository README.
- Final repository-wide validation must pass on the latest PR head before the batch is considered structurally complete.
- Review the four migrated chapters as a learner journey before extending the pattern to Chapters 07–20.

**Acceptance:** source-content comparison, updated navigation, and successful latest-head documentation-quality CI. Application/infrastructure exercises are not claimed as executed by this structural migration.


## 18. Topic migration batch 3 — Chapters 07 and 08

The next batch applies the established topic model to Professional FastAPI and Authentication/Authorization/Security.

Provisional boundaries, subject to heading-level source review:

- Chapter 07: app factory/settings/lifespan; request IDs/logging/problem details; API design depth; advanced schemas/streaming/tests; practice/reference.
- Chapter 08: authentication foundations; registration/login/token lifecycle; MFA/reauthentication/OIDC; authorization; application security; encryption/secrets/privacy/threat modeling; security tests; practice/reference.

Preserve all implementation examples, labs, exercises, answer hints, recall, flashcards, and resource lists. Update cross-chapter and project links before removing legacy files. Compare each migrated file against its exact source range, then require documentation-quality CI on the latest head. All 13 migrated lesson files have been compared against their exact source ranges and the legacy files have been removed. Keep the PR draft and unmerged until the latest documentation-quality CI passes.


## 19. Topic migration batch 4 — Chapters 09 and 10

The next batch covers asynchronous execution and background work:

- Chapter 09: event-loop/concurrency mental model; async database stack; concurrent HTTP fan-out; CPU/blocking work and cancellation; async feature tests; practice/reference.
- Chapter 10: cache/queue/bus mental model; Redis caching; durable PostgreSQL job queue; transactional outbox; Redis rate limiting; Celery/broker selection; failure drills and practice/reference.

Keep the sequence aligned with the existing curriculum. Preserve all code, labs, verification steps, exercises, recall, flashcards, and resources. Update links before removing monolithic sources and require source-range comparisons plus latest-head documentation CI.


## 20. Topic migration batch 5 — Chapters 11 and 12

The next batch separates file/integration/search engineering from testing/code-quality practice.

- Chapter 11: uploads; object storage/pre-signed URLs; transactional email; resilient third-party APIs; outgoing/incoming webhooks; bulk import/export; PostgreSQL full-text search; failure drills/practice.
- Chapter 12: test strategy/inventory; pytest unit tests/fixtures; database isolation; API/async/contract tests; property-based tests; browser E2E; quality gates/CI; code review; inherited-codebase lab; practice/reference.

Preserve all labs, project specifications, code examples, security notes, exercises, recall, flashcards, and resources. Update links before removing legacy files. All 18 migrated lesson files have been compared against their exact source ranges and the legacy files have been removed. Require latest-head documentation CI before closing this batch.


## 21. Topic migration batch 6 — Chapters 13 and 14 (completed)

This batch separates deployment/release engineering from observability/incident response.

- Chapter 13: production images; deployable stack; reverse proxy/TLS; CI/CD; zero-downtime migrations; graceful shutdown/readiness/releases; cloud deployment; failure drills/practice.
- Chapter 14: observability signals; logs/redaction; metrics; health/readiness; distributed tracing; error tracking; SLOs/alerts/runbooks; incidents/postmortems; profiling/cost; practice/reference.

Preserve every deployment lab, verification command, observability example, runbook, exercise, recall question, flashcard, and resource. Update all references before deleting the source files, compare each new lesson against its exact source range, and require latest-head documentation CI.


**Completion record:** Chapter 13 is now eight lessons and Chapter 14 is ten lessons. All 18 lesson files were compared against their exact source ranges. The course index, downstream chapter breadcrumbs (15–20), optional deployment/Kubernetes references, and Chapter 14's Chapter 13 hand-off were updated. The two legacy monolithic files were removed after those checks. Documentation-quality CI passed on final cleanup commit `4eb8ae6a0382e51a450e21b67acb6809f8054ce1`; learner-path review remains a separate gate.

## 21. Learner-path review gate and remaining migration sequence

The 2026-12-20 learner-path review covers all 85 migrated lesson files in Chapters 01, 03, and 05–14, their landing pages, Chapter 04, the course index, and Core/Professional route transitions. Review fixes are recorded in `PROGRESS.md`. This is a structural and pedagogical review; it does not certify every code sample or lab as executed.

**Acceptance gate for each remaining batch:**
1. Inventory the source chapter, including headings, diagrams, commands, expected outputs, labs, exercises, hint ladders, full solutions, active recall, flashcards, resources, and inbound links.
2. Define concept-based lesson boundaries and a learner-facing `README.md`; do not force a fixed number of sections or files.
3. Preserve all substantive content and clearly identify prerequisites, Core requirements, and Professional extensions.
4. Compare each destination lesson with its exact source ranges before removing the legacy source.
5. Update every inbound/outbound link, course-map row, project reference, revision deck, and progress record affected by the move.
6. Run the documentation validator and review the latest-head CI. Record technical/runtime work that was not run as `NOT YET RUN`.
7. Keep the pull request draft and unmerged until the final learner-path pass and all outstanding checks are complete.

**Remaining batches:** None. Batches A–D have migrated Chapters 02, 10a, and 15–20 into 76 focused lessons. Exact source-section preservation and landing-page/navigation review are complete for all four batches. The final end-to-end learner-path pass is complete. Targeted technical review of Chapters 15–20 and P4/P5 specifications has been performed, with corrective commits recorded in `docs/TECHNICAL-REVIEW.md`. On 2026-12-21 the Chapter 15–17 runtime labs were executed on disposable PostgreSQL 19.0 containers and an isolated seeded Task API (logical `pg_dump`/`pg_restore`, physical backup/verify, WAL archiving, PITR, replication/sync, fencing/failover, no-rewind-required rejoin, genuine divergent-history `pg_rewind` reconciliation/rejoin, Locust/k6); evidence is in `docs/evidence/`. The k6 ≈200 req/s run failed on capacity and is recorded as failed; the logical backup/restore and divergent-history rewind drills passed. Off-site/encrypted/object-locked backup hardening was not run (no object-storage target). Remote CI passed on the logical-backup/divergence evidence head (`e9d7d20...`, four workflows for push and pull_request). P4/P5/P6/P7 implementation workspaces and executable harnesses have now been added; the latest capstone CI and measured milestone acceptance drills are pending. P6 10K+ RPS, P5 live saga/consumer-kill, P4 measured replica/load/DR/blue-green, and P7 game-day evidence remain unverified. Independent reviewer verification is pending and final technical sign-off remains withheld. Complete one batch at a time and review it before starting the next.


### Final PR-head validation — 2026-12-21

- Final branch head inspected: `25b7f32580258dca001d4b6f1045bd278d5577b7`.
- GitHub Actions: documentation-quality, sqlalchemy-lab, security-atomicity, and checkout-integrity all passed for both `push` and `pull_request` (8/8 successful runs; exact links in PR #2).
- Chapter 17-T6 logical backup/restore and 17-T7 genuine divergent-history `pg_rewind` evidence is recorded under `docs/evidence/chapter-17/`.
- Remaining gates: P4/P5/P6/P7 acceptance evidence and independent reviewer verification; off-site/encrypted/object-locked backup hardening was not run. PR #2 remains draft and unmerged.


## P4–P7 implementation tranche — 2026-12-21

- P4 now includes tenant RLS, Redis token-bucket limits, bounded durable jobs/worker, usage/audit APIs, tenant cache and 2-second replica staleness fallback, PgBouncer, primary/standby with checksums/WAL archive and explicit standby `application_name`, Prometheus RED metrics, OpenTelemetry tracing, Nginx blue-green slots, expanded M1–M5 tests, and load/DR scripts. The P4 k6 HTTP import is corrected.
- P5 now includes three-service databases/outboxes, concurrency-safe idempotency claims, idempotent charge/reservation/refund/saga paths, RabbitMQ publisher confirms, consumers/DLQ/replay, broker crash/redelivery and consumer-restart tests, per-consumer Prometheus metrics, and W3C trace-context propagation with local Jaeger/OTLP configuration.
- P6 now includes the URL shortener behind a local Nginx edge cache with 30-second 302 caching and hot-key coalescing, URL abuse checks, Redis Stream analytics consumer with dedupe, post-commit ACK, XAUTOCLAIM recovery, safe trim policy, and negative-cache/expiry/DNS regression tests. Managed CDN/Redis Cluster and 10K+ RPS measurement remain open.
- P7 now includes Prometheus/Grafana/Jaeger, multi-window burn-rate alerts, backup/PITR, failover/rejoin, secret-rotation with old/new credential assertions, dependency-outage, blue-green and alert-injection scripts; pre-fence failover abort recovery was added.
- These are implementation artifacts and expanded regression tests, not completed acceptance. Exact-head expanded CI has not reached terminal conclusions; no new capstone CI pass is claimed. Do not claim P4–P7 milestones complete until exact-head CI and measured runtime drills pass and evidence is independently reviewed.
