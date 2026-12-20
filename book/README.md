# Python Backend Engineering — Guided Course

> **Start here if you are new.** This is the maintained, step-by-step course. The roadmap file is archival and kept for scope reference.

| Resource | Link |
|---|---|
| Roadmap & reference (archival) | [Python-Backend-Engineering-90-Days.md](../archive/Python-Backend-Engineering-90-Days.md) |
| Plan | [PLAN.md](../docs/PLAN.md) |
| Progress | [PROGRESS.md](../docs/PROGRESS.md) |
| Curriculum contract | [PROMPT.md](../docs/PROMPT.md) |

## What this book is

The roadmap is archival: it tells you **what** was planned and **when**. This guided course is the maintained path and tells you **why**, **where**, **how**, and **how to verify** it.

You will install real tools, run real commands, see real output, fix real errors, and build projects one step at a time. The goal is not just to write FastAPI endpoints. It is to engineer backends that are reliable, secure, maintainable, observable, recoverable, and scalable.

## Who this is for

- You know **basic Python**: variables, types, strings/lists/dicts, conditionals, loops, functions, simple classes, basic exceptions and file handling, `pip`.
- You may not know the terminal, Git, SQL, Docker, Linux, or deployment.
- You want to build and understand, not just copy code.

Intermediate Python that backend work needs (decorators, generators, context managers, type hints, dataclasses, logging) is taught **just in time** in the chapter that first uses it, and summarized in [Appendix F](appendices/F-python-bridge.md).

### Prerequisite self-check

