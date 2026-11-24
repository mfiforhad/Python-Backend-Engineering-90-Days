# Python Backend Engineering — Guided Course

> **Start here if you are new.** This is the step-by-step companion to the roadmap.

| Resource | Link |
|---|---|
| Roadmap & reference | [Python-Backend-Engineering-90-Days.md](../Python-Backend-Engineering-90-Days.md) |
| Plan | [PLAN.md](../PLAN.md) |
| Progress | [PROGRESS.md](../PROGRESS.md) |

## What this book is

The roadmap tells you **what** to learn and **when**. This guided course tells you **why**, **where**, **how**, and **how to verify** it.

You will install real tools, run real commands, see real output, fix real errors, and build projects one step at a time.

## Who this is for

- You know basic Python: variables, functions, loops, classes.
- You may not know the terminal, Git, SQL, Docker, or deployment.
- You want to build and understand, not just copy code.

If Python is completely new, spend one week on a Python primer first. The setup chapter links to free options.

## How to use this book

1. Read the chapter intro and the **New terms** table.
2. Open two windows: your terminal and VS Code.
3. Follow one step at a time. Do not paste a whole section at once.
4. Compare your output with **Expected output**.
5. Stop at every **Checkpoint** and verify before continuing.
6. Do the exercises before opening the solutions.
7. Answer the recall questions with the book closed.
8. Schedule the spaced-repetition reviews.
9. Update [PROGRESS.md](../PROGRESS.md) when you finish a chapter.

## Where to run things

| Label | Meaning |
|---|---|
| `RUN IN: PowerShell` | Type the command in a Windows PowerShell terminal |
| `RUN IN: psql` | Type the command inside the PostgreSQL shell |
| `FILE:` | Create or edit this file in VS Code |
| `BROWSER:` | Open this URL in your browser |
| `DOCKER:` | Run this Docker or Docker Compose command |
| `EXPECTED:` | Sample successful output |
| `CHECKPOINT:` | Stop and verify before continuing |

## Before you start

You need:

- Windows 10 or 11
- PowerShell (installed with Windows)
- Permission to install software
- About 10 GB of free disk space
- A stable internet connection

You do **not** need prior backend, SQL, Docker, or cloud experience.

The first chapter, [00-setup.md](00-setup.md), installs and verifies everything. Do not skip it.

## Sync-first note

This guided course teaches **sync SQLAlchemy first** because it is easier to debug when you are new.

- Parts 5–8 use `create_engine`, `Session`, `sessionmaker`, and `def` endpoints.
- Part 9 upgrades the Task API to `async def`, `AsyncSession`, and `asyncpg`.

The roadmap may mention async earlier. That is intentional: the roadmap is the destination; this course chooses a gentler path.

## Course map

Chapter files are created phase by phase. A filename in backticks is planned; it becomes a link when published.

### Phase 1 — Foundations

