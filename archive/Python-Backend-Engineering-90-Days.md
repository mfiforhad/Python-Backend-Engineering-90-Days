<div align="center">

<h1>🐍 Python Backend Engineering</h1>
<h2>From Fundamentals to Production and Scalable Systems</h2>
<h3>A 90-Day, Project-Based, Active-Recall Curriculum</h3>

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%2B-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/docs/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/)
[![License](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey)](https://creativecommons.org/licenses/by/4.0/)

<strong>Build it. Break it. Explain it. Recall it. Scale it.</strong>

</div>

---

> **New here?** Start with the step-by-step guided course: **[book/README.md](../book/README.md)**. This file remains the roadmap and quick reference.

> **The promise of this book**
>
> Most backend courses teach you how to make an API return JSON.
> This one teaches you how to **design its database, secure it, test it, deploy it,
> monitor it, recover it after failure, and scale it when traffic grows.**
>
> That difference is what turns a tutorial follower into a backend engineer.

---

## 📖 Read Me First

This is not a book you read once. It is a **training program** you work through with your hands on a keyboard.

**Prerequisites:** basic Python (variables, functions, loops, classes) and comfort with a terminal. If Python is new, spend one week on a primer first. No prior backend, SQL, Docker, or cloud experience is assumed.

> 📊 **Rendering note:** Diagrams use [Mermaid](https://mermaid.js.org/) and render automatically on GitHub, GitLab, and most modern Markdown viewers. If yours does not support Mermaid, paste a block into [mermaid.live](https://mermaid.live/).

| Rule | Why it matters |
|---|---|
| 🛠️ **Build more than you read** | Reading creates familiarity. Building creates skill. Aim for 60% building, 40% reading. |
| 🧠 **Recall before review** | Close the book and try to explain a concept from memory *before* looking it up. This is called **active recall** and it is the single strongest study technique. |
| 🔁 **Revisit on a schedule** | Review each topic on days **1, 3, 7, 14, 30, and 60**. This is **spaced repetition**. |
| 🚀 **Deploy early** | You will deploy a working API in **Week 1**. Production is a skill, not a final chapter. |
| 🔐 **Security is a habit** | Security appears in *every* chapter, not one isolated chapter. Look for the 🔐 **Security Spotlight** boxes. |
| 🧸 **Explain it simply** | If you cannot explain a concept to a 10-year-old, you do not understand it yet. Every chapter has an **Explain It to a 10-Year-Old** box. |
| 🐘 **One database, deeply** | PostgreSQL is used throughout. Depth in one tool beats shallow exposure to five. |
| 🧱 **Monolith before microservices** | Learn to build a clean modular monolith first. Microservices are an organizational and scaling decision, not a beginner milestone. |

### 💸 Zero-Budget Setup

You do **not** need to pay to complete this curriculum. Everything core runs free locally or on free tiers:

| Need | Free option |
|---|---|
| Code + CI | VS Code, Git, GitHub, GitHub Actions (public repos) |
| Python stack | Python, `uv`, FastAPI, SQLAlchemy, pytest, Locust |
| Database | PostgreSQL in Docker, or Neon/Supabase free tier |
| Cache, queues, search | Redis, RabbitMQ, Kafka, Elasticsearch in Docker; Upstash free tier |
| Deploy + TLS | Render/Fly.io/Railway free or trial allowance; Let's Encrypt; platform subdomain |
| Observability | Prometheus, Grafana, Jaeger, Loki locally |

> 💡 Run heavy projects (Kafka, Elasticsearch, HA/DR drills) with Docker Compose. Optional costs: a custom domain (~$10–15/year), paid managed services, or books/courses. Free tiers change and may sleep or require card verification.

### 🗺️ Legend

| Icon | Meaning |
|---|---|
| 🧸 | Explain it to a 10-year-old |
| 🌍 | Real-world analogy |
| 🛠️ | Hands-on build task |
| ✍️ | Exercise or challenge |
| 🧠 | Active recall questions (answers hidden) |
| 🔁 | Spaced repetition instruction |
| 🔐 | Security spotlight |
| ⚙️ | Production / engineering note |
| 📚 | Curated resources |
| 💡 | Pro tip |
| ⚠️ | Common mistake |
| 🏗️ | Architecture decision |
| 🧪 | Testing task |
| 📊 | Observability / metrics |
| 🎯 | Checkpoint or milestone |

---

## 🧠 The Learning Engine

### The Forge Loop (use it for every topic)

```mermaid
flowchart LR
    A["📥 Learn<br/>read + watch"] --> B["🛠️ Build<br/>small working thing"]
    B --> C["💥 Break<br/>edge cases + load"]
    C --> D["🧸 Explain<br/>plain language"]
    D --> E["🧠 Recall<br/>closed book"]
    E --> F["🔁 Revisit<br/>1·3·7·14·30 days"]
    F --> A
```

### Active Recall: the 5-minute ritual

After every study session, close everything and answer:

1. **What problem does this concept solve?**
2. **What are its 3 most important rules?**
3. **When would I *not* use it?**
4. **Draw the flow from memory.**
5. **Teach it out loud** as if a friend asked.

> 💡 **The Feynman Technique:** explain the idea in simple words. When you get stuck, that exact spot is your knowledge gap. Go back, fill it, and explain again.

### Spaced Repetition schedule

| Review | When | What to do |
|---|---|---|
| R1 | Same day | 5-minute recall + 3 flashcards |
| R2 | Day +1 | Rebuild the smallest example from memory |
| R3 | Day +3 | Answer chapter recall questions |
| R4 | Day +7 | Explain the concept in a README or blog note |
| R5 | Day +14 | Apply it inside the current project |
| R6 | Day +30 | Teach it to someone (or record a 5-min video) |
| R7 | Day +60 | Re-solve an old exercise without notes |

**Flashcard rules:** one idea per card, question on front, *why* on back. Bad card: "What is an index?" Good card: "Why does a B-tree index make `WHERE email = ?` fast, and what does it cost on writes?"

**Tools:** [Anki](https://apps.ankiweb.net/) (free, spaced repetition), [Obsidian](https://obsidian.md/) (notes + linking), [Excalidraw](https://excalidraw.com/) (diagrams).

### The project ladder

```mermaid
flowchart TD
    P0["🟢 Project 0<br/>Hello API + Deploy"] --> P1["🟢 Project 1<br/>Task Management API"]
    P1 --> P2["🟡 Project 2<br/>E-commerce Backend"]
    P1 --> P3["🟡 Project 3<br/>Real-Time Chat"]
    P2 --> P4["🟠 Project 4<br/>Scalable SaaS Backend"]
    P3 --> P4
    P4 --> P5["🔴 Project 5<br/>Distributed Order Processing"]
    P5 --> P6["🏁 Project 6<br/>URL Shortener at Scale"]
```

Each project reuses and deepens earlier skills. Nothing is throwaway.

### Daily rhythm (90–150 minutes)

| Time | Activity |
|---|---|
| 10 min | 🔁 Review yesterday's flashcards |
| 30 min | 📥 Learn the day's concept |
| 50 min | 🛠️ Build the day's task |
| 10 min | 🧠 Closed-book recall |
| 10 min | ✍️ Write 3 flashcards + commit code |

---

## 🗂️ Table of Contents & 90-Day Map

| Part | Topic | Weeks | Core Project |
|---|---|---|---|
| [Part 0](#part-0-the-learning-engine) | The Learning Engine | Ongoing | — |
| [Part 1](#part-1-web-fundamentals) | Web Fundamentals | Week 1 | Project 0 |
| [Part 2](#part-2-git-github-and-your-first-deployment) | Git, GitHub & First Deployment | Week 1 | Project 0 |
| [Part 3](#part-3-sql-and-relational-database-design) | SQL & Relational Database Design | Week 2 | Project 1 |
| [Part 4](#part-4-postgresql-engineering) | PostgreSQL Engineering | Weeks 3, 8 | Project 1 |
| [Part 5](#part-5-python-sqlalchemy-and-alembic) | Python, SQLAlchemy & Alembic | Week 3 | Project 1 |
| [Part 6](#part-6-fastapi-fundamentals) | FastAPI Fundamentals | Week 4 | Project 1 |
| [Part 7](#part-7-professional-fastapi) | Professional FastAPI | Week 6 | Project 1 |
| [Part 8](#part-8-authentication-authorization-and-security) | Auth, Authorization & Security | Week 5 | Project 1 & 2 |
| [Part 9](#part-9-async-python-and-concurrency) | Async Python & Concurrency | Week 7 | Project 3 |
| [Part 10](#part-10-caching-background-jobs-and-messaging) | Caching, Jobs & Messaging | Weeks 7, 13 | Project 3 & 5 |
| [Part 11](#part-11-files-email-integrations-and-search) | Files, Email, Integrations & Search | Week 7 | Project 3 |
| [Part 12](#part-12-testing-and-code-quality) | Testing & Code Quality | Week 6 | All projects |
| [Part 13](#part-13-deployment-and-devops) | Deployment & DevOps | Week 10 | Project 2 |
| [Part 14](#part-14-observability) | Observability | Week 11 | Project 4 |
| [Part 15](#part-15-performance-and-load-testing) | Performance & Load Testing | Week 11 | Project 4 |
| [Part 16](#part-16-database-scaling-and-high-availability) | Database Scaling & HA | Week 12 | Project 4 |
| [Part 17](#part-17-disaster-recovery-and-business-continuity) | Disaster Recovery & Continuity | Week 12 | Project 4 |
| [Part 18](#part-18-advanced-architecture) | Advanced Architecture | Week 13 | Project 5 |
| [Part 19](#part-19-system-design-and-distributed-systems) | System Design & Distributed Systems | Week 13 | Project 5 |
| [Part 20](#part-20-capstone-projects) | Capstone Projects | All | Projects 1–6 |
| [Appendix A](#appendix-a-command-cheat-sheet) | Command Cheat Sheet | — | — |
| [Appendix B](#appendix-b-glossary) | Glossary | — | — |
| [Appendix C](#appendix-c-spaced-repetition-deck) | Spaced Repetition Deck | — | — |
| [Appendix D](#appendix-d-curated-resource-library) | Curated Resource Library | — | — |
| [Appendix E](#appendix-e-90-day-tracker) | 90-Day Tracker | — | — |

---

## 🏆 The 90-Day Challenge

### At a glance

| Week | Days | Theme | Ship this |
|---|---|---|---|
| 1 | 1–7 | Web, Git, first deploy | 🟢 Hello API live |
| 2 | 8–14 | Database design + SQL | 🟢 Task API schema + SQL drills |
| 3 | 15–21 | PostgreSQL, ORM, migrations | 🟢 Task API v1 deployed |
| 4 | 22–28 | FastAPI fundamentals | 🟢 Task API core complete & deployed |
| 5 | 29–35 | Auth, authorization, security | 🟢 Secured API |
| 6 | 36–42 | Professional FastAPI + testing | 🟢 v1.0 with CI |
| 7 | 43–49 | Async, Redis, Celery, WebSockets | 🟡 Chat app v1 |
| 8 | 50–56 | Advanced PostgreSQL | 🟡 Query optimization report |
| 9 | 57–63 | E-commerce project | 🟡 E-commerce backend |
| 10 | 64–70 | Docker, Nginx, CI/CD | 🟠 E-commerce deployed |
| 11 | 71–77 | Observability + load testing | 🟠 Dashboards + load report |
| 12 | 78–84 | Scaling, HA, disaster recovery | 🟠 SaaS backend + DR drill |
| 13 | 85–90 | Architecture, distributed systems | 🔴 Order system + portfolio |

### Day-by-day plan

<details>
<summary><b>Week 1 — Web Foundations & First Deploy (Days 1–7)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 1 | Internet, DNS, IP, TCP vs UDP, what happens when you type a URL | Draw the full request lifecycle from memory |
| 2 | HTTP/HTTPS, methods, status codes, headers, cookies vs sessions | 15 `curl` exercises against a public API |
| 3 | REST principles, JSON, idempotency, versioning, pagination | Design a REST contract on paper for a bookstore |
| 4 | Proxies, caching, TLS handshake, HTTP/2 & HTTP/3 | Inspect headers and cache behavior in DevTools |
| 5 | Git mental model, GitHub, branching, `.gitignore` | Create repo, practice branch → PR → merge |
| 6 | Python env, `uv`/venv, first FastAPI app | Build `/` and `/health` endpoints |
| 7 | PaaS deployment, env vars, logs | 🎯 Deploy Hello API + write README |

</details>

<details>
<summary><b>Week 2 — Database Design & SQL Core (Days 8–14)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 8 | Why databases, relational model, tables/rows/keys | Model users and tasks in a spreadsheet first |
| 9 | ERD, entities, attributes, relationships | Draw Task API ERD in dbdiagram.io |
| 10 | 1:1, 1:N, M:N, junction tables, constraints | Design tags + task_tags |
| 11 | DDL: `CREATE`, `ALTER`, data types, `NOT NULL`, `UNIQUE`, `CHECK`, `DEFAULT` | Create the Task API schema |
| 12 | CRUD: `INSERT`, `SELECT`, `UPDATE`, `DELETE`, filters, ordering | 20 SQL drills |
| 13 | Joins: inner, left, right, full, cross, self; aggregates | 10 join exercises |
| 14 | Normalization 1NF→BCNF, denormalization, soft deletes | 🎯 Review schema, seed 1,000 rows |

</details>

<details>
<summary><b>Week 3 — PostgreSQL, SQLAlchemy & Alembic (Days 15–21)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 15 | PostgreSQL types, `uuid`, `timestamptz`, `jsonb`, `numeric` | Migrate schema to Postgres |
| 16 | Indexes: B-tree, composite, partial, covering; `EXPLAIN` | Index lab: before/after query plans |
| 17 | Transactions, ACID, isolation levels | Reproduce dirty/non-repeatable/phantom reads |
| 18 | Row locks, deadlocks, optimistic vs pessimistic locking | Reproduce and fix a deadlock |
| 19 | SQLAlchemy 2.0 models, relationships, sessions | Map Task API to SQLAlchemy |
| 20 | Alembic init, revisions, autogenerate, data migrations | First 3 migrations + downgrade test |
| 21 | Deploy with managed Postgres (Neon/Supabase/RDS) | 🎯 Task API v1 live with real DB |

</details>

<details>
<summary><b>Week 4 — FastAPI Fundamentals (Days 22–28)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 22 | App structure, lifespan, routers, settings | Split app into modules |
| 23 | Path/query params, request body, Pydantic v2 | Add validation + filters |
| 24 | Response models, status codes, error handling | Custom exception handlers |
| 25 | Dependency injection, DB session, pagination | Paginated task list |
| 26 | Middleware, CORS, correlation IDs, logging | Request-ID middleware |
| 27 | OpenAPI/Swagger customization, API versioning | `/api/v1` + rich docs |
| 28 | Review + tests + docs | 🎯 Project 1 core complete & deployed (auth next week) |

</details>

<details>
<summary><b>Week 5 — Authentication, Authorization & Security (Days 29–35)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 29 | Hashing (Argon2/bcrypt), auth vs authz, sessions vs JWT | User model + registration |
| 30 | OAuth2 password flow, JWT access/refresh tokens | Login + refresh + logout |
| 31 | RBAC, permissions, object-level & multi-tenant authz | Owner/admin rules on tasks |
| 32 | OWASP Top 10: injection, XSS, CSRF, SSRF, mass assignment | Attack your own API |
| 33 | CORS, security headers, cookies, rate limiting | Add slowapi/Redis limiter |
| 34 | Secrets, `.env`, pydantic-settings, Vault/KMS, rotation | Move all secrets out of code |
| 35 | Threat modeling (STRIDE) | 🎯 Security review + fixes |

</details>

<details>
<summary><b>Week 6 — Professional FastAPI & Testing (Days 36–42)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 36 | Advanced Pydantic validators, serializers, dependency overrides | Custom field validation |
| 37 | Async SQLAlchemy, session lifecycle, pooling | Convert DB layer to async |
| 38 | pytest fixtures, parametrize, TestClient/HTTPX | 20 unit + API tests |
| 39 | Mocking, Factory Boy, Faker, test DB rollback | Factories + isolated DB tests |
| 40 | Coverage, TDD kata, Ruff, mypy/pyright, pre-commit | TDD a new endpoint |
| 41 | Playwright basics, GitHub Actions CI | E2E smoke + CI pipeline |
| 42 | Refactor + release | 🎯 v1.0 tag + ADR + changelog |

</details>

<details>
<summary><b>Week 7 — Async, Cache, Jobs & Realtime (Days 43–49)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 43 | Event loop, coroutines, tasks, timeouts, cancellation | Async playground exercises |
| 44 | Concurrency vs parallelism, threads vs processes | I/O-bound vs CPU-bound benchmark |
| 45 | Redis basics, data structures, cache-aside, TTL | Cache task list endpoint |
| 46 | Cache stampede, distributed locks, Redis rate limiting | Stampede simulation + fix |
| 47 | Celery broker/worker/retries/Beat/idempotency | Email-sending worker |
| 48 | WebSockets + auth, background tasks | Chat server v1 |
| 49 | Uploads, S3 presigned URLs, email | 🎯 Chat app v1 with attachments |

</details>

<details>
<summary><b>Week 8 — Advanced PostgreSQL (Days 50–56)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 50 | Subqueries, CTEs, recursive CTEs | Org-chart recursive query |
| 51 | Window functions, views, materialized views | Leaderboards + sales report |
| 52 | Functions, triggers, audit tables | Auto-update `updated_at` + audit log |
| 53 | `EXPLAIN ANALYZE`, plans, N+1 | Find and fix 5 slow queries |
| 54 | GIN/GiST, partial/covering indexes, maintenance | Full-text search index |
| 55 | VACUUM, autovacuum, WAL, roles, config | Monitoring query pack |
| 56 | Backup/restore, PITR basics | 🎯 Restore a database from backup |

</details>

<details>
<summary><b>Week 9 — Project 2: E-commerce Backend (Days 57–63)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 57 | Domain modeling + ERD review | Full e-commerce ERD |
| 58 | Catalog, search, filter, pagination | Product APIs |
| 59 | Order state machine + transactions | Cart → checkout |
| 60 | Inventory concurrency, idempotent checkout, payments | Payment simulation + webhook |
| 61 | Reviews, RBAC admin, audit columns, soft delete | Admin panel APIs |
| 62 | Unit/integration/contract tests | Coverage > 80% |
| 63 | Index + query optimization + load test | 🎯 E-commerce v1 |

</details>

<details>
<summary><b>Week 10 — Docker, Nginx, CI/CD & Deploy (Days 64–70)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 64 | Linux filesystem, permissions, processes, SSH | Server scavenger hunt |
| 65 | Docker images, layers, multi-stage, non-root | Production Dockerfile |
| 66 | Compose: api + db + redis + worker | Full local stack |
| 67 | Nginx reverse proxy, TLS, gzip, rate limit; Uvicorn/Gunicorn | Nginx in front of API |
| 68 | GitHub Actions CI/CD, migrations, secrets | Push-to-deploy pipeline |
| 69 | Blue-green / rolling deploys, health checks, rollback | Zero-downtime rehearsal |
| 70 | DNS, HTTPS, Let's Encrypt, production checklist | 🎯 E-commerce deployed |

</details>

<details>
<summary><b>Week 11 — Observability, Performance & Load Testing (Days 71–77)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 71 | Structured logging, correlation IDs, centralization | JSON logs + request tracing |
| 72 | Metrics, Prometheus, Grafana, RED/USE | Dashboard for API + DB |
| 73 | OpenTelemetry, Sentry, SLI/SLO/SLA, alerts | Error tracking + SLO |
| 74 | Latency vs throughput, P50/P95/P99, profiling | Profile a slow endpoint |
| 75 | Caching, pool tuning, query optimization | Optimize top 3 endpoints |
| 76 | Locust load testing, stress/spike/soak | Load test report |
| 77 | k6 + capacity planning | 🎯 Performance report + fixes |

</details>

<details>
<summary><b>Week 12 — Scaling, HA & Disaster Recovery (Days 78–84)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 78 | Connection pooling, PgBouncer, pool sizing | Pool tuning experiment |
| 79 | Read replicas, replication lag, failover | Route reads to replica |
| 80 | Partitioning, sharding, shard keys, consistent hashing | Partition a large table |
| 81 | CQRS, distributed cache/locks, consistency | Cache + lock design doc |
| 82 | Backups, WAL archiving, PITR, restore drill | Restore to a point in time |
| 83 | RPO/RTO, incident response, BCP, game day | DR runbook + drill |
| 84 | Multi-tenancy, replicas, monitoring | 🎯 Project 4 SaaS v1 |

</details>

<details>
<summary><b>Week 13 — Architecture, Distributed Systems & Capstone (Days 85–90)</b></summary>

| Day | Learn | Build / Exercise |
|---|---|---|
| 85 | Clean/layered architecture, repository, service layer, DI, DDD basics | Refactor to layers |
| 86 | Modular monolith, boundaries, design patterns | Enforce module boundaries |
| 87 | RabbitMQ/Kafka, delivery guarantees, outbox, saga | Publish order events |
| 88 | Microservices, API gateway, discovery, resilience | Split one service |
| 89 | CAP, ACID vs BASE, load balancing, backpressure | System design mock |
| 90 | Project 5 slice + portfolio | 🎯 Demo day + retrospective |

</details>

### How each chapter is structured

Every part follows the same shape so your brain can predict it:

1. 🧸 **Explain it to a 10-year-old** + 🌍 **real-world analogy**
2. 📚 **Core concepts**, diagrams, and code
3. 🔐 **Security spotlight** and ⚙️ **production notes**
4. 🛠️ **Build** task and ✍️ **exercises**
5. 🧠 **Active recall** questions (answers hidden)
6. 🔁 **Spaced repetition** instruction
7. 📚 **Curated resources**

---

## Part 0: The Learning Engine

> 🧸 **Explain it to a 10-year-old:** Your brain is not a bucket you pour facts into. It is a muscle. You get strong by *pulling*, not by *watching*. Reading feels easy and makes you feel smart, but only retrieval builds memory.

> 🌍 **Real-world analogy:** Learning backend engineering is like learning to cook. Watching 100 cooking videos does not feed anyone. You have to burn some rice, taste it, adjust, and cook again next week.

### Why this curriculum works

| Principle | How this book applies it |
|---|---|
| **Project-based learning** | Every concept lands inside a running project, not a disposable snippet. |
| **Active recall** | Each chapter ends with closed-book questions before answers. |
| **Spaced repetition** | Explicit review schedule at 1, 3, 7, 14, 30, 60 days. |
| **Interleaving** | Old topics return inside new projects (e.g., indexes reappear in the e-commerce load test). |
| **Desirable difficulty** | Exercises are slightly harder than the examples on purpose. |
| **Concrete → abstract** | Analogy first, then formal definition, then code. |
| **Immediate feedback** | Tests, `EXPLAIN ANALYZE`, load tests, and deployments tell you the truth. |

### The 3-pass method for hard topics

1. **Pass 1 — Tour (30 min):** get the shape. Do not chase every detail.
2. **Pass 2 — Build (2–4 hours):** implement the smallest real version.
3. **Pass 3 — Teach (30 min):** write a short explanation with a diagram and one trade-off.

> ⚠️ **Do not get stuck in tutorial hell.** If you have watched two videos on a topic, stop and build. Confusion is resolved by action and feedback, not by more input.

### Using AI without outsourcing your brain

AI is a brilliant tutor and a terrible substitute for practice.

| ✅ Good use | ❌ Bad use |
|---|---|
| "Explain this error like I'm new." | "Write my whole project." |
| "Quiz me on transaction isolation." | "Give me the answer before I try." |
| "Review my schema for missing constraints." | Copy-paste code you cannot explain. |
| "Give me 5 edge cases for this endpoint." | Letting AI hide the bug from you. |

**Rule:** never merge code you cannot explain, test, or debug at 2 a.m.

### Portfolio mindset

By Day 90 you should own:

- 5–6 deployed repositories with READMEs, diagrams, and tests
- 1 architecture decision record (ADR) per major choice
- 1 load-test report with before/after numbers
- 1 disaster-recovery runbook you actually executed
- 1 system design document for a project you built

That portfolio is worth more than a certificate.

### 🛠️ Build: your study system

- [ ] Create an Anki deck named **Backend 90**
- [ ] Create a GitHub repo `backend-journey` with a `README.md`
- [ ] Add a `notes/` folder with one file per part
- [ ] Schedule 30 minutes of review every morning
- [ ] Copy the tracker from [Appendix E](#appendix-e-90-day-tracker)
- [ ] Bookmark the [Resource Library](#appendix-d-curated-resource-library)
- [ ] Write your goal for Day 90 in one sentence

### 🧠 Active Recall

<details>
<summary>1. Why is active recall stronger than rereading?</summary>

Rereading creates familiarity, not retrieval strength. Recalling from memory forces the brain to reconstruct the idea, which builds durable, accessible memory.

</details>

<details>
<summary>2. What makes a good flashcard?</summary>

One atomic idea, a clear question on the front, and the *why* or a concrete example on the back. Avoid vague cards and long lists.

</details>

<details>
<summary>3. Why interleave topics instead of studying one subject for weeks?</summary>

Interleaving forces you to choose the right approach, improving discrimination and transfer. It feels harder but produces better long-term learning.

</details>

<details>
<summary>4. What should you do when you get stuck?</summary>

Build the smallest runnable example, add a test or measurement, and isolate one variable. Use AI to explain errors, not to skip the struggle.

</details>

<details>
<summary>5. Why deploy early?</summary>

Deployment exposes real constraints (config, networking, TLS, migrations, logs) that local tutorials hide. Shipping early turns abstract knowledge into feedback.

</details>

### 🔁 Spaced Repetition

- **Today:** set up the deck and tracker.
- **Day +1:** review your Day 90 goal and adjust the plan.
- **Day +3:** check whether your daily rhythm is realistic.
- **Day +7:** review the first week's flashcards.
- **Day +14:** refine your note-taking system.
- **Day +30:** assess whether you are building more than reading.

### 📚 Resources

- [Learning How to Learn (Coursera)](https://www.coursera.org/learn/learning-how-to-learn)
- [Make It Stick — retrieval practice companion](https://www.retrievalpractice.org/make-it-stick)
- [Feynman Technique](https://fs.blog/feynman-technique/)
- [Anki manual](https://docs.ankiweb.net/)
- [Roadmap.sh Backend](https://roadmap.sh/backend)

---

## Part 1: Web Fundamentals

> 🧸 **Explain it to a 10-year-old:** The internet is a giant postal system. Your computer writes a letter (request), writes the address (URL/DNS), hands it to a delivery truck (TCP), seals it in a locked box (TLS), and a far-away computer writes a letter back (response). Your browser opens the envelope and shows you the picture.

> 🌍 **Real-world analogy:** A restaurant.
> - **DNS** = the phone book that finds the restaurant's address.
> - **IP address** = the street address.
> - **Port** = the specific door (kitchen entrance vs customer entrance).
> - **TCP** = a waiter who confirms every dish arrived.
> - **UDP** = shouting across the room — fast, but no confirmation.
> - **HTTP** = the menu language you use to order.
> - **HTTPS** = the same conversation inside a soundproof, locked booth.

### 1.1 What happens when you type a URL

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as DNS Resolver
    participant S as Server
    B->>B: Parse URL, check caches
    B->>D: What is the IP for example.com?
    D-->>B: 93.184.216.34
    B->>S: TCP handshake (SYN, SYN-ACK, ACK)
    B->>S: TLS handshake (certificate + keys)
    B->>S: GET / HTTP/1.1 (headers, cookies)
    S-->>B: 200 OK + HTML
    B->>B: Parse HTML, fetch CSS/JS/images
    B->>B: Render page
```

**The full path, in order:**

1. **URL parsing** — scheme (`https`), host (`example.com`), port (`443`), path (`/blog`), query (`?page=2`), fragment (`#comments`).
2. **Browser cache** — have we seen this recently? Is it still fresh?
3. **DNS resolution** — browser cache → OS cache → resolver → root → TLD → authoritative nameserver.
4. **TCP connection** — three-way handshake; reliable, ordered bytes.
5. **TLS handshake** — verify certificate, agree on keys, encrypt the channel.
6. **HTTP request** — method, path, headers, optional body.
7. **Server processing** — routing, auth, business logic, database, caching.
8. **HTTP response** — status, headers, body.
9. **Rendering** — HTML parsed, sub-resources fetched, page painted.
10. **Connection reuse / close** — keep-alive or HTTP/2 multiplexing.

> 💡 **Interview favorite:** "What happens when you type google.com?" Answer in layers: DNS → TCP → TLS → HTTP → server → render. Add caching and CDN at each layer for a senior-level answer.

### 1.2 DNS — the internet's phone book

| Record | Meaning | Example |
|---|---|---|
| `A` | Domain → IPv4 | `example.com → 93.184.216.34` |
| `AAAA` | Domain → IPv6 | `example.com → 2606:2800:...` |
| `CNAME` | Alias to another name | `www → example.com` |
| `MX` | Mail server | `example.com → mail.example.com` |
| `TXT` | Text proof (SPF, DKIM, verification) | `v=spf1 include:...` |
| `NS` | Which nameservers are authoritative | `ns1.example.com` |

- **TTL (Time To Live):** how long resolvers may cache an answer. Low TTL = faster changes, more DNS traffic.
- **Propagation:** DNS changes are not instant; caches must expire.
- **Subdomains:** `api.example.com`, `admin.example.com` are separate names pointing to (possibly) different servers.

```bash
# Try these
nslookup example.com
dig example.com A
dig +short api.github.com
curl -v https://example.com
```

> ⚙️ **Production note:** Put your API behind a DNS name you control, not a raw IP. IPs change; DNS names let you fail over, add load balancers, and move clouds.

### 1.3 IP, TCP, UDP, and ports

| Concept | What it is | Analogy |
|---|---|---|
| **IP address** | Unique address of a machine | Street address |
| **Port** | Number identifying a service on that machine | Apartment number |
| **TCP** | Reliable, ordered, connection-oriented | Registered mail with tracking |
| **UDP** | Unreliable, fast, connectionless | Postcard tossed in the mail |
| **Socket** | IP + port pair | A specific mailbox |

- HTTP/1.1 and HTTP/2 run over **TCP**. HTTP/3 runs over **QUIC/UDP**.
- Common ports: `80` HTTP, `443` HTTPS, `5432` PostgreSQL, `6379` Redis, `8000` local dev.
- **TCP** is used when correctness matters (web pages, APIs, databases). **UDP** is used when speed matters more than perfect delivery (video calls, games, DNS queries).

> 🔐 **Security spotlight:** TLS protects data *in transit*. It does not protect data *at rest* and does not prove the server is trustworthy — only that the certificate matches the domain and a trusted authority signed it.

### 1.4 Client–server architecture

```mermaid
flowchart LR
    C1[📱 Mobile Client] --> LB[⚖️ Load Balancer]
    C2[💻 Browser] --> LB
    C3[🤖 Another Service] --> LB
    LB --> A1[🐍 FastAPI #1]
    LB --> A2[🐍 FastAPI #2]
    A1 --> DB[(🐘 PostgreSQL)]
    A2 --> DB
    A1 --> R[(⚡ Redis)]
    A2 --> R
```

- **Client** initiates requests; **server** waits and responds.
- Servers should be **stateless** where possible: any instance can handle any request. State lives in the database, Redis, or a token.
- **Horizontal scaling** = add more servers. **Vertical scaling** = make one server bigger.

### 1.5 HTTP and HTTPS

**HTTP is a text-based request/response protocol.** It is *stateless*: each request stands alone unless you add state (cookies, tokens, sessions).

```http
GET /api/v1/tasks?status=open&limit=20 HTTP/1.1
Host: api.example.com
Authorization: Bearer eyJhbGciOi...
Accept: application/json
User-Agent: curl/8.5.0
```

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Cache-Control: private, max-age=60
X-Request-ID: 8f3c2a1e

{"items": [], "next_cursor": null}
```

**HTTPS = HTTP + TLS.** TLS gives you:

- **Encryption** — nobody on the wire can read it.
- **Integrity** — tampering is detected.
- **Authentication** — the certificate proves you reached the intended domain.

**TLS handshake (simplified):**

1. Client says hello, lists supported cipher suites and TLS versions.
2. Server sends its certificate and chooses parameters.
3. Client verifies the certificate chain against trusted roots.
4. Both derive a shared session key (Diffie–Hellman).
5. Encrypted HTTP flows over the connection.

> 💡 **HTTP versions:** HTTP/1.1 (one request at a time per connection, keep-alive), HTTP/2 (multiplexed streams over one TCP connection, header compression), HTTP/3 (QUIC over UDP, faster handshake, better on lossy networks).

### 1.6 HTTP methods

| Method | Purpose | Safe? | Idempotent? | Body? |
|---|---|---|---|---|
| `GET` | Read a resource | ✅ | ✅ | No (by convention) |
| `POST` | Create / non-idempotent action | ❌ | ❌ | Yes |
| `PUT` | Replace a resource completely | ❌ | ✅ | Yes |
| `PATCH` | Partially update a resource | ❌ | Usually not guaranteed | Yes |
| `DELETE` | Remove a resource | ❌ | ✅ | Rarely |
| `HEAD` | Like GET but headers only | ✅ | ✅ | No |
| `OPTIONS` | Discover allowed methods / CORS preflight | ✅ | ✅ | No |

**Safe** = does not change server state. **Idempotent** = repeating the request has the same effect as doing it once.

> 🧸 **Idempotency analogy:** Pressing an elevator button once or five times still calls one elevator. That is idempotent. Sending a payment five times is *not* — unless you attach an idempotency key so the server deduplicates.

### 1.7 Status codes

| Range | Meaning | Common codes |
|---|---|---|
| `1xx` | Informational | `100 Continue`, `101 Switching Protocols` (WebSockets) |
| `2xx` | Success | `200 OK`, `201 Created`, `202 Accepted`, `204 No Content` |
| `3xx` | Redirection | `301 Moved Permanently`, `304 Not Modified`, `307 Temporary Redirect` |
| `4xx` | Client error | `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `409 Conflict`, `422 Unprocessable Entity`, `429 Too Many Requests` |
| `5xx` | Server error | `500 Internal Server Error`, `502 Bad Gateway`, `503 Service Unavailable`, `504 Gateway Timeout` |

**Rules of thumb:**

- `401` = "I don't know who you are." `403` = "I know who you are, but you can't do this."
- `409` = conflict with current state (duplicate email, stock exhausted).
- `422` = syntactically valid JSON but semantically invalid (Pydantic validation errors).
- `500` = a bug on your side. Never leak stack traces to clients.

### 1.8 Headers and content negotiation

Headers carry metadata: who you are, what format you accept, how to cache, how to trace.

| Header | Purpose |
|---|---|
| `Authorization` | Credentials (`Bearer <token>`, `Basic ...`) |
| `Content-Type` | Format of the body (`application/json`) |
| `Accept` | Format the client wants |
| `Accept-Encoding` / `Content-Encoding` | Compression (`gzip`, `br`) |
| `Cache-Control` | Caching policy |
| `ETag` / `If-None-Match` | Conditional requests |
| `X-Request-ID` / `traceparent` | Correlation and tracing |
| `Set-Cookie` / `Cookie` | State |
| `Location` | Where a created resource lives (`201`) |
| `Retry-After` | When to retry (`429`, `503`) |

**Content negotiation** = client and server agree on representation (`Accept: application/json` vs `text/html` vs `application/xml`).

### 1.9 Cookies vs sessions vs tokens

| Approach | Where state lives | Pros | Cons |
|---|---|---|---|
| **Cookie** | Client stores small key-values | Simple, automatic | Size limits, CSRF risk, privacy |
| **Server session** | Server/Redis stores session, cookie holds ID | Easy revocation, small cookie | Needs shared store across instances |
| **JWT** | Client stores signed token | Stateless, scales easily | Hard to revoke, size, must validate carefully |

> 🧸 **Cookie analogy:** a coat-check ticket. The ticket is not your coat; it is a reference the server can look up. A JWT is more like a signed wristband that already contains your name and permissions.

### 1.10 Proxies and CDNs

- **Forward proxy** — sits in front of *clients* (company egress filter, VPN).
- **Reverse proxy** — sits in front of *servers* (Nginx, load balancer, API gateway).
- **CDN** — geographically distributed reverse proxy cache for static and sometimes dynamic content.

```mermaid
flowchart LR
    U[User] --> CDN[🌍 CDN edge cache]
    CDN -->|miss| LB[⚖️ Load balancer]
    LB --> API[🐍 API]
    API --> DB[(🐘 DB)]
```

> ⚙️ **Production note:** Your FastAPI app should almost never be exposed directly. Put Nginx or a cloud load balancer in front for TLS, compression, static files, rate limiting, and connection handling.

### 1.11 HTTP caching

| Header | Meaning |
|---|---|
| `Cache-Control: no-store` | Never cache |
| `Cache-Control: private, max-age=60` | Only browser may cache for 60s |
| `Cache-Control: public, max-age=3600` | Shared caches may cache for 1h |
| `ETag` | Fingerprint of the representation |
| `If-None-Match` | "Only send if the ETag changed" → `304` |
| `Last-Modified` / `If-Modified-Since` | Time-based validation |

**Cache flow:**

```mermaid
flowchart TD
    A[Request] --> B{Fresh in cache?}
    B -->|yes| C[✅ Serve from cache]
    B -->|no| D{Validator available?}
    D -->|yes| E[Ask server: changed?]
    E -->|304| F[✅ Reuse cached body]
    E -->|200| G[Download + store]
    D -->|no| G
```

> 🔐 **Security spotlight:** Never cache authenticated responses in shared caches unless you fully understand `Vary` and `private`. A misconfigured CDN can serve one user's data to another.

### 1.12 REST API principles

**REST** is an architectural style, not a library.

| Principle | Meaning | Example |
|---|---|---|
| **Client–server** | Separate UI from data | React app + FastAPI |
| **Statelessness** | Each request carries its own context | JWT in `Authorization` |
| **Cacheability** | Responses declare if they can be cached | `Cache-Control` |
| **Uniform interface** | Predictable resources and verbs | `/tasks/{id}` + `GET` |
| **Layered system** | Proxies, gateways, load balancers allowed | Nginx in front |
| **Code on demand** (optional) | Server sends executable code | JS bundles |

**Resource naming rules:**

```text
✅ GET    /api/v1/tasks
✅ GET    /api/v1/tasks/42
✅ POST   /api/v1/tasks
✅ PATCH  /api/v1/tasks/42
✅ DELETE /api/v1/tasks/42
✅ GET    /api/v1/tasks/42/comments

❌ GET  /getAllTasks
❌ POST /createTask
❌ GET  /tasks/delete/42
❌ /api/v1/task_list
```

**Plural nouns, no verbs in paths, HTTP verbs carry the action, hierarchy for ownership.**

### 1.13 JSON

JSON is the lingua franca of APIs.

```json
{
  "id": 42,
  "title": "Write the report",
  "done": false,
  "tags": ["work", "urgent"],
  "owner": {"id": 7, "name": "Ada"},
  "created_at": "2026-01-15T09:30:00Z"
}
```

**Rules:**

- Keys are strings in double quotes. No comments. No trailing commas.
- Use ISO 8601 UTC timestamps (`2026-01-15T09:30:00Z`).
- Money should be integer minor units (`1999` cents) or strings — never floats for currency.
- Prefer `null` over missing fields when the field is meaningful.
- Keep responses consistent: same field names and shapes across endpoints.

### 1.14 REST vs GraphQL vs gRPC

| | REST | GraphQL | gRPC |
|---|---|---|---|
| Transport | HTTP/1.1 or 2 | Usually HTTP | HTTP/2 |
| Payload | JSON (usually) | JSON | Protobuf (binary) |
| Strength | Simple, cacheable, universal | Client asks exactly what it needs | Fast, typed, streaming |
| Weakness | Over/under-fetching | Complexity, caching harder | Browser support, debugging |
| Best for | Public APIs, CRUD | Aggregating many sources, mobile | Internal service-to-service |

> 💡 Start with REST. Choose GraphQL when clients need flexible shapes. Choose gRPC for high-performance internal calls.

### 1.15 API design essentials

**Versioning**

```text
/api/v1/tasks      ← URL versioning (most common, easiest)
Accept: application/vnd.api+json; version=1   ← header versioning
```

Never break clients silently. Add fields freely; remove or rename only in a new major version.

**Pagination**

| Style | How | Pros | Cons |
|---|---|---|---|
| Offset | `?limit=20&offset=40` | Simple, jump to page | Slow on large offsets, unstable if data changes |
| Cursor | `?limit=20&cursor=eyJpZCI6NDJ9` | Stable, fast | No random page access |

```json
{
  "items": [...],
  "next_cursor": "eyJpZCI6NDJ9",
  "has_more": true
}
```

**Filtering, sorting, searching**

```text
GET /api/v1/tasks?status=open&priority=high&sort=-created_at&q=report
```

- Whitelist sortable fields. Never interpolate user input into SQL.
- Bound `limit` (e.g., max 100) to protect the database.

**Idempotency**

For `POST` operations that must not duplicate (payments, orders), accept an `Idempotency-Key` header. Store the key + result; return the same result for repeats.

**Rate limiting**

Return `429` with `Retry-After`. Common algorithms: fixed window, sliding window, token bucket, leaky bucket.

### 1.16 What "stateless" really means

A stateless API can serve any request on any instance because the request contains everything needed (token, tenant ID, version) and shared state lives in a database/cache.

```mermaid
flowchart LR
    U[Request with JWT] --> A1[API #1]
    U --> A2[API #2]
    A1 --> R[(Redis sessions)]
    A2 --> R
```

If you store "logged-in user" only in one process's memory, you cannot scale horizontally and you lose sessions on restart.

### 🛠️ Build: your first HTTP playground

1. Pick a public API (GitHub, JSONPlaceholder, httpbin).
2. Run and record the output of:

```bash
curl -i https://jsonplaceholder.typicode.com/posts/1
curl -i -X POST https://jsonplaceholder.typicode.com/posts \
  -H "Content-Type: application/json" \
  -d '{"title":"hello","body":"world","userId":1}'
curl -i https://jsonplaceholder.typicode.com/posts/999999
curl -I https://github.com
```

3. For each response, identify: status code, `Content-Type`, caching headers, body shape.
4. Draw the request lifecycle for one of them, including DNS, TCP, TLS, HTTP.

### ✍️ Exercises

1. **Status code drill:** choose the correct code for: duplicate email, expired token, deleting an already-deleted item, invalid JSON, server bug, too many requests, resource created.
2. **REST redesign:** turn these into REST endpoints: `getUserOrders`, `markOrderPaid`, `searchProductsByName`, `deleteReview`.
3. **Pagination design:** design cursor pagination for a feed ordered by `created_at DESC, id DESC`. What must the cursor contain?
4. **Idempotency:** design a payment endpoint that is safe to retry. What do you store, and for how long?
5. **Caching:** which of these can be cached publicly: product list, current user's cart, static logo, exchange rates? Why?
6. **DNS:** explain why lowering TTL before a migration is smart, and what can still go wrong.
7. **GraphQL vs REST:** list two cases where GraphQL would hurt more than help.

### 🧠 Active Recall

<details>
<summary>1. Walk through what happens after you press Enter on a URL.</summary>

URL parse → cache check → DNS → TCP handshake → TLS handshake → HTTP request → server processing → response → render → sub-resource fetches. Caches and CDNs can short-circuit several steps.

</details>

<details>
<summary>2. Difference between 401 and 403?</summary>

401 means unauthenticated (missing/invalid credentials). 403 means authenticated but not allowed.

</details>

<details>
<summary>3. Which HTTP methods are safe and which are idempotent?</summary>

Safe: GET, HEAD, OPTIONS. Idempotent: GET, HEAD, OPTIONS, PUT, DELETE. POST is neither. PATCH is generally not guaranteed idempotent.

</details>

<details>
<summary>4. Why is HTTP called stateless, and how do we add state?</summary>

Each request is independent; the server does not rely on memory of previous requests. State is added via cookies, server-side sessions, or tokens (JWT), plus shared stores like Redis.

</details>

<details>
<summary>5. Offset vs cursor pagination — when do you choose which?</summary>

Offset for small/admin datasets where page jumping matters. Cursor for large, changing feeds where stability and performance matter.

</details>

<details>
<summary>6. What does TLS actually guarantee?</summary>

Encryption in transit, integrity, and authentication of the server's domain via certificates. It does not guarantee the server is honest or that data is safe at rest.

</details>

<details>
<summary>7. Reverse proxy vs forward proxy?</summary>

Reverse proxy sits in front of servers (Nginx, load balancer). Forward proxy sits in front of clients (corporate egress, VPN).

</details>

<details>
<summary>8. What is idempotency and why does it matter for payments?</summary>

Repeating the same request has the same effect as sending it once. Networks retry; without idempotency keys a retried payment can charge a customer twice.

</details>

### 🔁 Spaced Repetition

- **Today:** create 10 flashcards (methods, status codes, DNS records, TLS, caching).
- **Day +1:** redraw the URL lifecycle without notes.
- **Day +3:** redo the status code drill.
- **Day +7:** explain REST vs GraphQL vs gRPC to someone.
- **Day +14:** design pagination for Project 1.
- **Day +30:** revisit HTTP caching when adding Redis.

### 📚 Resources

- [MDN — HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP)
- [MDN — Learn Web Development](https://developer.mozilla.org/en-US/docs/Learn)
- [Cloudflare — What is DNS?](https://www.cloudflare.com/learning/dns/what-is-dns/)
- [Cloudflare — What is HTTPS?](https://www.cloudflare.com/learning/ssl/what-is-https/)
- [HTTP/3 explained](https://http3-explained.haxx.se/)
- [REST API Tutorial](https://restfulapi.net/)
- [JSON.org](https://www.json.org/json-en.html)
- [roadmap.sh/backend](https://roadmap.sh/backend)
- [httpbin](https://httpbin.org/) — test HTTP requests
- [JSONPlaceholder](https://jsonplaceholder.typicode.com/) — fake REST API

---

## Part 2: Git, GitHub, and Your First Deployment

> 🧸 **Explain it to a 10-year-old:** Git is a time machine for your project. Every time you finish a small piece of work, you take a snapshot. If you break something, you can travel back to a snapshot that worked. GitHub is the online locker where you keep those snapshots safe and share them.

> 🌍 **Real-world analogy:** Git is like saving a video game before a boss fight. You can try risky things, and if you die, you reload. Branches are parallel save files.

### 2.1 The Git mental model

Git stores **snapshots**, not diffs. A commit points to a complete tree of your files plus metadata (author, message, parent commit).

```mermaid
flowchart LR
    A["commit A"] --> B["commit B"] --> C["commit C"]
    C --> D["branch: feature/login"]
    C --> E["branch: main"]
    D --> F["commit D"]
    F --> G["merge into main"]
    E --> G
```

| Area | What it is |
|---|---|
| **Working directory** | Your actual files |
| **Staging area (index)** | What will go into the next commit |
| **Local repository** | Commits on your machine |
| **Remote** | GitHub/GitLab copy |

### 2.2 The commands you will use daily

```bash
git init
git status
git add .
git commit -m "feat: add task creation endpoint"
git log --oneline --graph --decorate
git diff
git diff --staged

git switch -c feature/task-filters
git add .
git commit -m "feat: filter tasks by status"
git push -u origin feature/task-filters

git switch main
git pull --rebase
git merge feature/task-filters
git push
```

**Undo toolkit:**

| Situation | Command |
|---|---|
| Unstage a file | `git restore --staged file.py` |
| Discard local changes to a file | `git restore file.py` |
| Fix the last commit message | `git commit --amend` |
| Undo a pushed commit safely | `git revert <sha>` |
| See who changed a line | `git blame file.py` |
| Find the commit that broke it | `git bisect` |

> ⚠️ **Never** run `git reset --hard` on work you have not backed up. **Never** force-push to `main` on a shared repo.

### 2.3 Commit messages that help future you

Use Conventional Commits:

```text
feat: add refresh token rotation
fix: prevent duplicate checkout with idempotency key
docs: document pagination contract
refactor: extract order pricing into service layer
test: cover expired JWT rejection
chore: upgrade FastAPI to 0.115
perf: add composite index for task listing
```

Format: `type(scope): imperative summary`. The body explains **why**, not what.

### 2.4 `.gitignore` for Python projects

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
.env.*
!.env.example
.pytest_cache/
.ruff_cache/
.mypy_cache/
htmlcov/
.coverage
dist/
build/
*.egg-info/
*.sqlite3
.DS_Store
```

> 🔐 **Security spotlight:** `.env` must never be committed. Commit `.env.example` with **names only**, never values. Add a pre-commit secret scanner (gitleaks) on Day 1, not after an incident.

### 2.5 Branching and pull requests

A simple, professional flow:

1. `main` is always deployable.
2. Create a short-lived branch per change.
3. Open a PR early (draft is fine).
4. CI runs lint + tests.
5. At least one review (or a self-review checklist if solo).
6. Squash or merge; delete the branch.
7. Deploy from `main`.

**PR checklist:**

- [ ] Tests added/updated and passing
- [ ] No secrets, debug prints, or commented-out code
- [ ] Migration included and reversible
- [ ] API change documented in `CHANGELOG.md`
- [ ] Screenshots/logs for behavior changes
- [ ] Rollback plan noted

### 2.6 Python environment with `uv` (recommended) or `venv`

```bash
# Modern, fast
uv init task-api
cd task-api
uv add fastapi "uvicorn[standard]" pydantic-settings
uv run fastapi dev main.py

# Traditional
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install "fastapi[standard]"
uvicorn main:app --reload
```

**Project skeleton (start simple, grow deliberately):**

```text
task-api/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   └── routers/
│       └── tasks.py
├── tests/
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

> 💡 Pin dependencies in `pyproject.toml`/lockfile. "It worked yesterday" is usually an unpinned dependency.

### 2.7 Hello FastAPI

```python
# app/main.py
from fastapi import FastAPI

app = FastAPI(title="Hello API", version="0.1.0")


@app.get("/")
def root():
    return {"message": "Hello, backend!", "status": "ok"}


@app.get("/health")
def health():
    return {"status": "healthy"}
```

```bash
uv run fastapi dev app/main.py
# open http://127.0.0.1:8000/docs
```

### 2.8 Deploy on Day 1

Pick one PaaS and ship:

- **Render** — connect GitHub, set build/start commands, add env vars.
- **Railway** — similar, good Postgres/Redis add-ons.
- **Fly.io** — Docker-based, global regions.
- **FastAPI Cloud** — official first-party option.

**Start command:**

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

**Minimum production settings:**

```text
ENVIRONMENT=production
LOG_LEVEL=info
DATABASE_URL=postgresql+asyncpg://...
SECRET_KEY=<generated-random-value>
```

**Deployment checklist:**

- [ ] App boots from a clean environment
- [ ] `/health` returns 200
- [ ] Secrets come from the platform, not the repo
- [ ] Logs are visible in the dashboard
- [ ] You know how to roll back (redeploy previous commit)

> ⚙️ **Production note:** `--reload` is for local development only. It watches files and restarts workers — unacceptable in production.

### 2.9 Rollback practice

1. Deploy a commit that intentionally breaks `/health`.
2. Watch the platform health check fail.
3. Roll back to the previous deploy (dashboard button or `git revert` + push).
4. Confirm recovery.
5. Write down how long it took. That is your first **RTO** measurement.

### 🛠️ Build: Project 0 — Hello API

- [ ] GitHub repo with README (what it is, how to run, how to deploy)
- [ ] `/` and `/health` endpoints
- [ ] `.gitignore` + `.env.example`
- [ ] Deployed public URL
- [ ] `CHANGELOG.md` with `v0.1.0`
- [ ] One feature branch + PR merged

### ✍️ Exercises

1. Create a branch, make three commits, squash them into one, and explain what changed.
2. Recover a deleted file using `git restore` and then using `git checkout <sha> -- file`.
3. Write five conventional commit messages for changes you made today.
4. Add a GitHub Actions workflow that runs `ruff check .` on every push.
5. Break your deployment, roll back, and record the timeline.

### 🧠 Active Recall

<details>
<summary>1. What is the difference between `git add` and `git commit`?</summary>

`git add` stages changes into the index; `git commit` records the staged snapshot permanently in local history.

</details>

<details>
<summary>2. Merge vs rebase?</summary>

Merge creates a merge commit and preserves branch history. Rebase rewrites commits onto a new base for a linear history. Rebase local branches; avoid rebasing shared branches.

</details>

<details>
<summary>3. Why is `main` kept deployable?</summary>

So you can ship at any time, roll back predictably, and avoid long-lived integration risk. Work happens on short branches.

</details>

<details>
<summary>4. What belongs in `.env.example`?</summary>

Variable names and safe placeholder values, never real secrets. It documents required configuration.

</details>

<details>
<summary>5. Why is `--reload` dangerous in production?</summary>

It watches files and restarts processes, causing downtime, duplicate workers, and unpredictable behavior.

</details>

### 🔁 Spaced Repetition

- **Today:** make a Git command flashcard deck (10 cards).
- **Day +1:** recreate the repo from scratch and deploy again.
- **Day +3:** practice a revert and a rollback.
- **Day +7:** teach branching to a friend.
- **Day +14:** add CI to the repo if not done.

### 📚 Resources

- [Pro Git (free book)](https://git-scm.com/book/en/v2)
- [GitHub Skills](https://skills.github.com/)
- [Conventional Commits](https://www.conventionalcommits.org/)
- [Oh Shit, Git!?!](https://ohshitgit.com/)
- [uv documentation](https://docs.astral.sh/uv/)
- [FastAPI — First Steps](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [Render Docs](https://render.com/docs)
- [Railway Docs](https://docs.railway.com/)
- [Fly.io Docs](https://fly.io/docs/)
- [The Twelve-Factor App](https://12factor.net/)

---

## Part 3: SQL and Relational Database Design

> 🧸 **Explain it to a 10-year-old:** A database is a set of very strict notebooks. Each notebook is a table. Each row is one thing (one user, one order). Each column is a fact about that thing. The strict rules stop you from writing nonsense, like an order with no customer.

> 🌍 **Real-world analogy:** A library.
> - **Table** = a shelf category (books, members, loans).
> - **Row** = one book or one member.
> - **Primary key** = the unique barcode on each item.
> - **Foreign key** = a loan record pointing to a real book and a real member.
> - **Constraint** = the librarian refusing to file a loan for a book that does not exist.
> - **Index** = the catalog that lets you find a book without walking every shelf.

> 🏗️ **Design before ORM.** You cannot let SQLAlchemy think for you until you can model relationships on paper. ORMs hide SQL; they do not hide bad design.

### 3.1 Why relational databases still win

| Strength | Meaning |
|---|---|
| **Structured data** | Types, constraints, and relationships enforced by the database |
| **ACID transactions** | Money, inventory, and bookings stay correct under concurrency |
| **Declarative queries** | Ask *what* you want; the planner decides *how* |
| **Mature tooling** | Backups, replication, monitoring, migrations |
| **Integrity** | Foreign keys prevent orphaned rows |

Relational databases are the default for transactional business data. Choose something else only for a specific access pattern (documents, search, time series, blobs).

### 3.2 The three levels of database design

```mermaid
flowchart LR
    A["🧠 Conceptual<br/>What things exist?"] --> B["📐 Logical<br/>Tables, keys, relationships"]
    B --> C["💾 Physical<br/>Types, indexes, partitions"]
```

| Level | Question | Artifact |
|---|---|---|
| **Conceptual** | What are the entities and how do they relate? | ERD with names and cardinalities |
| **Logical** | What tables, columns, keys, constraints? | Normalized schema |
| **Physical** | What types, indexes, storage, partitioning? | PostgreSQL DDL |

**Process:**

1. List nouns → candidate entities (`user`, `task`, `order`, `product`).
2. List verbs → relationships and actions (`user creates task`, `order contains products`).
3. Decide cardinality (1:1, 1:N, M:N).
4. Assign keys.
5. Add constraints.
6. Normalize.
7. Add indexes for real query patterns.
8. Review with real queries and sample data.

### 3.3 Entity-Relationship Diagrams (ERD)

```mermaid
erDiagram
    USERS ||--o{ TASKS : owns
    USERS ||--o{ PROJECTS : creates
    PROJECTS ||--o{ TASKS : contains
    TASKS ||--o{ COMMENTS : has
    TASKS }o--o{ TAGS : labeled_with
    USERS {
        uuid id PK
        text email UK
        text password_hash
        timestamptz created_at
    }
    TASKS {
        uuid id PK
        uuid project_id FK
        uuid owner_id FK
        text title
        text status
        timestamptz due_at
    }
    TAGS {
        uuid id PK
        text name UK
    }
    TASK_TAGS {
        uuid task_id FK
        uuid tag_id FK
    }
```

**Cardinality cheat sheet:**

| Notation | Meaning | Example |
|---|---|---|
| `1:1` | One row relates to exactly one row | `users` ↔ `user_profiles` |
| `1:N` | One row relates to many rows | `users` → `tasks` |
| `M:N` | Many rows relate to many rows | `tasks` ↔ `tags` (via `task_tags`) |

> 💡 Use [dbdiagram.io](https://dbdiagram.io/) or [draw.io](https://www.drawio.com/) to draw ERDs. Commit the image or DBML file next to the schema.

### 3.4 Keys

| Key type | What it is | Example |
|---|---|---|
| **Primary key (PK)** | Unique, non-null identifier for a row | `id uuid primary key` |
| **Foreign key (FK)** | Reference to another table's PK | `owner_id references users(id)` |
| **Composite PK** | PK made of multiple columns | `(task_id, tag_id)` in `task_tags` |
| **Natural key** | Real-world unique value | `email`, `isbn`, `country_code` |
| **Surrogate key** | Generated value with no business meaning | `uuid`, `bigserial` |
| **Unique key** | Uniqueness constraint, not necessarily PK | `unique (email)` |

**Natural vs surrogate:**

- Natural keys are meaningful but can change (people change emails, ISBN formats change).
- Surrogate keys are stable and compact but require extra lookups.
- **Common practice:** surrogate PK (`uuid` or `bigint`) + unique constraint on the natural key.

**UUID vs bigint:**

| | UUID | BIGINT identity |
|---|---|---|
| Uniqueness across systems | ✅ | ❌ (needs coordination) |
| Guessability | Low | High (enumerable) |
| Index size | Larger | Smaller |
| Sort locality | Random (unless UUIDv7) | Sequential |

> 💡 Use **UUIDv7** for public IDs when you want non-guessable IDs with better index locality. Keep internal `bigint` keys for high-volume join tables if needed.

### 3.5 Relationships in practice

**One-to-many:** FK lives on the "many" side.

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

**Many-to-many:** junction table with a composite PK.

```sql
CREATE TABLE tags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE task_tags (
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id  UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
);
```

**One-to-one:** shared PK or unique FK.

```sql
CREATE TABLE user_profiles (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT,
    avatar_url TEXT
);
```

### 3.6 Constraints: the database as a guardrail

| Constraint | Purpose | Example |
|---|---|---|
| `NOT NULL` | Value required | `email TEXT NOT NULL` |
| `UNIQUE` | No duplicates | `UNIQUE (email)` |
| `CHECK` | Business rule | `CHECK (price_cents >= 0)` |
| `DEFAULT` | Value when omitted | `DEFAULT now()` |
| `PRIMARY KEY` | Unique + not null | `id UUID PRIMARY KEY` |
| `FOREIGN KEY` | Referential integrity | `REFERENCES users(id)` |
| `EXCLUDE` | Advanced overlap prevention | No overlapping bookings |

```sql
CREATE TABLE order_items (
    order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    PRIMARY KEY (order_id, product_id)
);
```

> 🔐 **Security spotlight:** Constraints are a security control. If the database accepts `quantity = -5`, an attacker can create negative totals and credit themselves. Validate in the app *and* enforce in the database.

### 3.7 Normalization

Normalization removes redundancy and update anomalies.

| Form | Rule | Fix |
|---|---|---|
| **1NF** | Atomic values, no repeating groups | Split `tags = "a,b,c"` into a tag table |
| **2NF** | 1NF + no partial dependency on part of a composite key | Move attributes that depend on only one key column |
| **3NF** | 2NF + no transitive dependency (non-key → non-key) | Move `city → country` into its own table |
| **BCNF** | Every determinant is a candidate key | Split further when needed |

**Example — unnormalized:**

| order_id | customer_name | customer_email | products |
|---|---|---|---|
| 1 | Ada | ada@x.com | "pen, notebook" |

Problems: duplicate customer data, impossible to query one product cleanly, update anomalies.

**Normalized:**

```text
customers(id, name, email)
orders(id, customer_id, created_at)
products(id, name, price_cents)
order_items(order_id, product_id, quantity, unit_price_cents)
```

> ⚠️ **Over-normalization** can make every read a 7-table join. Normalize for correctness first, then denormalize deliberately for measured performance needs.

**Denormalization trade-off:**

| Benefit | Cost |
|---|---|
| Faster reads, fewer joins | Duplicated data can drift |
| Simpler reporting queries | More complex writes |
| Better cacheability | Must maintain consistency |

Common deliberate denormalizations: `order_total_cents` stored on `orders`, `comment_count` on `posts`, materialized views for dashboards.

### 3.8 Referential integrity, cascades, and deletes

| Action | Behavior |
|---|---|
| `ON DELETE RESTRICT` | Block delete if children exist (default) |
| `ON DELETE CASCADE` | Delete children too |
| `ON DELETE SET NULL` | Keep children, null the FK |
| `ON UPDATE CASCADE` | Propagate key changes |

```sql
-- Deleting a user deletes their tasks (careful!)
owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE

-- Deleting a category keeps products but clears the link
category_id UUID REFERENCES categories(id) ON DELETE SET NULL
```

**Soft delete vs hard delete:**

| | Soft delete | Hard delete |
|---|---|---|
| Data remains | ✅ | ❌ |
| Easy restore | ✅ | ❌ (needs backup) |
| Query complexity | Must filter `deleted_at IS NULL` everywhere | Simple |
| Privacy/GDPR | Needs real purge eventually | Immediate |
| Unique constraints | Tricky (partial unique index) | Simple |

```sql
ALTER TABLE tasks ADD COLUMN deleted_at TIMESTAMPTZ;
CREATE UNIQUE INDEX tasks_owner_title_active
    ON tasks (owner_id, lower(title))
    WHERE deleted_at IS NULL;
```

> 💡 **Audit columns:** almost every business table should have `created_at`, `updated_at`, and often `created_by`, `updated_by`, `deleted_at`. They answer "who changed this and when?" during incidents.

### 3.9 Multi-tenant schema design

| Model | How | Isolation | Cost |
|---|---|---|---|
| **Shared schema** | Every table has `tenant_id` | Low (app + RLS must be perfect) | Cheapest, easiest to scale |
| **Schema per tenant** | One Postgres schema per tenant | Medium | Many schemas, migration complexity |
| **Database per tenant** | Separate DB per tenant | Highest | Expensive, hard to operate |

**Shared-schema rules:**

- Every tenant-owned table has `tenant_id NOT NULL`.
- Every unique constraint includes `tenant_id`: `UNIQUE (tenant_id, email)`.
- Every query filters by tenant — enforce in the repository layer and consider Postgres **Row-Level Security (RLS)**.
- Never trust a `tenant_id` from the request body; derive it from the authenticated principal.

> 🔐 **Security spotlight:** The #1 multi-tenant bug is **cross-tenant data leakage** (IDOR at tenant level). Test it explicitly: user A from tenant 1 must receive 404/403 for tenant 2's resources.

### 3.10 Schema evolution

Schemas change. Plan for it:

- Every change is a **migration** (versioned, reviewed, reversible).
- **Expand → migrate → contract** for zero-downtime:
  1. Add new column (nullable/default).
  2. Dual-write or backfill.
  3. Switch reads.
  4. Remove old column in a later release.
- Never rename a column in one step on a live system.
- Backfills must be batched, idempotent, and resumable.

### 3.11 SQL: DDL and CRUD

**DDL**

```sql
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT projects_name_not_blank CHECK (length(trim(name)) > 0)
);

ALTER TABLE projects ADD COLUMN archived_at TIMESTAMPTZ;
CREATE INDEX projects_owner_idx ON projects (owner_id);
```

**CRUD**

```sql
-- Create
INSERT INTO projects (owner_id, name)
VALUES ('...', 'Launch plan')
RETURNING id, created_at;

-- Read
SELECT id, name, created_at
FROM projects
WHERE owner_id = '...' AND archived_at IS NULL
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;

-- Update
UPDATE projects
SET name = 'Launch plan v2', updated_at = now()
WHERE id = '...'
RETURNING *;

-- Delete (hard)
DELETE FROM projects WHERE id = '...';

-- Upsert
INSERT INTO tags (name) VALUES ('urgent')
ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
RETURNING id;
```

### 3.12 Joins and aggregates

```sql
-- Inner join: only tasks with an existing owner
SELECT t.id, t.title, u.email
FROM tasks t
JOIN users u ON u.id = t.owner_id;

-- Left join: all users, even those with zero tasks
SELECT u.email, count(t.id) AS task_count
FROM users u
LEFT JOIN tasks t ON t.owner_id = u.id
GROUP BY u.email
ORDER BY task_count DESC;

-- Many-to-many
SELECT t.title, array_agg(tag.name ORDER BY tag.name) AS tags
FROM tasks t
JOIN task_tags tt ON tt.task_id = t.id
JOIN tags tag ON tag.id = tt.tag_id
GROUP BY t.id, t.title;

-- Anti-join: users with no tasks
SELECT u.*
FROM users u
WHERE NOT EXISTS (SELECT 1 FROM tasks t WHERE t.owner_id = u.id);
```

| Join | Returns |
|---|---|
| `INNER JOIN` | Rows matching in both tables |
| `LEFT JOIN` | All left rows + matches (NULLs if none) |
| `RIGHT JOIN` | All right rows + matches |
| `FULL JOIN` | All rows from both sides |
| `CROSS JOIN` | Cartesian product |
| `SELF JOIN` | Table joined to itself (hierarchies) |

> ⚠️ **N+1 alert:** Loading 100 tasks and then querying the owner for each is 101 queries. Use a join or eager loading. This bug appears in Part 4 and Part 8; learn it now.

### 3.13 Schema anti-patterns

| Anti-pattern | Why it hurts | Better |
|---|---|---|
| Comma-separated IDs in a column | Cannot join, index, or enforce integrity | Junction table |
| No foreign keys | Orphaned data, silent corruption | Add FKs |
| `varchar(255)` everywhere | No validation, wasted assumptions | Right-size types, `text` + `CHECK` |
| Storing money as `float` | Rounding errors | `numeric` or integer cents |
| Local time without timezone | Ambiguous across regions | `timestamptz`, store UTC |
| EAV (entity-attribute-value) everywhere | Unreadable queries, no type safety | Real columns or `jsonb` for truly dynamic data |
| Boolean columns for states | Combinatorial explosion | Status enum/state machine |
| Deleting rows with no audit | Impossible to investigate | Soft delete + audit log |

### 🛠️ Build: Project 1 schema (Task Management API)

Design, do not code yet:

```mermaid
erDiagram
    USERS ||--o{ PROJECTS : owns
    USERS ||--o{ TASKS : owns
    PROJECTS ||--o{ TASKS : groups
    TASKS ||--o{ COMMENTS : has
    USERS ||--o{ COMMENTS : writes
    TASKS }o--o{ TAGS : tagged
    TASKS ||--o{ TASK_HISTORY : audits
```

**Required tables:** `users`, `projects`, `tasks`, `comments`, `tags`, `task_tags`, `task_history`.

**Requirements:**

- UUID primary keys.
- `tasks.status` limited to `todo | in_progress | done | archived`.
- `tasks.priority` limited to `low | medium | high | urgent`.
- A task belongs to one project and one owner.
- Tags are many-to-many.
- Soft delete tasks.
- Audit columns everywhere.
- Unique project name per owner.
- Seed 1,000 tasks across 10 users and 5 projects.

### ✍️ Exercises (20 SQL drills)

1. Create the full schema with all constraints.
2. Insert 10 users, 5 projects, 1,000 tasks, 20 tags, and random tag links.
3. List all tasks for a given user, newest first.
4. Count tasks per status.
5. Find users with zero tasks.
6. Find projects with more than 50 tasks.
7. List tasks with their owner email and project name.
8. Find tasks that have the tag `urgent`.
9. List tags with their usage count, most used first.
10. Find the top 3 users by completed tasks.
11. Find tasks created in the last 7 days.
12. Find duplicate emails (should be none — prove the constraint works).
13. Attempt to insert a task with a non-existent owner; explain the error.
14. Attempt `quantity = -1`-style invalid data in a related table; observe the `CHECK`.
15. Update all `todo` tasks older than 30 days to `archived`.
16. Soft-delete a task and prove it disappears from normal queries.
17. Write a query that returns each task with its comment count (including zero).
18. Write an anti-join for tasks with no tags.
19. Explain the difference between `WHERE` and `HAVING` with an example.
20. Draw the ERD from memory and compare it to your file.

### 🧠 Active Recall

<details>
<summary>1. Primary key vs unique constraint?</summary>

A PK uniquely identifies a row and cannot be null; a table has one PK. A unique constraint enforces uniqueness on one or more columns, can allow nulls (depending on DB), and a table can have many.

</details>

<details>
<summary>2. Why use a junction table for many-to-many?</summary>

Relational columns hold atomic values. A junction table stores one pair per row, allows FKs, indexing, and extra attributes like `created_at` or `role`.

</details>

<details>
<summary>3. What does 3NF remove?</summary>

Transitive dependencies: non-key columns depending on other non-key columns. Example: storing `country` on `orders` when `city_id → country` already exists.

</details>

<details>
<summary>4. When is denormalization justified?</summary>

When a measured read bottleneck outweighs the cost of keeping duplicated data consistent — e.g., cached counters, reporting tables, materialized views.

</details>

<details>
<summary>5. `ON DELETE CASCADE` — when is it dangerous?</summary>

When deleting a parent silently destroys critical child data (users → orders). Prefer `RESTRICT` or soft deletes for business-critical records.

</details>

<details>
<summary>6. Why store money as integer cents or `numeric`?</summary>

Floating point cannot represent most decimal fractions exactly. `0.1 + 0.2 != 0.3` in binary floating point, which corrupts totals.

</details>

<details>
<summary>7. Natural vs surrogate key?</summary>

Natural = real-world unique value (email, ISBN). Surrogate = generated identifier with no business meaning (UUID, bigint). Surrogates are stable; natural keys need a unique constraint.

</details>

<details>
<summary>8. How do you prevent cross-tenant leaks?</summary>

Derive `tenant_id` from the authenticated principal, scope every query by it, include it in unique constraints, consider RLS, and test cross-tenant access explicitly.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for keys, cardinality, normalization, constraints.
- **Day +1:** redraw the Task API ERD from memory.
- **Day +3:** redo 10 SQL drills.
- **Day +7:** explain normalization with a real table.
- **Day +14:** review constraints when writing SQLAlchemy models.
- **Day +30:** revisit schema during the e-commerce project.

### 📚 Resources

- [PostgreSQL Tutorial (official)](https://www.postgresql.org/docs/current/tutorial.html)
- [PostgreSQL — SQL Language](https://www.postgresql.org/docs/current/sql.html)
- [Use The Index, Luke!](https://use-the-index-luke.com/)
- [dbdiagram.io](https://dbdiagram.io/)
- [draw.io](https://www.drawio.com/)
- [SQLBolt (interactive SQL)](https://sqlbolt.com/)
- [PostgreSQL Exercises](https://pgexercises.com/)
- [Mode SQL Tutorial](https://mode.com/sql-tutorial/)
- [Database Normalization Guide](https://www.studytonight.com/dbms/database-normalization.php)

---

## Part 4: PostgreSQL Engineering

> 🧸 **Explain it to a 10-year-old:** PostgreSQL is a super-organized librarian with a perfect memory, a rulebook, and a magic index. You can ask complicated questions, and it will find the answer quickly — but if you ask a silly question or forget an index, it may run around the whole library.

> 🌍 **Real-world analogy:** A busy bank.
> - **Transactions** = a transfer that either fully happens or fully doesn't.
> - **Isolation levels** = how much one customer can see of another customer's in-progress transfer.
> - **Locks** = a clerk saying "wait, I'm updating this account."
> - **WAL** = the bank's journal, written before the money moves.
> - **VACUUM** = the cleaner removing old paperwork that is no longer needed.

### 4.1 Why PostgreSQL

| Feature | Why it matters |
|---|---|
| ACID + strong consistency | Correct money, inventory, and bookings |
| Rich types (`jsonb`, arrays, ranges, UUID, `numeric`) | Model real data without hacks |
| Advanced indexing (B-tree, GIN, GiST, BRIN) | Fast search, JSON, geo, full-text |
| Window functions & CTEs | Serious analytics without a separate warehouse |
| Extensions (`pg_stat_statements`, `pgcrypto`, `PostGIS`, `pg_trgm`) | Extend instead of replace |
| Mature replication & PITR | Production-grade availability and recovery |

### 4.2 PostgreSQL data types that matter

| Type | Use for | Notes |
|---|---|---|
| `uuid` | Public IDs | Use `gen_random_uuid()`; prefer UUIDv7 for locality |
| `bigint` / `GENERATED ALWAYS AS IDENTITY` | Internal sequential IDs | Compact, fast joins |
| `text` | Strings of any length | Prefer over `varchar(n)` unless a real limit exists |
| `timestamptz` | Timestamps | Store UTC; never use `timestamp` without tz for events |
| `numeric(p,s)` | Money, exact decimals | Never `float` for currency |
| `integer` cents | Money alternative | Fast and exact; document the unit |
| `boolean` | Flags | Name them positively (`is_active`) |
| `jsonb` | Flexible/dynamic attributes | Indexable with GIN; do not use as a schema escape hatch |
| `enum` | Fixed small sets | Cheap, but altering values is a migration |
| `text[]` | Small ordered lists | Great for tags, but junction tables scale better |
| `bytea` | Small binary blobs | Large files belong in object storage |

```sql
CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL REFERENCES orders(id),
    amount_cents BIGINT NOT NULL CHECK (amount_cents > 0),
    currency CHAR(3) NOT NULL DEFAULT 'USD',
    status TEXT NOT NULL CHECK (status IN ('pending','succeeded','failed','refunded')),
    provider_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

### 4.3 Advanced SQL

**Subquery vs CTE vs join**

```sql
-- Subquery
SELECT * FROM tasks
WHERE owner_id IN (SELECT id FROM users WHERE is_active);

-- CTE: readable, composable
WITH active_users AS (
    SELECT id FROM users WHERE is_active
), task_counts AS (
    SELECT owner_id, count(*) AS total
    FROM tasks
    WHERE owner_id IN (SELECT id FROM active_users)
    GROUP BY owner_id
)
SELECT u.email, tc.total
FROM users u
JOIN task_counts tc ON tc.owner_id = u.id
ORDER BY tc.total DESC;
```

**Recursive CTE (org chart / category tree)**

```sql
WITH RECURSIVE tree AS (
    SELECT id, name, parent_id, 1 AS depth
    FROM categories
    WHERE parent_id IS NULL
    UNION ALL
    SELECT c.id, c.name, c.parent_id, t.depth + 1
    FROM categories c
    JOIN tree t ON c.parent_id = t.id
)
SELECT * FROM tree ORDER BY depth, name;
```

**Window functions**

```sql
SELECT
    owner_id,
    title,
    created_at,
    row_number() OVER (PARTITION BY owner_id ORDER BY created_at DESC) AS rn,
    count(*) OVER (PARTITION BY owner_id) AS tasks_by_owner,
    avg(priority_score) OVER (PARTITION BY owner_id) AS avg_priority
FROM tasks;
```

```sql
-- Top 3 most recent tasks per owner
WITH ranked AS (
    SELECT *, row_number() OVER (
        PARTITION BY owner_id ORDER BY created_at DESC
    ) AS rn
    FROM tasks
)
SELECT * FROM ranked WHERE rn <= 3;
```

**Views and materialized views**

```sql
CREATE VIEW open_tasks AS
SELECT id, owner_id, title, due_at
FROM tasks
WHERE status = 'todo' AND deleted_at IS NULL;

CREATE MATERIALIZED VIEW daily_order_stats AS
SELECT date_trunc('day', created_at) AS day,
       count(*) AS orders,
       sum(total_cents) AS revenue_cents
FROM orders
GROUP BY 1;

REFRESH MATERIALIZED VIEW CONCURRENTLY daily_order_stats;
```

> ⚙️ **Production note:** A normal view is just a saved query (no storage). A materialized view stores results and must be refreshed. `CONCURRENTLY` needs a unique index but avoids blocking reads.

**Functions and triggers**

```sql
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tasks_set_updated_at
BEFORE UPDATE ON tasks
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

> 💡 Triggers are powerful but invisible. Use them for auditing and timestamps; avoid hiding core business logic in them.

### 4.4 EXPLAIN and query plans

```sql
EXPLAIN ANALYZE
SELECT t.id, t.title, u.email
FROM tasks t
JOIN users u ON u.id = t.owner_id
WHERE t.status = 'todo'
ORDER BY t.created_at DESC
LIMIT 20;
```

What to look for:

| Signal | Meaning |
|---|---|
| `Seq Scan` on a large table | Missing or unusable index |
| `Index Scan` | Index used for selective lookup |
| `Bitmap Index Scan` | Index used, then heap access in batches |
| `Nested Loop` | Good for small inputs; dangerous for large ones |
| `Hash Join` | Good for larger unsorted joins |
| `Sort` with high cost | Missing index matching `ORDER BY` |
| `rows=` estimate far from `actual rows=` | Stale statistics → `ANALYZE` |
| `Buffers: shared read` high | Data not cached; disk I/O |

**Query optimization workflow:**

1. Reproduce with realistic data volume.
2. `EXPLAIN (ANALYZE, BUFFERS)`.
3. Identify the most expensive node.
4. Check indexes, predicates, and join order.
5. Rewrite if needed (avoid `SELECT *`, reduce rows early).
6. Re-measure. Never guess.

> ⚠️ **Tiny-table trap:** On 100 rows, Postgres may choose a sequential scan even with a perfect index. Test on production-like data.

### 4.5 Indexing deep dive

```mermaid
flowchart TD
    Q[Query] --> P{Planner}
    P -->|selective equality/range| B[B-tree index]
    P -->|JSON/array/full-text| G[GIN index]
    P -->|geo/ranges| GI[GiST index]
    P -->|huge ordered table| BR[BRIN index]
    P -->|no useful index| S[Sequential scan]
```

| Index | Best for | Example |
|---|---|---|
| **B-tree** (default) | `=`, `<`, `>`, `BETWEEN`, `ORDER BY`, prefix `LIKE 'abc%'` | `CREATE INDEX ON tasks (owner_id, created_at DESC)` |
| **Hash** | Equality only | `CREATE INDEX ON sessions USING hash (token)` |
| **GIN** | `jsonb`, arrays, full-text search | `CREATE INDEX ON tasks USING gin (tags)` |
| **GiST** | Geometry, ranges, fuzzy search | PostGIS, `tsvector` alternatives |
| **BRIN** | Very large, naturally ordered tables | Time-series append-only tables |
| **Partial** | Index only relevant rows | `WHERE deleted_at IS NULL` |
| **Covering** | Avoid heap fetch | `INCLUDE (title, status)` |
| **Expression** | Query on a function | `CREATE INDEX ON users (lower(email))` |

```sql
-- Composite: equality columns first, range/sort last
CREATE INDEX tasks_owner_status_created_idx
    ON tasks (owner_id, status, created_at DESC);

-- Partial: small, fast, matches the hot query
CREATE INDEX tasks_open_due_idx
    ON tasks (due_at)
    WHERE status = 'todo' AND deleted_at IS NULL;

-- Covering: index-only scan for a list endpoint
CREATE INDEX tasks_owner_covering_idx
    ON tasks (owner_id, created_at DESC)
    INCLUDE (title, status);

-- Expression: case-insensitive email lookup
CREATE UNIQUE INDEX users_email_lower_uidx ON users (lower(email));

-- Full-text
CREATE INDEX tasks_search_idx
    ON tasks USING gin (to_tsvector('english', title || ' ' || coalesce(description, '')));
```

**Index trade-offs:**

- Every index speeds reads but slows `INSERT`/`UPDATE`/`DELETE` and consumes disk.
- Index the columns your real queries filter, join, and sort on.
- Column order in composite indexes matters.
- Unused indexes are pure cost: find them with `pg_stat_user_indexes`.
- Create indexes on live tables with `CREATE INDEX CONCURRENTLY`.

### 4.6 Transactions and ACID

```sql
BEGIN;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
UPDATE accounts SET balance = balance + 100 WHERE id = 2;
COMMIT;
-- or ROLLBACK;
```

| Property | Meaning | Failure example |
|---|---|---|
| **Atomicity** | All or nothing | Debit succeeds, credit fails → rollback both |
| **Consistency** | Constraints hold before and after | Balance cannot go below zero |
| **Isolation** | Concurrent transactions do not corrupt each other | Two buyers cannot both get the last item |
| **Durability** | Committed data survives crashes | WAL is flushed to disk |

**Isolation levels and anomalies:**

| Level | Dirty read | Non-repeatable read | Phantom read | Notes |
|---|---|---|---|---|
| `READ UNCOMMITTED` | Possible (not in PG) | Possible | Possible | Postgres treats as Read Committed |
| `READ COMMITTED` (default) | No | Possible | Possible | Each statement sees a new snapshot |
| `REPEATABLE READ` | No | No | Possible (PG prevents most) | One snapshot per transaction |
| `SERIALIZABLE` | No | No | No | May abort with serialization failure; retry |

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
-- ...
COMMIT;
```

> 🧸 **Isolation analogy:** You are reading a shared Google Doc. Read Committed = you see every save as it happens. Repeatable Read = you see the document as it was when you opened it. Serializable = it behaves as if only one person edited at a time.

**Transaction boundaries in application code:**

- One HTTP request usually equals one transaction (or a few clearly scoped ones).
- Keep transactions **short**. Never call a slow third-party API inside a transaction.
- Do not hold a transaction open while waiting for user input.
- Commit before sending emails or pushing to a queue (or use the outbox pattern).

**Distributed transactions (fundamentals):** when one business operation spans multiple databases or services, a local ACID transaction cannot cover it. Options:

| Approach | Trade-off |
|---|---|
| **Two-phase commit (2PC)** | Strong atomicity, but blocking, slow, and rarely used across microservices |
| **Saga** | Local transactions + compensating actions; eventual consistency |
| **Outbox + events** | Reliable publishing and convergence; no global rollback |
| **Keep it local** | Best option: design boundaries so one transaction owns the change |

> 💡 Prefer keeping a business invariant inside one service/database. Reach for sagas only when the workflow genuinely crosses boundaries.

### 4.7 Locking, deadlocks, and race conditions

```sql
-- Pessimistic: lock the row for update
BEGIN;
SELECT * FROM inventory WHERE product_id = $1 FOR UPDATE;
UPDATE inventory SET quantity = quantity - 1 WHERE product_id = $1;
COMMIT;
```

```sql
-- Skip locked rows: safe queue processing
SELECT id FROM jobs
WHERE status = 'pending'
ORDER BY created_at
FOR UPDATE SKIP LOCKED
LIMIT 10;
```

| Strategy | How | Best for |
|---|---|---|
| **Optimistic** | Version column; update `WHERE version = n`; retry on conflict | Low contention, web edits |
| **Pessimistic** | `SELECT ... FOR UPDATE` | High contention, inventory, money |
| **Advisory locks** | `pg_advisory_lock(key)` | Cross-process coordination |

Postgres also uses **table-level locks** for DDL and explicit `LOCK TABLE`. `ALTER TABLE` can block reads/writes depending on the operation; use `CONCURRENTLY` where supported and schedule migrations carefully.

**Deadlock example:**

```text
T1: locks row A, wants row B
T2: locks row B, wants row A
→ Postgres detects the cycle and aborts one transaction.
```

**Prevention:**

- Always lock rows in a consistent order (e.g., by primary key ascending).
- Keep transactions short.
- Use `NOWAIT`/`SKIP LOCKED` where appropriate.
- Retry serialization failures with exponential backoff and jitter.

> ⚠️ **Lost update:** two requests read `quantity = 1`, both write `0`, and you sold two items. Fix with row locks, atomic updates (`SET quantity = quantity - 1 WHERE quantity >= 1`), or optimistic versioning.

### 4.8 PostgreSQL administration

**Roles and permissions (least privilege):**

```sql
CREATE ROLE app_user LOGIN PASSWORD '...';
GRANT CONNECT ON DATABASE appdb TO app_user;
GRANT USAGE ON SCHEMA public TO app_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_user;

-- Read-only analytics role
CREATE ROLE analytics LOGIN PASSWORD '...';
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analytics;
```

**Row-Level Security (RLS):**

```sql
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

CREATE POLICY tasks_tenant_isolation ON tasks
USING (tenant_id = current_setting('app.tenant_id')::uuid);
```

**Operational queries:**

```sql
-- Current activity
SELECT pid, usename, state, wait_event_type, wait_event, query
FROM pg_stat_activity
WHERE state <> 'idle';

-- Slow queries (requires pg_stat_statements)
SELECT calls, mean_exec_time, total_exec_time, query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;

-- Table sizes
SELECT relname, pg_size_pretty(pg_total_relation_size(relid)) AS total
FROM pg_catalog.pg_statio_user_tables
ORDER BY pg_total_relation_size(relid) DESC;

-- Unused indexes
SELECT relname, indexrelname, idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;
```

**Key configuration settings to know:**

| Setting | What it controls |
|---|---|
| `shared_buffers` | Memory Postgres uses for caching data pages |
| `work_mem` | Memory per sort/hash operation (careful: per operation, not per query) |
| `maintenance_work_mem` | Memory for VACUUM, index builds |
| `effective_cache_size` | Planner hint about OS cache |
| `max_connections` | Hard connection limit; use a pooler |
| `statement_timeout` | Kill runaway queries |
| `idle_in_transaction_session_timeout` | Kill sessions holding transactions open |
| `log_min_duration_statement` | Log slow queries |

**WAL, VACUUM, and bloat:**

- **WAL (Write-Ahead Log):** every change is written to a log before data files. Enables crash recovery and replication.
- **VACUUM:** reclaims space from dead rows; prevents transaction ID wraparound.
- **AUTOVACUUM:** background maintenance; tune for busy tables.
- **ANALYZE:** refreshes statistics used by the query planner.

```sql
VACUUM (ANALYZE) tasks;
ANALYZE tasks;
```

> ⚙️ **Production note:** Monitor long-running transactions (`pg_stat_activity`). They block vacuum, cause bloat, and hold locks. Set `statement_timeout` and `idle_in_transaction_session_timeout`.

### 🔐 Security Spotlight: Database Edition

- App role should not be a superuser. No `DROP TABLE` privileges in production.
- Separate migration role from runtime role.
- Enable TLS for database connections.
- Encrypt backups.
- Audit privileged access.
- Never log full connection strings or query parameters containing PII.
- Use parameterized queries. ORMs do this by default; raw SQL string formatting does not.

### 🛠️ Build: PostgreSQL lab

1. Install Postgres locally or use Docker:

```bash
docker run --name pg-lab -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 -d postgres:16
```

2. Create the Task API schema.
3. Seed 100k tasks with `generate_series`.
4. Run `EXPLAIN ANALYZE` on five queries.
5. Add indexes and compare plans and timings.
6. Reproduce a lost update with two `psql` sessions.
7. Fix it with `FOR UPDATE`.
8. Reproduce a deadlock and fix lock ordering.
9. Create a read-only analytics role and prove writes fail.
10. Enable `pg_stat_statements` and find the slowest query.

### ✍️ Exercises

1. Write a recursive CTE for a category tree three levels deep.
2. Write a window-function query for the top 3 tasks per owner.
3. Create a materialized view for daily revenue and refresh it concurrently.
4. Build a trigger that writes to `task_history` on every status change.
5. Create a partial index for open tasks and prove it is used.
6. Create a covering index and achieve an index-only scan.
7. Explain the difference between `EXPLAIN` and `EXPLAIN ANALYZE`.
8. Simulate `READ COMMITTED` vs `REPEATABLE READ` with two sessions.
9. Write the SQL to find tables with no primary key.
10. Write the SQL to find the five largest tables and their indexes.

### 🧠 Active Recall

<details>
<summary>1. Why is `timestamptz` preferred over `timestamp`?</summary>

`timestamptz` stores an absolute point in time (UTC internally) and converts on display. `timestamp` has no timezone context, causing ambiguity across regions and DST changes.

</details>

<details>
<summary>2. What does `EXPLAIN ANALYZE` do that `EXPLAIN` does not?</summary>

It actually executes the query and reports real timings and row counts, not just the planner's estimates. Use it carefully on writes.

</details>

<details>
<summary>3. Why does composite index column order matter?</summary>

The index is sorted by the first column, then the second. It can serve queries filtering on a left-hand prefix. A query on only the second column usually cannot use it efficiently.

</details>

<details>
<summary>4. Default isolation level in PostgreSQL, and what anomaly remains possible?</summary>

`READ COMMITTED`. Non-repeatable reads and phantom reads are still possible between statements.

</details>

<details>
<summary>5. Optimistic vs pessimistic locking?</summary>

Optimistic checks a version at write time and retries on conflict (good for low contention). Pessimistic locks rows up front (good for high contention like inventory).

</details>

<details>
<summary>6. What causes a deadlock and how do you prevent it?</summary>

Two transactions each hold a lock the other needs. Prevent with consistent lock ordering, short transactions, and retries.

</details>

<details>
<summary>7. What is VACUUM for?</summary>

Reclaims space from dead tuples and prevents transaction ID wraparound. Autovacuum does this automatically but may need tuning.

</details>

<details>
<summary>8. Why not index every column?</summary>

Indexes slow writes, consume disk and memory, and increase maintenance. Index only based on real query patterns.

</details>

<details>
<summary>9. How do you find slow queries in production?</summary>

`pg_stat_statements` for aggregate timings, `pg_stat_activity` for live queries, `log_min_duration_statement` for logging, plus APM/tracing.

</details>

<details>
<summary>10. What is the N+1 query problem?</summary>

One query to fetch N parents, then N queries for children. Fix with joins or eager loading (`selectinload`). It is often invisible in dev and fatal at scale.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for index types, isolation levels, locks, ACID.
- **Day +1:** re-run the index lab.
- **Day +3:** explain isolation anomalies with examples.
- **Day +7:** review query plans for Project 1 endpoints.
- **Day +14:** revisit N+1 during SQLAlchemy work.
- **Day +30:** apply to e-commerce inventory concurrency.

### 📚 Resources

- [PostgreSQL Documentation](https://www.postgresql.org/docs/current/)
- [PostgreSQL Indexes](https://www.postgresql.org/docs/current/indexes.html)
- [PostgreSQL Transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html)
- [PostgreSQL Performance Tips](https://www.postgresql.org/docs/current/performance-tips.html)
- [Use The Index, Luke!](https://use-the-index-luke.com/)
- [explain.dalibo.com](https://explain.dalibo.com/) — visualize query plans
- [pgAdmin](https://www.pgadmin.org/)
- [DBeaver](https://dbeaver.io/)
- [Neon Postgres Tutorial](https://neon.com/postgresql/tutorial)

---

## Part 5: Python, SQLAlchemy, and Alembic

> 🧸 **Explain it to a 10-year-old:** SQLAlchemy is a translator. You speak Python; the database speaks SQL. Instead of writing SQL by hand every time, you describe your tables as Python classes and SQLAlchemy writes the SQL for you. Alembic is the diary that records every change to the table structure.

> 🌍 **Real-world analogy:** SQLAlchemy is a real-estate agent who knows the building (database). You say "give me all 3-bedroom apartments under $500k," and the agent talks to the building manager in their language. Alembic is the renovation log: every wall moved is recorded, so you can undo it.

### 5.1 Modern Python for backend engineers

**Type hints are contracts.**

```python
from datetime import datetime
from uuid import UUID

def is_overdue(due_at: datetime | None, now: datetime) -> bool:
    return due_at is not None and due_at < now
```

| Tool | Purpose |
|---|---|
| `uv` | Fast dependency and environment management |
| `ruff` | Linting + formatting (replaces flake8, isort, black) |
| `mypy` / `pyright` | Static type checking |
| `pytest` | Testing |
| `pydantic` | Runtime validation and serialization |
| `pydantic-settings` | Typed configuration from env vars |

**Project layout that scales:**

```text
app/
├── main.py
├── core/
│   ├── config.py
│   ├── security.py
│   └── exceptions.py
├── db/
│   ├── base.py
│   └── session.py
├── models/
│   ├── user.py
│   └── task.py
├── schemas/
│   ├── user.py
│   └── task.py
├── repositories/
├── services/
├── api/
│   └── v1/
│       ├── router.py
│       └── endpoints/
├── workers/
└── tests/
```

> 💡 Start with fewer folders. Split when a file exceeds ~300 lines or a module has more than one reason to change. Architecture should emerge from pressure, not from a template.

### 5.2 SQLAlchemy 2.0 essentials

```python
# app/db/base.py
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

```python
# app/models/task.py
import uuid
from datetime import datetime
from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="todo", index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    owner: Mapped["User"] = relationship(back_populates="tasks")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )
```

**Engine and session:**

```python
# app/db/session.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine(
    settings.database_url,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=1800,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

**Queries (2.0 style):**

```python
from sqlalchemy import select

stmt = (
    select(Task)
    .where(Task.owner_id == user_id, Task.status == "todo")
    .order_by(Task.created_at.desc())
    .limit(20)
)
tasks = session.scalars(stmt).all()
```

**Eager loading to kill N+1:**

```python
from sqlalchemy.orm import selectinload

stmt = (
    select(Task)
    .options(selectinload(Task.comments), selectinload(Task.owner))
    .where(Task.owner_id == user_id)
)
```

| Loader | SQL shape | Use for |
|---|---|---|
| `selectinload` | One extra query with `IN (...)` | Collections (1:N, M:N) |
| `joinedload` | `LEFT JOIN` in the same query | Many-to-one |
| `subqueryload` | Subquery + join | Large collections (older pattern) |
| `raiseload` | Error if lazy load happens | Catch accidental N+1 |

> ⚠️ **Lazy loading in async code** raises `MissingGreenlet`. Always eager-load what you need, or use `AsyncSession` correctly.

### 5.3 Async SQLAlchemy

```python
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

engine = create_async_engine(
    "postgresql+asyncpg://user:pass@localhost/app",
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

```python
async def get_task(session: AsyncSession, task_id: UUID) -> Task | None:
    return await session.get(Task, task_id)
```

> ⚙️ **Production note:** `asyncpg` is fast but does not support all features of `psycopg`. Pick one driver and use it consistently. Never mix sync and async sessions in the same request path.

### 5.4 Alembic migrations

```bash
uv add alembic
alembic init -t async migrations
```

```python
# migrations/env.py (key parts)
from app.db.base import Base
from app.models import user, task, comment  # import all models

target_metadata = Base.metadata
```

```bash
# Generate a migration from model changes
alembic revision --autogenerate -m "add tasks table"

# Review the generated file! Autogenerate is a draft, not truth.
alembic upgrade head
alembic downgrade -1
alembic history
alembic current
```

**Every migration must be reviewed for:**

- [ ] Correct types, nullability, defaults
- [ ] Indexes and constraints included
- [ ] Data migrations safe for existing rows
- [ ] Reversible `downgrade()` (or documented why not)
- [ ] Locking impact on large tables
- [ ] Deploy order compatible with the running app

**Zero-downtime migration pattern (expand–contract):**

```text
Release 1: add nullable column + dual write
Release 2: backfill in batches + switch reads
Release 3: make column NOT NULL + drop old column
```

> ⚠️ **Never** let `--autogenerate` silently drop a column in production. Review every diff. A dropped column is a data-loss event.

**Data migration example:**

```python
def upgrade() -> None:
    op.add_column("users", sa.Column("display_name", sa.String(100)))
    op.execute("""
        UPDATE users
        SET display_name = split_part(email, '@', 1)
        WHERE display_name IS NULL
    """)
    op.alter_column("users", "display_name", nullable=False)
```

> 💡 For very large tables, batch the backfill (e.g., 10k rows at a time) and run it as a background job, not inside a single migration transaction.

### 5.5 Repository pattern preview

Keep SQLAlchemy out of your route handlers.

```python
class TaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, task_id: UUID) -> Task | None:
        return await self.session.get(Task, task_id)

    async def list_for_owner(self, owner_id: UUID, limit: int, offset: int) -> list[Task]:
        stmt = (
            select(Task)
            .where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
            .order_by(Task.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self.session.scalars(stmt)).all())

    async def add(self, task: Task) -> Task:
        self.session.add(task)
        await self.session.flush()
        return task
```

The repository owns persistence. The service owns business rules. The route owns HTTP. You will formalize this in Part 18.

### 🛠️ Build: connect Project 1 to PostgreSQL

- [ ] Create models for users, projects, tasks, comments, tags.
- [ ] Configure async engine + session.
- [ ] Write the first Alembic migration.
- [ ] Seed script with realistic data.
- [ ] Add `selectinload` for task → owner and task → comments.
- [ ] Add a `TaskRepository`.
- [ ] Prove migrations work: `upgrade head`, `downgrade -1`, `upgrade head`.

### ✍️ Exercises

1. Add a `deleted_at` column via migration and a partial unique index.
2. Write a query that returns tasks with comment counts in one round trip.
3. Demonstrate an N+1 query with SQL echo on, then fix it with `selectinload`.
4. Add `pool_pre_ping=True` and explain what problem it solves.
5. Write a data migration that backfills a new `slug` column from `title`.
6. Create a `CHECK` constraint through Alembic and verify it in the DB.
7. Write a repository method with cursor pagination.
8. Explain why `expire_on_commit=False` is useful in async web apps.
9. Add a `version_id` column for optimistic locking.
10. Write a test that rolls back a transaction after each test.

### 🧠 Active Recall

<details>
<summary>1. What is the difference between `flush()` and `commit()`?</summary>

`flush()` sends pending SQL to the DB within the current transaction (so IDs are generated) but does not commit. `commit()` flushes and permanently commits the transaction.

</details>

<details>
<summary>2. Why is lazy loading dangerous in async FastAPI?</summary>

Accessing an unloaded relationship triggers I/O outside the async context, raising `MissingGreenlet`. Eager-load relationships instead.

</details>

<details>
<summary>3. What does Alembic autogenerate compare?</summary>

It compares SQLAlchemy metadata with the actual database schema and produces a draft migration. It misses some changes (renames, data changes, certain constraints), so review is mandatory.

</details>

<details>
<summary>4. Why separate models from Pydantic schemas?</summary>

Models describe persistence and relationships; schemas describe API input/output. Coupling them leaks internal fields and makes API evolution painful.

</details>

<details>
<summary>5. What is `pool_pre_ping` for?</summary>

It tests a pooled connection before use, avoiding "server closed the connection unexpectedly" errors after idle time or a DB restart.

</details>

<details>
<summary>6. When would you use `joinedload` vs `selectinload`?</summary>

`joinedload` for many-to-one (one row per parent). `selectinload` for one-to-many/many-to-many to avoid row multiplication.

</details>

<details>
<summary>7. Why avoid `SELECT *` in application queries?</summary>

It fetches unnecessary data, breaks when schemas change, and prevents covering indexes. Select explicit columns.

</details>

<details>
<summary>8. What is the expand–contract migration pattern?</summary>

Add new structures first, dual-write/backfill, switch reads, then remove old structures in a later release — enabling zero-downtime schema changes.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for session lifecycle, eager loading, migration workflow.
- **Day +1:** create a model + migration from memory.
- **Day +3:** fix an N+1 query.
- **Day +7:** review repository boundaries.
- **Day +14:** revisit async sessions.
- **Day +30:** apply expand–contract in e-commerce.

### 📚 Resources

- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [SQLAlchemy ORM Quick Start](https://docs.sqlalchemy.org/en/20/orm/quickstart.html)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [FastAPI — SQL Databases](https://fastapi.tiangolo.com/tutorial/sql-databases/)
- [FastAPI — Async SQL](https://fastapi.tiangolo.com/advanced/async-sql-databases/)
- [full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template)
- [fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices)

---

## Part 6: FastAPI Fundamentals

> 🧸 **Explain it to a 10-year-old:** FastAPI is a restaurant front desk. Customers ask for things using a menu (URLs and methods). The desk checks that the order makes sense (validation), passes it to the kitchen (your function), and returns the dish in the right box (response model). It even prints a menu for everyone (Swagger docs) without you writing it.

> 🌍 **Real-world analogy:** An airport.
> - **Router** = terminal.
> - **Endpoint** = gate.
> - **Pydantic schema** = passport check (shape and validity).
> - **Dependency** = security checkpoint every passenger passes through.
> - **Middleware** = the moving walkway everyone uses.
> - **Exception handler** = the desk that handles lost luggage consistently.

### 6.1 Install and run

```bash
uv init task-api
cd task-api
uv add "fastapi[standard]" sqlalchemy asyncpg alembic pydantic-settings
uv run fastapi dev app/main.py
```

```python
from fastapi import FastAPI

app = FastAPI(
    title="Task API",
    version="1.0.0",
    description="A production-style task management API.",
)
```

Open:

- `http://127.0.0.1:8000/docs` — Swagger UI
- `http://127.0.0.1:8000/redoc` — ReDoc
- `http://127.0.0.1:8000/openapi.json` — raw schema

### 6.2 Application lifecycle

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup: create pools, load models, warm caches
    app.state.redis = await create_redis_pool()
    yield
    # shutdown: close pools gracefully
    await app.state.redis.close()

app = FastAPI(lifespan=lifespan)
```

> ⚙️ **Production note:** Do not open a DB connection per request at module import time. Create pools once at startup, store them on `app.state`, and close them on shutdown. This enables graceful restarts.

### 6.3 Path and query parameters

```python
from uuid import UUID
from fastapi import APIRouter, Path, Query

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.get("/{task_id}")
async def get_task(
    task_id: UUID = Path(..., description="Task UUID"),
    include_comments: bool = Query(False),
):
    ...
```

```python
@router.get("")
async def list_tasks(
    status: str | None = Query(None, pattern="^(todo|in_progress|done|archived)$"),
    priority: str | None = Query(None),
    q: str | None = Query(None, min_length=1, max_length=100),
    sort: str = Query("-created_at"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    ...
```

| Where | Comes from | Example |
|---|---|---|
| Path | URL path | `/tasks/{task_id}` |
| Query | `?key=value` | `?status=todo&limit=20` |
| Body | JSON payload | `POST /tasks` |
| Header | Request headers | `Authorization` |
| Cookie | Cookies | `session_id` |

### 6.4 Request bodies and Pydantic v2

```python
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"

class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5_000)
    priority: Priority = Priority.medium
    due_at: datetime | None = None

    @field_validator("due_at")
    @classmethod
    def due_at_must_be_future(cls, v: datetime | None) -> datetime | None:
        if v and v < datetime.now(v.tzinfo):
            raise ValueError("due_at must be in the future")
        return v

class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    priority: Priority | None = None
    due_at: datetime | None = None

class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    description: str | None
    status: str
    priority: Priority
    due_at: datetime | None
    created_at: datetime
```

> 🔐 **Security spotlight:** `extra="forbid"` blocks **mass assignment** — a client sending `{"role": "admin"}` cannot silently set fields you did not expose. Never bind request JSON directly to an ORM model.

### 6.5 Response models and status codes

```python
@router.post("", response_model=TaskRead, status_code=201)
async def create_task(payload: TaskCreate, ...):
    ...

@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(...):
    ...

@router.delete("/{task_id}", status_code=204)
async def delete_task(...):
    return None
```

**Why response models matter:**

- They filter secrets (`password_hash`, internal flags).
- They document the contract.
- They validate output, catching bugs before clients see them.
- They decouple DB shape from API shape.

```python
class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: str
    display_name: str
    # password_hash is deliberately absent
```

### 6.6 Dependency injection

Dependencies are reusable functions that FastAPI calls for you.

```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

async def get_db() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

@router.get("/{task_id}")
async def get_task(task_id: UUID, db: AsyncSession = Depends(get_db)):
    ...
```

**Dependency chains:**

```python
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    ...

async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return user
```

| Benefit | Explanation |
|---|---|
| Reuse | DB sessions, auth, pagination, tenant context |
| Testability | Override dependencies in tests |
| Clarity | Route signatures declare their needs |
| Lifecycle | `yield` dependencies handle setup/teardown |

> 💡 Keep dependencies small and composable. A dependency that does five unrelated things is a hidden framework.

### 6.7 Routing with APIRouter

```python
# app/api/v1/router.py
from fastapi import APIRouter
from app.api.v1.endpoints import tasks, users, auth

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(tasks.router)
```

```python
# app/main.py
app.include_router(api_router)
```

**Rules:**

- One router per resource/domain.
- Prefixes and tags for clean docs.
- Version at the router level (`/api/v1`).
- Keep endpoint functions thin: parse → call service → return.

### 6.8 Error handling

```python
from fastapi import HTTPException, status

raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="Task not found",
)
```

**Custom exception handlers for consistent error bodies:**

```python
from fastapi import Request
from fastapi.responses import JSONResponse

class DomainError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code

@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "request_id": getattr(request.state, "request_id", None),
            }
        },
    )
```

**Validation errors** are handled by FastAPI with `422` and a detailed body. You can customize the shape with a `RequestValidationError` handler.

> ⚠️ Never return raw exception strings or stack traces to clients. Log them with a request ID; return a safe message.

### 6.9 Middleware

Middleware wraps every request/response.

```python
import time, uuid
from fastapi import Request

@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    start = time.perf_counter()

    response = await call_next(request)

    duration_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{duration_ms:.1f}"
    return response
```

**Middleware order matters.** The first added is the outermost. Use it for:

- CORS
- Request IDs / correlation IDs
- Timing and access logs
- Security headers
- Compression (often better at Nginx)
- Global rate limiting (often better at the edge)

> ⚠️ Do not do heavy work or DB queries in middleware. It runs for every request, including health checks.

### 6.10 Swagger and OpenAPI

FastAPI generates OpenAPI from your types.

```python
@router.get(
    "/{task_id}",
    response_model=TaskRead,
    summary="Get one task",
    description="Returns a task if the caller owns it.",
    responses={
        404: {"description": "Task not found"},
        403: {"description": "Not the owner"},
    },
)
async def get_task(...):
    ...
```

- Add `tags`, `summary`, `description`, and `examples`.
- Use `response_model` so docs show the real output.
- Protect docs in production if the API is private (`docs_url=None`).
- Keep `openapi.json` in CI to detect accidental breaking changes.

### 6.11 Pagination, filtering, sorting

```python
class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int
    has_more: bool
```

```python
@router.get("", response_model=Page[TaskRead])
async def list_tasks(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: str | None = None,
    sort: str = Query("-created_at"),
    db: AsyncSession = Depends(get_db),
):
    ...
```

**Whitelist sort fields:**

```python
SORTABLE = {"created_at": Task.created_at, "title": Task.title, "due_at": Task.due_at}

def apply_sort(stmt, sort: str):
    desc = sort.startswith("-")
    field = sort.lstrip("-")
    column = SORTABLE.get(field)
    if column is None:
        raise HTTPException(400, "Invalid sort field")
    return stmt.order_by(column.desc() if desc else column.asc())
```

> 🔐 **Security spotlight:** Never interpolate `sort` or filter fields into raw SQL. Whitelist columns and use bound parameters.

### 6.12 The "thin route" pattern

```python
@router.post("", response_model=TaskRead, status_code=201)
async def create_task(
    payload: TaskCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = await task_service.create_task(db, owner=user, data=payload)
    return task
```

- Route: HTTP concerns only.
- Service: business rules, transactions.
- Repository: persistence.
- Schema: validation and serialization.

This separation is what makes Part 18 (Clean Architecture) feel natural instead of academic.

### 🛠️ Build: Project 1 API surface

- [ ] `POST /api/v1/auth/register`
- [ ] `POST /api/v1/auth/login`
- [ ] `GET /api/v1/users/me`
- [ ] `GET/POST /api/v1/projects`
- [ ] `GET/POST /api/v1/tasks`
- [ ] `GET/PATCH/DELETE /api/v1/tasks/{id}`
- [ ] `POST /api/v1/tasks/{id}/comments`
- [ ] Filtering by status, priority, tag
- [ ] Sorting whitelist
- [ ] Offset pagination with `total`
- [ ] Consistent error envelope
- [ ] Request ID middleware
- [ ] Swagger examples

### ✍️ Exercises

1. Add `GET /tasks/{id}` that returns `404` for another user's task (not `403`, to avoid leaking existence).
2. Add a `PATCH` endpoint that only updates provided fields.
3. Add a `422` test for an invalid priority value.
4. Add a dependency that extracts and validates a tenant ID.
5. Add a middleware that rejects requests without `X-Client-Version`.
6. Add `response_model_exclude_none=True` to one endpoint and explain the trade-off.
7. Add an exception handler that maps a `DuplicateEmail` domain error to `409`.
8. Add cursor pagination to the task list as an alternative.
9. Add OpenAPI examples for create/update.
10. Measure middleware overhead with a simple benchmark.

### 🧠 Active Recall

<details>
<summary>1. Why use `response_model` instead of returning ORM objects directly?</summary>

It filters sensitive/internal fields, validates output, documents the contract, and decouples persistence from API shape.

</details>

<details>
<summary>2. What does a `yield` dependency do?</summary>

It runs setup before `yield` and teardown after the response. Used for DB sessions, connections, and other resources that must be closed.

</details>

<details>
<summary>3. Path vs query parameter?</summary>

Path parameters identify a resource (`/tasks/42`). Query parameters modify/filter a collection (`?status=todo&limit=20`).

</details>

<details>
<summary>4. Why is `extra="forbid"` a security feature?</summary>

It rejects unknown fields, preventing mass assignment of fields the client should not control (e.g., `role`, `is_admin`).

</details>

<details>
<summary>5. Where should business logic live?</summary>

In a service layer, not in route handlers or ORM models. Routes handle HTTP; services handle rules and transactions; repositories handle persistence.

</details>

<details>
<summary>6. What is dependency override used for?</summary>

Replacing a dependency (e.g., real DB) with a fake in tests via `app.dependency_overrides`.

</details>

<details>
<summary>7. Why should middleware stay light?</summary>

It runs on every request. Heavy work adds latency globally and can break health checks or error handling.

</details>

<details>
<summary>8. How do you version an API in FastAPI?</summary>

Mount routers under a version prefix (`/api/v1`), or use header/media-type versioning. Keep old versions until clients migrate.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for params, Pydantic, DI, status codes.
- **Day +1:** rebuild a CRUD router from memory.
- **Day +3:** add validation and error handling to a new endpoint.
- **Day +7:** explain the thin-route pattern.
- **Day +14:** revisit dependency overrides in testing.
- **Day +30:** review pagination in e-commerce.

### 📚 Resources

- [FastAPI Tutorial](https://fastapi.tiangolo.com/tutorial/)
- [FastAPI Advanced Guide](https://fastapi.tiangolo.com/advanced/)
- [Pydantic v2 Docs](https://docs.pydantic.dev/latest/)
- [FastAPI Best Practices](https://github.com/zhanymkanov/fastapi-best-practices)
- [FastAPI Tips](https://github.com/Kludex/fastapi-tips)
- [Real Python — FastAPI](https://realpython.com/courses/start-building-with-fastapi/)

---

## Part 7: Professional FastAPI

> 🧸 **Explain it to a 10-year-old:** Now that the restaurant works, we add professional touches: a settings binder for all the rules, a proper opening/closing routine, a complaint form that always looks the same, and a back door for testing without real customers.

> 🌍 **Real-world analogy:** Upgrading a food truck into a restaurant: configuration management, opening/closing checklists, standardized complaint handling, a test kitchen, and a menu that can change without rebuilding the whole building.

### 7.1 Settings with `pydantic-settings`

```python
# app/core/config.py
from functools import lru_cache
from pydantic import Field, PostgresDsn, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: str = "development"
    debug: bool = False
    database_url: PostgresDsn
    secret_key: SecretStr = Field(min_length=32)
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: list[str] = []

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

```python
settings = get_settings()
```

**Rules:**

- One settings object, validated at startup. Fail fast if config is missing.
- Use `SecretStr` so secrets do not appear in logs/reprs.
- Different env files per environment; never commit real values.
- Validate URLs, ranges, and required combinations.

> 🔐 **Security spotlight:** `SecretStr` prevents accidental printing, but it does not encrypt. Real secret management lives in the platform, Vault, or a cloud secrets manager (Part 8).

### 7.2 Lifespan resources

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_engine = create_async_engine(settings.database_url)
    app.state.session_factory = async_sessionmaker(app.state.db_engine)
    app.state.redis = redis.asyncio.from_url(settings.redis_url)
    app.state.http = httpx.AsyncClient(timeout=10)
    yield
    await app.state.http.aclose()
    await app.state.redis.aclose()
    await app.state.db_engine.dispose()
```

> ⚙️ **Production note:** Graceful shutdown matters. Let in-flight requests finish, close pools, and stop workers. A hard kill mid-transaction can leave locks and inconsistent state.

### 7.3 Advanced Pydantic

**Computed fields:**

```python
from pydantic import computed_field

class OrderRead(BaseModel):
    subtotal_cents: int
    tax_cents: int

    @computed_field
    @property
    def total_cents(self) -> int:
        return self.subtotal_cents + self.tax_cents
```

**Model validators (cross-field):**

```python
from pydantic import model_validator

class DateRange(BaseModel):
    start: date
    end: date

    @model_validator(mode="after")
    def check_order(self):
        if self.end < self.start:
            raise ValueError("end must be after start")
        return self
```

**Discriminated unions:**

```python
from typing import Literal
from pydantic import BaseModel

class CardPayment(BaseModel):
    method: Literal["card"]
    last4: str

class BankPayment(BaseModel):
    method: Literal["bank"]
    iban: str

Payment = Annotated[CardPayment | BankPayment, Field(discriminator="method")]
```

**Serialization aliases and custom serializers:**

```python
class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)
    id: UUID
    email: str = Field(serialization_alias="emailAddress")
```

> 💡 Keep API schemas separate from ORM models. Validation belongs at the boundary; business invariants belong in the domain/service layer.

### 7.4 Custom responses, streaming, and downloads

```python
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse

@router.get("/export")
async def export_tasks(db: AsyncSession = Depends(get_db)):
    async def rows():
        yield "id,title,status\n"
        async for task in stream_tasks(db):
            yield f"{task.id},{task.title},{task.status}\n"
    return StreamingResponse(rows(), media_type="text/csv")

@router.get("/files/{name}")
async def download(name: str):
    path = safe_join(UPLOAD_DIR, name)
    return FileResponse(path, filename=name)
```

**Custom JSON response (e.g., consistent envelope):**

```python
class ApiResponse(JSONResponse):
    def render(self, content) -> bytes:
        return super().render({"data": content, "error": None})
```

> 🔐 **Security spotlight:** Validate file paths against traversal (`../`). Serve downloads with `Content-Disposition: attachment` and a strict `Content-Type`. Never trust a user-supplied filename.

### 7.5 Dependency overrides

```python
# tests/conftest.py
async def override_get_db():
    async with TestSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db
```

Also override:

- `get_current_user` → fake user with a role
- `get_settings` → test settings
- external clients → fakes

> 💡 Overrides are for test seams, not production branching. If you override half the app, your tests are not testing the app.

### 7.6 WebSocket authentication

```python
from fastapi import WebSocket, WebSocketDisconnect

@app.websocket("/ws/chat/{room_id}")
async def chat(websocket: WebSocket, room_id: str, token: str = Query(...)):
    user = await decode_token_or_close(websocket, token)
    if user is None:
        return
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive_text()
            await broadcast(room_id, user.id, message)
    except WebSocketDisconnect:
        await remove_connection(room_id, websocket)
```

**Rules:**

- Authenticate **before** `accept()` when possible, or close with code `1008`.
- Authorize room membership, not just identity.
- Enforce message size limits and rate limits.
- Handle disconnects and clean up presence state.
- Use Redis pub/sub for multi-instance fan-out.

### 7.7 OpenAPI customization

```python
app = FastAPI(
    title="Task API",
    version="1.0.0",
    contact={"name": "API Team", "email": "api@example.com"},
    license_info={"name": "MIT"},
    openapi_tags=[
        {"name": "tasks", "description": "Task CRUD and filtering"},
        {"name": "auth", "description": "Registration and login"},
    ],
)
```

- Add `servers` for staging/production.
- Hide internal endpoints with `include_in_schema=False`.
- Disable docs in production if private: `docs_url=None, redoc_url=None`.
- Generate a typed client from `openapi.json` for frontend teams.

### 7.8 Correlation IDs and request context

```python
from contextvars import ContextVar

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

@app.middleware("http")
async def correlation_id(request: Request, call_next):
    rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    token = request_id_ctx.set(rid)
    request.state.request_id = rid
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response
    finally:
        request_id_ctx.reset(token)
```

Use the context var in logs, error responses, and downstream HTTP calls. This is the thread that lets you trace one request across services.

### 7.9 Jinja2: serving HTML when you need it

FastAPI can serve server-rendered pages alongside your API.

```python
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request, tasks: list[Task] = Depends(list_tasks)):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "tasks": tasks},
    )
```

```html
<!-- app/templates/index.html -->
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Tasks</title>
  <link rel="stylesheet" href="/static/app.css">
</head>
<body>
  <h1>Tasks</h1>
  <ul>
    {% for task in tasks %}
      <li>{{ task.title }} — {{ task.status }}</li>
    {% else %}
      <li>No tasks yet.</li>
    {% endfor %}
  </ul>
</body>
</html>
```

**When to use Jinja2:**

- Server-rendered admin pages, emails, invoices, docs.
- Small projects without a frontend build.
- SEO-friendly pages.

**When not to:**

- Rich interactive apps → use a SPA (React/Vue/Svelte) and keep FastAPI as a JSON API.
- Do not mix heavy business logic into templates.

> 🔐 **Security spotlight:** Jinja2 autoescapes HTML by default in FastAPI templates. Never use `|safe` on user input. Add a strict Content Security Policy and avoid inline scripts.

### 🛠️ Build: harden Project 1

- [ ] Settings object with validation and `.env`
- [ ] Lifespan-managed DB/Redis/HTTP clients
- [ ] Custom exception hierarchy + handlers
- [ ] Request ID middleware + structured logs
- [ ] Dependency overrides for tests
- [ ] Streaming CSV export
- [ ] Jinja2 admin page for tasks
- [ ] OpenAPI tags, descriptions, examples
- [ ] Docs disabled in production

### ✍️ Exercises

1. Add a `Settings` field that must be one of `development|staging|production`; prove invalid values fail at startup.
2. Write a model validator ensuring `due_at > created_at`.
3. Add a discriminated union for two notification types.
4. Add a `/metrics` endpoint placeholder and exclude it from OpenAPI.
5. Override `get_current_user` in a test to simulate an admin.
6. Build a WebSocket echo endpoint that requires a valid token.
7. Add a Jinja2 page listing tasks with a filter form.
8. Add `X-Request-ID` propagation to an outbound HTTPX call.
9. Stream a 100k-row CSV without loading it all into memory.
10. Add a custom `RequestValidationError` handler with a stable error shape.

### 🧠 Active Recall

<details>
<summary>1. Why validate settings at startup?</summary>

Fail fast: a missing `DATABASE_URL` or weak `SECRET_KEY` should stop the process, not surface as a runtime error during a request.

</details>

<details>
<summary>2. Why use `lru_cache` on `get_settings`?</summary>

It parses and validates environment configuration once, then reuses the same settings object, avoiding repeated I/O and inconsistent config.

</details>

<details>
<summary>3. What is a discriminated union in Pydantic?</summary>

A union where a field (the discriminator) selects which model to validate, producing clear errors and correct serialization for polymorphic payloads.

</details>

<details>
<summary>4. Why authenticate a WebSocket before accepting?</summary>

Accepting first and then rejecting leaks a connection and can confuse clients. Authenticate/authorize, then accept or close with a policy code.

</details>

<details>
<summary>5. When is Jinja2 the right choice?</summary>

Server-rendered pages, admin tools, invoices, emails, and SEO content where a SPA adds unnecessary complexity.

</details>

<details>
<summary>6. What is a correlation ID for?</summary>

It ties logs, errors, and downstream calls from one request together, making debugging across services possible.

</details>

<details>
<summary>7. Why separate API schemas from ORM models?</summary>

Different concerns: persistence vs contract. Separation prevents leaking fields, enables versioning, and keeps validation explicit.

</details>

<details>
<summary>8. What is the risk of `response_model_exclude_none=True`?</summary>

Clients may not distinguish "field absent" from "field null," and contracts can become ambiguous. Use deliberately.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for settings, lifespan, validators, overrides.
- **Day +1:** rebuild the settings module from memory.
- **Day +3:** add a custom validator and handler.
- **Day +7:** explain correlation IDs.
- **Day +14:** revisit Jinja2 when building the admin page.
- **Day +30:** review OpenAPI in the e-commerce API.

### 📚 Resources

- [FastAPI — Settings](https://fastapi.tiangolo.com/advanced/settings/)
- [FastAPI — Lifespan](https://fastapi.tiangolo.com/advanced/events/)
- [FastAPI — Templates](https://fastapi.tiangolo.com/advanced/templates/)
- [FastAPI — WebSockets](https://fastapi.tiangolo.com/advanced/websockets/)
- [FastAPI — Testing Dependencies](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [Jinja2 Docs](https://jinja.palletsprojects.com/)

---

## Part 8: Authentication, Authorization, and Security

> 🧸 **Explain it to a 10-year-old:** Authentication is the bouncer checking your ID at the door. Authorization is the bouncer checking whether your ticket lets you into the VIP room. Security is making sure nobody can fake an ID, sneak in through the kitchen, or read other people's mail.

> 🌍 **Real-world analogy:** A hotel.
> - **Authentication** = showing your passport at check-in.
> - **Authorization** = your key card only opens your room, not the penthouse.
> - **Session/JWT** = your key card.
> - **RBAC** = staff keys open staff areas.
> - **Encryption** = the safe in your room.
> - **Rate limiting** = the front desk blocking someone trying 1,000 room numbers.
> - **Audit log** = the camera recording who entered where.

> 🔐 **Security is not a chapter; it is a habit.** Every endpoint you write from now on must answer: *Who is calling? What may they do? What could go wrong if they lie?*

### 8.1 The four security questions

| Question | Name | Example |
|---|---|---|
| Who are you? | **Identification / Authentication** | Login with email + password |
| What may you do? | **Authorization** | Only owners can edit their tasks |
| What did you do? | **Auditing** | Log who deleted the order |
| How do we prove it later? | **Non-repudiation / logging** | Signed requests, immutable audit trail |

### 8.2 Password hashing

**Never store passwords. Store password hashes.**

| Algorithm | Status | Notes |
|---|---|---|
| **Argon2id** | ✅ Recommended | Memory-hard, resists GPU cracking; tune memory/time/parallelism |
| **bcrypt** | ✅ Good | Battle-tested, 72-byte input limit, cost factor ~12+ |
| **scrypt** | ✅ Good | Memory-hard, less common in web stacks |
| **PBKDF2** | ⚠️ Acceptable | FIPS contexts; weaker against GPUs than Argon2 |
| **SHA-256 / MD5** | ❌ Never | Fast = easy to brute-force |
| **Encryption** | ❌ Wrong tool | Passwords must be one-way hashed, not decrypted |

```python
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()  # Argon2id

def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)
```

**Rules:**

- Hash on the server, never in the browser.
- Use a unique random salt per password (the library does this).
- Rehash on login when parameters change (`verify_and_update`).
- Enforce a reasonable minimum length (12+) and check against breached-password lists.
- Never log passwords, hashes, or reset tokens.
- Add a server-side **pepper** (secret key) for defense in depth if your threat model requires it.

> ⚠️ **Timing attacks:** compare hashes with a constant-time function. Password libraries already do this; do not compare with `==` yourself.

### 8.3 Sessions vs JWT

```mermaid
sequenceDiagram
    participant U as User
    participant A as API
    participant R as Redis/DB
    U->>A: POST /login (email, password)
    A->>R: Store session {id, user_id, expires}
    A-->>U: Set-Cookie: session_id=...; HttpOnly; Secure; SameSite=Lax
    U->>A: GET /tasks (Cookie)
    A->>R: Look up session
    R-->>A: user_id
    A-->>U: 200 OK
```

| | Server session | JWT |
|---|---|---|
| State | Server/Redis | Token payload |
| Revocation | Easy (delete session) | Hard (needs denylist/version) |
| Scaling | Needs shared store | Stateless |
| Size | Small cookie | Larger header |
| Best for | Web apps with a backend | APIs, mobile, service-to-service |

> 💡 Hybrid: short-lived JWT access token + server-side refresh token record. You get stateless verification and revocable sessions.

**API key authentication (service-to-service or developer access):**

```python
import hashlib

def hash_api_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()

async def get_api_client(
    key: str = Header(..., alias="X-API-Key"),
    db: AsyncSession = Depends(get_db),
) -> ApiClient:
    client = await db.scalar(
        select(ApiClient).where(ApiClient.key_hash == hash_api_key(key))
    )
    if client is None or client.revoked_at is not None:
        raise HTTPException(401, "Invalid API key")
    return client
```

| Rule | Why |
|---|---|
| Store only a hash of the key | A DB leak must not expose usable keys |
| Show the key once at creation | It cannot be recovered later |
| Scope keys to permissions/tenants | Limit blast radius |
| Support revocation and rotation | Keys inevitably leak |
| Rate limit per key | Prevent abuse and noisy neighbors |
| Prefer short-lived tokens for users | API keys are for machines, not browsers |

### 8.4 OAuth2 and OpenID Connect

**OAuth2 is an authorization framework**, not an authentication protocol. **OIDC** adds authentication on top (an ID token).

```mermaid
sequenceDiagram
    participant U as User
    participant C as Client App
    participant P as Auth Provider
    participant API as Resource API
    U->>C: Click "Login with Google"
    C->>P: Authorization request (client_id, redirect_uri, scope, state, PKCE)
    P->>U: Login + consent
    P-->>C: Authorization code
    C->>P: Exchange code + verifier for tokens
    P-->>C: Access token (+ ID token, refresh token)
    C->>API: Call with Bearer access token
```

**Flows:**

| Flow | Use case |
|---|---|
| **Authorization Code + PKCE** | Web/mobile apps (recommended) |
| **Client Credentials** | Machine-to-machine |
| **Device Code** | TVs, CLI tools |
| ~~Implicit~~ | Deprecated |
| ~~Password grant~~ | Legacy; avoid for third-party apps |

**FastAPI's `OAuth2PasswordBearer`** implements a simple password flow for first-party APIs. It is fine for learning and internal apps; use a real identity provider (Auth0, Keycloak, Cognito, Google) for serious SSO.

> 🔐 **Security spotlight:** Validate the `state` parameter (CSRF), use PKCE, whitelist `redirect_uri`, and never put tokens in URLs.

### 8.5 JWT access and refresh tokens

A JWT has three parts: `header.payload.signature`.

```json
{
  "sub": "user-uuid",
  "role": "admin",
  "type": "access",
  "iat": 1760000000,
  "exp": 1760000900,
  "jti": "unique-token-id"
}
```

```python
import jwt
from datetime import datetime, timedelta, timezone

def create_access_token(user_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=15),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(
        payload,
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )

def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=["HS256"],
        options={"require": ["exp", "iat", "sub"]},
    )
```

**Validation checklist:**

- [ ] Verify signature with an explicit algorithm allowlist (`algorithms=["HS256"]`).
- [ ] Reject `alg: none`.
- [ ] Check `exp`, `iat`, `nbf`.
- [ ] Check `iss` and `aud` if tokens come from an identity provider.
- [ ] Check token `type` (access vs refresh).
- [ ] Never trust claims without verifying the signature.

**Refresh token rotation:**

```text
Login → access (15 min) + refresh (30 days, stored hashed in DB)
Refresh → new access + NEW refresh; old refresh marked used
Reuse of an old refresh → revoke the entire token family (theft detected)
Logout → revoke refresh family
```

**Revocation options:**

| Method | Trade-off |
|---|---|
| Short access TTL (5–15 min) | Simple; small window of misuse |
| Denylist by `jti` in Redis | Immediate; adds state |
| `token_version` on user | Revoke all tokens on password change |
| Rotating refresh + reuse detection | Strong protection for long sessions |

> ⚠️ **Do not store JWTs in `localStorage`** for browser apps if you can avoid it — XSS can steal them. Prefer `HttpOnly; Secure; SameSite` cookies, with CSRF protection.

### 8.6 Login, refresh, and logout in FastAPI

```python
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise credentials_error

    if payload.get("type") != "access":
        raise credentials_error

    user = await db.get(User, UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise credentials_error
    return user

@router.post("/token")
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    user = await authenticate_user(db, form.username, form.password)
    if not user:
        raise HTTPException(401, "Incorrect email or password")
    return {
        "access_token": create_access_token(str(user.id), user.role),
        "refresh_token": await issue_refresh_token(db, user),
        "token_type": "bearer",
    }
```

**Account lifecycle:**

- **Email verification** before activation (signed, expiring token).
- **Password reset**: single-use token, short TTL, invalidate sessions after reset.
- **Deactivation**: `is_active = false`; revoke refresh tokens; keep data for audit.
- **Login attempt tracking**: count failures per account + IP; lock or add delays after thresholds.
- **MFA/TOTP**: enroll with a secret, verify 6-digit codes, store recovery codes hashed.

> 🔐 **Security spotlight:** Return the same error and timing for "unknown email" and "wrong password" to prevent account enumeration.

### 8.7 Authorization models

| Model | Question answered | Example |
|---|---|---|
| **RBAC** | What role do you have? | `admin`, `manager`, `member` |
| **Permission-based** | Do you have this permission? | `tasks:write`, `orders:refund` |
| **ABAC** | Do your attributes satisfy the rule? | Department = Finance AND region = EU |
| **Resource-level** | Can you act on this specific resource? | Owner of task 42 |
| **Multi-tenant** | Are you in this tenant? | `tenant_id` must match |

```python
def require_permission(permission: str):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if permission not in user.permissions:
            raise HTTPException(403, "Insufficient permissions")
        return user
    return checker

@router.delete("/{task_id}", dependencies=[Depends(require_permission("tasks:delete"))])
async def delete_task(...):
    ...
```

**Object-level authorization (the most-missed control):**

```python
task = await repo.get(task_id)
if task is None or task.owner_id != current_user.id:
    raise HTTPException(404, "Task not found")  # do not reveal existence
```

> ⚠️ **IDOR (Insecure Direct Object Reference):** changing `/tasks/42` to `/tasks/43` must not expose another user's task. Test every endpoint with two users.

**RBAC table example:**

| Role | `tasks:read` | `tasks:write` | `users:manage` | `billing:refund` |
|---|---|---|---|---|
| member | ✅ own | ✅ own | ❌ | ❌ |
| manager | ✅ team | ✅ team | ❌ | ❌ |
| admin | ✅ all | ✅ all | ✅ | ✅ |

> 💡 Roles are coarse; permissions are fine-grained; object checks are mandatory. Use all three.

### 8.8 OWASP Top 10 for backend engineers

| Risk | What it looks like | Mitigation |
|---|---|---|
| **Broken Access Control** | User edits another user's order | Object-level checks, deny by default, tests |
| **Cryptographic Failures** | MD5 passwords, HTTP, weak keys | Argon2, TLS, AES-GCM, key rotation |
| **Injection** | SQL/NoSQL/command injection | Parameterized queries, ORM, input validation |
| **Insecure Design** | No rate limit on password reset | Threat modeling, abuse-case tests |
| **Security Misconfiguration** | Debug on in prod, open S3 bucket | Hardened defaults, config review, least privilege |
| **Vulnerable Components** | Outdated dependency with CVE | `pip-audit`, Dependabot, pinned versions |
| **Identification/Auth Failures** | Credential stuffing, weak sessions | MFA, rate limits, secure cookies, rotation |
| **Software/Data Integrity Failures** | Unsigned updates, unsafe deserialization | Signatures, trusted sources, no `pickle` on untrusted data |
| **Logging/Monitoring Failures** | Breach unnoticed for months | Structured logs, alerts, audit trails |
| **SSRF** | Server fetches attacker-chosen URL | Allowlist, block metadata IPs, egress controls |

**SQL injection:**

```python
# ❌ NEVER
cursor.execute(f"SELECT * FROM users WHERE email = '{email}'")

# ✅ Parameterized
cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
```

**XSS:** escape output, use Jinja2 autoescaping, set CSP, never inject user HTML with `|safe`.

**CSRF:** use `SameSite=Lax/Strict` cookies, CSRF tokens for state-changing form posts, and avoid cookie auth for cross-origin APIs (or require a custom header).

**SSRF:** never fetch arbitrary user URLs. Allowlist domains, block `169.254.169.254`, `localhost`, and private ranges, and use a dedicated egress proxy.

**Mass assignment:** use explicit Pydantic schemas with `extra="forbid"`; never `**request.json()` into a model.

### 8.9 CORS, security headers, and cookies

**CORS** is a browser rule, not a server security boundary.

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,  # never ["*"] with credentials
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    max_age=600,
)
```

**Security headers:**

```python
@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=()"
    return response
```

**Secure cookies:**

```python
response.set_cookie(
    "refresh_token",
    value=token,
    httponly=True,
    secure=True,
    samesite="lax",
    max_age=30 * 24 * 3600,
    path="/api/v1/auth",
)
```

> ⚠️ `SameSite=None` requires `Secure` and increases CSRF exposure. Prefer `Lax` unless you truly need cross-site cookies.

### 8.10 Rate limiting and brute-force protection

| Layer | Tool | Protects against |
|---|---|---|
| Edge/CDN | Cloudflare, Nginx | DDoS, volumetric floods |
| API gateway | Kong, AWS API Gateway | Per-key quotas |
| App | Redis sliding window | Login attempts, expensive endpoints |
| Account | Lockout + exponential backoff | Credential stuffing |

```python
# Simple Redis fixed-window limiter (use a library in production)
async def check_rate_limit(key: str, limit: int, window: int):
    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, window)
    if current > limit:
        raise HTTPException(
            429, "Too many requests", headers={"Retry-After": str(window)}
        )
```

**Login protection:**

- Limit by account **and** IP.
- Add increasing delays, not just hard lockouts (lockouts enable denial of service).
- Alert on spikes.
- Require MFA for privileged accounts.
- Never reveal whether an email exists.

> 🔐 **Security spotlight:** Rate limit password reset and verification endpoints too. They are common abuse targets for spam and enumeration.

**DDoS fundamentals:** volumetric attacks saturate bandwidth; application-layer attacks exhaust connections or expensive endpoints. Mitigate at the edge with a CDN/WAF, connection limits, rate limits, caching, autoscaling, and provider-level scrubbing. App-level limits alone cannot absorb a network flood.

### 8.11 Encryption, hashing, and encoding

| Operation | Reversible? | Purpose | Example |
|---|---|---|---|
| **Encoding** | ✅ | Represent data | Base64, URL encoding |
| **Hashing** | ❌ | Verify integrity / passwords | SHA-256, Argon2 |
| **Encryption** | ✅ with key | Confidentiality | AES-GCM, RSA |

> 🧸 **Analogy:** Encoding is translating a letter into Morse code. Hashing is putting it through a paper shredder. Encryption is locking it in a box only your key opens.

**Symmetric encryption (AES-GCM):**

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os

key = AESGCM.generate_key(bit_length=256)
aesgcm = AESGCM(key)
nonce = os.urandom(12)
ciphertext = aesgcm.encrypt(nonce, b"secret data", b"associated-data")
plaintext = aesgcm.decrypt(nonce, ciphertext, b"associated-data")
```

**Asymmetric encryption (RSA/ECC):**

- Public key encrypts/verifies; private key decrypts/signs.
- ECC (e.g., Ed25519, ECDSA, ECDH) is smaller and faster than RSA at equivalent security.
- Use asymmetric crypto for key exchange, signatures, and certificates — not for bulk data.

**Encryption at rest vs in transit:**

| Layer | How |
|---|---|
| In transit | TLS 1.2+/1.3, HSTS, mTLS for services |
| At rest | Disk/volume encryption, database TDE, encrypted backups |
| Field-level | Encrypt specific columns (PII, tokens) with app-managed keys |
| Key management | KMS/HSM, envelope encryption, rotation |

**Field-level encryption pattern:**

```python
# Store ciphertext + key version; decrypt only when needed
encrypted = encrypt_field(value, key_version="v3")
```

> ⚠️ Encrypted columns cannot be queried with normal `WHERE`/`LIKE`. If you need searchable encryption, use deterministic encryption carefully or a dedicated search index with its own protections.

### 8.12 Key management and secrets

> 💡 What some curricula call **"master encryption"** and **"master secrets"** is covered here as **key management (KMS)** and **secrets management**. Those names are clearer and map to real tools and practices.

**Secrets are not configuration.** They are credentials that grant access.

| Bad | Better |
|---|---|
| Hard-coded in code | Environment variables from a secret manager |
| Committed `.env` | `.env` locally, platform secrets in prod |
| Shared across environments | Separate secrets per environment |
| Never rotated | Scheduled rotation with overlap |
| In logs / error messages | Redaction + `SecretStr` |

**`.env` limitations:**

- Easy to leak (editor backups, screenshots, CI logs, Docker layers).
- No audit trail of who read it.
- No automatic rotation.
- Hard to scope per service.

**Better options:**

- **HashiCorp Vault** — dynamic secrets, leasing, audit log, PKI.
- **AWS Secrets Manager / SSM Parameter Store**, **GCP Secret Manager**, **Azure Key Vault**.
- **Kubernetes Secrets** (base64, not encryption by default — enable encryption at rest + RBAC).
- **SOPS + age/KMS** for encrypted secrets in Git (GitOps).

**Key rotation:**

```text
1. Generate new key version.
2. Encrypt new writes with the new version.
3. Keep old versions for decryption.
4. Re-encrypt data in batches.
5. Retire old versions after a safety window.
```

**Prevent leaks:**

```bash
# pre-commit
gitleaks protect --staged
pip-audit
```

- Enable GitHub secret scanning and push protection.
- Add `.env*` to `.gitignore` (except `.env.example`).
- Scrub secrets from logs and traces.
- Rotate immediately if a secret is exposed — assume compromise.

> 🔐 **Security spotlight:** If a secret ever reaches Git history, rotating it is mandatory. Deleting the commit is not enough; clones, forks, and caches may retain it.

### 8.13 Threat modeling with STRIDE

| Threat | Question | Example mitigation |
|---|---|---|
| **Spoofing** | Can someone pretend to be another user? | Strong auth, MFA |
| **Tampering** | Can data be modified in transit/at rest? | TLS, signatures, integrity checks |
| **Repudiation** | Can an action be denied later? | Audit logs, signed events |
| **Information disclosure** | Can data leak? | Least privilege, encryption, redaction |
| **Denial of service** | Can service be overwhelmed? | Rate limits, quotas, autoscaling |
| **Elevation of privilege** | Can a user gain more rights? | Server-side authz, object checks |

**Exercise:** pick one endpoint (e.g., `POST /orders`) and write one abuse case per STRIDE category.

### 8.14 Dependency and supply-chain security

```bash
pip-audit
uv pip list --outdated
```

- Pin versions and commit a lockfile.
- Enable Dependabot/Renovate.
- Review new dependencies (maintainer, downloads, license, recent CVEs).
- Generate an SBOM in CI (`cyclonedx-py`).
- Sign container images (cosign) for high-security environments.
- Never install packages from untrusted indexes.

### 🛠️ Build: secure Project 1

- [ ] Registration with Argon2id hashing
- [ ] Login with rate limiting + generic errors
- [ ] Short-lived access token + rotating refresh token
- [ ] Logout revokes refresh family
- [ ] Email verification token (logged in dev)
- [ ] Password reset with single-use token
- [ ] RBAC: member/manager/admin
- [ ] Object-level ownership checks on every task route
- [ ] CORS locked to known origins
- [ ] Security headers middleware
- [ ] Secrets via settings, `.env.example` committed
- [ ] `gitleaks` + `pip-audit` in CI
- [ ] Threat model document with STRIDE table

### ✍️ Exercises

1. Register two users and prove user A cannot read, update, or delete user B's task.
2. Decode your JWT at [jwt.io](https://jwt.io/) and explain each claim.
3. Tamper with a JWT payload and confirm rejection.
4. Set `alg: none` and prove your verifier rejects it.
5. Implement refresh token reuse detection and revoke the family.
6. Add TOTP MFA with `pyotp` and recovery codes.
7. Write a test for account enumeration on login.
8. Add a Redis sliding-window limiter to `/auth/token`.
9. Encrypt a `phone_number` column with AES-GCM and a key version.
10. Write a STRIDE threat model for `POST /orders`.
11. Run `pip-audit` and fix one finding.
12. Simulate a leaked `.env` in a scratch repo and clean it with `gitleaks`.

### 🧠 Active Recall

<details>
<summary>1. Authentication vs authorization?</summary>

Authentication proves identity ("who are you?"). Authorization decides permissions ("what may you do?").

</details>

<details>
<summary>2. Why Argon2id over SHA-256 for passwords?</summary>

SHA-256 is fast, so attackers can try billions of guesses. Argon2id is memory-hard and slow by design, making brute force expensive.

</details>

<details>
<summary>3. Access token vs refresh token?</summary>

Access tokens are short-lived and used for API calls. Refresh tokens are long-lived, stored securely, and used only to obtain new access tokens; they can be rotated and revoked.

</details>

<details>
<summary>4. Why is object-level authorization essential?</summary>

Role checks alone do not stop user A from accessing user B's resource by changing an ID. Every resource access must verify ownership/tenant.

</details>

<details>
<summary>5. What is CSRF and how do you prevent it?</summary>

An attacker tricks a logged-in browser into sending a state-changing request. Prevent with `SameSite` cookies, CSRF tokens, origin checks, and avoiding cookie auth for cross-origin APIs.

</details>

<details>
<summary>6. What is SSRF and why is it dangerous in cloud environments?</summary>

Server-Side Request Forgery makes the server fetch an attacker-controlled URL, potentially reaching internal services or cloud metadata (`169.254.169.254`). Prevent with allowlists and egress controls.

</details>

<details>
<summary>7. Hashing vs encryption?</summary>

Hashing is one-way and used for integrity/passwords. Encryption is reversible with a key and used for confidentiality.

</details>

<details>
<summary>8. Why are `.env` files not a production secret strategy?</summary>

They lack auditability, rotation, and fine-grained access, and are easy to leak into images, logs, or Git.

</details>

<details>
<summary>9. What does `SameSite=Lax` do?</summary>

It prevents cookies from being sent on most cross-site requests, reducing CSRF risk while allowing top-level navigation.

</details>

<details>
<summary>10. What is mass assignment?</summary>

Binding untrusted input directly to a model, letting clients set fields they should not (e.g., `role`). Prevent with explicit schemas and `extra="forbid"`.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for auth vs authz, JWT claims, OWASP, encryption vs hashing.
- **Day +1:** implement login + protected route from memory.
- **Day +3:** test IDOR with two users.
- **Day +7:** explain refresh rotation.
- **Day +14:** review secrets management before deployment.
- **Day +30:** revisit OWASP during the e-commerce security review.

### 📚 Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/)
- [FastAPI — Security](https://fastapi.tiangolo.com/tutorial/security/)
- [FastAPI — OAuth2 JWT](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
- [JWT.io](https://jwt.io/)
- [Pwdlib](https://github.com/frankie567/pwdlib)
- [PyJWT Docs](https://pyjwt.readthedocs.io/)
- [Cryptography Docs](https://cryptography.io/en/latest/)
- [HashiCorp Vault](https://developer.hashicorp.com/vault/docs)
- [gitleaks](https://github.com/gitleaks/gitleaks)
- [pip-audit](https://pypi.org/project/pip-audit/)
- [PortSwigger Web Security Academy](https://portswigger.net/web-security)

---

## Part 9: Async Python and Concurrency

> 🧸 **Explain it to a 10-year-old:** Imagine one cook making many dishes. While the pasta boils, the cook chops vegetables instead of staring at the pot. `async` is the cook switching tasks whenever they would otherwise be waiting. It does not make the cook faster at chopping; it stops the cook from wasting time waiting.

> 🌍 **Real-world analogy:** A restaurant kitchen.
> - **Event loop** = the head chef deciding what to do next.
> - **Coroutine** = a recipe that can pause and resume.
> - **Task** = a dish currently being worked on.
> - **Concurrency** = many dishes in progress at once.
> - **Parallelism** = multiple cooks actually working at the same instant.
> - **Blocking call** = the chef falling asleep while the pasta boils.

### 9.1 The event loop

```mermaid
flowchart LR
    Q[Ready tasks] --> E[Event loop]
    E --> R[Run task until it awaits]
    R --> W[Waiting on I/O]
    W -->|ready| Q
    E --> N[Next task]
```

The event loop runs one task at a time on one thread. When a task `await`s I/O, it yields control so another task can run. This is why async shines for **I/O-bound** work (network, disk, databases) and does nothing for **CPU-bound** work (hashing, image processing, heavy math).

### 9.2 Coroutines, tasks, and structured concurrency

```python
import asyncio

async def fetch_user(user_id: int) -> dict:
    await asyncio.sleep(0.2)  # pretend network call
    return {"id": user_id}

async def main() -> None:
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(fetch_user(1))
        t2 = tg.create_task(fetch_user(2))
    print(t1.result(), t2.result())

asyncio.run(main())
```

| Concept | Meaning |
|---|---|
| `async def` | Defines a coroutine function |
| `await` | Pauses until the awaitable completes |
| `asyncio.create_task` | Schedules a coroutine to run concurrently |
| `TaskGroup` | Structured concurrency: waits for all, cancels siblings on error |
| `asyncio.gather` | Runs awaitables concurrently, returns results |
| `asyncio.timeout` | Cancels work after a deadline |

```python
async def call_api(client, url):
    async with asyncio.timeout(5):
        response = await client.get(url)
        return response.json()
```

> 💡 Prefer `TaskGroup` over bare `create_task`. If one child fails, siblings are cancelled and the error is not silently lost.

**Async context managers** guarantee cleanup for async resources:

```python
async with AsyncSessionLocal() as session:
    ...

async with httpx.AsyncClient() as client:
    ...
```

Implement your own with `@asynccontextmanager`:

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def temporary_redis(url: str):
    client = redis.from_url(url)
    try:
        yield client
    finally:
        await client.aclose()
```

### 9.3 Concurrency vs parallelism

| | Concurrency | Parallelism |
|---|---|---|
| Definition | Many tasks in progress, interleaved | Many tasks executing simultaneously |
| Hardware | One core can do it | Needs multiple cores |
| Python tool | `asyncio` | `multiprocessing`, `ProcessPoolExecutor` |
| Best for | I/O-bound | CPU-bound |

| Workload | Example | Best tool |
|---|---|---|
| I/O-bound | HTTP calls, DB queries, file reads | `asyncio` |
| CPU-bound | Image resize, PDF generation, encryption | `ProcessPoolExecutor` |
| Blocking library | Legacy SDK without async support | `ThreadPoolExecutor` |

```python
from concurrent.futures import ProcessPoolExecutor

def cpu_heavy(n: int) -> int:
    return sum(i * i for i in range(n))

with ProcessPoolExecutor() as pool:
    results = list(pool.map(cpu_heavy, [10**6, 10**6]))
```

```python
from concurrent.futures import ThreadPoolExecutor

def blocking_sdk_call(item: str) -> str:
    return legacy_client.fetch(item)  # no async support

with ThreadPoolExecutor(max_workers=10) as pool:
    results = list(pool.map(blocking_sdk_call, items))
```

> ⚠️ The GIL means threads do not give you parallel CPU work in CPython. Threads help with blocking I/O; processes help with CPU work.

### 9.4 Async database and HTTP clients

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

async def get_open_tasks(session: AsyncSession, owner_id: UUID) -> list[Task]:
    stmt = select(Task).where(Task.owner_id == owner_id, Task.status == "todo")
    return list((await session.scalars(stmt)).all())
```

```python
import httpx

async def fetch_rates(client: httpx.AsyncClient) -> dict:
    response = await client.get("https://api.example.com/rates", timeout=5)
    response.raise_for_status()
    return response.json()
```

**Connection limits:**

```python
limits = httpx.Limits(max_connections=100, max_keepalive_connections=20)
client = httpx.AsyncClient(limits=limits, timeout=httpx.Timeout(10))
```

**Bound concurrency with a semaphore:**

```python
sem = asyncio.Semaphore(10)

async def limited_fetch(client, url):
    async with sem:
        return await client.get(url)
```

> ⚙️ **Production note:** Unbounded `gather` over 10,000 URLs will exhaust sockets, memory, and the event loop. Always bound concurrency.

### 9.5 Timeouts, cancellation, and exceptions

```python
async def resilient_call(client, url):
    try:
        async with asyncio.timeout(3):
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
    except TimeoutError:
        return None
    except httpx.HTTPStatusError as exc:
        logger.warning("upstream_status", status=exc.response.status_code)
        return None
```

**Cancellation rules:**

- Never swallow `asyncio.CancelledError`.
- Use `try/finally` for cleanup (close files, release locks).
- Set timeouts on every external call: HTTP, DB, Redis, queues.
- Propagate cancellation so shutdown is fast.

### 9.6 Background tasks in FastAPI

```python
from fastapi import BackgroundTasks

@router.post("/tasks/{task_id}/notify")
async def notify(task_id: UUID, background: BackgroundTasks):
    background.add_task(send_notification, task_id)
    return {"status": "queued"}
```

| | `BackgroundTasks` | Celery / queue |
|---|---|---|
| Runs in | Same process after response | Separate worker process |
| Survives restart | ❌ | ✅ |
| Retries | Manual | Built-in |
| Good for | Tiny, non-critical tasks | Email, payments, reports, anything durable |

> ⚠️ `BackgroundTasks` is not a job queue. If the process crashes, the task is lost. Use Celery/RQ/Arq for anything that matters.

### 9.7 Common async mistakes

| Mistake | Symptom | Fix |
|---|---|---|
| Calling blocking code in async | Event loop stalls, all requests slow | Use async libs or `run_in_threadpool` |
| `requests` inside `async def` | Whole server freezes | Use `httpx.AsyncClient` |
| Unbounded `gather` | Socket/memory exhaustion | Semaphore + batching |
| Fire-and-forget `create_task` | Lost errors, tasks cancelled at shutdown | Track tasks, await them, or use a queue |
| Sharing mutable state | Race conditions | Avoid globals; use locks/queues |
| Missing timeouts | Hanging requests, cascading failure | Set timeouts everywhere |
| Sync SQLAlchemy in async route | `MissingGreenlet` or blocking | Async engine/session |

> 💡 If a library is blocking-only, wrap it: `await asyncio.to_thread(blocking_fn, ...)`. Do not pretend it is async.

### 🛠️ Build: async lab

1. Fetch 50 URLs with `httpx` sequentially; measure time.
2. Fetch them concurrently with `TaskGroup` + semaphore; measure again.
3. Add a 2-second timeout to one slow URL and handle it.
4. Cancel a task group and prove cleanup runs.
5. Compare a CPU-bound task in-process vs `ProcessPoolExecutor`.
6. Add a `BackgroundTasks` notification and then replace it with a Celery task (Part 10).
7. Run 100 concurrent requests against a blocking endpoint and watch latency explode.

### ✍️ Exercises

1. Explain why `asyncio.sleep(1)` is not the same as `time.sleep(1)`.
2. Write a function that fetches 1,000 URLs with max 20 in flight.
3. Add retries with exponential backoff and jitter to an HTTP call.
4. Implement a `gather` that returns partial results even if one call fails.
5. Prove that a CPU-bound loop blocks the event loop.
6. Use `asyncio.to_thread` to wrap a blocking SDK.
7. Add graceful shutdown that waits for in-flight tasks.
8. Write a test for timeout behavior using a fake slow server.

### 🧠 Active Recall

<details>
<summary>1. Does async make Python faster?</summary>

Not for CPU work. It improves throughput for I/O-bound workloads by avoiding idle waiting. CPU-bound work needs processes or native extensions.

</details>

<details>
<summary>2. What happens if you call `time.sleep()` inside `async def`?</summary>

It blocks the entire event loop thread, so no other task can run. Use `asyncio.sleep()` or `asyncio.to_thread()`.

</details>

<details>
<summary>3. Concurrency vs parallelism?</summary>

Concurrency is interleaving progress on many tasks; parallelism is executing multiple tasks at the same instant on multiple cores.

</details>

<details>
<summary>4. Why bound concurrency?</summary>

Unbounded concurrency exhausts sockets, file descriptors, memory, and downstream capacity, causing timeouts and cascading failures.

</details>

<details>
<summary>5. When use `BackgroundTasks` vs Celery?</summary>

`BackgroundTasks` for tiny, best-effort work after the response. Celery for durable, retryable, long-running jobs that must survive restarts.

</details>

<details>
<summary>6. Why is cancellation important?</summary>

It stops wasted work on timeouts/shutdown and releases resources. Swallowing `CancelledError` can hang shutdown.

</details>

<details>
<summary>7. What is structured concurrency?</summary>

A model where child tasks are scoped to a parent block: the parent waits for children and cancels them on failure (`TaskGroup`).

</details>

<details>
<summary>8. Why set timeouts on every external call?</summary>

Without them, one slow dependency can exhaust your workers and take down the whole service.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for event loop, concurrency vs parallelism, timeouts.
- **Day +1:** rerun the 50-URL benchmark.
- **Day +3:** explain blocking calls.
- **Day +7:** review async DB patterns.
- **Day +14:** revisit when adding Celery.
- **Day +30:** apply semaphores in the SaaS project.

### 📚 Resources

- [Python asyncio Docs](https://docs.python.org/3/library/asyncio.html)
- [FastAPI — Concurrency and async/await](https://fastapi.tiangolo.com/async/)
- [HTTPX Async](https://www.python-httpx.org/async/)
- [SQLAlchemy asyncio](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Real Python — Async IO](https://realpython.com/async-io-python/)
- [Python Concurrency](https://realpython.com/python-concurrency/)

---

## Part 10: Caching, Background Jobs, and Messaging

> 🧸 **Explain it to a 10-year-old:** Caching is keeping a snack in your pocket so you do not walk to the kitchen every time. A job queue is a to-do list for a helper: you write "send this email" on a note and keep playing; the helper does it later. A message broker is the mailbox between helpers.

> 🌍 **Real-world analogy:** A busy restaurant.
> - **Redis cache** = pre-cut vegetables ready at the counter.
> - **TTL** = throwing away old pre-cut food.
> - **Cache stampede** = all waiters rushing the kitchen at once when the pre-cut tray empties.
> - **Celery worker** = a prep cook working through a ticket rail.
> - **RabbitMQ/Kafka** = the order rail / a permanent order journal.
> - **Outbox pattern** = writing the order in the book first, then sending it, so nothing is lost.

### 10.1 Redis fundamentals

Redis is an in-memory data structure store. It is fast because data lives in RAM, with optional persistence.

| Structure | Use for |
|---|---|
| `STRING` | Cache values, counters, locks |
| `HASH` | Objects (user session, product fields) |
| `LIST` | Queues, recent items |
| `SET` | Unique membership, tags |
| `SORTED SET` | Leaderboards, rate limiting, scheduled jobs |
| `STREAM` | Event log / lightweight queue |
| `BITMAP` / `HYPERLOGLOG` | Presence, approximate counts |

```python
import redis.asyncio as redis

r = redis.from_url(settings.redis_url, decode_responses=True)

await r.set("task:42", json.dumps(task), ex=60)
value = await r.get("task:42")
await r.incr("rate:user:7:2026-01-15")
await r.zadd("leaderboard", {"user:1": 100})
```

> ⚙️ **Production note:** Redis is not a primary database for business records unless you configure persistence and accept its durability trade-offs. Treat it as a cache/coordination layer.

### 10.2 Caching strategies

| Pattern | Flow | Best for |
|---|---|---|
| **Cache-aside** | App checks cache → miss → DB → write cache | General purpose |
| **Read-through** | Cache library loads from DB on miss | Simpler app code |
| **Write-through** | Write DB + cache together | Read-heavy, strong freshness |
| **Write-behind** | Write cache, flush to DB later | High write throughput (risk of loss) |
| **Refresh-ahead** | Refresh before expiry | Predictable hot keys |

```python
async def get_task_cached(task_id: UUID) -> dict | None:
    key = f"task:{task_id}"
    cached = await r.get(key)
    if cached:
        return json.loads(cached)

    task = await repo.get(task_id)
    if task is None:
        return None

    await r.set(key, json.dumps(serialize(task)), ex=60)
    return serialize(task)
```

**What to cache:**

- Expensive reads (dashboards, joins, aggregations)
- Hot, rarely changing data (product catalog, settings)
- Session data, rate-limit counters
- Rendered fragments (with care)

**What not to cache:**

- Highly personalized data without user-scoped keys
- Money/authorization decisions without invalidation
- Anything you cannot tolerate being stale

### 10.3 TTL, invalidation, and stampede

**TTL strategies:**

- Short TTL (seconds–minutes) for volatile data.
- Long TTL + explicit invalidation for stable data.
- Add **jitter** to TTLs to avoid synchronized expiry.

**Invalidation:**

```python
async def update_task(task_id: UUID, data: TaskUpdate) -> Task:
    task = await repo.update(task_id, data)
    await r.delete(f"task:{task_id}")
    await r.delete("tasks:list:owner:...")  # or use versioned keys
    return task
```

**Cache stampede:** when a hot key expires and 1,000 requests all hit the DB at once.

```python
async def get_with_lock(key: str, loader, ttl: int = 60):
    cached = await r.get(key)
    if cached:
        return json.loads(cached)

    lock_key = f"lock:{key}"
    acquired = await r.set(lock_key, "1", nx=True, ex=10)
    if not acquired:
        await asyncio.sleep(0.05)
        return await get_with_lock(key, loader, ttl)

    try:
        value = await loader()
        await r.set(key, json.dumps(value), ex=ttl + random.randint(0, 5))
        return value
    finally:
        await r.delete(lock_key)
```

> ⚠️ Distributed locks have failure modes (lock expiry, clock skew, paused process). For correctness-critical sections, prefer database transactions or a proper lock service (e.g., Redlock is debated; use with care).

### 10.4 Celery architecture

```mermaid
flowchart LR
    API[🐍 FastAPI] -->|enqueue task| B[(🧵 Broker<br/>Redis/RabbitMQ)]
    B --> W1[👷 Worker 1]
    B --> W2[👷 Worker 2]
    W1 --> DB[(🐘 DB)]
    W2 --> DB
    W1 --> R[(📦 Result backend)]
    BEAT[⏰ Celery Beat] --> B
```

```python
# app/workers/celery_app.py
from celery import Celery

celery_app = Celery(
    "tasks",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_default_retry_delay=30,
    task_time_limit=300,
)
```

```python
@celery_app.task(
    bind=True,
    max_retries=5,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
)
def send_email(self, to: str, subject: str, body: str):
    email_client.send(to, subject, body)
```

**Rules:**

- Tasks must be **idempotent**: retries happen.
- Pass IDs, not huge objects.
- Keep tasks small and observable.
- Set time limits and retry limits.
- Use `acks_late` so a crashed worker re-delivers the task.
- Monitor with Flower or your observability stack.

**Celery Beat (scheduled tasks):**

```python
celery_app.conf.beat_schedule = {
    "expire-stale-orders": {
        "task": "app.workers.tasks.expire_stale_orders",
        "schedule": 300.0,
    },
}
```

**Dead-letter queue:** after max retries, move the message to a DLQ for inspection instead of losing it or retrying forever.

> 💡 For Python-only stacks, also consider **RQ**, **Arq**, or **Dramatiq**. Celery is powerful but operationally heavier.

### 10.5 RabbitMQ vs Kafka

| | RabbitMQ | Kafka |
|---|---|---|
| Model | Message broker (queues, exchanges) | Distributed commit log |
| Delivery | Push to consumers | Pull by consumers |
| Retention | Deleted after ack | Retained for a configured time |
| Ordering | Per queue | Per partition |
| Throughput | High | Very high |
| Best for | Task queues, work distribution | Event streaming, event sourcing, analytics |
| Replay | Limited | ✅ Replay from offset |

**When to use which:**

- **Celery + RabbitMQ/Redis** for background jobs and work queues.
- **Kafka** for durable event streams, multiple independent consumers, and replay.
- Do not add Kafka because it is fashionable. It brings operational complexity.

### 10.6 Delivery guarantees

| Guarantee | Meaning | Cost |
|---|---|---|
| **At-most-once** | May lose messages, never duplicate | Fast, simple |
| **At-least-once** | Never lose, may duplicate | Requires idempotent consumers |
| **Exactly-once** | No loss, no duplicates | Hard; often "effectively once" via idempotency |

> 🧸 **Analogy:** At-most-once is shouting a message across a river. At-least-once is mailing it with a follow-up call. Exactly-once is a certified courier — expensive and still needs a signature.

**Idempotent consumer pattern:**

```python
async def handle_order_created(event: dict):
    key = f"processed:{event['id']}"
    if not await r.set(key, "1", nx=True, ex=86400):
        return  # already processed
    await create_invoice(event)
```

### 10.7 Event-driven architecture

```mermaid
flowchart LR
    O[Order Service] -->|OrderCreated| K[(Kafka / RabbitMQ)]
    K --> I[Inventory Service]
    K --> P[Payment Service]
    K --> N[Notification Service]
```

**Benefits:** decoupling, independent scaling, resilience.
**Costs:** eventual consistency, debugging complexity, duplicate handling, ordering.

**Eventual consistency:** after an order is created, the invoice may appear a second later. Design UX and APIs for that reality.

### 10.8 Outbox pattern

The dual-write problem: write to DB then publish to a broker. If the broker publish fails, the system is inconsistent.

```text
BEGIN TX
  INSERT INTO orders (...)
  INSERT INTO outbox (id, type, payload, status='pending')
COMMIT
-- separate relay publishes outbox rows and marks them sent
```

```sql
CREATE TABLE outbox (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    attempts INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ
);
```

The relay must be idempotent and handle duplicates. This is the standard fix for reliable event publishing.

### 10.9 Saga pattern (overview)

A saga coordinates a multi-service transaction using local transactions and compensating actions.

```mermaid
sequenceDiagram
    participant O as Order
    participant P as Payment
    participant I as Inventory
    O->>P: charge
    P-->>O: charged
    O->>I: reserve stock
    I-->>O: reserved
    Note over O,I: If reserve fails → refund payment (compensation)
```

| Type | Coordination |
|---|---|
| **Choreography** | Services react to events |
| **Orchestration** | A central coordinator directs steps |

> ⚠️ Sagas trade atomicity for availability and complexity. Use them only when you truly have distributed transactions.

### 10.10 CQRS (overview)

**Command Query Responsibility Segregation:** separate write models from read models.

- Writes go to a normalized transactional store.
- Reads go to denormalized projections/materialized views.
- Events keep them in sync.

Use when read and write workloads differ dramatically. Do not use it for a CRUD app.

### 🛠️ Build: caching + jobs lab

- [ ] Cache `GET /tasks` for 30 seconds with cache-aside.
- [ ] Invalidate on create/update/delete.
- [ ] Simulate a stampede and fix it with a lock.
- [ ] Move email sending to Celery.
- [ ] Add retries with exponential backoff and jitter.
- [ ] Add a scheduled cleanup task with Beat.
- [ ] Make the email task idempotent with a dedupe key.
- [ ] Add a dead-letter path after max retries.
- [ ] Publish `TaskCreated` to Redis Streams or RabbitMQ.
- [ ] Add an outbox table and a relay (stretch).

### ✍️ Exercises

1. Compare cache-aside vs write-through with a concrete failure scenario.
2. Add TTL jitter and explain why it helps.
3. Write a test proving a retried task does not send two emails.
4. Design a DLQ inspection workflow.
5. Explain why `acks_late` can cause duplicate execution.
6. Design topics/queues for an order system.
7. Implement an idempotent consumer with Redis `SET NX`.
8. Write the outbox relay and prove no event is lost when the broker is down.
9. Explain when Kafka is overkill.
10. Draw a saga for order → payment → inventory with compensations.

### 🧠 Active Recall

<details>
<summary>1. What is cache-aside?</summary>

The app checks the cache; on a miss it loads from the DB and writes the result back to the cache. The app owns cache logic.

</details>

<details>
<summary>2. What causes a cache stampede and how do you prevent it?</summary>

Many requests miss the same hot key simultaneously. Prevent with locks/single-flight, early refresh, jittered TTLs, or serving stale data briefly.

</details>

<details>
<summary>3. Why must background tasks be idempotent?</summary>

Queues guarantee at-least-once delivery; workers can retry after crashes/timeouts. Repeating a task must not duplicate side effects.

</details>

<details>
<summary>4. RabbitMQ vs Kafka in one sentence?</summary>

RabbitMQ is a broker for distributing work; Kafka is a durable, replayable log for streaming events.

</details>

<details>
<summary>5. What is the dual-write problem?</summary>

Writing to the DB and publishing an event are two separate operations; one can succeed while the other fails, causing inconsistency. The outbox pattern fixes it.

</details>

<details>
<summary>6. What does at-least-once mean for consumers?</summary>

Messages are never lost but may be delivered more than once, so consumers must deduplicate.

</details>

<details>
<summary>7. When is eventual consistency acceptable?</summary>

When the business can tolerate a short delay (notifications, analytics, feeds) and the UX communicates pending states. Not for balances without careful design.

</details>

<details>
<summary>8. What is CQRS?</summary>

Separating write models from read models, often synchronized by events, to optimize each side independently.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for cache patterns, Celery, delivery guarantees.
- **Day +1:** add caching to one endpoint.
- **Day +3:** move one task to Celery.
- **Day +7:** explain the outbox pattern.
- **Day +14:** review idempotency in webhooks.
- **Day +30:** apply to Project 5.

### 📚 Resources

- [Redis Docs](https://redis.io/docs/latest/)
- [Celery Docs](https://docs.celeryq.dev/)
- [RabbitMQ Docs](https://www.rabbitmq.com/docs)
- [Kafka Docs](https://kafka.apache.org/documentation/)
- [microservices.io — Patterns](https://microservices.io/patterns/)
- [AWS — Caching Best Practices](https://aws.amazon.com/caching/best-practices/)
- [Flower (Celery monitoring)](https://flower.readthedocs.io/)

---

## Part 11: Files, Email, Integrations, and Search

> 🧸 **Explain it to a 10-year-old:** Your API sometimes needs to hold things it cannot make itself: a photo you upload, an email it sends, a payment service it asks, or a search engine it uses to find things fast. Each outside helper needs rules: what to accept, how to ask safely, and what to do when the helper is slow or broken.

> 🌍 **Real-world analogy:** A hotel concierge.
> - **File upload** = accepting luggage (check size, contents, and tag it).
> - **Object storage** = the luggage room (not the lobby).
> - **Presigned URL** = a temporary claim ticket.
> - **Email/SMS** = sending a message through the post office.
> - **Third-party API** = calling a restaurant for a guest.
> - **Circuit breaker** = stopping calls to a restaurant that keeps failing.
> - **Webhook** = the restaurant calling you back.
> - **Elasticsearch** = the concierge's fast index of everything nearby.

### 11.1 File uploads

Browsers send file uploads as `multipart/form-data`; FastAPI's `UploadFile` gives you a streamed file object plus metadata (filename, content type, size).

```python
from fastapi import UploadFile, File, HTTPException

ALLOWED = {"image/jpeg", "image/png", "application/pdf"}
MAX_BYTES = 5 * 1024 * 1024

@router.post("/uploads")
async def upload(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED:
        raise HTTPException(415, "Unsupported file type")

    contents = await file.read(MAX_BYTES + 1)
    if len(contents) > MAX_BYTES:
        raise HTTPException(413, "File too large")

    stored_name = await storage.save(contents, content_type=file.content_type)
    return {"id": stored_name}
```

**Validation checklist:**

- [ ] Enforce a maximum size **while streaming**, not after loading everything.
- [ ] Check the real content type (magic bytes), not just the header.
- [ ] Generate a random storage name; never trust the original filename.
- [ ] Store outside the web root.
- [ ] Strip metadata (EXIF) from images if privacy matters.
- [ ] Scan for malware in high-risk environments.
- [ ] Serve with `Content-Disposition: attachment` for untrusted files.
- [ ] Set per-user quotas.

> 🔐 **Security spotlight:** Path traversal (`../../etc/passwd`), polyglot files, zip bombs, and stored XSS via SVG are real. Validate, rename, isolate, and serve with strict headers.

### 11.2 Local vs object storage

| | Local disk | Object storage (S3/GCS/Azure Blob) |
|---|---|---|
| Setup | Easy | Requires credentials/bucket |
| Scaling | Tied to one server | Effectively unlimited |
| Durability | Your problem | Provider-managed |
| CDN | Manual | Native integration |
| Best for | Dev, small apps | Production |

**S3 presigned upload flow:**

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant S as S3
    C->>A: POST /uploads/presign {filename, content_type}
    A->>A: authorize + generate key
    A-->>C: {upload_url, object_key}
    C->>S: PUT file to presigned URL
    S-->>C: 200 OK
    C->>A: POST /uploads/complete {object_key}
    A->>S: HEAD object (verify size/type)
    A-->>C: {file_id}
```

```python
import boto3
from botocore.config import Config

s3 = boto3.client(
    "s3",
    region_name=settings.aws_region,
    config=Config(signature_version="s3v4"),
)

def presign_put(key: str, content_type: str) -> str:
    return s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.bucket, "Key": key, "ContentType": content_type},
        ExpiresIn=300,
    )
```

**Rules:**

- Presigned URLs are bearer credentials: short TTL, scoped key, expected content type.
- Verify the object after upload (size, type, checksum).
- Keep buckets private; serve via signed GET or CDN with signed cookies.
- Set lifecycle rules for temp uploads and old versions.

**Image processing:**

```python
from PIL import Image
import io

def make_thumbnail(data: bytes, size=(256, 256)) -> bytes:
    image = Image.open(io.BytesIO(data))
    image.thumbnail(size)
    output = io.BytesIO()
    image.convert("RGB").save(output, format="WEBP", quality=80)
    return output.getvalue()
```

> ⚠️ Decompression bombs: cap pixel dimensions before decoding. Run image processing in a worker, not the request path.

### 11.3 Email

```python
import smtplib
from email.message import EmailMessage

def send_email(to: str, subject: str, html: str) -> None:
    message = EmailMessage()
    message["From"] = settings.mail_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content("Please view this email in an HTML client.")
    message.add_alternative(html, subtype="html")

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as smtp:
        smtp.starttls()
        smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
```

**Production email providers:** Resend, SendGrid, Mailgun, Amazon SES, Postmark.

**Rules:**

- Send from a worker, never block the request.
- Use templates (Jinja2) with escaped variables.
- Configure SPF, DKIM, and DMARC for deliverability.
- Handle bounces and complaints (webhooks).
- Never put secrets or sensitive data in email.
- Add unsubscribe links for marketing mail.

> 🔐 **Security spotlight:** Email is not confidential. Do not send passwords, full tokens, or sensitive PII. Send a short-lived reset link instead.

### 11.4 SMS and notifications

- Use a provider (Twilio, SNS, Vonage) behind an interface.
- Rate limit per user and per phone number.
- Template messages; avoid free-form PII.
- Track delivery status via webhooks.
- Respect quiet hours and opt-outs.

### 11.5 Calling third-party APIs with HTTPX

```python
import httpx

async def get_exchange_rate(client: httpx.AsyncClient, base: str) -> dict:
    response = await client.get(
        "https://api.example.com/rates",
        params={"base": base},
        timeout=httpx.Timeout(5.0, connect=2.0),
        headers={"User-Agent": "task-api/1.0"},
    )
    response.raise_for_status()
    return response.json()
```

**Resilience rules:**

| Concern | Practice |
|---|---|
| Timeout | Always set connect + read timeouts |
| Retries | Only idempotent calls; exponential backoff + jitter |
| Circuit breaker | Stop calling a failing dependency for a cool-down |
| Bulkhead | Separate connection pools/limits per dependency |
| Fallback | Cached/default response where business-safe |
| Observability | Log latency, status, and correlation ID |

```python
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential_jitter(initial=0.5, max=8),
    reraise=True,
)
async def fetch_with_retry(client, url):
    response = await client.get(url, timeout=5)
    if response.status_code >= 500:
        raise RuntimeError("upstream error")
    response.raise_for_status()
    return response.json()
```

> ⚠️ Do not retry `POST` calls unless the endpoint is idempotent or you send an idempotency key. Retrying a charge can double-charge.

### 11.6 Circuit breaker (overview)

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: failure threshold reached
    Open --> HalfOpen: cool-down elapsed
    HalfOpen --> Closed: probe succeeds
    HalfOpen --> Open: probe fails
```

- **Closed:** calls pass through; failures counted.
- **Open:** calls fail fast without hitting the dependency.
- **Half-open:** allow a few probes to test recovery.

Use a library (e.g., `pybreaker`) or implement with Redis counters. Pair with timeouts and fallbacks.

### 11.7 Webhooks

Webhooks are inbound HTTP callbacks from a provider.

```python
import hmac, hashlib

def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

@router.post("/webhooks/payments")
async def payment_webhook(request: Request):
    raw = await request.body()
    signature = request.headers.get("X-Signature", "")
    if not verify_signature(raw, signature, settings.webhook_secret):
        raise HTTPException(401, "Invalid signature")

    event = json.loads(raw)
    await handle_event_idempotently(event)
    return {"received": True}
```

**Webhook checklist:**

- [ ] Verify the signature over the **raw** body.
- [ ] Reject old timestamps (replay protection).
- [ ] Deduplicate by event ID (providers retry).
- [ ] Respond `2xx` quickly; process asynchronously.
- [ ] Handle out-of-order events.
- [ ] Log failures and expose a replay mechanism.

### 11.8 Elasticsearch

Elasticsearch is a distributed search engine built on an **inverted index**: it maps terms to the documents containing them, making full-text search fast.

| Use it for | Avoid it for |
|---|---|
| Full-text search with relevance | Primary transactional data |
| Faceted filtering | Money/inventory source of truth |
| Fuzzy matching, typo tolerance | Small datasets (Postgres FTS is enough) |
| Log/analytics search | Strict ACID requirements |

**Indexing a document:**

```python
await es.index(
    index="products",
    id=str(product.id),
    document={
        "name": product.name,
        "description": product.description,
        "category": product.category,
        "price_cents": product.price_cents,
        "in_stock": product.in_stock,
    },
)
```

**Query:**

```python
result = await es.search(
    index="products",
    query={
        "bool": {
            "must": [{"multi_match": {"query": q, "fields": ["name^3", "description"]}}],
            "filter": [{"term": {"in_stock": True}}],
        }
    },
)
```

**Keeping Postgres and Elasticsearch in sync:**

- Dual-write from the app (fragile).
- **Outbox + relay** (recommended): write DB + outbox in one transaction, publish, index.
- Periodic reconciliation job for drift.
- Track an `updated_at`/version to avoid stale writes.

> ⚙️ **Production note:** Elasticsearch is a separate distributed system with its own sizing, backups, and failure modes. Start with PostgreSQL full-text search (`tsvector` + GIN); move to Elasticsearch when you need relevance, facets, or scale.

**Alternatives:** Meilisearch (simple), OpenSearch (fork), Typesense, Postgres FTS.

### 🛠️ Build: uploads, email, webhooks

- [ ] `POST /uploads` with type/size validation
- [ ] Presigned S3 upload (or MinIO locally)
- [ ] Thumbnail generation in a Celery task
- [ ] Welcome email sent by a worker
- [ ] Jinja2 email template
- [ ] HTTPX client with timeouts + retries
- [ ] Payment webhook with HMAC verification
- [ ] Idempotent webhook handler
- [ ] Product search endpoint backed by Postgres FTS
- [ ] (Stretch) Sync products to Elasticsearch via outbox

### ✍️ Exercises

1. Upload a 10 MB file and confirm a clean `413`.
2. Upload a `.exe` renamed to `.png` and confirm rejection via magic bytes.
3. Generate a presigned URL and upload with `curl`.
4. Send a templated email through a local mail catcher (MailHog/Mailpit).
5. Add retry + timeout to a flaky fake API.
6. Implement a simple circuit breaker with Redis.
7. Verify a webhook signature and reject a tampered body.
8. Replay the same webhook twice and prove one effect.
9. Build a Postgres full-text search endpoint with ranking.
10. Explain when you would add Elasticsearch.

### 🧠 Active Recall

<details>
<summary>1. Why not store uploads on the API server's local disk in production?</summary>

Local disk is tied to one instance, complicates scaling and deploys, and risks data loss. Object storage is durable, shared, and CDN-friendly.

</details>

<details>
<summary>2. What is a presigned URL?</summary>

A time-limited URL signed with credentials that grants specific access to an object without exposing the secret key.

</details>

<details>
<summary>3. Why verify webhook signatures over the raw body?</summary>

Any re-serialization can change bytes and break the HMAC. The signature is computed over the exact payload sent.

</details>

<details>
<summary>4. Why must webhook handlers be idempotent?</summary>

Providers retry on timeouts/failures, so the same event can arrive multiple times. Deduplicate by event ID.

</details>

<details>
<summary>5. Circuit breaker vs retry?</summary>

Retry handles transient failures. A circuit breaker stops hammering a dependency that is persistently failing, allowing recovery and fast failure.

</details>

<details>
<summary>6. When is Elasticsearch the wrong choice?</summary>

When Postgres can answer the query (small data, simple search) or when you need strict transactional guarantees as the source of truth.

</details>

<details>
<summary>7. What is an inverted index?</summary>

A mapping from terms to the documents containing them, enabling fast full-text lookup instead of scanning every document.

</details>

<details>
<summary>8. How do you keep a search index consistent with the database?</summary>

Use an outbox/event stream to publish changes reliably, make indexing idempotent, and run periodic reconciliation for drift.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for uploads, presigned URLs, webhooks, search.
- **Day +1:** implement a validated upload.
- **Day +3:** verify a webhook signature.
- **Day +7:** explain circuit breakers.
- **Day +14:** add search to Project 2.
- **Day +30:** review outbox sync.

### 📚 Resources

- [FastAPI — Request Files](https://fastapi.tiangolo.com/tutorial/request-files/)
- [AWS S3 Presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [HTTPX Docs](https://www.python-httpx.org/)
- [Tenacity Docs](https://tenacity.readthedocs.io/)
- [Stripe Webhooks](https://docs.stripe.com/webhooks)
- [Elasticsearch Guide](https://www.elastic.co/guide/index.html)
- [PostgreSQL Full-Text Search](https://www.postgresql.org/docs/current/textsearch.html)
- [Pillow Docs](https://pillow.readthedocs.io/)
- [Mailpit (local email testing)](https://mailpit.axllent.org/)

---

## Part 12: Testing and Code Quality

> 🧸 **Explain it to a 10-year-old:** Tests are robot checkers. You tell them "when I do this, expect that." Then every time you change the code, the robots check again, so you do not accidentally break something you built last week.

> 🌍 **Real-world analogy:** A pre-flight checklist. Pilots do not skip it because they are experienced; they do it because memory fails and mistakes are expensive. Tests are the checklist for your code.

### 12.1 The test pyramid

```mermaid
flowchart TD
    E2E["🔺 E2E / UI (few, slow)"] --> INT["🔸 Integration (some)"]
    INT --> UNIT["🟩 Unit (many, fast)"]
```

| Type | Scope | Speed | Example |
|---|---|---|---|
| **Unit** | One function/class | Milliseconds | `test_hash_password` |
| **Integration** | API + DB + cache | Seconds | `POST /tasks` writes a row |
| **Contract** | Provider/consumer agreement | Seconds | Response matches OpenAPI schema |
| **E2E** | Full user flow in a browser | Slow | Register → create task → see it |
| **Regression** | Previously broken behavior | Varies | Bug #123 stays fixed |
| **Load/Stress** | Performance under traffic | Slow | Part 15 |

> 💡 Test behavior, not implementation. A test that breaks when you rename a private method is a liability.

### 12.2 pytest fundamentals

```python
# tests/test_pricing.py
import pytest
from app.services.pricing import apply_discount

@pytest.mark.parametrize(
    "subtotal,percent,expected",
    [
        (1000, 0, 1000),
        (1000, 10, 900),
        (999, 50, 500),   # round half up
        (0, 50, 0),
    ],
)
def test_apply_discount(subtotal, percent, expected):
    assert apply_discount(subtotal, percent) == expected

def test_rejects_negative_percent():
    with pytest.raises(ValueError):
        apply_discount(1000, -5)
```

**Fixtures:**

```python
import pytest

@pytest.fixture
def sample_task():
    return {"title": "Write tests", "priority": "high"}

def test_title(sample_task):
    assert sample_task["title"] == "Write tests"
```

**Scopes:** `function` (default), `class`, `module`, `session`.

> ⚠️ Keep fixtures small and explicit. A 200-line `conftest.py` with hidden magic is worse than duplication.

### 12.3 Testing FastAPI endpoints

```python
# tests/conftest.py
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.db.session import get_db

@pytest.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c
    app.dependency_overrides.clear()
```

```python
# tests/test_tasks.py
import pytest

@pytest.mark.anyio
async def test_create_task_requires_auth(client):
    response = await client.post("/api/v1/tasks", json={"title": "x"})
    assert response.status_code == 401

@pytest.mark.anyio
async def test_create_task(client, auth_headers):
    response = await client.post(
        "/api/v1/tasks",
        json={"title": "Write tests", "priority": "high"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Write tests"
    assert "id" in body
```

`TestClient` (sync) is fine for simple cases:

```python
from fastapi.testclient import TestClient

def test_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "healthy"}
```

### 12.4 Test database strategies

| Strategy | Pros | Cons |
|---|---|---|
| SQLite in-memory | Fast | Different behavior from Postgres |
| Real Postgres (local) | Accurate | Setup overhead |
| **Testcontainers** | Real Postgres, isolated, CI-friendly | Docker required |
| Transaction rollback per test | Fast isolation | Breaks if code commits internally |
| Truncate between tests | Simple, accurate | Slower on large schemas |

**Transaction rollback fixture:**

```python
@pytest.fixture
async def db_session(engine):
    connection = await engine.connect()
    transaction = await connection.begin()
    session = AsyncSession(bind=connection, expire_on_commit=False)
    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()
```

> 💡 Do not test against SQLite if production is PostgreSQL. You will miss `jsonb`, `timestamptz`, `ON CONFLICT`, locking, and constraint differences.

**Testcontainers:**

```python
from testcontainers.postgres import PostgresContainer

with PostgresContainer("postgres:16") as pg:
    url = pg.get_connection_url()
```

### 12.5 Factories and fake data

```python
import factory
from app.models.task import Task

class TaskFactory(factory.Factory):
    class Meta:
        model = Task

    title = factory.Sequence(lambda n: f"Task {n}")
    status = "todo"
    priority = "medium"
```

**Faker:**

```python
from faker import Faker

fake = Faker()
email = fake.email()
name = fake.name()
```

> ⚠️ Do not share mutable factory instances across tests. Generate fresh data per test to avoid order dependence.

### 12.6 Mocking and patching

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.anyio
async def test_sends_welcome_email(client, monkeypatch):
    mock_send = AsyncMock()
    monkeypatch.setattr("app.services.users.send_email", mock_send)

    await client.post("/api/v1/auth/register", json={...})

    mock_send.assert_awaited_once()
```

**Mock at the boundary** (external service, clock, randomness), not your own business logic.

| Mock this | Do not mock this |
|---|---|
| Payment provider | Your pricing function |
| Email/SMS sender | Your own repository in an integration test |
| Current time | The thing you are testing |
| Random UUID | Database constraints |

> 💡 Over-mocking produces tests that pass while production breaks. Prefer real DB + fake external services.

### 12.7 Coverage and TDD

```bash
pytest --cov=app --cov-report=term-missing --cov-fail-under=80
```

Coverage is a **floor**, not a goal. 100% coverage with no assertions is worthless.

**TDD loop (red → green → refactor):**

1. **Red:** write a failing test for the next behavior.
2. **Green:** write the simplest code that passes.
3. **Refactor:** clean up while tests stay green.

```python
# 1. Red
def test_cannot_checkout_empty_cart():
    with pytest.raises(EmptyCartError):
        checkout(cart=[])

# 2. Green: implement the guard
# 3. Refactor: extract validation, keep the test passing
```

### 12.8 Linting, formatting, and type checking

```toml
# pyproject.toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "S", "RUF"]

[tool.mypy]
strict = true
plugins = ["pydantic.mypy"]
```

```bash
ruff check .
ruff format .
mypy app
pyright
```

**Pre-commit:**

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: check-added-large-files
```

> ⚙️ **Production note:** Run the same checks locally, in pre-commit, and in CI. "Works on my machine" disappears when the machine is reproducible.

### 12.9 Playwright for E2E

```python
# tests/e2e/test_login.py
from playwright.sync_api import Page, expect

def test_user_can_log_in(page: Page):
    page.goto("http://localhost:3000/login")
    page.get_by_label("Email").fill("ada@example.com")
    page.get_by_label("Password").fill("correct horse battery staple")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_text("Welcome, Ada")).to_be_visible()
```

```bash
uv add --dev pytest-playwright
playwright install
pytest tests/e2e
```

**Playwright best practices:**

- Use role/label locators, not brittle CSS selectors.
- Test user-visible behavior.
- Use `expect` with auto-waiting; avoid `sleep`.
- Isolate tests with fresh state.
- Run against a seeded staging environment.
- Capture traces/screenshots on failure.

### 12.10 Load, stress, spike, and soak testing

| Type | Question |
|---|---|
| **Load** | Does it meet SLOs at expected traffic? |
| **Stress** | Where does it break? |
| **Spike** | Can it survive a sudden surge? |
| **Soak** | Does it leak/degrade over hours? |

Detailed tooling (Locust, k6) is in Part 15.

### 12.11 Security testing

- Run `pip-audit` in CI.
- Add SAST (Semgrep, Bandit).
- Scan containers (Trivy).
- Test authorization with two users on every endpoint.
- Fuzz file uploads and query parameters.
- Include security regression tests for fixed bugs.

### 🛠️ Build: test suite for Project 1

- [ ] 20 unit tests (services, validators, pricing)
- [ ] 15 API integration tests (auth, CRUD, pagination, errors)
- [ ] Two-user authorization tests on every route
- [ ] Factory Boy + Faker seed data
- [ ] Test DB with transaction rollback
- [ ] Coverage ≥ 80%
- [ ] Ruff + mypy + pre-commit
- [ ] Playwright smoke test for the Jinja2 admin page
- [ ] CI runs everything on every PR

### ✍️ Exercises

1. Write a failing test first for "cannot create a task with a past due date," then implement it.
2. Add a parametrized test for all invalid status values.
3. Write a test proving user A gets `404` for user B's task.
4. Replace a mock with a real test DB and explain the trade-off.
5. Add a contract test that validates responses against `openapi.json`.
6. Measure coverage and find one untested branch.
7. Add a pre-commit hook and intentionally commit a lint error.
8. Write a Playwright test for login + create task.
9. Add a regression test for a bug you fixed.
10. Explain why 100% coverage can still be bad.

### 🧠 Active Recall

<details>
<summary>1. Unit vs integration test?</summary>

Unit tests isolate one piece of logic with fakes. Integration tests exercise multiple real components (API + DB + cache) together.

</details>

<details>
<summary>2. Why prefer a real Postgres in tests?</summary>

It catches behavior SQLite misses: `jsonb`, `timestamptz`, constraints, `ON CONFLICT`, locking, and query plans.

</details>

<details>
<summary>3. What is a fixture?</summary>

A reusable setup/teardown function pytest injects into tests, with configurable scope.

</details>

<details>
<summary>4. When should you mock?</summary>

At external boundaries (network, email, payments, time, randomness), not at your own business logic.

</details>

<details>
<summary>5. What is the TDD cycle?</summary>

Red (failing test) → Green (minimal implementation) → Refactor (clean while green).

</details>

<details>
<summary>6. Why is coverage not a quality metric by itself?</summary>

It measures executed lines, not assertions or correctness. You can execute every line and assert nothing.

</details>

<details>
<summary>7. What does a contract test protect?</summary>

The agreement between API provider and consumer (fields, types, status codes), catching breaking changes.

</details>

<details>
<summary>8. Why use role-based locators in Playwright?</summary>

They mirror how users and assistive tech find elements, making tests resilient and accessible.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for test types, fixtures, mocking, TDD.
- **Day +1:** write three tests from memory.
- **Day +3:** add a DB rollback fixture.
- **Day +7:** explain contract testing.
- **Day +14:** add Playwright.
- **Day +30:** review coverage in e-commerce.

### 📚 Resources

- [pytest Docs](https://docs.pytest.org/)
- [FastAPI — Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [HTTPX Test Client](https://www.python-httpx.org/advanced/)
- [Testcontainers for Python](https://testcontainers-python.readthedocs.io/)
- [Factory Boy](https://factoryboy.readthedocs.io/)
- [Faker](https://faker.readthedocs.io/)
- [Ruff](https://docs.astral.sh/ruff/)
- [mypy](https://mypy.readthedocs.io/)
- [Pyright](https://microsoft.github.io/pyright/)
- [pre-commit](https://pre-commit.com/)
- [Playwright Python](https://playwright.dev/python/)
- [Coverage.py](https://coverage.readthedocs.io/)

---

## Part 13: Deployment and DevOps

> 🧸 **Explain it to a 10-year-old:** You built a toy car that works on your desk. Deployment is building a real road, a garage, and a mechanic so the car can run for other people every day — even when it rains.

> 🌍 **Real-world analogy:** Opening a restaurant to the public.
> - **Linux** = the building and utilities.
> - **Docker** = a standardized kitchen unit you can move anywhere.
> - **Nginx** = the front door and host.
> - **CI/CD** = the inspection line and delivery route.
> - **Blue-green deploy** = preparing a second identical dining room and switching guests over.
> - **Monitoring** = cameras and smoke alarms.

### 13.1 Linux essentials

| Concept | Commands |
|---|---|
| Files & navigation | `pwd`, `ls -la`, `cd`, `find`, `tree` |
| Permissions | `chmod`, `chown`, `umask`, `ls -l` |
| Processes | `ps aux`, `top`, `htop`, `kill`, `kill -9` |
| Signals | `SIGTERM` (graceful), `SIGKILL` (force), `SIGHUP` |
| Networking | `ss -tulpn`, `curl`, `dig`, `traceroute`, `nc` |
| Disk | `df -h`, `du -sh`, `ncdu` |
| Logs | `journalctl -u app`, `tail -f`, `grep` |
| Services | `systemctl status/start/stop/restart` |
| SSH | `ssh user@host`, `scp`, `ssh-keygen` |
| Text | `grep`, `sed`, `awk`, `jq` (JSON) |

**Permissions in one line:** `rwx` for owner/group/others. `chmod 640 file` = owner read/write, group read, others none.

> ⚙️ **Production note:** Your app should run as a **non-root** user. If an attacker escapes the app, root means they own the host.

**Bash scripting basics:**

```bash
#!/usr/bin/env bash
set -euo pipefail

for file in backups/*.sql.gz; do
    echo "Uploading ${file}"
    aws s3 cp "$file" "s3://my-bucket/backups/"
done
```

`set -euo pipefail` = exit on error, unset variables, and failed pipes. Use it in every serious script.

### 13.2 Git branching strategies

| Strategy | How | Best for |
|---|---|---|
| **Trunk-based** | Short branches, merge to `main` daily, feature flags | High-performing teams, CI/CD |
| **GitHub Flow** | Branch → PR → merge → deploy | Most small/medium teams |
| **GitFlow** | `develop`, `release/*`, `hotfix/*` | Scheduled releases, legacy |
| **Release branches** | Cut a branch per release | Mobile/desktop, long QA cycles |

> 💡 For a backend API, **trunk-based + feature flags** is usually the best default. Long-lived branches create painful merges and delayed integration.

### 13.3 Docker fundamentals

| Concept | Meaning |
|---|---|
| **Image** | Immutable filesystem + metadata |
| **Container** | Running instance of an image |
| **Layer** | Cached filesystem diff per instruction |
| **Volume** | Persistent data outside the container |
| **Network** | Virtual network for service discovery |
| **Registry** | Image storage (Docker Hub, GHCR, ECR) |

**Networking and volumes:**

| Concept | What to know |
|---|---|
| **Bridge network** | Default; containers reach each other by service name in Compose |
| **Host network** | Shares the host network stack; less isolation |
| **Overlay network** | Multi-host networking (Swarm/Kubernetes) |
| **Named volume** | Docker-managed persistent storage (recommended for DB data) |
| **Bind mount** | Host path mounted into the container (dev convenience, prod risk) |
| **tmpfs** | In-memory mount for secrets/scratch data |

> ⚠️ Never store database data only in a container's writable layer. It disappears when the container is recreated. Use a named volume or managed database.

**Production Dockerfile (multi-stage, non-root):**

```dockerfile
# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app
RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
RUN uv sync --frozen --no-dev

FROM python:3.12-slim AS runtime

RUN groupadd --system app && useradd --system --gid app app
WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/app /app/app
COPY alembic.ini ./
COPY migrations ./migrations

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```dockerignore
.git
.venv
__pycache__
.pytest_cache
.ruff_cache
.env
tests
docs
*.md
```

**Container security checklist:**

- [ ] Non-root user
- [ ] Minimal base image (`slim`, distroless)
- [ ] No secrets in layers or build args
- [ ] Pinned base image digest
- [ ] Read-only filesystem where possible
- [ ] Resource limits (CPU/memory)
- [ ] Vulnerability scan (Trivy/Grype)
- [ ] Health check

> ⚠️ Never copy `.env` into an image. Anyone with the image can read it.

### 13.4 Docker Compose

```yaml
services:
  api:
    build: .
    env_file: .env
    ports: ["8000:8000"]
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000

  worker:
    build: .
    env_file: .env
    command: celery -A app.workers.celery_app worker -l info
    depends_on: [redis, db]

  db:
    image: postgres:16
    environment:
      POSTGRES_USER: app
      POSTGRES_PASSWORD: app
      POSTGRES_DB: app
    volumes: ["pgdata:/var/lib/postgresql/data"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U app"]
      interval: 5s
      timeout: 3s
      retries: 10

  redis:
    image: redis:7-alpine
    volumes: ["redisdata:/data"]

  nginx:
    image: nginx:1.27-alpine
    ports: ["80:80"]
    volumes: ["./nginx.conf:/etc/nginx/conf.d/default.conf:ro"]
    depends_on: [api]

volumes:
  pgdata:
  redisdata:
```

> 💡 Compose is for local development and small deployments. Production orchestration usually means Kubernetes, ECS, Nomad, or a PaaS.

### 13.5 Nginx as a reverse proxy

```nginx
upstream api_backend {
    server api:8000;
    keepalive 32;
}

server {
    listen 80;
    server_name api.example.com;

    client_max_body_size 10m;

    location / {
        proxy_pass http://api_backend;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
        proxy_read_timeout 30s;
    }

    location /health {
        proxy_pass http://api_backend/health;
        access_log off;
    }

    gzip on;
    gzip_types application/json text/css application/javascript;
}
```

**Why Nginx in front:**

- TLS termination
- Compression
- Static files
- Connection buffering (slow clients do not tie up Python workers)
- Rate limiting
- Multiple upstreams / load balancing
- Request size limits

> ⚙️ **Production note:** Forward `X-Forwarded-For` and `X-Forwarded-Proto`, and configure FastAPI/Uvicorn to trust the proxy (`--proxy-headers`, `--forwarded-allow-ips`) so client IPs and HTTPS URLs are correct.

### 13.6 Uvicorn and Gunicorn

```bash
# Development
uvicorn app.main:app --reload

# Production (single process manager)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

# Gunicorn with Uvicorn workers (classic)
gunicorn app.main:app \
  -k uvicorn.workers.UvicornWorker \
  -w 4 -b 0.0.0.0:8000 \
  --timeout 60 --graceful-timeout 30
```

**Worker sizing:**

- Start with `2 × CPU cores + 1` for sync/blocking workloads.
- For async I/O-heavy apps, fewer workers can handle more concurrency.
- Measure. Too many workers cause memory pressure and context switching.

> ⚠️ Do not run `--reload` or multiple Gunicorn layers in containers. One process manager, clear worker count.

### 13.7 The Twelve-Factor App

| Factor | Practice |
|---|---|
| Codebase | One repo, many deploys |
| Dependencies | Explicitly declared and isolated |
| Config | In environment, not code |
| Backing services | Treat DB/Redis/S3 as attached resources |
| Build, release, run | Strict separation |
| Processes | Stateless, share-nothing |
| Port binding | Export via port |
| Concurrency | Scale via process model |
| Disposability | Fast startup, graceful shutdown |
| Dev/prod parity | Same services everywhere |
| Logs | Treat as event streams |
| Admin processes | Run as one-off tasks |

### 13.8 CI/CD with GitHub Actions

```yaml
name: ci

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_USER: app
          POSTGRES_PASSWORD: app
          POSTGRES_DB: app_test
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U app"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 10
      redis:
        image: redis:7
        ports: ["6379:6379"]

    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --frozen
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy app
      - run: uv run alembic upgrade head
        env:
          DATABASE_URL: postgresql+asyncpg://app:app@localhost:5432/app_test
      - run: uv run pytest --cov=app --cov-fail-under=80
        env:
          DATABASE_URL: postgresql+asyncpg://app:app@localhost:5432/app_test
          REDIS_URL: redis://localhost:6379/0
          SECRET_KEY: test-secret-key-at-least-32-characters

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/build-push-action@v6
        with:
          context: .
          push: false
          tags: app:${{ github.sha }}
```

**Pipeline stages:**

```mermaid
flowchart LR
    A[Push/PR] --> B[Lint]
    B --> C[Type check]
    C --> D[Unit + integration tests]
    D --> E[Build image]
    E --> F[Scan image]
    F --> G[Push registry]
    G --> H[Deploy staging]
    H --> I[E2E smoke]
    I --> J[Deploy production]
```

> 🔐 **Security spotlight:** Use GitHub OIDC to cloud providers instead of long-lived keys. Store secrets in GitHub Environments with required reviewers for production.

### 13.9 Migrations in deployment

```bash
alembic upgrade head
```

**Rules:**

- Run migrations as a separate step **before** starting new app instances.
- Make migrations backward-compatible (expand–contract).
- Never auto-run destructive migrations without a backup.
- Use an advisory lock to prevent two deployers migrating simultaneously.
- Test migrations against a production-like snapshot.

### 13.10 Zero-downtime deployment strategies

| Strategy | How | Rollback |
|---|---|---|
| **Recreate** | Stop old, start new | Downtime; redeploy old |
| **Rolling** | Replace instances gradually | Roll back batch by batch |
| **Blue-green** | Two identical environments; switch traffic | Switch back instantly |
| **Canary** | Send small % of traffic to new version | Shift traffic back |

```mermaid
flowchart LR
    LB[⚖️ Load balancer] --> B1[🔵 Blue v1]
    LB -.->|switch| G1[🟢 Green v2]
```

**Requirements for zero downtime:**

- Health/readiness checks
- Backward-compatible API and schema
- Graceful shutdown (finish in-flight requests)
- Stateless app instances
- Shared session/cache store

### 13.11 DNS, HTTPS, and Let's Encrypt

1. Point an `A`/`AAAA` record at your load balancer.
2. Issue a certificate with Let's Encrypt (Certbot or the platform).
3. Redirect HTTP → HTTPS.
4. Enable HSTS after verifying HTTPS works everywhere.
5. Auto-renew certificates and monitor expiry.

```bash
sudo certbot --nginx -d api.example.com
sudo certbot renew --dry-run
```

> ⚠️ Certificate expiry is a classic outage. Alert at 30, 14, and 7 days remaining.

### 13.12 Cloud and Infrastructure as Code

- **Compute:** VMs, containers, serverless.
- **Managed data:** RDS/Cloud SQL, ElastiCache/Memorystore, S3/GCS.
- **Networking:** VPC, subnets, security groups, load balancers.
- **IaC:** Terraform, Pulumi, CloudFormation.

```hcl
resource "aws_db_instance" "app" {
  identifier             = "app-prod"
  engine                 = "postgres"
  instance_class         = "db.t4g.medium"
  allocated_storage      = 100
  backup_retention_period = 14
  storage_encrypted      = true
  deletion_protection    = true
}
```

> 💡 Start with a PaaS. Move to Kubernetes/Terraform when you have a concrete operational need, not because it looks impressive.

### 13.13 Production checklist

- [ ] HTTPS everywhere, HSTS enabled
- [ ] Secrets in a secret manager, not in images
- [ ] Non-root container, read-only filesystem
- [ ] Health, readiness, and liveness endpoints
- [ ] Resource limits and autoscaling policy
- [ ] Backups + restore tested
- [ ] Migrations automated and reversible
- [ ] Structured logs with request IDs
- [ ] Metrics, dashboards, alerts
- [ ] Rate limiting at the edge
- [ ] Error tracking (Sentry)
- [ ] Rollback rehearsed
- [ ] Runbook for common failures
- [ ] Dependency and image scanning

### 🛠️ Build: deploy Project 2

- [ ] Multi-stage Dockerfile, non-root
- [ ] Compose stack: api + db + redis + worker + nginx
- [ ] Nginx reverse proxy with gzip and health route
- [ ] GitHub Actions: lint → typecheck → test → build
- [ ] Migrations run before release
- [ ] Staging deploy with smoke test
- [ ] Production deploy with HTTPS
- [ ] Blue-green or rolling rehearsal
- [ ] Documented rollback

### ✍️ Exercises

1. Build an image and inspect its layers with `docker history`.
2. Prove the container runs as non-root (`id`).
3. Add a `.dockerignore` and measure build time improvement.
4. Configure Nginx to return `429` after 100 requests/minute.
5. Add a readiness check that fails until the DB is reachable.
6. Write a GitHub Actions job that only deploys on tags.
7. Simulate a bad migration and roll it back.
8. Perform a blue-green switch locally with two Compose services.
9. Explain why `X-Forwarded-Proto` matters for redirects.
10. Write a one-page runbook for "API returns 502."

### 🧠 Active Recall

<details>
<summary>1. Image vs container?</summary>

An image is an immutable template; a container is a running instance of that image with its own filesystem layer and processes.

</details>

<details>
<summary>2. Why multi-stage builds?</summary>

They keep build tools and caches out of the runtime image, reducing size and attack surface.

</details>

<details>
<summary>3. Why run as non-root?</summary>

A container escape or app compromise as root gives far more control over the host and mounted resources.

</details>

<details>
<summary>4. What does a reverse proxy do?</summary>

It sits in front of app servers, handling TLS, compression, static files, buffering, rate limiting, and routing.

</details>

<details>
<summary>5. Blue-green vs canary?</summary>

Blue-green switches all traffic between two identical environments. Canary sends a small percentage to the new version first, then increases.

</details>

<details>
<summary>6. Why must migrations be backward-compatible?</summary>

Old and new app versions run simultaneously during rolling/blue-green deploys; the schema must support both.

</details>

<details>
<summary>7. What is graceful shutdown?</summary>

Stop accepting new requests, finish in-flight ones, close pools, then exit. Prevents dropped requests and broken transactions.

</details>

<details>
<summary>8. Why use OIDC for cloud deploys?</summary>

It issues short-lived credentials per pipeline run instead of storing long-lived cloud keys that can leak.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for Docker layers, Nginx, deploy strategies.
- **Day +1:** rebuild the Dockerfile.
- **Day +3:** add a health check.
- **Day +7:** explain blue-green.
- **Day +14:** review migrations in CI.
- **Day +30:** revisit during Project 4.

### 📚 Resources

- [Docker Docs](https://docs.docker.com/)
- [Docker Compose](https://docs.docker.com/compose/)
- [Nginx Docs](https://nginx.org/en/docs/)
- [Uvicorn](https://www.uvicorn.org/)
- [Gunicorn](https://docs.gunicorn.org/)
- [GitHub Actions](https://docs.github.com/en/actions)
- [The Twelve-Factor App](https://12factor.net/)
- [Let's Encrypt](https://letsencrypt.org/docs/)
- [Terraform](https://developer.hashicorp.com/terraform/docs)
- [Linux Journey](https://linuxjourney.com/)

---

## Part 14: Observability

> 🧸 **Explain it to a 10-year-old:** Observability is like having cameras, a heart-rate monitor, and a diary for your app. When something goes wrong at 3 a.m., you can see what happened instead of guessing.

> 🌍 **Real-world analogy:** A hospital.
> - **Logs** = the patient's diary ("at 10:03, fever 39°C").
> - **Metrics** = the monitors (heart rate, blood pressure).
> - **Traces** = the full journey through departments for one patient.
> - **Alerts** = the alarm when vitals cross a threshold.
> - **SLO** = the promise "99.9% of patients are seen within 4 hours."

### 14.1 The three pillars

```mermaid
flowchart LR
    L[📝 Logs<br/>what happened] --> O[🔭 Observability]
    M[📊 Metrics<br/>how much / how fast] --> O
    T[🧵 Traces<br/>where time went] --> O
```

| Pillar | Answers | Cost | Example |
|---|---|---|---|
| **Logs** | What happened to this request? | High volume | `task_created task_id=42` |
| **Metrics** | How is the system behaving over time? | Low, aggregated | `http_requests_total{status="500"}` |
| **Traces** | Where did the time go across services? | Medium | `POST /orders` → DB 120ms → payment 300ms |

> 💡 Logs are for **events**, metrics for **trends**, traces for **causality**. You need all three for production.

### 14.2 Structured logging

```python
import structlog

logger = structlog.get_logger()

logger.info(
    "task_created",
    task_id=str(task.id),
    owner_id=str(user.id),
    request_id=request_id_ctx.get(),
)
```

Output (JSON):

```json
{"event":"task_created","task_id":"...","owner_id":"...","request_id":"...","level":"info","timestamp":"2026-01-15T09:30:00Z"}
```

**Rules:**

- Log JSON in production; pretty logs locally.
- Use stable event names (`task_created`, not a sentence).
- Include `request_id`, `user_id` (hashed if needed), `route`, `latency_ms`.
- Never log passwords, tokens, full card numbers, or raw PII.
- Log at boundaries: incoming request, outbound call, job start/end, errors.

**Levels:**

| Level | Use |
|---|---|
| `DEBUG` | Development detail (off in prod) |
| `INFO` | Business events, lifecycle |
| `WARNING` | Recoverable problems, retries |
| `ERROR` | Failed operation needing attention |
| `CRITICAL` | Service-wide failure |

**Centralized logging:** ship JSON logs to Loki, ELK/OpenSearch, or a managed service. Include `service`, `environment`, `request_id`, and `trace_id` so you can pivot from a log line to a trace.

> ⚠️ Logging inside tight loops can double your CPU and storage cost. Sample high-volume debug logs.

### 14.3 Metrics

**RED method (services):**

- **Rate** — requests per second
- **Errors** — error rate
- **Duration** — latency distribution

**USE method (resources):**

- **Utilization** — % busy
- **Saturation** — queue depth
- **Errors** — hardware/software errors

```python
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app, endpoint="/metrics")
```

**Useful metrics:**

| Metric | Type | Why |
|---|---|---|
| `http_requests_total{method,route,status}` | Counter | Traffic + error rate |
| `http_request_duration_seconds` | Histogram | P50/P95/P99 |
| `db_pool_checked_out` | Gauge | Pool saturation |
| `cache_hits_total` / `cache_misses_total` | Counter | Cache effectiveness |
| `celery_tasks_total{state}` | Counter | Job health |
| `queue_depth` | Gauge | Backlog |

> ⚙️ **Production note:** Avoid unbounded label values (user IDs, raw URLs). Each unique combination creates a time series and can kill Prometheus.

### 14.4 Distributed tracing

```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

FastAPIInstrumentor.instrument_app(app)
SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
HTTPXClientInstrumentor().instrument()

tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("process_order"):
    await charge_payment()
    await reserve_inventory()
```

**A trace is a tree of spans.** Each span has a name, start/end, attributes, and a parent. Context propagation (`traceparent` header) links services.

**What to trace:**

- Incoming requests
- DB queries (slow ones)
- Outbound HTTP calls
- Queue publish/consume
- Expensive business operations

> 💡 Sample traces in high-traffic systems (e.g., 1–10%) and always keep errors.

### 14.5 Error tracking with Sentry

```python
import sentry_sdk

sentry_sdk.init(
    dsn=settings.sentry_dsn,
    environment=settings.environment,
    traces_sample_rate=0.1,
    send_default_pii=False,
)
```

**Sentry gives you:**

- Stack traces with local variables
- Release and commit association
- Breadcrumbs (what happened before the error)
- User impact and frequency
- Alerting

> 🔐 **Security spotlight:** Scrub PII and secrets before sending events. Configure `before_send` to redact headers, cookies, and request bodies.

### 14.6 Health checks

| Endpoint | Purpose | Checks |
|---|---|---|
| `/health/live` | Is the process alive? | Event loop responsive |
| `/health/ready` | Can it serve traffic? | DB, Redis, migrations, dependencies |
| `/health/startup` | Has startup finished? | Warm caches, pools |

```python
@router.get("/health/ready")
async def ready(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        await redis.ping()
    except Exception:
        raise HTTPException(503, "Dependencies unavailable")
    return {"status": "ready"}
```

> ⚠️ A liveness check that queries the DB will restart healthy pods during a DB outage, making things worse. Keep liveness cheap; put dependency checks in readiness.

### 14.7 SLI, SLO, SLA, and error budgets

| Term | Meaning | Example |
|---|---|---|
| **SLI** | Measured indicator | % of requests < 300ms |
| **SLO** | Internal target | 99.9% of requests succeed |
| **SLA** | Contractual promise | 99.5% uptime or credits |
| **Error budget** | Allowed failure | 0.1% of a month ≈ 43 minutes |

**SLO example:**

```text
Availability SLO: 99.9% of HTTP requests return non-5xx over 30 days.
Latency SLO: 95% of GET /tasks respond under 300ms.
Error budget: 0.1% × 30 days ≈ 43.2 minutes of full outage.
```

**Alerting philosophy:**

- **Page** on symptoms users feel (high error rate, latency SLO burn), not on every CPU spike.
- **Ticket** on trends (disk filling, cert expiring).
- Use **multi-window burn-rate alerts** to catch fast and slow burns.
- Every alert must have a runbook and an owner.

> 💡 If an alert does not require action, delete it. Noisy alerts train people to ignore real ones.

### 14.8 Dashboards

A good service dashboard answers, in order:

1. Is it up? (availability, error rate)
2. Is it fast? (P50/P95/P99 latency)
3. Is it saturated? (CPU, memory, DB pool, queue depth)
4. Is it healthy downstream? (DB, Redis, external APIs)
5. What changed? (deploy markers, config changes)

**Tools:** Grafana + Prometheus, Datadog, New Relic, Honeycomb, AWS CloudWatch. For logs: Loki, ELK/OpenSearch, or a managed log service. **APM** (Datadog, New Relic, Elastic APM, Sentry Performance) combines traces, metrics, and errors; OpenTelemetry keeps you vendor-neutral.

### 🛠️ Build: observability for Project 4

- [ ] JSON structured logs with request IDs
- [ ] `/metrics` with RED metrics
- [ ] Grafana dashboard (traffic, errors, latency, saturation)
- [ ] OpenTelemetry tracing to a local Jaeger/Tempo
- [ ] Sentry error tracking with PII scrubbing
- [ ] Liveness + readiness endpoints
- [ ] SLO document + two burn-rate alerts
- [ ] One runbook per alert

### ✍️ Exercises

1. Add a request ID to every log line and trace.
2. Create a histogram metric and compute P95 in PromQL.
3. Break a dependency and confirm readiness fails while liveness stays up.
4. Write an SLO and calculate its monthly error budget.
5. Add a Sentry `before_send` redaction rule.
6. Create a dashboard with a deploy annotation.
7. Write a runbook for "5xx rate > 5% for 5 minutes."
8. Explain why high CPU alone is a poor page.

### 🧠 Active Recall

<details>
<summary>1. Logs vs metrics vs traces?</summary>

Logs are discrete events; metrics are aggregated numeric time series; traces follow one request across services with timing per span.

</details>

<details>
<summary>2. What is the RED method?</summary>

Rate, Errors, Duration — the core service metrics.

</details>

<details>
<summary>3. Liveness vs readiness?</summary>

Liveness: should the process be restarted? Readiness: should it receive traffic? Dependency failures should affect readiness, not liveness.

</details>

<details>
<summary>4. What is an error budget?</summary>

The allowed amount of unreliability implied by an SLO (e.g., 0.1% of 30 days). It balances reliability work against feature velocity.

</details>

<details>
<summary>5. Why avoid high-cardinality metric labels?</summary>

Each unique label combination creates a time series, exploding memory and storage in Prometheus.

</details>

<details>
<summary>6. What does a trace span contain?</summary>

Name, start/end time, attributes, status, and parent span ID, forming a tree for one request.

</details>

<details>
<summary>7. Why page on symptoms rather than causes?</summary>

Users care about errors and latency. Paging on CPU causes noise; CPU may be high while users are fine.

</details>

<details>
<summary>8. Why scrub PII from logs and error trackers?</summary>

Logs and third-party trackers are broadly accessible and retained; leaking PII creates legal and security risk.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for pillars, RED/USE, SLI/SLO.
- **Day +1:** add structured logs.
- **Day +3:** create a metrics endpoint.
- **Day +7:** explain traces.
- **Day +14:** write an SLO.
- **Day +30:** review during load testing.

### 📚 Resources

- [Google SRE Book](https://sre.google/sre-book/table-of-contents/)
- [OpenTelemetry Docs](https://opentelemetry.io/docs/)
- [Prometheus Docs](https://prometheus.io/docs/)
- [Grafana Docs](https://grafana.com/docs/)
- [Sentry Docs](https://docs.sentry.io/)
- [structlog](https://www.structlog.org/)
- [prometheus-fastapi-instrumentator](https://github.com/trallnag/prometheus-fastapi-instrumentator)

---

## Part 15: Performance and Load Testing

> 🧸 **Explain it to a 10-year-old:** Performance is about how long you wait and how many people the system can serve at once. Load testing is inviting a crowd to your lemonade stand to see when the line gets too long and what breaks first.

> 🌍 **Real-world analogy:** A highway.
> - **Latency** = how long one car takes to reach the destination.
> - **Throughput** = how many cars pass per hour.
> - **P95** = the slow trip that 5% of drivers experience.
> - **Bottleneck** = the toll booth everyone queues at.
> - **Capacity planning** = how many lanes you need next summer.

### 15.1 Latency vs throughput

| Term | Meaning | Unit |
|---|---|---|
| **Latency** | Time for one request | ms |
| **Throughput** | Requests completed per unit time | RPS |
| **Concurrency** | Requests in flight simultaneously | count |
| **Little's Law** | `Concurrency = Throughput × Latency` | — |

Example: 200 RPS × 0.1s latency = 20 concurrent requests.

> 💡 If latency doubles and traffic stays the same, you need twice the concurrency (workers/connections) or you will queue.

### 15.2 Percentiles

| Metric | Meaning |
|---|---|
| **P50** | Median; half of requests are faster |
| **P95** | 95% are faster; captures typical tail |
| **P99** | 1% are slower; catches worst experiences |
| **P99.9** | Extreme tail; important at scale |

**Averages lie.** One 10-second request among 99 fast ones barely moves the average but ruins a user's day. Track P95/P99 and the **maximum**.

> ⚠️ Never compare percentiles across different time windows or sample sets. They are not additive.

### 15.3 Finding bottlenecks

```mermaid
flowchart LR
    C[Client] --> N[Nginx]
    N --> A[API workers]
    A --> D[(DB)]
    A --> R[(Redis)]
    A --> X[External API]
```

Check in order:

1. **Client/network** — DNS, TLS, payload size.
2. **Nginx** — connection limits, buffering, gzip.
3. **API** — worker count, event loop blocking, CPU, memory.
4. **DB** — slow queries, missing indexes, locks, pool exhaustion.
5. **Redis** — hot keys, latency, evictions.
6. **External APIs** — timeouts, retries, rate limits.

**Symptoms:**

| Symptom | Likely cause |
|---|---|
| Latency rises with traffic | Queueing, pool exhaustion, CPU saturation |
| P99 much worse than P50 | Locks, GC pauses, cold caches, noisy neighbors |
| Errors under load | Timeouts, connection limits, OOM |
| DB CPU high | Bad queries, missing indexes, too many connections |
| Memory grows over time | Leak, unbounded cache, large payloads |

### 15.4 Profiling

```bash
python -m cProfile -o profile.out -m uvicorn app.main:app
python -c "import pstats; pstats.Stats('profile.out').sort_stats('cumtime').print_stats(30)"

# Sampling profiler (low overhead, production-friendly)
py-spy top --pid 12345
py-spy record -o profile.svg --pid 12345

# Line-level profiling
scalene app/main.py
```

| Tool | Use |
|---|---|
| `cProfile` | Function-level CPU profiling |
| `py-spy` | Sampling profiler for running processes |
| `scalene` | CPU + memory + GPU line-level |
| `memray` | Memory allocation tracking |
| `EXPLAIN ANALYZE` | Database query profiling |
| `asyncio` debug mode | Slow callbacks, unawaited coroutines |

> ⚙️ **Production note:** Profile a **copy** or use sampling with care. Profilers add overhead and can expose sensitive data in traces.

### 15.5 API performance optimization

| Technique | Impact |
|---|---|
| Fix N+1 queries | Often 10–100× fewer queries |
| Add the right indexes | Turns scans into seeks |
| Paginate everything | Bounds memory and time |
| Select only needed columns | Less I/O and serialization |
| Cache hot reads | Avoids DB entirely |
| Compress responses | Less network time |
| Use async I/O | Better concurrency under load |
| Reduce payload size | Faster JSON encode/transfer |
| Connection pooling | Avoids handshake cost |
| Avoid blocking calls | Keeps the event loop free |

**Serialization matters:** Pydantic v2 is fast, but serializing 10,000 ORM objects is still work. Use `response_model` wisely and avoid returning huge nested graphs.

### 15.6 Connection pool tuning

```python
engine = create_async_engine(
    settings.database_url,
    pool_size=10,          # persistent connections
    max_overflow=20,       # burst connections
    pool_timeout=30,       # wait before error
    pool_recycle=1800,     # avoid stale connections
    pool_pre_ping=True,
)
```

**Sizing rule of thumb:**

```text
DB max_connections >= (app_instances × (pool_size + max_overflow)) + admin headroom
```

With 4 API pods × (10 + 20) = 120 connections, plus workers and migrations. Postgres defaults to 100 — you will exhaust it.

> ⚠️ More connections is not better. Postgres performance degrades with hundreds of active connections. Use PgBouncer (Part 16).

### 15.7 Load testing with Locust

```python
# locustfile.py
from locust import HttpUser, task, between

class ApiUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        response = self.client.post("/api/v1/auth/token", data={
            "username": "load@example.com",
            "password": "password123",
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    @task(5)
    def list_tasks(self):
        self.client.get("/api/v1/tasks?limit=20", headers=self.headers)

    @task(1)
    def create_task(self):
        self.client.post(
            "/api/v1/tasks",
            json={"title": "Load test task"},
            headers=self.headers,
        )
```

```bash
locust -f locustfile.py --host http://localhost:8000
# web UI at http://localhost:8089
locust -f locustfile.py --headless -u 200 -r 20 -t 5m --host http://localhost:8000
```

### 15.8 Load testing with k6

```javascript
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '2m', target: 50 },
    { duration: '5m', target: 200 },
    { duration: '2m', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<300'],
    http_req_failed: ['rate<0.01'],
  },
};

export default function () {
  const res = http.get('http://localhost:8000/api/v1/tasks?limit=20');
  check(res, { 'status is 200': (r) => r.status === 200 });
  sleep(1);
}
```

```bash
k6 run script.js
```

| Tool | Strength |
|---|---|
| **Locust** | Python, flexible scenarios, distributed |
| **k6** | JS, great thresholds, CI-friendly, efficient |
| **wrk/ab** | Simple raw HTTP benchmarking |
| **JMeter** | Enterprise, GUI, protocols |

### 15.9 Test types

| Type | Pattern | Question |
|---|---|---|
| **Load** | Ramp to expected peak, hold | Do we meet SLOs? |
| **Stress** | Ramp beyond capacity | Where do we break? |
| **Spike** | Sudden jump | Can we absorb bursts? |
| **Soak** | Moderate load for hours | Do we leak or degrade? |

**A good load test:**

1. Uses production-like data volume.
2. Mixes realistic read/write ratios.
3. Includes think time.
4. Warms caches first.
5. Measures P95/P99, error rate, and resource saturation.
6. Records the exact commit and config.

> ⚠️ Load testing against production without permission is a denial-of-service attack on yourself. Use staging or a dedicated environment.

### 15.10 Capacity planning

```text
Peak RPS = 500
P95 latency = 200ms
Required concurrency ≈ 500 × 0.2 = 100
Per pod safe concurrency = 25
Pods needed = 4, plus 30% headroom = 6
```

Add headroom for:

- Traffic growth
- Failover (lose a zone/pod)
- Deploy overlap (rolling)
- Burst events

### 🛠️ Build: performance report

- [ ] Seed 1M rows
- [ ] Baseline P50/P95/P99 at 50 RPS
- [ ] Profile the slowest endpoint
- [ ] Fix N+1 and add indexes
- [ ] Tune the connection pool
- [ ] Re-run at 200 RPS
- [ ] Run a stress test to failure
- [ ] Run a 1-hour soak test
- [ ] Write a report with before/after graphs
- [ ] Document the bottleneck and capacity estimate

### ✍️ Exercises

1. Compute concurrency for 300 RPS at 150ms latency.
2. Explain why P99 can be 10× P50.
3. Use `EXPLAIN ANALYZE` to find a slow query.
4. Profile an endpoint with `py-spy` and identify the hot function.
5. Add a cache and measure the hit ratio.
6. Exhaust the DB pool and observe the error.
7. Write a k6 threshold that fails CI on P95 > 300ms.
8. Design a soak test for a memory leak.
9. Estimate pods needed for 1,000 RPS with 30% headroom.
10. Explain why load testing with 100 rows is meaningless.

### 🧠 Active Recall

<details>
<summary>1. Latency vs throughput?</summary>

Latency is time per request; throughput is requests per unit time. They interact through concurrency (Little's Law).

</details>

<details>
<summary>2. Why track P95/P99 instead of averages?</summary>

Averages hide tail latency, which is what many users actually experience. Percentiles expose the slow tail.

</details>

<details>
<summary>3. What is the first place to look when latency rises with traffic?</summary>

Queueing and saturation: DB pool, worker count, CPU, locks, and downstream timeouts.

</details>

<details>
<summary>4. How do you size a DB connection pool?</summary>

By DB capacity and app instances: total connections must stay below Postgres limits with headroom. More is not better.

</details>

<details>
<summary>5. Load vs stress vs spike vs soak?</summary>

Load = expected peak; stress = beyond capacity; spike = sudden surge; soak = long duration for leaks/degradation.

</details>

<details>
<summary>6. What does Little's Law tell you?</summary>

`Concurrency = Throughput × Latency`. It connects the three and helps size workers/connections.

</details>

<details>
<summary>7. Why is profiling in production risky?</summary>

Overhead, potential slowdowns, and sensitive data exposure. Use sampling profilers and short windows.

</details>

<details>
<summary>8. What makes a load test realistic?</summary>

Production-like data volume, realistic traffic mix, think time, warm caches, and measurement of tail latency and saturation.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for latency/throughput, percentiles, pool sizing.
- **Day +1:** run a baseline load test.
- **Day +3:** profile one endpoint.
- **Day +7:** explain Little's Law.
- **Day +14:** review pool sizing before scaling.
- **Day +30:** rerun the report after optimizations.

### 📚 Resources

- [Locust Docs](https://locust.io/)
- [k6 Docs](https://k6.io/docs/)
- [Google SRE — Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)
- [py-spy](https://github.com/benfred/py-spy)
- [Scalene](https://github.com/plasma-umass/scalene)
- [Use The Index, Luke!](https://use-the-index-luke.com/)
- [Web Performance Fundamentals](https://web.dev/learn/performance)

---

## Part 16: Database Scaling and High Availability

> 🧸 **Explain it to a 10-year-old:** One librarian can only help so many kids. First you make the librarian faster (indexes). Then you add a helper who copies the catalog (read replica). Then you split the library into sections (partitioning). Only if the library becomes a giant city do you open separate buildings (sharding).

> 🌍 **Real-world analogy:** A chain of banks.
> - **Connection pooling** = one shared queue instead of everyone crowding the teller.
> - **Read replicas** = branch copies for people who only want to check balances.
> - **Failover** = a backup manager takes over when the main one is sick.
> - **Partitioning** = organizing vaults by year.
> - **Sharding** = separate bank buildings, each owning different customers.

> 🏗️ **Scaling order matters:** indexes → query optimization → caching → connection pooling → read replicas → partitioning → sharding. **Do not shard first.** Most applications never need it.

**Horizontal vs vertical scaling:**

| | Vertical (scale up) | Horizontal (scale out) |
|---|---|---|
| How | Bigger CPU/RAM/disk on one machine | More machines/instances |
| Complexity | Low | Higher (coordination, replication) |
| Limit | Hardware ceiling | Near-unlimited |
| Downtime | Often requires restart | Rolling changes |
| Best for | Databases early on, quick wins | Stateless APIs, read scaling |

### 16.1 Connection pooling

Opening a Postgres connection is expensive (TCP + TLS + auth + backend process). Pools reuse connections.

| Layer | What it does |
|---|---|
| **App pool** (SQLAlchemy) | Reuses connections per process |
| **External pooler** (PgBouncer) | Multiplexes many app connections onto few DB connections |
| **DB `max_connections`** | Hard limit per Postgres instance |

```python
engine = create_async_engine(
    settings.database_url,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True,
)
```

**PgBouncer modes:**

| Mode | Behavior | Caveat |
|---|---|---|
| **Session** | One server connection per client session | Least multiplexing |
| **Transaction** | Connection returned after each transaction | No session-level features (prepared statements, `SET`) |
| **Statement** | Returned after each statement | Very restrictive; rarely used |

```ini
; pgbouncer.ini
[databases]
app = host=postgres port=5432 dbname=app

[pgbouncer]
listen_port = 6432
pool_mode = transaction
max_client_conn = 1000
default_pool_size = 25
reserve_pool_size = 5
server_idle_timeout = 60
```

> ⚠️ With `pool_mode=transaction`, async drivers using named prepared statements can break. Configure `statement_cache_size=0` for asyncpg or use PgBouncer-compatible settings.

**Sizing:**

```text
Total DB connections = app_instances × pool_size (+ overflow) + workers + admin
Keep total well below Postgres max_connections.
```

### 16.2 Read replicas

```mermaid
flowchart LR
    W[✍️ Writes] --> P[(Primary)]
    P -->|streaming replication| R1[(Replica 1)]
    P -->|streaming replication| R2[(Replica 2)]
    RD[📖 Reads] --> R1
    RD --> R2
```

**Streaming replication:** the primary ships WAL records; replicas replay them.

| | Synchronous | Asynchronous |
|---|---|---|
| Commit waits for replica | ✅ | ❌ |
| Data loss on primary failure | None (up to sync replica) | Possible |
| Latency | Higher | Lower |
| Throughput | Lower | Higher |

**Replication lag:** replicas are behind by some amount. Consequences:

- **Read-your-writes violation:** user writes, then reads a replica and does not see their data.
- Stale dashboards and lists.

**Fixes:**

- Route reads for a user to the primary for N seconds after a write.
- Use sticky sessions or a "read from primary" flag.
- Use synchronous replication for critical reads.
- Monitor `pg_last_wal_receive_lsn()` / `pg_last_wal_replay_lsn()`.

```python
# Simple read/write split (conceptual)
async def get_task(task_id: UUID, *, consistent: bool = False):
    session = primary_session if consistent else replica_session
    ...
```

> 💡 Start with a single primary. Add replicas when read load or availability requirements justify the complexity.

### 16.3 High availability and failover

| Component | Role |
|---|---|
| **Primary** | Accepts writes |
| **Standby** | Replicates; promoted on failure |
| **Leader election** | Decides who is primary (Patroni/etcd/Consul) |
| **Load balancer / VIP** | Points apps at the current primary |
| **Health checks** | Detect failure |

**Tools:**

- **Patroni** + etcd/Consul + HAProxy — self-managed HA.
- **Managed services** (RDS Multi-AZ, Cloud SQL HA, Azure Flexible Server) — provider handles failover.
- **Pgpool-II** — pooling + failover (older).
- **Database clustering** — multiple nodes acting as one logical system. HA clusters (Patroni) protect availability; distributed clusters (Citus) shard data across nodes. They solve different problems.

**Failover checklist:**

- [ ] Automated detection and promotion tested
- [ ] Apps reconnect automatically (pool pre-ping, retry)
- [ ] DNS/VIP updated
- [ ] Split-brain prevention (fencing/quorum)
- [ ] Post-failover validation queries
- [ ] Runbook for manual failover

> ⚠️ Failover is not backup. A replicated `DELETE` is replicated too. You still need PITR (Part 17).

### 16.4 Partitioning

Partitioning splits one logical table into smaller physical tables.

| Type | How | Example |
|---|---|---|
| **Range** | By value range | Orders by month |
| **List** | By discrete values | By region |
| **Hash** | By hash of key | Even distribution |

```sql
CREATE TABLE events (
    id BIGSERIAL,
    tenant_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    payload JSONB
) PARTITION BY RANGE (created_at);

CREATE TABLE events_2026_01 PARTITION OF events
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');

CREATE TABLE events_2026_02 PARTITION OF events
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
```

**Benefits:**

- Query pruning (only relevant partitions scanned)
- Cheap archival/drop of old partitions
- Smaller indexes per partition
- Parallel maintenance

**Costs:**

- More complex DDL and migrations
- Unique constraints must include the partition key
- Cross-partition queries can be slower
- Too many partitions hurt planning

> ⚙️ **Production note:** Automate partition creation (pg_partman or a scheduled job). A missing future partition causes inserts to fail.

### 16.5 Sharding

Sharding splits data across **independent databases** by a shard key.

```mermaid
flowchart LR
    A[App / Router] --> S1[(Shard 1<br/>tenant A–F)]
    A --> S2[(Shard 2<br/>tenant G–M)]
    A --> S3[(Shard 3<br/>tenant N–Z)]
```

**Shard key selection:**

| Key | Pros | Cons |
|---|---|---|
| `tenant_id` | Natural isolation, co-located data | Hot tenants |
| `user_id` | Even distribution | Cross-user queries scatter |
| `order_id` | Even distribution | Order history by user scatters |
| Time | Good for retention | Hot recent shard |

**Good shard keys:** high cardinality, stable, present in most queries, evenly distributed.

**Consistent hashing:** minimizes data movement when adding/removing shards.

```mermaid
flowchart LR
    K1[key A] --> R1[Ring position 10]
    K2[key B] --> R2[Ring position 120]
    K3[key C] --> R3[Ring position 250]
    R1 --> N1[Node 1]
    R2 --> N2[Node 2]
    R3 --> N3[Node 3]
```

**Hard problems:**

- Cross-shard joins and transactions
- Resharding without downtime
- Hot shards / celebrity tenants
- Global unique IDs (use UUIDs or a ID service)
- Operational overhead (backups, migrations × N)
- Reporting across shards

**When to shard:** when a single primary cannot handle writes/volume even after indexing, caching, pooling, partitioning, and vertical scaling — and you have the engineering team to operate it.

> ⚠️ Most "we need sharding" problems are actually missing indexes, N+1 queries, or unbounded growth. Measure first.

### 16.6 Distributed caching and locks

- **Distributed cache:** Redis cluster or a managed cache shared by all instances.
- **Cache consistency:** versioned keys, short TTLs, invalidation events.
- **Distributed locks:** Redis `SET NX PX`, ZooKeeper, etcd, or Postgres advisory locks.
- **Lock safety:** always set a TTL, use fencing tokens for critical writes, and handle lock loss.

> 💡 Prefer idempotency and database constraints over distributed locks. Locks are hard to get right under partitions and pauses.

### 16.7 CQRS and read models (overview)

When reads and writes have very different shapes:

- Write model: normalized, transactional.
- Read model: denormalized projections optimized for queries.
- Sync via events/outbox.
- Accept eventual consistency and monitor lag.

Use for dashboards, feeds, search, and reporting — not for simple CRUD.

### 16.8 Scaling decision framework

| Symptom | First move | Next |
|---|---|---|
| Slow queries | Indexes + `EXPLAIN` | Query rewrite, caching |
| High read load | Cache | Read replicas |
| Connection exhaustion | Pool tuning | PgBouncer |
| Huge tables | Archiving | Partitioning |
| Write throughput ceiling | Vertical scale | Sharding (last resort) |
| Availability risk | Backups + standby | Automated failover |
| Global latency | CDN + regional replicas | Multi-region (very advanced) |

### 🛠️ Build: scaling lab

- [ ] Add PgBouncer to Compose
- [ ] Measure connections with/without pooling
- [ ] Create a streaming replica (or managed read replica)
- [ ] Demonstrate replication lag
- [ ] Implement read-your-writes routing
- [ ] Partition an events table by month
- [ ] Show partition pruning with `EXPLAIN`
- [ ] Design a shard key for a multi-tenant SaaS
- [ ] Write a resharding plan with dual-write + backfill
- [ ] Document why you would (or would not) shard

### ✍️ Exercises

1. Calculate total DB connections for 6 pods × pool 10 + overflow 20.
2. Explain transaction vs session pooling.
3. Simulate replication lag and show a stale read.
4. Fix the stale read with primary routing.
5. Create monthly partitions and query only one month.
6. Prove a missing partition breaks inserts.
7. Choose a shard key for a chat app and justify it.
8. List three cross-shard queries that become hard.
9. Explain consistent hashing vs modulo hashing.
10. Write the order of operations before sharding.

### 🧠 Active Recall

<details>
<summary>1. Why use a connection pooler?</summary>

Postgres connections are expensive and limited. A pooler multiplexes many clients onto fewer server connections, protecting the database.

</details>

<details>
<summary>2. What is replication lag and why does it matter?</summary>

The delay before a replica applies primary changes. It causes stale reads and read-your-writes violations.

</details>

<details>
<summary>3. Synchronous vs asynchronous replication?</summary>

Synchronous waits for a replica to confirm before commit (no data loss, higher latency). Asynchronous commits immediately (lower latency, possible loss on failover).

</details>

<details>
<summary>4. Partitioning vs sharding?</summary>

Partitioning splits a table within one database. Sharding splits data across independent databases/nodes.

</details>

<details>
<summary>5. What makes a good shard key?</summary>

High cardinality, even distribution, stable, and present in most queries so operations stay on one shard.

</details>

<details>
<summary>6. What is consistent hashing for?</summary>

Distributing keys across nodes so adding/removing a node moves only a fraction of keys, not almost all of them.

</details>

<details>
<summary>7. Why is sharding a last resort?</summary>

It multiplies operational complexity: cross-shard queries, distributed transactions, resharding, backups, and migrations.

</details>

<details>
<summary>8. How do you avoid read-your-writes issues?</summary>

Route reads to the primary briefly after a write, use sticky sessions, or use synchronous replication for critical paths.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for pooling, replicas, partitioning, sharding.
- **Day +1:** add PgBouncer.
- **Day +3:** demonstrate replication lag.
- **Day +7:** explain shard keys.
- **Day +14:** review partitioning.
- **Day +30:** revisit during DR.

### 📚 Resources

- [PostgreSQL High Availability](https://www.postgresql.org/docs/current/high-availability.html)
- [PostgreSQL Partitioning](https://www.postgresql.org/docs/current/ddl-partitioning.html)
- [PgBouncer Docs](https://docs.pgbouncer.org/)
- [Patroni](https://patroni.readthedocs.io/)
- [System Design Primer — Scaling](https://github.com/donnemartin/system-design-primer)
- [AWS — Read Replicas](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html)
- [Citus — Sharding](https://docs.citusdata.com/)

---

## Part 17: Disaster Recovery and Business Continuity

> 🧸 **Explain it to a 10-year-old:** Disaster recovery is a fire drill for your app. You hope the building never burns, but you still practice getting everyone out, keep copies of important papers, and know who calls the fire department.

> 🌍 **Real-world analogy:** A bank vault.
> - **Backup** = a copy of the ledgers in another building.
> - **PITR** = rewinding the security tape to 10:42 a.m.
> - **RPO** = how much footage you can afford to lose.
> - **RTO** = how long the bank can stay closed.
> - **Game day** = practicing a robbery response before it happens.

### 17.1 Backup types

| Type | What | Restore speed | Storage |
|---|---|---|---|
| **Full** | Entire database | Fastest | Largest |
| **Incremental** | Changes since last backup | Medium | Medium |
| **Differential** | Changes since last full | Medium | Medium |
| **WAL archiving** | Continuous transaction log | Point-in-time | Continuous |
| **Snapshot** | Storage-level copy | Fast | Varies |

**PostgreSQL tools:**

```bash
# Logical backup (single DB, portable)
pg_dump -Fc -h localhost -U app appdb > appdb.dump

# Restore
pg_restore -h localhost -U app -d appdb_restore appdb.dump

# Physical base backup
pg_basebackup -h localhost -U replicator -D /backups/base -Ft -z -P

# Plain SQL
pg_dump -h localhost -U app appdb | gzip > appdb.sql.gz
```

> 💡 `pg_dump` is logical and portable but slow for very large databases. `pg_basebackup` + WAL is the basis for physical PITR.

### 17.2 Write-Ahead Logging and PITR

**WAL** records every change before it is applied to data files. Archiving WAL enables **Point-In-Time Recovery**: restore a base backup, then replay WAL up to a chosen moment.

```conf
# postgresql.conf
wal_level = replica
archive_mode = on
archive_command = 'cp %p /archive/%f'
```

```conf
# recovery target (PostgreSQL 12+)
restore_command = 'cp /archive/%f %p'
recovery_target_time = '2026-01-15 10:42:00+00'
recovery_target_action = 'promote'
```

**PITR drill:**

1. Take a base backup.
2. Let traffic run; archive WAL.
3. Simulate data loss (e.g., accidental `DELETE`).
4. Restore base backup to a new instance.
5. Replay WAL to just before the delete.
6. Validate row counts and business invariants.
7. Record actual RTO.

> ⚠️ **Test restores regularly.** An untested backup is a hope, not a recovery plan.

### 17.3 RPO and RTO

| Term | Question | Example |
|---|---|---|
| **RPO** (Recovery Point Objective) | How much data can we lose? | 5 minutes |
| **RTO** (Recovery Time Objective) | How long can we be down? | 30 minutes |

```mermaid
flowchart LR
    A[Last backup] -->|data loss = RPO| B[Disaster]
    B -->|downtime = RTO| C[Service restored]
```

**Design implications:**

| RPO/RTO | Strategy |
|---|---|
| Hours | Daily backups |
| Minutes | WAL archiving + PITR |
| Seconds | Synchronous replication + automated failover |
| Near-zero | Multi-region active-active (very expensive) |

> 💡 Business decides RPO/RTO; engineering designs to meet it. Write it down and test against it.

### 17.4 Disaster recovery tiers

| Tier | Setup | Cost | RTO |
|---|---|---|---|
| **Backup & restore** | Backups in another region | Low | Hours |
| **Pilot light** | Minimal core running, scale on disaster | Medium | Tens of minutes |
| **Warm standby** | Scaled-down replica always running | Medium-high | Minutes |
| **Multi-site active-active** | Traffic served from multiple regions | High | Near-zero |

### 17.5 Failover and replication recovery

- Promote a standby when the primary fails.
- Reconfigure the old primary as a replica after recovery (rejoin, resync).
- Validate data consistency and replication lag.
- Avoid split-brain with fencing/quorum.
- Update DNS/VIP and application connection strings.

**Post-failover checks:**

- [ ] Writes succeed on the new primary
- [ ] Replicas stream from the new primary
- [ ] App pools reconnected
- [ ] Background workers resumed
- [ ] No duplicate processing
- [ ] Monitoring green
- [ ] Incident timeline recorded

### 17.6 Backup security and retention

- **Encrypt backups** at rest and in transit.
- Store copies in a **separate account/region** (blast-radius isolation).
- Use **immutable/object-lock** storage to resist ransomware.
- Restrict access with least privilege and audit reads.
- Define retention: daily (30 days), weekly (12 weeks), monthly (12 months), legal holds.
- Test deletion and expiry policies.
- Never store backups on the same disk/host as the database.

> 🔐 **Security spotlight:** A backup contains all your data. Treat it with the same or stricter controls as production. Encrypt, isolate, and audit.

### 17.7 Incident response

```mermaid
flowchart LR
    D[Detect] --> T[Triage]
    T --> M[Mitigate]
    M --> R[Recover]
    R --> P[Postmortem]
    P --> I[Improve]
```

**Roles:**

- **Incident commander** — coordinates, decides.
- **Comms lead** — updates stakeholders.
- **Ops lead** — technical mitigation.
- **Scribe** — timeline and decisions.

**Runbook template:**

```text
Alert: API 5xx rate > 5% for 5 minutes
Impact: Users cannot create tasks
1. Check dashboards: error rate, latency, DB, Redis
2. Check recent deploys; roll back if correlated
3. Check DB connectivity and pool saturation
4. Check external dependencies
5. If data corruption: freeze writes, assess PITR target
6. Communicate status every 15 minutes
7. After recovery: postmortem within 48 hours
```

**Blameless postmortem:**

- Timeline
- Impact (users, duration, revenue)
- Root cause(s)
- What went well
- What went poorly
- Action items with owners and dates

### 17.8 Business continuity planning

- Identify critical services and dependencies.
- Document manual workarounds.
- Cross-train responders.
- Keep out-of-band communication (status page, phone tree).
- Review vendor/cloud dependencies.
- Run **game days**: inject failures and practice recovery.

**Game day ideas:**

1. Kill the primary DB and practice failover.
2. Revoke a secret and rotate it.
3. Simulate a bad deploy and roll back.
4. Block an external API and test the circuit breaker.
5. Restore a backup into a clean environment.
6. Fill the disk and observe alerts.

### 🛠️ Build: DR drill for Project 4

- [ ] Automated nightly `pg_dump` to object storage
- [ ] WAL archiving enabled (or managed PITR)
- [ ] Documented RPO/RTO
- [ ] Restore into a clean environment
- [ ] PITR to 5 minutes before a simulated delete
- [ ] Failover rehearsal (managed or Patroni)
- [ ] Incident runbook + status page template
- [ ] Game day report with actual RTO
- [ ] Backup encryption + retention policy
- [ ] Access audit for backup storage

### ✍️ Exercises

1. Take a `pg_dump`, drop a table, restore, and verify row counts.
2. Restore a base backup and replay WAL to a timestamp.
3. Calculate RPO impact for daily vs WAL-archived backups.
4. Design a 15-minute RTO architecture and its cost.
5. Write an incident runbook for "database unavailable."
6. Simulate a bad migration and recover.
7. Explain why replication is not a backup.
8. Test backup restore time and compare to RTO.
9. List five game-day scenarios for your project.
10. Write a blameless postmortem for a simulated outage.

### 🧠 Active Recall

<details>
<summary>1. RPO vs RTO?</summary>

RPO = maximum acceptable data loss (time). RTO = maximum acceptable downtime (time to restore service).

</details>

<details>
<summary>2. Why is replication not a backup?</summary>

Destructive changes (DELETE, DROP, ransomware) replicate too. Backups/PITR let you go back in time.

</details>

<details>
<summary>3. What does PITR require?</summary>

A base backup plus continuous WAL archives, replayed to a target timestamp.

</details>

<details>
<summary>4. What is the difference between `pg_dump` and `pg_basebackup`?</summary>

`pg_dump` is a logical export of database objects/data. `pg_basebackup` is a physical copy of the data directory, used with WAL for PITR.

</details>

<details>
<summary>5. Why test restores?</summary>

Backups can be corrupt, incomplete, or missing dependencies. Only a restore proves recoverability and measures real RTO.

</details>

<details>
<summary>6. What is a warm standby?</summary>

A scaled-down but running replica/environment that can be promoted or scaled up quickly after a disaster.

</details>

<details>
<summary>7. What is a game day?</summary>

A planned exercise that injects failures to test detection, response, and recovery under realistic conditions.

</details>

<details>
<summary>8. Why encrypt and isolate backups?</summary>

Backups contain the full dataset and are a prime target. Encryption protects confidentiality; isolation limits blast radius.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for RPO/RTO, PITR, backup types.
- **Day +1:** restore a dump.
- **Day +3:** explain PITR.
- **Day +7:** write a runbook.
- **Day +14:** run a failover drill.
- **Day +30:** review the DR plan.

### 📚 Resources

- [PostgreSQL Backup & Restore](https://www.postgresql.org/docs/current/backup.html)
- [PostgreSQL PITR](https://www.postgresql.org/docs/current/continuous-archiving.html)
- [pg_dump](https://www.postgresql.org/docs/current/app-pgdump.html)
- [pg_basebackup](https://www.postgresql.org/docs/current/app-pgbasebackup.html)
- [Google SRE — Postmortem Culture](https://sre.google/sre-book/postmortem-culture/)
- [AWS Backup](https://docs.aws.amazon.com/aws-backup/)
- [PagerDuty Incident Response](https://response.pagerduty.com/)

---

## Part 18: Advanced Architecture

> 🧸 **Explain it to a 10-year-old:** Architecture is how you organize a big Lego build. If every brick is glued to every other brick, changing one thing breaks everything. Good architecture puts related bricks in modules with clear connections, so you can replace a wall without demolishing the house.

> 🌍 **Real-world analogy:** A city.
> - **Clean architecture** = zoning laws and roads that keep factories away from homes.
> - **Repository pattern** = a warehouse interface; the shop does not care how boxes are stored.
> - **Service layer** = city departments that enforce rules.
> - **Modular monolith** = one city with distinct districts.
> - **Microservices** = separate towns connected by highways.
> - **API gateway** = the main highway entrance.
> - **Event-driven** = a postal system where districts announce changes.

### 18.1 Why architecture matters

Without boundaries:

- A change to the database ripples into HTTP handlers.
- Business rules are duplicated in routes, jobs, and scripts.
- Tests need a real database for trivial logic.
- Every feature makes the next feature harder.

Architecture is about **managing change**, not drawing boxes.

### 18.2 Clean Architecture

```mermaid
flowchart TD
    UI[🌐 API / Controllers / CLI] --> UC[⚙️ Use Cases / Services]
    UC --> DOM[🧠 Domain Entities & Rules]
    UC --> PORTS[🔌 Ports: Repository Interfaces]
    INFRA[🗄️ Infrastructure: SQLAlchemy, Redis, HTTP] -.implements.-> PORTS
    INFRA -.depends on.-> DOM
```

**The dependency rule:** source code dependencies point **inward**. The domain knows nothing about FastAPI, SQLAlchemy, Redis, or HTTP.

| Layer | Contains | Knows about |
|---|---|---|
| **Domain** | Entities, value objects, business rules | Nothing external |
| **Use cases** | Application workflows, orchestration | Domain + ports |
| **Adapters / API** | FastAPI routes, schemas, presenters | Use cases |
| **Infrastructure** | DB, cache, queues, external APIs | Ports + domain |

**Benefits:** testable business logic, replaceable infrastructure, clear ownership.

**Cost:** more files and indirection. Do not apply it dogmatically to a 3-endpoint prototype.

### 18.3 Layered architecture (the practical default)

```text
app/
├── api/            # HTTP: routes, schemas, dependencies
├── services/       # business workflows
├── repositories/   # persistence interfaces + implementations
├── models/         # SQLAlchemy models
├── domain/         # pure business rules (optional)
└── core/           # config, security, logging
```

**Rules:**

- Routes do HTTP only.
- Services own transactions and business rules.
- Repositories own queries.
- Models are persistence details.
- Cross-cutting concerns live in `core/`.

### 18.4 Repository pattern

```python
from abc import ABC, abstractmethod

class TaskRepository(ABC):
    @abstractmethod
    async def get(self, task_id: UUID) -> Task | None: ...

    @abstractmethod
    async def list_for_owner(self, owner_id: UUID, limit: int, offset: int) -> list[Task]: ...

    @abstractmethod
    async def add(self, task: Task) -> Task: ...

    @abstractmethod
    async def delete(self, task: Task) -> None: ...
```

```python
class SqlTaskRepository(TaskRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, task_id: UUID) -> Task | None:
        return await self.session.get(Task, task_id)

    async def add(self, task: Task) -> Task:
        self.session.add(task)
        await self.session.flush()
        return task
```

**Benefits:** swap implementations, fake in tests, centralize query logic.
**Risk:** a generic `BaseRepository` with 20 methods becomes a leaky abstraction. Prefer **specific repositories** with intention-revealing methods.

> 💡 Do not wrap every ORM call in a repository "just because." Wrap the queries that represent business operations.

### 18.5 Service layer

```python
class TaskService:
    def __init__(self, repo: TaskRepository, uow: UnitOfWork):
        self.repo = repo
        self.uow = uow

    async def create_task(self, owner: User, data: TaskCreate) -> Task:
        task = Task(
            owner_id=owner.id,
            title=data.title,
            priority=data.priority.value,
            due_at=data.due_at,
        )
        async with self.uow:
            await self.repo.add(task)
        await publish_event("TaskCreated", {"task_id": str(task.id)})
        return task
```

**Service responsibilities:**

- Enforce business invariants
- Coordinate repositories
- Define transaction boundaries
- Publish domain events
- Raise domain errors

**Not:** HTTP status codes, request parsing, SQL strings.

### 18.6 Dependency injection and inversion of control

- **Dependency injection:** pass dependencies in rather than constructing them inside.
- **Inversion of control:** the framework/container decides what to instantiate.

FastAPI's `Depends` is a lightweight DI container. For larger apps, a composition root wires implementations:

```python
def get_task_service(db: AsyncSession = Depends(get_db)) -> TaskService:
    return TaskService(
        repo=SqlTaskRepository(db),
        uow=SqlAlchemyUnitOfWork(db),
    )
```

**Why:** tests can inject fakes; infrastructure can change without touching use cases.

### 18.7 Domain-Driven Design (basics)

| Concept | Meaning | Example |
|---|---|---|
| **Entity** | Identity matters across changes | `Order` with an ID |
| **Value object** | Immutable, defined by values | `Money(amount, currency)` |
| **Aggregate** | Consistency boundary | `Order` + `OrderLine`s |
| **Aggregate root** | Only entry point to the aggregate | `Order` |
| **Domain event** | Something meaningful happened | `OrderPlaced` |
| **Bounded context** | A model valid within a boundary | Billing vs Shipping |
| **Ubiquitous language** | Shared vocabulary with domain experts | "Invoice", "Shipment" |

```python
@dataclass(frozen=True)
class Money:
    amount_cents: int
    currency: str

    def __post_init__(self):
        if self.amount_cents < 0:
            raise ValueError("Money cannot be negative")
```

> 💡 You do not need full DDD. Borrow the vocabulary and the aggregate boundary; skip the ceremony if it does not pay for itself.

### 18.8 Modular monolith

One deployable unit, strong internal boundaries.

```text
app/
├── modules/
│   ├── identity/
│   │   ├── api.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   └── models.py
│   ├── catalog/
│   ├── orders/
│   └── payments/
└── shared/
    ├── db.py
    └── events.py
```

**Rules:**

- A module exposes a small public API (`service.py`).
- Other modules must not import another module's models or repositories.
- Cross-module communication uses services or events.
- Enforce boundaries with import-linter in CI.

**Why start here:** you get most benefits of microservices (clear boundaries, independent reasoning) without distributed systems complexity.

> 🏗️ **Strong recommendation:** Build Project 2 and Project 4 as a **modular monolith**. Only split services when you have a concrete reason (independent scaling, team ownership, different release cadence).

### 18.9 Microservices

**When they help:**

- Independent scaling of very different workloads
- Independent deployment by separate teams
- Technology heterogeneity (rarely the main reason)
- Fault isolation for critical paths

**What they cost:**

- Network latency and partial failures
- Distributed transactions and eventual consistency
- Service discovery, gateways, tracing
- Multiple deployments, databases, and on-call rotations
- Harder local development and testing

**Service boundary heuristics:**

- Align with business capabilities (Orders, Payments, Inventory).
- Own your data; no shared database tables.
- Communicate via APIs/events, not direct DB access.
- Keep services small enough to own, large enough to be useful.

```mermaid
flowchart LR
    G[🚪 API Gateway] --> O[Orders]
    G --> C[Catalog]
    G --> I[Identity]
    O -->|events| Q[(Broker)]
    Q --> P[Payments]
    Q --> N[Notifications]
    O --> ODB[(Orders DB)]
    P --> PDB[(Payments DB)]
```

> ⚠️ A distributed monolith is the worst of both worlds: microservice operational complexity with monolith coupling. Boundaries first, deployment split second.

### 18.10 Design patterns you will actually use

| Pattern | Problem | Example |
|---|---|---|
| **Factory** | Complex object creation | Build payment providers by type |
| **Strategy** | Swap algorithms | Pricing rules, tax calculators |
| **Adapter** | Wrap a third-party API | `StripeAdapter`, `S3Storage` |
| **Observer** | React to events | Domain event subscribers |
| **Decorator** | Add behavior without modifying | Caching, retries, auth |
| **Unit of Work** | One transaction across repositories | Checkout service |
| **Circuit Breaker** | Stop calling failing dependencies | Payment gateway |
| **Outbox** | Reliable event publishing | Order events |
| **Saga** | Distributed workflow with compensation | Order → payment → stock |

> 💡 Patterns are vocabulary for trade-offs, not collectibles. Introduce one when it removes a real pain.

### 18.11 Distributed systems fundamentals

**CAP theorem:** under a network partition, choose **Consistency** or **Availability**.

| Choice | Behavior |
|---|---|
| **CP** | Reject requests rather than serve stale data (banking) |
| **AP** | Serve possibly stale data and reconcile later (feeds, catalogs) |

> ⚠️ CAP is about partitions, not general "pick two." PACELC adds latency trade-offs when there is no partition.

**ACID vs BASE:**

| ACID | BASE |
|---|---|
| Atomic, Consistent, Isolated, Durable | Basically Available, Soft state, Eventual consistency |
| Strong guarantees | Availability + convergence |
| Transactions, relational | Distributed, eventually consistent |

**Consistency models:**

- **Strong:** reads see the latest write.
- **Read-your-writes:** you see your own writes.
- **Monotonic reads:** you never go backward in time.
- **Eventual:** replicas converge eventually.

**Resilience patterns:**

| Pattern | Purpose |
|---|---|
| **Timeout** | Bound waiting |
| **Retry + backoff + jitter** | Handle transient failures |
| **Circuit breaker** | Stop hammering a failing dependency |
| **Bulkhead** | Isolate resource pools |
| **Graceful degradation** | Serve reduced functionality |
| **Backpressure** | Slow producers when consumers are saturated |
| **Idempotency** | Safe retries |
| **Rate limiting** | Protect capacity |

**Distributed locking:** use only when necessary; prefer idempotency and database constraints. If used, set TTLs and fencing tokens.

**Service discovery:** how services find each other (DNS, Consul, Kubernetes Services, service mesh).

**API gateway:** single entry point for routing, auth, rate limits, and observability.

**Load balancing:** round robin, least connections, consistent hashing, layer 4 vs layer 7.

### 18.12 Migrating from monolith to services

```text
1. Modularize the monolith (boundaries, no cross-module DB access).
2. Identify a low-risk, high-value seam (e.g., notifications).
3. Extract it behind an API/event contract.
4. Run both paths temporarily; compare behavior.
5. Move data ownership.
6. Delete the old path.
7. Repeat only when justified.
```

> ⚠️ Do not split by technical layer ("the database service", "the auth service") unless it is truly a business capability. Split by business boundary.

### 🛠️ Build: refactor Project 4 into layers

- [ ] Extract repositories for orders, products, users
- [ ] Create services with transaction boundaries
- [ ] Move HTTP concerns into routers/schemas
- [ ] Define module boundaries and enforce with import-linter
- [ ] Add a domain event (`OrderPlaced`) and a subscriber
- [ ] Add a unit of work
- [ ] Write architecture tests (no imports from `api` into `domain`)
- [ ] Document the architecture with a diagram and ADR

### ✍️ Exercises

1. Draw the dependency arrows for clean architecture and explain the rule.
2. Move one business rule out of a route into a service; write a unit test.
3. Replace a concrete repository with a fake in a test.
4. Identify two bounded contexts in the e-commerce app.
5. Design an aggregate boundary for `Order`.
6. List three costs of microservices and how you would mitigate each.
7. Choose a pattern for tax calculation and justify it.
8. Write an ADR for "modular monolith first."
9. Explain CAP with a real partition scenario.
10. Design a graceful degradation path when recommendations fail.

### 🧠 Active Recall

<details>
<summary>1. What is the dependency rule in clean architecture?</summary>

Dependencies point inward: domain has no knowledge of frameworks, DB, or transport. Outer layers depend on inner layers.

</details>

<details>
<summary>2. Why use a repository?</summary>

It centralizes persistence logic behind an interface, making business logic testable and storage replaceable.

</details>

<details>
<summary>3. What belongs in a service layer?</summary>

Business rules, orchestration, transaction boundaries, and domain events — not HTTP or SQL details.

</details>

<details>
<summary>4. Modular monolith vs microservices?</summary>

A modular monolith is one deployable with strong internal boundaries. Microservices split deployment and data ownership, adding network and operational complexity.

</details>

<details>
<summary>5. What is an aggregate?</summary>

A consistency boundary: a cluster of objects treated as one unit, accessed only through the aggregate root.

</details>

<details>
<summary>6. CAP theorem in practice?</summary>

During a network partition, a system must choose consistency or availability. Most business systems choose differently per feature.

</details>

<details>
<summary>7. What is a distributed monolith?</summary>

Services that are deployed separately but tightly coupled (shared DB, synchronous chains), getting microservice costs without benefits.

</details>

<details>
<summary>8. When should you introduce a design pattern?</summary>

When it removes a concrete, recurring pain — not preemptively to look sophisticated.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for layers, repository, service, CAP.
- **Day +1:** refactor one route into a service.
- **Day +3:** draw the architecture from memory.
- **Day +7:** explain microservice trade-offs.
- **Day +14:** review boundaries in Project 4.
- **Day +30:** revisit before Project 5.

### 📚 Resources

- [Clean Architecture — Robert C. Martin (O'Reilly)](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/)
- [Martin Fowler — Microservices](https://martinfowler.com/articles/microservices.html)
- [microservices.io Patterns](https://microservices.io/patterns/)
- [Cosmic Python (free book)](https://www.cosmicpython.com/)
- [Architecture Patterns with Python](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/)
- [System Design Primer](https://github.com/donnemartin/system-design-primer)
- [12 Factor App](https://12factor.net/)

---

## Part 19: System Design and Distributed Systems

> 🧸 **Explain it to a 10-year-old:** System design is planning a treehouse for the whole neighborhood before hammering the first nail. You ask how many kids will use it, what they will do, how strong the branches are, and what happens if one rope breaks.

> 🌍 **Real-world analogy:** Designing an airport.
> - **Requirements** = how many passengers, which destinations.
> - **Estimation** = gates, runways, security lanes.
> - **High-level design** = terminal layout.
> - **Deep dive** = baggage system, passport control.
> - **Bottlenecks** = the one security scanner everyone queues at.
> - **Trade-offs** = cost vs capacity vs resilience.

### 19.1 The system design framework

Use this order every time:

```mermaid
flowchart LR
    R[1. Requirements] --> E[2. Estimation]
    E --> A[3. API]
    A --> D[4. Data model]
    D --> H[5. High-level design]
    H --> X[6. Deep dives]
    X --> B[7. Bottlenecks & trade-offs]
```

1. **Clarify requirements**
   - Functional: what must it do?
   - Non-functional: scale, latency, availability, consistency, security.
   - Out of scope: say it explicitly.
2. **Estimate**
   - DAU/MAU, requests/sec, read/write ratio, storage/year, bandwidth.
3. **API contract**
   - Core endpoints, request/response shapes, pagination, errors.
4. **Data model**
   - Entities, relationships, access patterns, indexes, retention.
5. **High-level design**
   - Clients → CDN → LB/API gateway → services → DB/cache/queue/search.
6. **Deep dive**
   - The 1–2 hardest parts: hot keys, consistency, fan-out, payments, search.
7. **Bottlenecks and trade-offs**
   - What breaks first? What did you sacrifice? How do you monitor it?

> 💡 There is no perfect design. There is a design with explicit trade-offs that fits the requirements.

### 19.2 Numbers every backend engineer should know

| Operation | Approximate latency |
|---|---|
| L1 cache | ~0.5 ns |
| Main memory | ~100 ns |
| SSD random read | ~100 µs |
| Disk seek | ~10 ms |
| Same-datacenter round trip | ~0.5 ms |
| Cross-continent round trip | ~150 ms |
| Redis GET | ~0.1–1 ms |
| Postgres indexed read | ~1–5 ms |
| Postgres complex join | 10–500 ms |

**Back-of-envelope:**

```text
1M daily active users × 10 requests/day = 10M requests/day
10M / 86,400 s ≈ 116 RPS average
Peak at 5× ≈ 580 RPS
```

Storage: `rows × bytes/row × replication factor × retention`.

> ⚠️ These are orders of magnitude, not benchmarks. Use them to rule out impossible designs, then measure.

### 19.3 Building blocks

| Block | Purpose | Examples |
|---|---|---|
| **DNS** | Resolve names, route traffic | Route 53, Cloudflare |
| **CDN** | Cache static/dynamic content near users | Cloudflare, CloudFront |
| **Load balancer** | Distribute traffic, health checks | Nginx, ALB, HAProxy |
| **API gateway** | Auth, routing, quotas, observability | Kong, AWS API Gateway |
| **Service discovery** | Find service instances | Consul, Kubernetes DNS |
| **Cache** | Reduce latency and DB load | Redis, Memcached |
| **Queue/broker** | Async work, decoupling | RabbitMQ, Kafka, SQS |
| **Relational DB** | Transactional source of truth | PostgreSQL |
| **Search** | Full-text and facets | Elasticsearch, OpenSearch |
| **Object storage** | Files and blobs | S3, GCS |
| **Observability** | Know what is happening | Prometheus, Grafana, OTel |

### 19.4 Load balancing

| Algorithm | Best for |
|---|---|
| Round robin | Uniform requests |
| Least connections | Long-lived/variable requests |
| Least response time | Latency-sensitive |
| Consistent hashing | Cache locality, sticky sessions |
| Random | Simple, surprisingly effective |

- **Layer 4** balances TCP/UDP; fast, no HTTP awareness.
- **Layer 7** understands HTTP; can route by path/header, terminate TLS.

**Health checks are mandatory.** Remove unhealthy instances automatically.

### 19.5 Caching at scale

```mermaid
flowchart LR
    U[Users] --> CDN[🌍 CDN]
    CDN --> GW[🚪 API Gateway]
    GW --> APP[🐍 Services]
    APP --> L1[🧠 In-process cache]
    APP --> R[(⚡ Redis)]
    R --> DB[(🐘 Postgres)]
```

| Layer | Latency | Scope |
|---|---|---|
| Browser cache | ~0 ms | Per user |
| CDN | 10–50 ms | Global |
| In-process | ~µs | Per instance |
| Redis | ~1 ms | Shared |
| DB buffer cache | ~ms | Per DB |

**Watch for:** hot keys, stampedes, inconsistent invalidation, cache penetration (requests for nonexistent keys), and large values.

**Cache penetration fix:** cache negative results briefly, or use a Bloom filter.

### 19.6 Rate limiting at scale

| Algorithm | Behavior | Notes |
|---|---|---|
| **Fixed window** | Count per window | Burst at boundaries |
| **Sliding window log** | Exact timestamps | Memory heavy |
| **Sliding window counter** | Weighted windows | Good balance |
| **Token bucket** | Tokens refill over time | Allows bursts |
| **Leaky bucket** | Constant drain | Smooths traffic |

**Distributed implementation:** Redis + Lua for atomicity, or a gateway/CDN.

```lua
-- Token bucket sketch (conceptual)
local tokens = redis.call("HGET", key, "tokens")
local last = redis.call("HGET", key, "last")
-- refill based on elapsed time, decrement if available, else reject
```

> 💡 Rate limit by multiple dimensions: IP, user, API key, tenant, and endpoint. Return `429` + `Retry-After`.

### 19.7 Backpressure and graceful degradation

**Backpressure:** when consumers cannot keep up, slow down producers instead of buffering unboundedly.

- Bounded queues with rejection policies.
- `429`/`503` with `Retry-After`.
- Load shedding (drop low-priority traffic first).
- Adaptive concurrency limits.

**Graceful degradation:**

- Recommendations unavailable → show popular items.
- Search down → fall back to DB `LIKE`.
- Payment provider down → queue and retry, show pending.
- Cache down → hit DB with circuit breaker protection.

> ⚠️ An unbounded queue is a memory leak with extra steps. Bound it and define what happens when full.

### 19.8 Case study: URL shortener

**Requirements:** create short URL, redirect, analytics, high read ratio, low latency.

**API:**

```text
POST /api/v1/links        {long_url, expires_at?} → {short_code, short_url}
GET  /{code}              → 301/302 redirect
GET  /api/v1/links/{code}/stats
```

**Data model:**

```sql
CREATE TABLE links (
    code TEXT PRIMARY KEY,
    long_url TEXT NOT NULL,
    owner_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ,
    click_count BIGINT NOT NULL DEFAULT 0
);
CREATE INDEX links_owner_idx ON links (owner_id);
```

**Key decisions:**

- Code generation: base62 of a sequence, random with collision check, or hash.
- Reads dominate → cache `code → long_url` in Redis.
- Analytics → async events, not synchronous increments on every redirect.
- Expiry → TTL in cache + `expires_at` check.
- Abuse → rate limit creation, block malicious domains.

**Scale:** 100M links, 10K RPS reads. Redis handles hot codes; Postgres stores the source of truth; CDN can cache redirects briefly.

### 19.9 Case study: news feed

**Requirements:** follow users, publish posts, read a feed, fan-out.

| Approach | How | Trade-off |
|---|---|---|
| **Fan-out on write** | Push post IDs to followers' feeds | Fast reads, expensive writes for celebrities |
| **Fan-out on read** | Merge followees' posts at read time | Cheap writes, slower reads |
| **Hybrid** | Push for normal users, pull for celebrities | Complexity, best balance |

**Storage:** feed cache in Redis (list/zset), posts in Postgres, media in S3+CDN.

**Pagination:** cursor by `(created_at, post_id)`; never deep offset.

### 19.10 Case study: chat

**Requirements:** real-time messages, presence, history, multi-device.

**Design:**

- WebSockets for real-time; Redis Pub/Sub or Streams for fan-out across instances.
- Messages persisted in Postgres (or a write-optimized store).
- Presence in Redis with TTL heartbeats.
- Offline delivery via queue + sync on reconnect.
- Ordering per conversation via sequence numbers.
- Idempotent message IDs to handle retries.

```mermaid
flowchart LR
    C1[Client A] <-->|WebSocket| W1[WS node 1]
    C2[Client B] <-->|WebSocket| W2[WS node 2]
    W1 <--> R[(Redis Pub/Sub)]
    W2 <--> R
    W1 --> DB[(Postgres)]
    W2 --> DB
```

### 19.11 Case study: e-commerce checkout

**Requirements:** cart, pricing, inventory, payment, idempotency, exactly-once effects.

**Critical path:**

1. Validate cart and prices.
2. Reserve inventory (row lock or atomic decrement).
3. Create order in a transaction.
4. Charge payment (external, idempotency key).
5. Confirm order, publish `OrderPlaced`.
6. Release reservation on failure.

**Hard parts:**

- Double-charge prevention → idempotency keys.
- Overselling → atomic inventory updates + constraints.
- Partial failures → saga/compensation.
- Duplicate webhooks → dedupe by event ID.

### 19.12 Case study: distributed order processing

**Services:** Orders, Payments, Inventory, Notifications, Shipping.

**Flow:**

```mermaid
sequenceDiagram
    participant O as Orders
    participant P as Payments
    participant I as Inventory
    participant N as Notifications
    O->>O: create order (pending)
    O->>P: charge (idempotency key)
    P-->>O: charged
    O->>I: reserve
    I-->>O: reserved
    O->>N: OrderConfirmed event
    Note over O,I: Failure → compensate (refund/release)
```

**Patterns:** outbox for reliable events, saga for compensation, idempotent consumers, DLQ for poison messages, tracing across services.

### 19.13 System design interview prompts

Practice out loud, 35–45 minutes each:

1. Design a URL shortener.
2. Design a rate limiter.
3. Design a news feed.
4. Design a chat application.
5. Design an e-commerce checkout.
6. Design a notification service.
7. Design a file storage service.
8. Design a job scheduler.
9. Design a metrics/monitoring system.
10. Design a multi-tenant SaaS backend.

**Evaluation criteria:**

- Did you clarify requirements before designing?
- Did you estimate scale?
- Is the data model coherent with access patterns?
- Did you identify bottlenecks and trade-offs?
- Did you discuss failure modes and observability?
- Did you communicate clearly?

### 🛠️ Build: design docs

Write three one-page design docs:

- [ ] URL shortener (with capacity estimate)
- [ ] Chat (WebSocket + Redis fan-out)
- [ ] E-commerce checkout (idempotency + inventory)

Each must include: requirements, estimates, API, schema, diagram, bottlenecks, trade-offs, failure modes.

### ✍️ Exercises

1. Estimate RPS and storage for 5M DAU with 20 requests/day.
2. Design a rate limiter for 10K RPS across 20 instances.
3. Choose fan-out on write vs read for a celebrity-heavy feed.
4. Design cursor pagination for a chat history.
5. List five failure modes in checkout and mitigations.
6. Explain backpressure with a bounded queue.
7. Design graceful degradation when search is down.
8. Compare Redis Pub/Sub vs Kafka for chat fan-out.
9. Draw the high-level design for a notification service.
10. Present one design in 10 minutes and collect feedback.

### 🧠 Active Recall

<details>
<summary>1. What is the first step in system design?</summary>

Clarify functional and non-functional requirements and scope. Designing before understanding is the most common failure.

</details>

<details>
<summary>2. Why estimate before designing?</summary>

Scale determines architecture: a single Postgres may suffice at 100 RPS but not at 100K RPS. Estimates rule out impossible designs.

</details>

<details>
<summary>3. Fan-out on write vs read?</summary>

Write: precompute feeds for fast reads, expensive for many followers. Read: merge at request time, cheaper writes, slower reads. Hybrid for celebrities.

</details>

<details>
<summary>4. What is cache penetration?</summary>

Repeated requests for nonexistent keys bypass the cache and hit the DB. Fix with negative caching or a Bloom filter.

</details>

<details>
<summary>5. What is backpressure?</summary>

Mechanisms that slow producers or reject work when consumers are saturated, preventing unbounded queues and collapse.

</details>

<details>
<summary>6. Why is an unbounded queue dangerous?</summary>

It grows until memory is exhausted and latency explodes; failures become invisible until catastrophic.

</details>

<details>
<summary>7. How do you prevent double charging?</summary>

Idempotency keys on payment requests, unique constraints on the key, and idempotent webhook handling.

</details>

<details>
<summary>8. What does graceful degradation mean?</summary>

Serving reduced but useful functionality when a dependency fails, instead of failing the whole request.

</details>

<details>
<summary>9. Why is consistent hashing useful for caches?</summary>

It keeps most keys on the same node when nodes are added/removed, minimizing cache misses and rebalancing.

</details>

<details>
<summary>10. What should every design doc include?</summary>

Requirements, estimates, API, data model, diagram, deep dives, bottlenecks, trade-offs, failure modes, and monitoring.

</details>

### 🔁 Spaced Repetition

- **Today:** flashcards for framework, estimates, building blocks.
- **Day +1:** design a URL shortener from memory.
- **Day +3:** estimate a chat app.
- **Day +7:** explain backpressure.
- **Day +14:** present a design.
- **Day +30:** revisit before interviews.

### 📚 Resources

- [System Design Primer](https://github.com/donnemartin/system-design-primer)
- [System Design 101](https://github.com/ByteByteGoHq/system-design-101)
- [karanpratapsingh/system-design](https://github.com/karanpratapsingh/system-design)
- [awesome-system-design-resources](https://github.com/ashishps1/awesome-system-design-resources)
- [Martin Fowler — Patterns](https://martinfowler.com/articles/patterns-of-distributed-systems/)
- [AWS Architecture Center](https://aws.amazon.com/architecture/)
- [Google SRE Book](https://sre.google/sre-book/table-of-contents/)

---

## Part 20: Capstone Projects

> 🧸 **Explain it to a 10-year-old:** A portfolio is a shelf of things you actually built. Each project should show a different superpower: making it work, making it safe, making it fast, making it survive failure, and making it scale.

> 🌍 **Real-world analogy:** A chef's tasting menu. Each dish proves a skill: fundamentals, flavor, presentation, consistency under pressure, and feeding a crowd.

### Project 0 — Hello API 🟢

**Goal:** prove you can build, version, and deploy a working service.

| | |
|---|---|
| **Stack** | FastAPI, Uvicorn, GitHub, a PaaS |
| **Time** | 1 day |
| **Core** | `/`, `/health`, `/docs`, env vars |
| **Deliverables** | Public URL, README, `.gitignore`, `CHANGELOG.md` |
| **Stretch** | Custom domain, HTTPS, basic CI |

**Done when:** a stranger can open the URL and see a healthy response.

---

### Project 1 — Task Management API 🟢

**Goal:** master CRUD, relational modeling, auth, validation, and tests.

| | |
|---|---|
| **Stack** | FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic v2, pytest, JWT |
| **Time** | Weeks 2–6 |
| **Core** | Users, projects, tasks, comments, tags, history |
| **Features** | CRUD, pagination, filtering, sorting, search, soft delete, RBAC, ownership checks, request IDs, Swagger examples |
| **Database** | UUIDs, FKs, constraints, indexes, audit columns, migrations |
| **Security** | Argon2, JWT access/refresh, rate limiting, CORS, security headers |
| **Tests** | 20 unit + 15 integration, two-user authorization, coverage ≥ 80% |
| **Deploy** | Managed Postgres, HTTPS, CI pipeline |

**Schema hint:**

```text
users(id, email, password_hash, role, is_active, created_at)
projects(id, owner_id, name, archived_at, created_at, updated_at)
tasks(id, project_id, owner_id, title, description, status, priority, due_at, deleted_at, created_at, updated_at)
comments(id, task_id, author_id, body, created_at)
tags(id, name)
task_tags(task_id, tag_id)
task_history(id, task_id, changed_by, field, old_value, new_value, changed_at)
```

**Milestones:**

- [ ] M1: schema + migrations + seed
- [ ] M2: CRUD + validation + pagination
- [ ] M3: auth + RBAC + ownership
- [ ] M4: tests + CI
- [ ] M5: deploy + docs

**Stretch:** email verification, password reset, TOTP MFA, Jinja2 admin page, CSV export.

**Rubric:**

| Criterion | Weight |
|---|---|
| Correct schema and constraints | 20% |
| API design and validation | 20% |
| Security (auth, authz, secrets) | 20% |
| Tests and CI | 20% |
| Docs, deploy, and code clarity | 20% |

---

### Project 2 — E-commerce Backend 🟡

**Goal:** handle money, inventory, concurrency, and transactions correctly.

| | |
|---|---|
| **Stack** | FastAPI, PostgreSQL, SQLAlchemy, Alembic, Redis, Celery, Docker, Nginx |
| **Time** | Weeks 9–10 |
| **Core** | Users, products, categories, carts, orders, payments, inventory, reviews |
| **Features** | Catalog search/filter, cart, checkout, order state machine, admin RBAC, audit log, soft delete |
| **Hard parts** | Row locking, idempotent checkout, payment webhooks, inventory reservations, refunds |
| **Tests** | Concurrency tests, payment webhook replay, authorization matrix |
| **Deploy** | Docker + Nginx + CI/CD + HTTPS |

**Schema hint:**

```text
users(id, email, password_hash, role, created_at)
categories(id, parent_id, name, slug)
products(id, category_id, name, slug, description, price_cents, currency, is_active, created_at)
inventory(product_id PK, quantity, reserved, updated_at)
carts(id, user_id, status, created_at)
cart_items(cart_id, product_id, quantity, unit_price_cents, PRIMARY KEY(cart_id, product_id))
orders(id, user_id, status, subtotal_cents, tax_cents, total_cents, idempotency_key UNIQUE, created_at)
order_items(order_id, product_id, quantity, unit_price_cents, PRIMARY KEY(order_id, product_id))
payments(id, order_id, provider, provider_ref, amount_cents, status, created_at)
reviews(id, product_id, user_id, rating, body, created_at, UNIQUE(product_id, user_id))
```

**Checkout flow:**

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant DB as Postgres
    participant P as Payment
    C->>A: POST /checkout (Idempotency-Key)
    A->>DB: BEGIN; lock inventory; create order
    A->>P: charge (idempotency key)
    P-->>A: success
    A->>DB: confirm order; COMMIT
    A-->>C: 201 Created
```

**Milestones:**

- [ ] M1: catalog + admin CRUD
- [ ] M2: cart + pricing
- [ ] M3: checkout + inventory locks + idempotency
- [ ] M4: payments + webhooks + refunds
- [ ] M5: reviews + tests + load test
- [ ] M6: Docker + Nginx + deploy

**Stretch:** coupons, wishlists, Elasticsearch search, recommendation stub, multi-currency.

**Rubric:**

| Criterion | Weight |
|---|---|
| Transaction correctness (no oversell/double charge) | 25% |
| Schema and constraints | 15% |
| API and state machine | 15% |
| Security and RBAC | 15% |
| Tests (including concurrency) | 15% |
| Deploy and observability | 15% |

---

### Project 3 — Real-Time Chat 🟡

**Goal:** real-time communication, presence, and multi-instance fan-out.

| | |
|---|---|
| **Stack** | FastAPI WebSockets, PostgreSQL, Redis Pub/Sub, Celery, S3 |
| **Time** | Week 7 |
| **Core** | Rooms, messages, presence, attachments, notifications |
| **Features** | WebSocket auth, message history, cursor pagination, typing indicators, read receipts |
| **Hard parts** | Multi-instance fan-out, ordering, reconnect/sync, idempotent message IDs |
| **Tests** | WebSocket auth, reconnect, duplicate delivery, load test with many connections |

**Schema hint:**

```text
users(id, email, display_name)
rooms(id, name, created_by, created_at)
room_members(room_id, user_id, role, joined_at, PRIMARY KEY(room_id, user_id))
messages(id UUID, room_id, sender_id, body, client_message_id, created_at,
         UNIQUE(room_id, client_message_id))
attachments(id, message_id, object_key, content_type, size_bytes)
read_receipts(room_id, user_id, last_read_message_id, updated_at, PRIMARY KEY(room_id, user_id))
```

**Milestones:**

- [ ] M1: auth + rooms + history
- [ ] M2: WebSocket send/receive
- [ ] M3: Redis fan-out across instances
- [ ] M4: presence + typing + receipts
- [ ] M5: attachments + notifications
- [ ] M6: load test + deploy

**Stretch:** direct messages, E2E encryption, moderation, push notifications.

**Rubric:** real-time correctness 25%, ordering/idempotency 20%, auth 20%, tests/load 20%, UX/docs 15%.

---

### Project 4 — Scalable SaaS Backend 🟠

**Goal:** multi-tenancy, caching, replicas, observability, and operations.

| | |
|---|---|
| **Stack** | FastAPI, PostgreSQL + replica, PgBouncer, Redis, Celery, Docker, Prometheus/Grafana, OpenTelemetry |
| **Time** | Weeks 11–12 |
| **Core** | Tenants, users, roles, projects, usage metering, billing stubs |
| **Features** | Tenant isolation, per-tenant rate limits, caching, background jobs, audit log, SLOs |
| **Hard parts** | Cross-tenant leakage prevention, read-your-writes with replicas, pool sizing, noisy neighbors |
| **Tests** | Tenant isolation matrix, failover, load, DR drill |
| **Deploy** | Blue-green, HTTPS, backups, dashboards |

**Schema hint:**

```text
tenants(id, name, slug UNIQUE, plan, created_at)
users(id, tenant_id, email, password_hash, role, is_active, UNIQUE(tenant_id, email))
projects(id, tenant_id, name, created_at, UNIQUE(tenant_id, name))
usage_events(id, tenant_id, metric, quantity, occurred_at)
audit_log(id, tenant_id, actor_id, action, resource, metadata JSONB, created_at)
```

**Milestones:**

- [ ] M1: tenant model + RLS/repository scoping
- [ ] M2: RBAC + per-tenant limits
- [ ] M3: caching + pool tuning + replica reads
- [ ] M4: jobs + audit + metering
- [ ] M5: metrics/tracing/SLOs
- [ ] M6: load test + DR drill + blue-green deploy

**Stretch:** SSO, billing integration, usage-based pricing, admin analytics.

**Rubric:** tenant isolation 25%, scalability 20%, observability 20%, DR 15%, tests 10%, docs 10%.

---

### Project 5 — Distributed Order Processing 🔴

**Goal:** event-driven microservices with reliability and compensation.

| | |
|---|---|
| **Stack** | FastAPI services, PostgreSQL per service, RabbitMQ or Kafka, outbox, Redis, OpenTelemetry |
| **Time** | Week 13+ |
| **Services** | Orders, Payments, Inventory, Notifications, API Gateway |
| **Patterns** | Outbox, saga, idempotent consumers, DLQ, circuit breaker, tracing |
| **Hard parts** | Eventual consistency, duplicate events, ordering, compensation, partial failure |
| **Tests** | Contract tests, chaos/failure injection, replay, DLQ recovery |
| **Deploy** | Compose or Kubernetes, per-service CI, dashboards |

**Flow:**

```mermaid
flowchart LR
    G[API Gateway] --> O[Orders]
    O -->|OrderCreated outbox| B[(Broker)]
    B --> P[Payments]
    B --> I[Inventory]
    P -->|PaymentSucceeded| B
    I -->|StockReserved| B
    B --> N[Notifications]
    O --> ODB[(Orders DB)]
    P --> PDB[(Payments DB)]
    I --> IDB[(Inventory DB)]
```

**Milestones:**

- [ ] M1: service skeletons + contracts
- [ ] M2: order creation + outbox
- [ ] M3: payment + inventory consumers (idempotent)
- [ ] M4: saga + compensation
- [ ] M5: DLQ + replay + tracing
- [ ] M6: failure injection + runbook

**Stretch:** Kafka Streams projections, CQRS read model, multi-region.

**Rubric:** reliability 25%, consistency/idempotency 25%, observability 20%, failure handling 20%, docs 10%.

---

### Project 6 — URL Shortener at Scale 🏁

**Goal:** a small system designed for serious scale and abuse.

| | |
|---|---|
| **Stack** | FastAPI, Redis, PostgreSQL, CDN, load testing |
| **Core** | Create, redirect, expiry, analytics, rate limits |
| **Hard parts** | 10K+ RPS reads, hot keys, abuse, cache penetration |
| **Tests** | Load, soak, cache failure, rate limit |
| **Deliverables** | Design doc, implementation, load report, runbook |

**Rubric:** design quality 25%, read performance 25%, correctness 20%, abuse protection 15%, docs 15%.

---

### Project 7 — Production Hardening & Game Day 🛡️

**Goal:** prove you can operate what you built.

- [ ] SLOs and dashboards
- [ ] Alerts with runbooks
- [ ] Backup + PITR restore drill
- [ ] Failover drill
- [ ] Secret rotation drill
- [ ] Dependency outage simulation
- [ ] Incident postmortem
- [ ] Cost review

**Deliverable:** a 5-page operations report with actual measurements.

---

### 🧠 Project Retrospective (Active Recall)

For **each** project, answer these from memory before reading your notes:

1. What was the hardest bug, and what was its **root cause** (not just the symptom)?
2. Which database constraint or index saved you, and what would happen without it?
3. Where is the authorization check, and how did you test it with two users?
4. What happens when the database, Redis, or an external API is down?
5. Which query or endpoint was slowest, and how did you measure the improvement?
6. What would you change if traffic grew 100×?
7. What did you deploy, and how would you roll it back?
8. Which design decision would you defend in a review, and why?

> 💡 Record a 5-minute walkthrough for each project. Re-watch it on days 7 and 30; you will spot gaps you missed while building.

### 🔁 Spaced Repetition

- **After each project:** write a one-page retrospective.
- **Day +7:** re-explain the architecture without notes.
- **Day +30:** re-run one test suite and one load test.
- **Day +60:** revisit the project and add one improvement.

### Final portfolio checklist

- [ ] 5–7 repositories with clear READMEs
- [ ] Architecture diagrams (Mermaid or images)
- [ ] ADRs for major decisions
- [ ] Test suites + CI badges
- [ ] Deployed URLs (or reproducible Compose)
- [ ] Load-test report with before/after
- [ ] DR runbook with measured RTO
- [ ] Security checklist per project
- [ ] A 10-minute demo video or write-up
- [ ] Retrospective: what you would do differently

### 🎯 Day 90 demo script

1. **Problem** (30s): who is this for and what does it do?
2. **Architecture** (2 min): diagram, data flow, key trade-offs.
3. **Live demo** (3 min): happy path + one failure path.
4. **Engineering depth** (2 min): the hardest bug and how you found it.
5. **Operations** (1 min): metrics, SLO, backup/restore proof.
6. **Retrospective** (1 min): what you learned and what is next.

---

## Appendix A: Command Cheat Sheet

### Python & environment

```bash
uv init myapp
uv add fastapi "uvicorn[standard]" sqlalchemy asyncpg alembic pydantic-settings
uv add --dev pytest pytest-asyncio httpx ruff mypy pre-commit
uv sync
uv run fastapi dev app/main.py
uv run pytest -q
uv run ruff check . && uv run ruff format .
uv run mypy app
```

### Git

```bash
git status
git add -p
git commit -m "feat: add order checkout"
git switch -c feature/checkout
git push -u origin feature/checkout
git log --oneline --graph --decorate -20
git revert <sha>
git restore --staged file.py
git stash push -m "wip"
git stash pop
```

### PostgreSQL

```bash
psql -h localhost -U app -d appdb
\dt
\d+ tasks
\di
\x auto
\timing on
```

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;
SELECT * FROM pg_stat_activity WHERE state <> 'idle';
SELECT * FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;
VACUUM (ANALYZE) tasks;
```

### Alembic

```bash
alembic init -t async migrations
alembic revision --autogenerate -m "add orders"
alembic upgrade head
alembic downgrade -1
alembic history
alembic current
```

### Docker

```bash
docker build -t app:local .
docker run --rm -p 8000:8000 --env-file .env app:local
docker compose up -d --build
docker compose logs -f api
docker compose exec api bash
docker compose down -v
docker image prune -f
```

### HTTP

```bash
curl -i https://api.example.com/health
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","priority":"high"}'
curl -H "Accept-Encoding: gzip" -I https://example.com
```

### Redis

```bash
redis-cli
PING
SET task:1 '{"id":1}' EX 60
GET task:1
TTL task:1
INCR rate:user:1
ZADD leaderboard 100 user:1
```

### Celery

```bash
celery -A app.workers.celery_app worker -l info
celery -A app.workers.celery_app beat -l info
celery -A app.workers.celery_app inspect active
celery -A app.workers.celery_app purge
```

### Load testing

```bash
locust -f locustfile.py --headless -u 200 -r 20 -t 5m --host http://localhost:8000
k6 run --vus 100 --duration 2m script.js
```

### Linux

```bash
ps aux | grep uvicorn
ss -tulpn
df -h
du -sh *
journalctl -u myapp -f
chmod 640 .env
chown app:app /srv/app
```

---

## Appendix B: Glossary

| Term | Definition |
|---|---|
| **ACID** | Atomicity, Consistency, Isolation, Durability — transaction guarantees. |
| **Aggregate** | A consistency boundary in DDD, accessed through a root entity. |
| **Alembic** | Migration tool for SQLAlchemy. |
| **API gateway** | Single entry point for routing, auth, quotas, and observability. |
| **Argon2id** | Memory-hard password hashing algorithm; recommended default. |
| **Async** | Cooperative concurrency for I/O-bound work on an event loop. |
| **At-least-once** | Delivery guarantee where messages may duplicate but are not lost. |
| **Backpressure** | Slowing producers when consumers are saturated. |
| **B-tree** | Default PostgreSQL index for equality, range, and ordering. |
| **Blue-green** | Two identical environments with traffic switched between them. |
| **Bounded context** | A boundary within which a domain model is consistent. |
| **CQRS** | Separation of write models from read models. |
| **Cache-aside** | App loads from DB on cache miss and populates the cache. |
| **CAP** | Under a partition, choose consistency or availability. |
| **Celery** | Distributed task queue for Python. |
| **Circuit breaker** | Stops calls to a failing dependency for a cool-down period. |
| **Connection pool** | Reusable set of database connections. |
| **CORS** | Browser policy controlling cross-origin requests. |
| **CSRF** | Tricking a logged-in browser into sending a state-changing request. |
| **Cursor pagination** | Pagination using a stable position token instead of offset. |
| **Deadlock** | Two transactions each waiting for a lock the other holds. |
| **Denormalization** | Deliberate redundancy for read performance. |
| **Dependency injection** | Passing dependencies in rather than constructing them internally. |
| **Dirty read** | Reading uncommitted data from another transaction. |
| **DLQ** | Dead-letter queue for messages that repeatedly fail. |
| **DNS** | System mapping domain names to IP addresses. |
| **Eventual consistency** | Replicas converge over time rather than immediately. |
| **FK** | Foreign key referencing another table's key. |
| **GIN** | Inverted index type for JSON, arrays, and full-text search. |
| **Idempotency** | Repeating an operation has the same effect as doing it once. |
| **IDOR** | Insecure Direct Object Reference; accessing another user's resource by ID. |
| **Index** | Auxiliary structure that speeds lookups at a write/storage cost. |
| **Isolation level** | How much concurrent transactions can see of each other. |
| **JWT** | Signed token carrying claims; stateless authentication. |
| **KMS** | Key Management Service for encryption keys. |
| **Load shedding** | Dropping low-priority work to protect capacity. |
| **Materialized view** | Stored query result that must be refreshed. |
| **Microservice** | Independently deployable service owning its data. |
| **Modular monolith** | One deployable with strong internal module boundaries. |
| **N+1 query** | One query for parents plus one per child; a performance bug. |
| **Normalization** | Organizing data to reduce redundancy and anomalies. |
| **OAuth2** | Authorization framework for delegated access. |
| **OIDC** | Identity layer on top of OAuth2 (ID tokens). |
| **ORM** | Object-relational mapper (SQLAlchemy). |
| **Outbox** | Table storing events in the same transaction as data changes. |
| **Partitioning** | Splitting a table into smaller physical pieces. |
| **PgBouncer** | External PostgreSQL connection pooler. |
| **PITR** | Point-in-time recovery using base backup + WAL. |
| **PK** | Primary key uniquely identifying a row. |
| **Presigned URL** | Time-limited URL granting scoped access to object storage. |
| **RPO** | Maximum acceptable data loss. |
| **RTO** | Maximum acceptable downtime. |
| **RBAC** | Role-based access control. |
| **Read replica** | Read-only copy of a primary database. |
| **Replication lag** | Delay between primary write and replica apply. |
| **Repository** | Abstraction over persistence. |
| **REST** | Architectural style for resource-oriented APIs. |
| **Saga** | Multi-step distributed workflow with compensating actions. |
| **Sharding** | Splitting data across independent databases by a key. |
| **SLI / SLO / SLA** | Indicator / objective / contractual agreement. |
| **SSRF** | Server-side request forgery. |
| **Structured logging** | Machine-readable logs with consistent fields. |
| **Testcontainers** | Real dependencies (e.g., Postgres) in tests via Docker. |
| **TOTP** | Time-based one-time password for MFA. |
| **Tracing** | Following one request across services via spans. |
| **TTL** | Time-to-live for cached data. |
| **Unit of Work** | One transaction spanning multiple repository operations. |
| **VACUUM** | Reclaims dead row space in PostgreSQL. |
| **WAL** | Write-ahead log enabling durability and replication. |
| **Webhook** | Inbound HTTP callback from a provider. |
| **XSS** | Cross-site scripting via injected client-side code. |
| **Zero-downtime deploy** | Releasing without dropping live traffic. |

---

## Appendix C: Spaced Repetition Deck

Create these in Anki. Add one card per concept, review daily.

### Web

1. **Q:** Why is HTTP stateless, and how do we add state? → **A:** Each request is independent; state via cookies, sessions, or tokens + shared stores.
2. **Q:** 401 vs 403? → **A:** Unauthenticated vs authenticated-but-forbidden.
3. **Q:** Safe vs idempotent methods? → **A:** Safe: GET/HEAD/OPTIONS. Idempotent: + PUT/DELETE. POST neither.
4. **Q:** Offset vs cursor pagination? → **A:** Offset is simple but slow/unstable; cursor is stable/fast for large changing data.
5. **Q:** What does TLS guarantee? → **A:** Encryption in transit, integrity, server authentication.

### Database

6. **Q:** Why not store money as float? → **A:** Binary floating point cannot represent decimals exactly; use `numeric` or integer cents.
7. **Q:** 3NF removes what? → **A:** Transitive dependencies between non-key columns.
8. **Q:** Natural vs surrogate key? → **A:** Real-world unique value vs generated meaningless ID.
9. **Q:** When is denormalization justified? → **A:** Measured read bottleneck where duplication cost is acceptable.
10. **Q:** `ON DELETE CASCADE` risk? → **A:** Silent destruction of child data; prefer RESTRICT/soft delete for critical records.

### PostgreSQL

11. **Q:** Default isolation level and remaining anomaly? → **A:** READ COMMITTED; non-repeatable and phantom reads possible.
12. **Q:** Why composite index column order matters? → **A:** It is sorted by first column then next; only left-hand prefixes are efficient.
13. **Q:** Optimistic vs pessimistic locking? → **A:** Version check + retry vs lock rows up front.
14. **Q:** What causes a deadlock? → **A:** Circular lock dependency; prevent with consistent ordering and short transactions.
15. **Q:** What is VACUUM for? → **A:** Reclaim dead tuples and prevent transaction ID wraparound.

### SQLAlchemy & Alembic

16. **Q:** `flush` vs `commit`? → **A:** Flush sends SQL in the transaction; commit makes it permanent.
17. **Q:** `selectinload` vs `joinedload`? → **A:** Collections vs many-to-one; both prevent N+1.
18. **Q:** Why review autogenerated migrations? → **A:** Autogenerate misses renames/data changes and can drop columns.
19. **Q:** Expand–contract pattern? → **A:** Add, dual-write/backfill, switch reads, remove old — zero downtime.
20. **Q:** Why `pool_pre_ping`? → **A:** Validates stale pooled connections before use.

### FastAPI

21. **Q:** Why `response_model`? → **A:** Filters fields, validates output, documents contract.
22. **Q:** What does a `yield` dependency do? → **A:** Setup before yield, teardown after response.
23. **Q:** Why `extra="forbid"`? → **A:** Blocks mass assignment of unknown fields.
24. **Q:** Where does business logic live? → **A:** Service layer, not routes or models.
25. **Q:** Liveness vs readiness? → **A:** Restart vs receive traffic.

### Security

26. **Q:** Argon2id vs SHA-256? → **A:** Memory-hard and slow vs fast and brute-forceable.
27. **Q:** Access vs refresh token? → **A:** Short-lived API credential vs long-lived token to obtain new access tokens.
28. **Q:** Why object-level authorization? → **A:** Roles do not stop ID swaps; verify ownership/tenant per resource.
29. **Q:** Hashing vs encryption? → **A:** One-way integrity/passwords vs reversible confidentiality.
30. **Q:** Why are `.env` files not production secrets management? → **A:** No audit, rotation, fine-grained access; easy to leak.
31. **Q:** What is SSRF? → **A:** Server fetches attacker-controlled URL, reaching internal/metadata services.
32. **Q:** CSRF prevention? → **A:** SameSite cookies, CSRF tokens, origin checks.

### Async & jobs

33. **Q:** Does async speed up CPU work? → **A:** No; it improves I/O-bound throughput.
34. **Q:** Blocking call in `async def`? → **A:** Stalls the event loop; use async libs or `to_thread`.
35. **Q:** BackgroundTasks vs Celery? → **A:** Best-effort in-process vs durable, retryable worker queue.
36. **Q:** Cache stampede fix? → **A:** Single-flight lock, jittered TTL, early refresh.
37. **Q:** At-least-once implication? → **A:** Consumers must be idempotent.
38. **Q:** Outbox pattern solves what? → **A:** Dual-write inconsistency between DB and broker.

### Scaling & ops

39. **Q:** Scaling order before sharding? → **A:** Indexes → caching → pooling → replicas → partitioning → sharding.
40. **Q:** RPO vs RTO? → **A:** Data loss vs downtime.
41. **Q:** Why replication is not backup? → **A:** Destructive changes replicate; PITR goes back in time.
42. **Q:** Little's Law? → **A:** Concurrency = Throughput × Latency.
43. **Q:** P95 vs average? → **A:** P95 exposes tail latency hidden by averages.
44. **Q:** Blue-green vs canary? → **A:** Full switch vs gradual percentage rollout.
45. **Q:** Why non-root containers? → **A:** Limits blast radius of compromise.
46. **Q:** CAP during partition? → **A:** Choose consistency or availability.

### Architecture

47. **Q:** Dependency rule? → **A:** Dependencies point inward; domain knows no frameworks.
48. **Q:** Repository purpose? → **A:** Encapsulate persistence behind an interface.
49. **Q:** Modular monolith vs microservices? → **A:** One deployable with boundaries vs independent services with distributed complexity.
50. **Q:** What is a distributed monolith? → **A:** Separately deployed but tightly coupled services — worst of both.

> 💡 Review cards on days 1, 3, 7, 14, 30, 60. If a card feels easy, do not delete it — increase the interval.

---

## Appendix D: Curated Resource Library

### Learn & roadmaps

- [roadmap.sh/backend](https://roadmap.sh/backend)
- [System Design Primer](https://github.com/donnemartin/system-design-primer)
- [System Design 101](https://github.com/ByteByteGoHq/system-design-101)
- [awesome-system-design-resources](https://github.com/ashishps1/awesome-system-design-resources)
- [The Twelve-Factor App](https://12factor.net/)
- [Google SRE Book](https://sre.google/sre-book/table-of-contents/)

### Python

- [Python Docs](https://docs.python.org/3/)
- [Real Python](https://realpython.com/)
- [Python asyncio](https://docs.python.org/3/library/asyncio.html)
- [uv](https://docs.astral.sh/uv/)
- [Ruff](https://docs.astral.sh/ruff/)
- [mypy](https://mypy.readthedocs.io/)

### FastAPI & Pydantic

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [FastAPI Advanced](https://fastapi.tiangolo.com/advanced/)
- [Pydantic Docs](https://docs.pydantic.dev/)
- [fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices)
- [fastapi-tips](https://github.com/Kludex/fastapi-tips)
- [full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template)
- [awesome-fastapi](https://github.com/mjhea0/awesome-fastapi)

### Databases

- [PostgreSQL Docs](https://www.postgresql.org/docs/current/)
- [PostgreSQL Tutorial](https://www.postgresql.org/docs/current/tutorial.html)
- [Use The Index, Luke!](https://use-the-index-luke.com/)
- [SQLBolt](https://sqlbolt.com/)
- [PostgreSQL Exercises](https://pgexercises.com/)
- [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/)
- [Alembic](https://alembic.sqlalchemy.org/)
- [explain.dalibo.com](https://explain.dalibo.com/)
- [PgBouncer](https://docs.pgbouncer.org/)

### Security

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/)
- [PortSwigger Web Security Academy](https://portswigger.net/web-security)
- [JWT.io](https://jwt.io/)
- [PyJWT](https://pyjwt.readthedocs.io/)
- [Cryptography](https://cryptography.io/en/latest/)
- [HashiCorp Vault](https://developer.hashicorp.com/vault/docs)
- [gitleaks](https://github.com/gitleaks/gitleaks)

### Async, jobs, messaging

- [Celery](https://docs.celeryq.dev/)
- [Redis](https://redis.io/docs/latest/)
- [RabbitMQ](https://www.rabbitmq.com/docs)
- [Kafka](https://kafka.apache.org/documentation/)
- [HTTPX](https://www.python-httpx.org/)
- [Tenacity](https://tenacity.readthedocs.io/)
- [microservices.io](https://microservices.io/patterns/)

### Testing

- [pytest](https://docs.pytest.org/)
- [Playwright Python](https://playwright.dev/python/)
- [Testcontainers](https://testcontainers-python.readthedocs.io/)
- [Factory Boy](https://factoryboy.readthedocs.io/)
- [Faker](https://faker.readthedocs.io/)
- [pre-commit](https://pre-commit.com/)

### DevOps & observability

- [Docker](https://docs.docker.com/)
- [Nginx](https://nginx.org/en/docs/)
- [GitHub Actions](https://docs.github.com/en/actions)
- [Let's Encrypt](https://letsencrypt.org/docs/)
- [OpenTelemetry](https://opentelemetry.io/docs/)
- [Prometheus](https://prometheus.io/docs/)
- [Grafana](https://grafana.com/docs/)
- [Sentry](https://docs.sentry.io/)
- [Terraform](https://developer.hashicorp.com/terraform/docs)

### Performance & load

- [Locust](https://locust.io/)
- [k6](https://k6.io/docs/)
- [py-spy](https://github.com/benfred/py-spy)
- [Scalene](https://github.com/plasma-umass/scalene)

### Diagrams & learning tools

- [Excalidraw](https://excalidraw.com/)
- [draw.io](https://www.drawio.com/)
- [dbdiagram.io](https://dbdiagram.io/)
- [Anki](https://apps.ankiweb.net/)
- [Obsidian](https://obsidian.md/)

---

## Appendix E: 90-Day Tracker

Print this or copy it into your notes. Check a box only when you can **build it and explain it**.

### Weekly tracker

| Week | Theme | Build shipped | Recall done | Flashcards | Retro |
|---|---|---|---|---|---|
| 1 | Web + Git + Deploy | ☐ | ☐ | ☐ | ☐ |
| 2 | DB design + SQL | ☐ | ☐ | ☐ | ☐ |
| 3 | Postgres + ORM | ☐ | ☐ | ☐ | ☐ |
| 4 | FastAPI fundamentals | ☐ | ☐ | ☐ | ☐ |
| 5 | Auth + security | ☐ | ☐ | ☐ | ☐ |
| 6 | Professional FastAPI + tests | ☐ | ☐ | ☐ | ☐ |
| 7 | Async + cache + jobs | ☐ | ☐ | ☐ | ☐ |
| 8 | Advanced Postgres | ☐ | ☐ | ☐ | ☐ |
| 9 | E-commerce | ☐ | ☐ | ☐ | ☐ |
| 10 | Docker + CI/CD | ☐ | ☐ | ☐ | ☐ |
| 11 | Observability + load | ☐ | ☐ | ☐ | ☐ |
| 12 | Scaling + DR | ☐ | ☐ | ☐ | ☐ |
| 13 | Architecture + capstone | ☐ | ☐ | ☐ | ☐ |

### Weekly review template

```markdown
## Week N Review

**Shipped:**
-

**Hardest concept:**
-

**Bug I fixed and root cause:**
-

**What I can now explain without notes:**
-

**What still feels fuzzy (schedule review):**
-

**Next week's one measurable goal:**
-
```

### Mastery checklist (end of 90 days)

- [ ] I can explain HTTP, DNS, TLS, and REST without notes.
- [ ] I can design a normalized schema with constraints and indexes.
- [ ] I can read `EXPLAIN ANALYZE` and fix a slow query.
- [ ] I can explain isolation levels, locks, and deadlocks.
- [ ] I can build a FastAPI app with DI, validation, and error handling.
- [ ] I can implement secure auth with hashing, JWT, refresh rotation, and RBAC.
- [ ] I can identify and fix the OWASP Top 10 in my own code.
- [ ] I can write unit, integration, and E2E tests.
- [ ] I can use async correctly and avoid blocking the event loop.
- [ ] I can add caching, background jobs, and messaging.
- [ ] I can containerize and deploy with CI/CD and HTTPS.
- [ ] I can add logs, metrics, traces, and SLO-based alerts.
- [ ] I can load test and identify bottlenecks.
- [ ] I can explain pooling, replicas, partitioning, and when to shard.
- [ ] I can perform a backup restore and PITR drill.
- [ ] I can design a modular monolith and justify service boundaries.
- [ ] I can design a scalable system with explicit trade-offs.
- [ ] I have 5+ deployed projects and a portfolio narrative.

---

## 🚀 After Day 90

You are not "done." Backend engineering is a practice. Pick one direction and go deeper:

| Direction | Next steps |
|---|---|
| **Platform / DevOps** | Kubernetes, Terraform, service mesh, advanced CI/CD |
| **Data / Search** | Kafka Streams, ClickHouse, Elasticsearch at scale, CDC |
| **Security** | AppSec, threat modeling, pentesting, compliance |
| **Architecture** | DDD, event sourcing, multi-region systems |
| **Performance** | Profiling, database internals, benchmarking |
| **Open source** | Contribute to FastAPI, SQLAlchemy, or a library you use |

**Keep the loop:** build something real, write about it, teach it, then build something harder.

> *"The best backend engineers are not the ones who know the most tools. They are the ones who can reason about data, failure, and trade-offs — and who ship."*

---

<div align="center">

**Built for learners who want to go from fundamentals to production.**

⭐ Star this file, fork it, and make it yours.

</div>