You are ready if you can do all of these without looking anything up. If two or more are hard, spend a week on the [official Python tutorial](https://docs.python.org/3/tutorial/) or [Real Python](https://realpython.com/) first.

- [ ] Write a function that takes a list of dictionaries and returns those where a key matches a value.
- [ ] Read a text file line by line and write a filtered copy to a new file.
- [ ] Use `try`/`except` to handle a `ValueError` and a `FileNotFoundError` differently.
- [ ] Define a class with `__init__`, two methods, and one class attribute.
- [ ] Explain the difference between a list, a tuple, a set, and a dictionary.
- [ ] Create a virtual environment and install a package with `pip`.
- [ ] Import a function from another `.py` file of your own.
- [ ] Use a list comprehension and explain what it does.

## How to use this book

1. Read the chapter intro and the **New terms** table.
2. Open two windows: your terminal and VS Code.
3. Follow one step at a time. Do not paste a whole section at once.
4. Compare your output with **Expected output**.
5. Stop at every **Checkpoint** and verify before continuing.
6. Do each exercise **before** opening hints: try for the time-box, then open Hint 1, then Hint 2, then the full solution.
7. Answer the recall questions with the book closed.
8. Review with the spaced-repetition schedule (day 1, 3, 7, 14, 30, 60).
9. Update your own tracker ([Appendix E](appendices/E-learner-tracker-and-assessments.md)) when you finish a chapter.

## Tiers

| Tier | Label | Meaning |
|---|---|---|
| A | 🟢 **Core** | Everything you need to be an employable backend developer. Do these first. |
| B | 🟡 **Professional** | Production, scale, and recovery skills. Do these after the core. |
| C | 🔵 **Optional** | Specializations. Take only what you need. |

Inside the DevOps and observability chapters, individual sections are marked 🟢 or 🟡 so you can skip the extended parts on a first pass.

## Where to run things

You may use **PowerShell, CMD, Git Bash, or WSL2 (Ubuntu)**. Every command says which shell it is for. "Any shell" commands work the same everywhere.

| Label | Meaning |
|---|---|
| `RUN IN: Any shell` | Works the same in PowerShell, CMD, Git Bash, and WSL2 Bash |
| `RUN IN: PowerShell` | Windows PowerShell only |
| `RUN IN: CMD` | Windows Command Prompt only |
| `RUN IN: Git Bash` | Git for Windows Bash |
| `RUN IN: WSL2 (Bash)` | Ubuntu inside WSL2 |
| `RUN IN: psql` | Inside the PostgreSQL shell |
| `FILE:` | Create or edit this file in VS Code |
| `BROWSER:` | Open this URL in your browser |
| `DOCKER:` | Run this Docker or Docker Compose command |
| `EXPECTED:` | Real sample output from a successful run |
| `CHECKPOINT:` | Stop and verify before continuing |
| `NOT YET RUN:` | Documented, but the author has not executed it yet |

Differences between shells (environment variables, line continuation, quoting, `curl`, path separators, virtual environment activation) are collected in [Appendix I](appendices/I-shell-compatibility-card.md).

## Before you start

You need:

- Windows 10 or 11
- At least one terminal (PowerShell is installed with Windows)
- Permission to install software
- About 10 GB of free disk space
- A stable internet connection

You do **not** need prior backend, SQL, Docker, Linux, or cloud experience.

The first chapter, [00-setup.md](00-setup.md), installs and verifies everything. Do not skip it.

## Sync-first note

This guided course teaches **sync SQLAlchemy first** because it is easier to debug when you are new.

- Chapters 05–08 use `create_engine`, `Session`, `sessionmaker`, and `def` endpoints.
- Chapter 09 upgrades the Task API to `async def`, `AsyncSession`, and `asyncpg`.

The roadmap and curriculum contract may mention async earlier. That is intentional: they describe the destination; this course chooses a gentler path.

## Vocabulary

| Term | Meaning |
|---|---|
| **Chapter** | A file or folder under `book/` |
| **Stage** | A group of chapters (Foundations, Core backend, …) |
| **Part** | A section of the roadmap file (links below point at them) |
| **Module** | A topic block in the curriculum contract (`PROMPT.md`) |
| **Tier** | 🟢 Core, 🟡 Professional, 🔵 Optional |

File numbers are stable IDs so links never break. The **reading order** is the order in the tables below.

## Topic-based chapter structure

Chapters 01, 02, 03, 05–20, and 10a have been migrated into topic-based directories (161 focused lesson files). Chapter 04 already uses a directory-based structure and was not restructured in this migration. Each migrated chapter has a learner-facing `README.md` and focused lesson files grouped by learning objective. Lesson sections are selected according to educational value; no topic is required to contain every possible section. See the [curriculum architecture and migration rules](../docs/CURRICULUM-ARCHITECTURE.md), [Chapter 01](01-web-fundamentals/README.md), [Chapter 02](02-git-and-first-deployment/README.md), [Chapter 03](03-sql-and-database-design/README.md), [Chapter 05](05-python-sqlalchemy-alembic/README.md), [Chapter 06](06-fastapi-fundamentals/README.md), [Chapter 07](07-professional-fastapi/README.md), [Chapter 08](08-auth-authorization-security/README.md), [Chapter 09](09-async-python-concurrency/README.md), [Chapter 10](10-caching-jobs-messaging/README.md), [Chapter 11](11-files-email-integrations-search/README.md), [Chapter 12](12-testing-code-quality/README.md), [Chapter 13](13-deployment-devops/README.md), [Chapter 14](14-observability/README.md), [Chapter 15](15-performance-load-testing/README.md), [Chapter 16](16-database-scaling-ha/README.md), [Chapter 17](17-disaster-recovery/README.md), [Chapter 18](18-advanced-architecture/README.md), [Chapter 19](19-system-design-distributed-systems/README.md), [Chapter 20](20-capstone-projects/README.md), and [Chapter 10a](10a-realtime-websockets-sse/README.md). The planned topic-based chapter migration queue is complete; standalone setup modules and appendices retain their existing structures.

## Course map

A filename in backticks is planned; it becomes a link when published.

### Stage 1 — Foundations

| Chapter | File | Tier | Roadmap reference | Status |
|---|---|---|---|---|
| Setup | [00-setup.md](00-setup.md) | 🟢 | — | Done (signed off) |
| Web Fundamentals | [01-web-fundamentals/](01-web-fundamentals/README.md) | 🟢 | [Part 1](../archive/Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals) | **Review** (topic migration complete; content re-review pending) |
| Git & First Deployment | [02-git-and-first-deployment/](02-git-and-first-deployment/README.md) | 🟢 | [Part 2](../archive/Python-Backend-Engineering-90-Days.md#part-2-git-github-and-your-first-deployment) | **Review** (topic migration complete; learner review pending) |
| Linux, WSL2 & Shells | [02a-linux-wsl2-and-shells.md](02a-linux-wsl2-and-shells.md) | 🟢 | — | Done (signed off) |
| SQL & Database Design | [03-sql-and-database-design/](03-sql-and-database-design/README.md) | 🟢 | [Part 3](../archive/Python-Backend-Engineering-90-Days.md#part-3-sql-and-relational-database-design) | **Review** (topic migration complete; checkout/schema-contract verification tracked separately) |

### Stage 2 — Core backend

| Chapter | File | Tier | Roadmap reference | Status |
|---|---|---|---|---|
| PostgreSQL Engineering (5 topic files) | [04-postgresql-engineering/](04-postgresql-engineering/README.md) | 🟢 | [Part 4](../archive/Python-Backend-Engineering-90-Days.md#part-4-postgresql-engineering) | Done (signed off) |
| Python, SQLAlchemy, Alembic | [05-python-sqlalchemy-alembic/README.md](05-python-sqlalchemy-alembic/README.md) | 🟢 | [Part 5](../archive/Python-Backend-Engineering-90-Days.md#part-5-python-sqlalchemy-and-alembic) | **Review** (topic migration complete; content re-review pending) |
| FastAPI Fundamentals | [06-fastapi-fundamentals/README.md](06-fastapi-fundamentals/README.md) | 🟢 | [Part 6](../archive/Python-Backend-Engineering-90-Days.md#part-6-fastapi-fundamentals) | **Review** (topic migration complete; content re-review pending) |

The PostgreSQL folder contains: [mental model and lab](04-postgresql-engineering/00-mental-model-and-lab.md); [data types and advanced SQL](04-postgresql-engineering/01-data-types-and-advanced-sql.md); [indexes and query plans](04-postgresql-engineering/02-indexes-and-query-plans.md); [transactions and concurrency](04-postgresql-engineering/03-transactions-and-concurrency.md); [operations and security](04-postgresql-engineering/04-operations-and-security.md).

### Stage 3 — Professional backend

| Chapter | File | Tier | Roadmap reference | Status |
|---|---|---|---|---|
| Professional FastAPI | [07-professional-fastapi/README.md](07-professional-fastapi/README.md) | 🟢 | [Part 7](../archive/Python-Backend-Engineering-90-Days.md#part-7-professional-fastapi) | **Review** (topic migration complete; content re-review pending) |
| Auth, Authorization & Security | [08-auth-authorization-security/README.md](08-auth-authorization-security/README.md) | 🟢 | [Part 8](../archive/Python-Backend-Engineering-90-Days.md#part-8-authentication-authorization-and-security) | **Review** (topic migration complete; app integration and regression tests remain separate gates) |
| Async Python & Concurrency | [09-async-python-concurrency/README.md](09-async-python-concurrency/README.md) | 🟢 | [Part 9](../archive/Python-Backend-Engineering-90-Days.md#part-9-async-python-and-concurrency) | **Review** (topic migration complete; content re-review pending) |

### Stage 4 — Production skills

| Chapter | File | Tier | Roadmap reference | Status |
|---|---|---|---|---|
| Caching, Jobs, Messaging | [10-caching-jobs-messaging/README.md](10-caching-jobs-messaging/README.md) | 🟡 | [Part 10](../archive/Python-Backend-Engineering-90-Days.md#part-10-caching-background-jobs-and-messaging) | **Review** (Phase 25 limiter changes; runtime tests pending) |
| Real-time: WebSockets & SSE | [10a-realtime-websockets-sse/](10a-realtime-websockets-sse/README.md) | 🟡 | — | **Review** (topic migration complete; learner review pending) |
| Files, Email, Integrations, Search | [11-files-email-integrations-search/](11-files-email-integrations-search/README.md) | 🟡 | [Part 11](../archive/Python-Backend-Engineering-90-Days.md#part-11-files-email-integrations-and-search) | **Review** (topic migration complete; content re-review pending) |
| Testing & Code Quality | [12-testing-code-quality/](12-testing-code-quality/README.md) | 🟢 | [Part 12](../archive/Python-Backend-Engineering-90-Days.md#part-12-testing-and-code-quality) | **Review** (topic migration complete; content re-review pending) |
| Deployment & DevOps | [13-deployment-devops/](13-deployment-devops/README.md) | 🟢/🟡 | [Part 13](../archive/Python-Backend-Engineering-90-Days.md#part-13-deployment-and-devops) | **Review** (topic migration complete; automated docs validation passed; infrastructure proof remains `NOT YET RUN`) |
| Observability | [14-observability/](14-observability/README.md) | 🟢/🟡 | [Part 14](../archive/Python-Backend-Engineering-90-Days.md#part-14-observability) | **Review** (topic migration complete; automated docs validation passed; collector/Prometheus/Sentry steps remain `NOT YET RUN`) |

### Stage 5 — Scale and capstones

| Chapter | File | Tier | Roadmap reference | Status |
|---|---|---|---|---|
| Performance & Load Testing | [15-performance-load-testing/](15-performance-load-testing/README.md) | 🟡 | [Part 15](../archive/Python-Backend-Engineering-90-Days.md#part-15-performance-and-load-testing) | **Review** (topic migration complete; load/DB runs `NOT YET RUN`) |
| Database Scaling & HA | [16-database-scaling-ha/](16-database-scaling-ha/README.md) | 🟡 | [Part 16](../archive/Python-Backend-Engineering-90-Days.md#part-16-database-scaling-and-high-availability) | **Review** (topic migration complete; pooler/replica/failover steps `NOT YET RUN`) |
| Disaster Recovery | [17-disaster-recovery/](17-disaster-recovery/README.md) | 🟡 | [Part 17](../archive/Python-Backend-Engineering-90-Days.md#part-17-disaster-recovery-and-business-continuity) | **Review** (topic migration complete; backup/PITR/failover steps `NOT YET RUN`) |
| Advanced Architecture | [18-advanced-architecture/](18-advanced-architecture/README.md) | 🟡 | [Part 18](../archive/Python-Backend-Engineering-90-Days.md#part-18-advanced-architecture) | **Review** (topic migration complete; domain/service and import probes recorded) |
| System Design & Distributed Systems | [19-system-design-distributed-systems/](19-system-design-distributed-systems/README.md) | 🟡 | [Part 19](../archive/Python-Backend-Engineering-90-Days.md#part-19-system-design-and-distributed-systems) | **Review** (topic migration complete; cluster/cloud `NOT YET RUN`) |
| Capstone Projects | [20-capstone-projects/](20-capstone-projects/README.md) | 🟡 | [Part 20](../archive/Python-Backend-Engineering-90-Days.md#part-20-capstone-projects) | **Review** (topic migration complete; capstone proof `NOT YET RUN`) |

### 🔵 Optional chapters

| Chapter | File | Status |
|---|---|---|
| Elasticsearch and search engineering (after PostgreSQL full-text search) | [optional/elasticsearch-search-engineering.md](optional/elasticsearch-search-engineering.md) | **Draft** (written; cluster steps `NOT YET RUN`) |
| Messaging brokers: Kafka and RabbitMQ | [optional/messaging-brokers-kafka-rabbitmq.md](optional/messaging-brokers-kafka-rabbitmq.md) | **Draft** (written; broker steps `NOT YET RUN`) |
| Cloud and Terraform | [optional/cloud-terraform-and-iac.md](optional/cloud-terraform-and-iac.md) | **Draft** (written; plan/apply `NOT YET RUN`) |
| Secrets, Vault, and KMS | [optional/secrets-vault-and-kms.md](optional/secrets-vault-and-kms.md) | **Draft** (written; Vault steps `NOT YET RUN`) |
| Kubernetes concepts | [optional/kubernetes-concepts.md](optional/kubernetes-concepts.md) | **Draft** (written; cluster steps `NOT YET RUN`) |
| Microservices build | [optional/microservices-build.md](optional/microservices-build.md) | **Draft** (written; multi-service run `NOT YET RUN`) |
| LLM APIs and pgvector | [optional/llm-apis-and-pgvector.md](optional/llm-apis-and-pgvector.md) | **Draft** (written; LLM calls `NOT YET RUN`) |
| Dev containers | [optional/dev-containers.md](optional/dev-containers.md) | **Draft** (written; Docker steps `NOT YET RUN`) |
| Jinja2 server-rendered frontend | [optional/jinja2-server-rendered-frontend.md](optional/jinja2-server-rendered-frontend.md) | **Draft** (written) |

### Appendices

| Appendix | File | Status |
|---|---|---|
| A. Command Cheat Sheet | [appendices/A-command-cheat-sheet.md](appendices/A-command-cheat-sheet.md) | **Draft** |
| B. Glossary and Analogies | [appendices/B-glossary-and-analogies.md](appendices/B-glossary-and-analogies.md) | **Draft** |
| C. Spaced Repetition Deck | [appendices/C-spaced-repetition.md](appendices/C-spaced-repetition.md) | **Draft** |
| D. Resource Library | [appendices/D-resources.md](appendices/D-resources.md) | **Draft** |
| E. Learner Tracker and Assessments | [appendices/E-learner-tracker-and-assessments.md](appendices/E-learner-tracker-and-assessments.md) | **Draft** |
| F. Python Bridge | [appendices/F-python-bridge.md](appendices/F-python-bridge.md) | **Draft** |
| G. Framework Literacy: Django, Flask, FastAPI | [appendices/G-framework-literacy-django-flask-fastapi.md](appendices/G-framework-literacy-django-flask-fastapi.md) | **Draft** |
| H. Career and Job Readiness | [appendices/H-career-and-job-readiness.md](appendices/H-career-and-job-readiness.md) | **Draft** |
| I. Shell Compatibility Card | [appendices/I-shell-compatibility-card.md](appendices/I-shell-compatibility-card.md) | **Draft** |

## Projects

| ID | Project | Where | Tier |
|---|---|---|---|
| P0 | [Hello API deployed](projects/P0-hello-api.md) | 02 | 🟢 |
| P1 | [Task Management API](projects/P1-task-management-api.md) | 05–07, deployed in 13 | 🟢 |
| P2 | [Secure E-commerce Backend](projects/P2-secure-ecommerce.md) | 03 Part I, 08, extended in 10–11 | 🟢 → 🟡 |
| P3 | [Real-time chat](projects/P3-realtime-chat.md) | `10a` | 🟡 |
| P4 | [Scalable multi-tenant SaaS backend](projects/P4-scalable-saas.md) | 15, 16, 20 | 🟡 |
| P5 | [Order processing: modular monolith plus two extracted services](projects/P5-order-processing.md) | 18, 19, 20 | 🟡 |
| X1 | Game day: break it, diagnose it, write the postmortem | 17 | 🟡 |
| X2 | Document Q&A with pgvector | optional | 🔵 |

### Mini-projects

| ID | Project | Where | Status |
|---|---|---|---|
| M1 | URL shortener with analytics | `10` | Planned |
| M2 | Bulk CSV/Excel import and export | `11` | **Implemented in chapter 11 (Review; sign-off pending)** |
| M3 | [Booking system — prevent double-booking](projects/M3-booking-system.md) | `04/01`, `04/03` | **Spec written** |
| M4 | [Wallet and ledger](projects/M4-wallet-ledger.md) | `04/03`, revisited `16` | **Spec written** |
| M5 | Outgoing webhook delivery | `11` | **Implemented in chapter 11 (Review; sign-off pending)** |
| M6 | Token-bucket rate limiter in Redis | `10` | **Done (Exercise 6)** |
| M7 | Inherited-codebase lab | `12` | Planned |

M3 and M4 reuse the existing labs in chapters `03` and `04` and link to them rather than duplicating the explanations. Reference solutions are **deferred**: the spec and acceptance tests are published first, learners get an independent attempt window, and solutions are published in `book/projects/solutions/` only after the acceptance tests are frozen.

### Content additions

- `02` — **Makefile/Taskfile** section and exercise for one-command workflows (done; `13` references it in the CI pipeline).
- `12` — **code review practice** section, including reviewing AI-generated code and a guided flawed-PR exercise (done).
- `13` — links to the optional **dev containers** tutorial (done).

## Suggested routes

These are **estimates** at roughly 15–20 hours a week. Treat them as a starting guide; they will be adjusted after a pilot reader tries them.

### 🟢 Core route — about 13 weeks

| Week | Focus | Chapters |
|---|---|---|
| 1 | Setup, web fundamentals | 00, 01 |
| 2 | Git, first deploy, Linux/WSL2 | 02, 02a |
| 3 | Database design and SQL | 03 |
| 4 | PostgreSQL: mental model, advanced SQL, indexes | 04 (files 00–02) |
| 5 | PostgreSQL: transactions, concurrency, operations | 04 (files 03–04) |
| 6 | SQLAlchemy and Alembic | 05 |
| 7 | FastAPI fundamentals (Project P1) | 06 |
| 8 | Professional FastAPI | 07 |
| 9 | Authentication and authorization | 08 |
| 10 | Application security, secrets, Project P2 core | 08 |
| 11 | Async and concurrency | 09 |
| 12 | Testing and code quality | 12 |
| 13 | Docker deployment and observability basics | 13, 14 (🟢 sections) |

### 🟡 Professional route — about 11 more weeks

| Week | Focus | Chapters |
|---|---|---|
| 14–15 | Caching, jobs, real time (Project P3) | 10, 10a |
| 16 | Files, email, integrations, search | 11 |
| 17 | Performance and load testing | 15 |
| 18 | Database scaling and high availability | 16 |
| 19 | Disaster recovery and game day (X1) | 17 |
| 20 | Architecture: modular monolith, DDD | 18 |
| 21 | System design and distributed systems | 19 |
| 22–24 | Capstones (P4, P5) | 20 |

Optional chapters: take them when a job or project needs them.

## Assessment and mastery

At the end of each Stage you take an assessment (see [Appendix E](appendices/E-learner-tracker-and-assessments.md)).

| Category | Weight |
|---|---:|
| Conceptual understanding | 20% |
| Coding exercises | 25% |
| Practical implementation | 25% |
| Debugging and problem-solving | 15% |
| Architecture and engineering decisions | 15% |

You need **80%** to mark a Stage as mastered. Below 80%, review the weak areas, do the extra exercises, and retest.

## Real-world analogies used throughout

| Technical concept | Analogy |
|---|---|
| API | Restaurant waiter |
| HTTP request | Customer order |
| Server | Restaurant kitchen |
| Database | Storage room |
| Primary key | Unique identity card |
| Foreign key | Reference to another identity card |
| Index | Book index |
| Transaction | Bank transfer |
| Connection pool | Shared team of available workers |
| Cache | Frequently used items kept nearby |
| Message queue | Post office inbox |
| Background task | Employee working behind the scenes |
| Load balancer | Traffic police |
| Authentication | Showing an identity card |
| Authorization | Checking permissions |
| Encryption | Locking a message in a box |
| Docker | Shipping container |
| CI/CD | Automated factory assembly line |
| Microservices | Specialized company departments |
| Read replica | Copy of a library database |
| Sharding | Splitting a large library into branches |
| Disaster recovery | Emergency backup plan |

The full list lives in [Appendix B](appendices/B-glossary-and-analogies.md).

## If you get stuck

1. Read the exact error message, not just the first line.
2. Check the chapter's **Common errors** section.
3. Check that you are using the shell the step names.
4. Re-run the last verification command.
5. Search the exact error text plus your OS and tool version.
6. Ask AI with: the command, the shell, the full error, what you expected, and what you tried.
7. Do not skip the checkpoint. Later steps assume the earlier ones worked.

## Book status

See [PROGRESS.md](../docs/PROGRESS.md) for the live status, per-chapter checklists, the pending-verification queue, and the verification log.