| Chapter | File | Roadmap reference | Status |
|---|---|---|---|
| Setup | [00-setup.md](00-setup.md) | — | Review |
| Web Fundamentals | [01-web-fundamentals.md](01-web-fundamentals.md) | [Part 1](../Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals) | Review |
| Git & First Deployment | [02-git-and-first-deployment.md](02-git-and-first-deployment.md) | [Part 2](../Python-Backend-Engineering-90-Days.md#part-2-git-github-and-your-first-deployment) | Review |
| SQL & Database Design | [03-sql-and-database-design.md](03-sql-and-database-design.md) | [Part 3](../Python-Backend-Engineering-90-Days.md#part-3-sql-and-relational-database-design) | Review |

### Phase 2 — Core backend

| Chapter | File | Roadmap reference | Status |
|---|---|---|---|
| PostgreSQL Engineering | [04-postgresql-engineering.md](04-postgresql-engineering.md) | [Part 4](../Python-Backend-Engineering-90-Days.md#part-4-postgresql-engineering) | Review |
| Python, SQLAlchemy, Alembic | `05-python-sqlalchemy-alembic.md` | [Part 5](../Python-Backend-Engineering-90-Days.md#part-5-python-sqlalchemy-and-alembic) | Planned |
| FastAPI Fundamentals | `06-fastapi-fundamentals.md` | [Part 6](../Python-Backend-Engineering-90-Days.md#part-6-fastapi-fundamentals) | Planned |

### Phase 3 — Professional backend

| Chapter | File | Roadmap reference | Status |
|---|---|---|---|
| Professional FastAPI | `07-professional-fastapi.md` | [Part 7](../Python-Backend-Engineering-90-Days.md#part-7-professional-fastapi) | Planned |
| Auth, Authorization, Security | `08-auth-authorization-security.md` | [Part 8](../Python-Backend-Engineering-90-Days.md#part-8-authentication-authorization-and-security) | Planned |
| Async Python & Concurrency | `09-async-python-concurrency.md` | [Part 9](../Python-Backend-Engineering-90-Days.md#part-9-async-python-and-concurrency) | Planned |

### Phase 4 — Production skills

| Chapter | File | Roadmap reference | Status |
|---|---|---|---|
| Caching, Jobs, Messaging | `10-caching-jobs-messaging.md` | [Part 10](../Python-Backend-Engineering-90-Days.md#part-10-caching-background-jobs-and-messaging) | Planned |
| Files, Email, Integrations, Search | `11-files-email-integrations-search.md` | [Part 11](../Python-Backend-Engineering-90-Days.md#part-11-files-email-integrations-and-search) | Planned |
| Testing & Code Quality | `12-testing-code-quality.md` | [Part 12](../Python-Backend-Engineering-90-Days.md#part-12-testing-and-code-quality) | Planned |
| Deployment & DevOps | `13-deployment-devops.md` | [Part 13](../Python-Backend-Engineering-90-Days.md#part-13-deployment-and-devops) | Planned |
| Observability | `14-observability.md` | [Part 14](../Python-Backend-Engineering-90-Days.md#part-14-observability) | Planned |

### Phase 5 — Scale and capstones

| Chapter | File | Roadmap reference | Status |
|---|---|---|---|
| Performance & Load Testing | `15-performance-load-testing.md` | [Part 15](../Python-Backend-Engineering-90-Days.md#part-15-performance-and-load-testing) | Planned |
| Database Scaling & HA | `16-database-scaling-ha.md` | [Part 16](../Python-Backend-Engineering-90-Days.md#part-16-database-scaling-and-high-availability) | Planned |
| Disaster Recovery | `17-disaster-recovery.md` | [Part 17](../Python-Backend-Engineering-90-Days.md#part-17-disaster-recovery-and-business-continuity) | Planned |
| Advanced Architecture | `18-advanced-architecture.md` | [Part 18](../Python-Backend-Engineering-90-Days.md#part-18-advanced-architecture) | Planned |
| System Design & Distributed Systems | `19-system-design-distributed-systems.md` | [Part 19](../Python-Backend-Engineering-90-Days.md#part-19-system-design-and-distributed-systems) | Planned |
| Capstone Projects | `20-capstone-projects.md` | [Part 20](../Python-Backend-Engineering-90-Days.md#part-20-capstone-projects) | Planned |

### Appendices

| Appendix | File | Roadmap reference | Status |
|---|---|---|---|
| Command Cheat Sheet | `appendices/A-command-cheat-sheet.md` | [Appendix A](../Python-Backend-Engineering-90-Days.md#appendix-a-command-cheat-sheet) | Planned |
| Glossary | `appendices/B-glossary.md` | [Appendix B](../Python-Backend-Engineering-90-Days.md#appendix-b-glossary) | Planned |
| Spaced Repetition Deck | `appendices/C-spaced-repetition.md` | [Appendix C](../Python-Backend-Engineering-90-Days.md#appendix-c-spaced-repetition-deck) | Planned |
| Resource Library | `appendices/D-resources.md` | [Appendix D](../Python-Backend-Engineering-90-Days.md#appendix-d-curated-resource-library) | Planned |
| 90-Day Tracker | `appendices/E-tracker.md` | [Appendix E](../Python-Backend-Engineering-90-Days.md#appendix-e-90-day-tracker) | Planned |

## 13-week route

| Week | Focus | Guided chapters |
|---|---|---|
| 1 | Web, Git, first deploy | 00, 01, 02 |
| 2 | Database design and SQL | 03 |
| 3 | PostgreSQL, ORM, migrations | 04, 05 |
| 4 | FastAPI fundamentals | 06 |
| 5 | Auth, authorization, security | 08 |
| 6 | Professional FastAPI and testing | 07, 12 |
| 7 | Async, Redis, Celery, WebSockets | 09, 10 |
| 8 | Advanced PostgreSQL | 04, 16 |
| 9 | E-commerce project | 11, 20 |
| 10 | Docker, Nginx, CI/CD | 13 |
| 11 | Observability and load testing | 14, 15 |
| 12 | Scaling, HA, disaster recovery | 16, 17 |
| 13 | Architecture and capstone | 18, 19, 20 |

## If you get stuck

1. Read the exact error message, not just the first line.
2. Check the chapter’s **Common errors** section.
3. Re-run the last verification command.
4. Search the exact error text plus your OS and tool version.
5. Ask AI with: the command, the full error, what you expected, and what you tried.
6. Do not skip the checkpoint. Later steps assume the earlier ones worked.

## Book status

See [PROGRESS.md](../PROGRESS.md) for the live status, per-chapter checklists, and verification log.
