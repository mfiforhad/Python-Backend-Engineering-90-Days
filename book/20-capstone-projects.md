# 20 — Capstone Projects

> **You are here:** Stage 5 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → [13 Deployment & DevOps](13-deployment-devops/README.md) → [14 Observability](14-observability/README.md) → [15 Performance & Load Testing](15-performance-load-testing.md) → [16 Database Scaling & HA](16-database-scaling-ha.md) → [17 Disaster Recovery](17-disaster-recovery.md) → [18 Advanced Architecture](18-advanced-architecture.md) → [19 System Design & Distributed Systems](19-system-design-distributed-systems.md) → **20 Capstone Projects**
>
> **Roadmap reference:** [Part 20 — Capstone Projects](../archive/Python-Backend-Engineering-90-Days.md#part-20-capstone-projects)
>
> **Tier:** 🟡 Professional · **Time:** 20–40 hours (a capstone is a small project, not a reading week) · **Prerequisite chapters:** all of `00`–`19`, and especially `15`, `16` for P4 and `18`, `19` for P5

## What you will build

This is not a chapter to read in one sitting. It is the **portfolio stage**: you take everything you have learned and ship one or two systems that a hiring manager, a code reviewer, or a customer can actually use. The book has taught the pieces one at a time; a capstone is where you assemble them under real constraints (deadlines, trade-offs, failure) and then explain what you built.

You will produce three kinds of evidence:

1. **A working system** — deployed, tested, observable, and documented.
2. **A design and operations record** — architecture diagrams, ADRs, a load-test report, a backup/restore drill, and a runbook.
3. **A story** — a ten-minute demo and a retrospective that shows how you think, not just what you typed.

The chapter walks through the capstone ladder and then dives deep into the two professional capstones:

- **P4 — Scalable multi-tenant SaaS backend** (multi-tenancy, replicas, caching, observability, DR).
- **P5 — Distributed order processing** (a modular monolith plus two extracted services, outbox, sagas, idempotent consumers, DLQ).

Shorter capstones P0–P3, P6, P7, and the drills X1/X2 are summarized and linked so you can pick the sequence that fits your time.

By the end you will be able to:

- Turn a one-line product idea into requirements, a schema, an API, and a milestone plan.
- Choose where tenancy, caching, and read replicas go — and defend the choice.
- Split one service out of a monolith without a distributed monolith.
- Prove operations: SLOs, alerts, a restore drill, and a failover drill.
- Present a system in ten minutes and answer "what breaks first?".
- Write a portfolio README that a reviewer trusts in sixty seconds.

```text
capstone/
├── P4-saas/                    # your multi-tenant SaaS repo
│   ├── app/
│   ├── migrations/
│   ├── tests/
│   ├── docs/
│   │   ├── architecture.md
│   │   ├── adr/
│   │   ├── load-test-report.md
│   │   └── runbook.md
│   └── README.md
├── P5-orders/                  # modular monolith + two services
│   ├── monolith/
│   ├── services/
│   │   ├── payments/
│   │   └── inventory/
│   ├── contracts/
│   └── docs/
└── portfolio/                  # the shelf: README, demo links, retros
```

## Why it matters

Reading about transactions, replicas, and sagas is like reading about swimming. A capstone is the pool. Employers do not ask "have you read about idempotency?"; they ask "show me a system where a duplicate webhook did not double-charge". The gap between "I followed the tutorial" and "I can run this in production" is exactly the gap a capstone closes.

> 🧸 **Explain it to a 10-year-old:** A portfolio is a shelf of things you actually built. Each project should show a different superpower: making it work, making it safe, making it fast, making it survive failure, and making it scale.
>
> 🌍 **Real-world analogy:** A chef's tasting menu. Each dish proves a skill: fundamentals, flavor, presentation, consistency under pressure, and feeding a crowd. One perfect dish is not a menu; the menu is the story of range and control.

The value is not the code. You can copy code. The value is the **decisions and the evidence** around it: why this schema, why this index, what the load test measured, what the restore drill proved, and what you would change next.

## New terms

| Term | Plain-English meaning |
|---|---|
| **Capstone** | A substantial end-to-end project that integrates many skills and is judged as a whole |
| **Portfolio** | The curated set of projects, docs, and demos you show to others |
| **Multi-tenancy** | One running system serves many customers ("tenants") with strict isolation between them |
| **Tenant isolation** | The guarantee that tenant A can never read or affect tenant B's data |
| **Row-level security (RLS)** | Database-enforced rules that filter rows by the current tenant/user |
| **Noisy neighbor** | One tenant's heavy usage degrading service for others |
| **Metering** | Recording usage events so you can bill or rate-limit per tenant |
| **Strangler extraction** | Gradually moving a capability out of a monolith into a service behind the same contract |
| **Contract test** | A test that pins the request/response shape two components agree on |
| **Idempotent consumer** | A message handler that produces the same result if the same message arrives twice |
| **Saga** | A multi-step workflow with compensating actions instead of one distributed transaction |
| **Compensating action** | The "undo" step for an earlier saga step (e.g., refund a charge) |
| **Dead-letter queue (DLQ)** | A holding area for messages that repeatedly fail, so they can be inspected and replayed |
| **Runbook** | A short, step-by-step guide for handling a specific operational event |
| **Evidence** | Measured proof (test output, load report, restore timing), not a claim |
| **ADR** | Architecture Decision Record: the context, decision, and consequences in one short file |
| **Demo script** | A timed narrative of problem → architecture → live demo → depth → operations → retro |
| **Retrospective** | A structured review of what happened, why, and what to change next time |

## Before you start

You need the toolchain from Chapter 00 and everything Chapters 12–19 taught. At minimum:

| Need | Why | Where |
|---|---|---|
| Python 3.13, `uv`, Git | Build and version the project | [00](00-setup.md) |
| Docker + Compose | PostgreSQL, Redis, a broker, load tooling | [13](13-deployment-devops/README.md), [16](16-database-scaling-ha.md) |
| PostgreSQL 19 (container) | Primary database for both capstones | [03](03-sql-and-database-design/README.md), [04](04-postgresql-engineering/README.md) |
| `pytest`, `httpx`, `ruff`, `mypy` | Quality gate | [12](12-testing-code-quality/README.md) |
| Locust or k6, `cProfile`/py-spy | Performance evidence | [15](15-performance-load-testing.md) |
| Prometheus/Grafana, OpenTelemetry, Sentry | Observability evidence | [14](14-observability/README.md) |
| A load balancer / Nginx, TLS | Deployment realism | [13](13-deployment-devops/README.md) |
| A broker (RabbitMQ or Kafka) | P5 only | optional messaging chapter |

```bash
# RUN IN: Any shell — verify the baseline before you start a capstone
python --version          # 3.13.x
uv --version
docker version             # engine must actually be running
docker compose version
git status                 # clean tree
```

> ⚠️ If Docker is not running, fix that before starting P4/P5. A capstone without a real database, a real replica, or a real broker is a reading exercise, not a capstone.

### Repo hygiene for a capstone

```text
README.md            # problem, architecture, how to run, screenshots, demo link
LICENSE              # pick one; signals professionalism
.env.example         # every setting, no secrets
.gitignore           # .env, __pycache__, .venv, .pytest_cache
CHANGELOG.md         # dated, human-readable release notes
docs/                # architecture.md, adr/, load-test-report.md, runbook.md
.github/workflows/   # CI: lint, type-check, test, build image
```

Every capstone repository must be runnable from a clean clone with a documented command. If a reviewer cannot start it in five minutes, the project is not finished.

## Part A — 🟡 How capstones work

### A.1 Choose by evidence, not by ambition

Pick the capstone whose **evidence** you can actually produce in the time you have. A smaller system that is deployed, tested, and measured beats a grand system that runs on your laptop only.

| If you have… | Pick | Because |
|---|---|---|
| 2–4 weeks, want the broadest portfolio | **P4** | One deployable exercises tenancy, caching, replicas, observability, DR |
| 3–5 weeks, want distributed-systems depth | **P5** | Outbox, saga, idempotency, DLQ, tracing are the highest-signal interviews |
| Little time but want one sharp piece | **P6** (URL shortener) | Small surface, real scale/abuse story |
| Already deployed something | **P7** (hardening) | Turns a working app into a defensible operations story |

You do **not** have to do all of them. One strong P4 or P5, documented well, is worth more than five half-finished tutorials.

### A.2 The non-negotiable deliverables

Every capstone must ship all of these, or it is not done:

- [ ] A clean-clone run path (`README` + `compose.yaml` or deploy script).
- [ ] A schema with constraints, indexes, and migrations (not `create_all`).
- [ ] Authentication plus **object-level** authorization, tested with two users.
- [ ] An automated test suite that runs in CI (unit + integration).
- [ ] Structured logs and at least one metric and one trace.
- [ ] A load-test report with numbers before and after a tuning change.
- [ ] A backup/restore or DR drill with **measured** timing.
- [ ] `docs/architecture.md` with at least one Mermaid diagram.
- [ ] At least two ADRs for real decisions.
- [ ] A ten-minute demo (live or recorded) and a one-page retrospective.

### A.3 Definition of done for a capstone

A capstone is **done** when a stranger can clone it, run it, hit the happy path and one failure path, read the docs, and understand the trade-offs — without you in the room. "It works on my machine" and "the tests passed once" are not done.

### A.4 Checkpoint

- [ ] You picked one capstone and wrote its one-paragraph goal in your own words.
- [ ] You listed the deliverables you will produce.
- [ ] You have a running Docker engine and a real PostgreSQL 19 container.

## Part B — 🟡 The project ladder

### B.1 Short capstones (recap and links)

These were built across the course. Re-read their specs, then make sure your implementation still passes their acceptance criteria.

| Project | What it proves | Spec |
|---|---|---|
| P0 Hello API | Build, version, deploy | [P0](projects/P0-hello-api.md) |
| P1 Task Management API | CRUD, auth, tests | [P1](projects/P1-task-management-api.md) |
| P2 Secure E-commerce | Money, transactions, security | [P2](projects/P2-secure-ecommerce.md) |
| P3 Real-time Chat | WebSockets/SSE, fan-out | [P3](projects/P3-realtime-chat.md) |

### B.2 Professional capstones

| Project | What it proves | Full spec |
|---|---|---|
| P4 Scalable multi-tenant SaaS | Tenancy, replicas, caching, observability, DR | [P4](projects/P4-scalable-saas.md) |
| P5 Distributed order processing | Outbox, saga, idempotency, DLQ, tracing | [P5](projects/P5-order-processing.md) |

### B.3 Short specials

| Project | What it proves | Notes |
|---|---|---|
| P6 URL shortener at scale | 10K+ RPS reads, hot keys, abuse | Design doc + load report; see Part E |
| P7 Production hardening & game day | You can operate what you built | Operations report; see Part E |
| X1 Game day | Diagnose a broken deployed system | Run the drill in [17](17-disaster-recovery.md) |
| X2 Document Q&A with pgvector | Retrieval, embeddings, vector search | See the optional LLM/pgvector chapter |

### B.4 Checkpoint

- [ ] You can name which projects you already completed and which one you are building now.
- [ ] You know where each project's evidence lives (repo, docs, demo).

## Part C — 🟡 Project P4: scalable multi-tenant SaaS

Full spec: [P4 — Scalable multi-tenant SaaS](projects/P4-scalable-saas.md). This part is the teaching tour; the spec is the acceptance contract.

### C.1 The problem

Build a backend that serves many companies (tenants) from one deployment. Each tenant has users, projects, and usage. The hard requirements are **isolation**, **fairness**, and **operability**: tenant A must never see tenant B's data, one heavy tenant must not starve others, and operators must be able to see and recover the system.

### C.2 Requirements

**Functional**

- Tenants can sign up; users belong to exactly one tenant.
- Roles within a tenant: `owner`, `admin`, `member`.
- Projects are scoped to a tenant; members see only their tenant's projects.
- Usage events are recorded per tenant for metering and limits.
- Audit log records privileged actions.

**Non-functional**

- Tenant isolation enforced in the database, not only in code.
- Per-tenant rate limits and quotas.
- Reads may be served from a replica with a documented staleness budget.
- SLOs: availability and p95 latency, with dashboards and alerts.
- Backups plus a measured restore drill; a documented failover.

### C.3 Schema hint

```sql
CREATE TABLE tenants (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name        text NOT NULL,
  slug        text NOT NULL UNIQUE,
  plan        text NOT NULL DEFAULT 'free'
);
CREATE TABLE users (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenants(id),
  email         text NOT NULL,
  password_hash text NOT NULL,
  role          text NOT NULL DEFAULT 'member',
  is_active     boolean NOT NULL DEFAULT true,
  UNIQUE (tenant_id, email)
);
CREATE TABLE projects (
  id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid NOT NULL REFERENCES tenants(id),
  name      text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, name)
);
CREATE TABLE usage_events (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id   uuid NOT NULL REFERENCES tenants(id),
  metric      text NOT NULL,
  quantity    integer NOT NULL CHECK (quantity > 0),
  occurred_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_usage_tenant_time ON usage_events (tenant_id, occurred_at);
```

> 🧠 **Why `(tenant_id, email)` is unique, not `email`:** the same human may belong to two tenants. Make the business rule explicit in the constraint.

### C.4 Tenant isolation: defense in depth

Isolation is a stack of layers. Relying on any single one is a common and expensive mistake.

```mermaid
flowchart TD
    A[Request] --> B[Auth: token carries tenant_id]
    B --> C[Repository: every query filters tenant_id]
    C --> D[Row-Level Security: DB enforces tenant_id = current_setting]
    D --> E[Data]
```

*Figure C.1 — isolation is enforced at auth, repository, and database layers.*

```sql
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON projects
  USING (tenant_id = current_setting('app.tenant_id')::uuid);
```

Set the tenant at the start of each transaction:

```sql
SET LOCAL app.tenant_id = '...';
```

> ⚠️ RLS is a safety net, not a replacement for application-level scoping. A superuser or table owner bypasses RLS unless `FORCE ROW LEVEL SECURITY` is set. Test the isolation, do not assume it.

### C.5 Replica reads and the staleness budget

Writes go to the primary; a documented subset of reads go to a replica. The dangerous case is **read-your-writes**: a user creates a project and immediately does not see it.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant P as Primary
    participant R as Replica
    C->>A: POST /projects
    A->>P: INSERT ... RETURNING id
    A-->>C: 201 with id
    C->>A: GET /projects/{id}
    A->>R: SELECT ... (may be stale)
    R-->>A: 404 (lag)  ← the bug
```

*Figure C.2 — replica lag can break read-your-writes right after a write.*

Fixes: route reads for recent writes to the primary, carry a write timestamp and require a replica at least that fresh, or pin a user to the primary briefly after a write. Document the staleness budget in `docs/architecture.md`.

### C.6 Caching and noisy neighbors

- Cache per-tenant public data with **tenant id in the key** so tenants never share entries.
- Add jitter to TTLs and a single-flight lock to avoid a stampede after a deploy.
- Enforce per-tenant rate limits (token bucket) so one tenant cannot consume the whole pool.
- Bound the background job queue per tenant; a big import should not starve everyone else.

### C.7 Observability and SLOs

Emit RED metrics (rate, errors, duration) per endpoint and per tenant label. Define:

- **Availability SLI:** successful requests / total.
- **Latency SLI:** p95 under a target (e.g., 300 ms).
- **Error budget:** the allowed failure rate in a window.
- **Alerts:** burn-rate alerts, not raw threshold spikes.

### C.8 Milestones

- [ ] M1: tenant model, repository scoping, RLS, isolation tests.
- [ ] M2: RBAC, per-tenant rate limits and quotas.
- [ ] M3: caching, pool sizing, replica reads with a staleness budget.
- [ ] M4: background jobs, audit log, usage metering.
- [ ] M5: metrics, traces, SLOs, dashboards, alerts.
- [ ] M6: load test, DR drill, blue-green deploy, runbook.

### C.9 Checkpoint

- [ ] A second tenant cannot see the first tenant's projects (proven by test and by RLS).
- [ ] You can explain your staleness budget in one sentence.
- [ ] Your dashboard shows rate, errors, and p95 latency.

## Part D — 🟡 Project P5: distributed order processing

Full spec: [P5 — Distributed order processing](projects/P5-order-processing.md). This part explains the architecture you must implement.

### D.1 The problem

Orders, payments, and inventory live in different services with separate databases. A single HTTP request cannot wrap them in one transaction. You need correctness across failure: no lost orders, no double charges, and a way to undo partial work.

### D.2 Topology

```mermaid
flowchart LR
    G[API Gateway] --> O[Orders]
    O -->|OrderCreated outbox| B[(Broker)]
    B --> P[Payments]
    B --> I[Inventory]
    P -->|PaymentSucceeded / Failed| B
    I -->|StockReserved / OutOfStock| B
    B --> N[Notifications]
    O --> ODB[(Orders DB)]
    P --> PDB[(Payments DB)]
    I --> IDB[(Inventory DB)]
```

*Figure D.1 — the gateway fronts independent services that communicate through a broker.*

### D.3 The outbox

Never write the database and publish to the broker in two independent steps: a crash between them loses or duplicates the event. Write the event to an `outbox` table **in the same transaction** as the business change, then a relay publishes it and marks it sent.

```sql
CREATE TABLE outbox (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  topic        text NOT NULL,
  payload      jsonb NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now(),
  published_at timestamptz,
  attempts     integer NOT NULL DEFAULT 0
);
CREATE INDEX ix_outbox_unpublished ON outbox (created_at) WHERE published_at IS NULL;
```

The relay claims rows with `FOR UPDATE SKIP LOCKED` so multiple relay instances share the work without double-publishing.

### D.4 The saga

```mermaid
sequenceDiagram
    participant O as Orders
    participant P as Payments
    participant I as Inventory
    O->>P: Charge (idempotency_key=order_id)
    P-->>O: PaymentSucceeded
    O->>I: Reserve (idempotency_key=order_id)
    I-->>O: StockReserved
    Note over O,I: happy path
    I-->>O: OutOfStock
    O->>P: Refund(order_id)
    P-->>O: Refunded
    Note over O,I: compensation
```

*Figure D.2 — the saga charges, then reserves; if reservation fails, it compensates by refunding.*

### D.5 Rules that make it safe

- **Idempotency keys** on every command (`order_id`). A retried "charge" must not charge twice.
- **At-least-once delivery** means consumers must be idempotent.
- **Ordering** is per aggregate key; do not assume global order.
- **Timeouts and DLQs** for every consumer; inspect and replay from the DLQ.
- **Status is derived from events**, and the order state machine rejects illegal transitions.

### D.6 Extracting one service from a monolith

Do not start with five services. Start with a modular monolith (Chapter 18), then extract **one** capability behind its existing contract:

1. Define the contract and contract tests.
2. Run the new service in parallel (shadow traffic or dual-write behind a flag).
3. Switch reads, then writes, behind a flag.
4. Remove the old code path only after the new one is measured stable.

> ⚠️ If the extracted service reaches back into the monolith's database, you built a **distributed monolith** — the worst of both worlds. A service owns its data.

### D.7 Milestones

- [ ] M1: service skeletons, shared contracts, gateway.
- [ ] M2: order creation + outbox + relay.
- [ ] M3: idempotent payment and inventory consumers.
- [ ] M4: saga + compensation + order state machine.
- [ ] M5: DLQ, replay, tracing across services.
- [ ] M6: failure injection, runbook, load test.

### D.8 Checkpoint

- [ ] Killing the payment consumer mid-saga does not double-charge on replay.
- [ ] An `OutOfStock` event triggers a refund and a terminal order state.
- [ ] A trace shows one `order_id` across all three services.

## Part E — 🟡 Project P6 and P7

### E.1 P6 — URL shortener at scale

Small surface, serious scale. Build create/redirect/expiry/analytics with:

- 10K+ RPS reads, cache-aside with a CDN in front.
- Hot-key protection and cache-penetration defense (cache negative lookups).
- Abuse controls: rate limits, target-URL allow/deny rules, SSRF checks.
- Deliverables: a design doc, a load report, and a runbook.

### E.2 P7 — Production hardening and game day

Take a system you already built and prove you can operate it:

- [ ] SLOs and dashboards.
- [ ] Alerts with runbooks.
- [ ] Backup + PITR restore drill (measured).
- [ ] Failover drill (measured).
- [ ] Secret rotation drill.
- [ ] Dependency outage simulation.
- [ ] Incident postmortem.
- [ ] Cost review.

Deliverable: a five-page operations report with **actual measurements**, not promises.

### E.3 Checkpoint

- [ ] You can state your system's p95 latency and its availability SLO.
- [ ] You have a runbook that another engineer could follow.

## Part F — 🟡 The portfolio and the demo

### F.1 Portfolio README

A reviewer gives your repository about sixty seconds. Make those seconds count:

````markdown
# Project Name

One sentence: what it does and who it is for.

**Live demo:** https://...
**Architecture:** [docs/architecture.md](docs/architecture.md)

## What it proves
- Multi-tenant isolation with RLS + repository scoping (tested).
- Read replicas with a documented staleness budget.
- SLOs, dashboards, and burn-rate alerts.

## Run it
```bash
docker compose up -d --build
uv run pytest -q
```

## Evidence
- Load test: [report](docs/load-test-report.md) — p95 180 ms at 500 RPS.
- Restore drill: [runbook](docs/runbook.md) — RTO 11 min, RPO 5 min.
````

### F.2 The portfolio checklist

- [ ] 5–7 repositories with clear READMEs.
- [ ] Architecture diagrams (Mermaid or images).
- [ ] ADRs for major decisions.
- [ ] Test suites and CI badges.
- [ ] Deployed URLs or a reproducible Compose file.
- [ ] Load-test report with before/after.
- [ ] DR runbook with measured RTO/RPO.
- [ ] A security checklist per project.
- [ ] A ten-minute demo video or write-up.
- [ ] A retrospective: what you would do differently.

### F.3 The day-90 demo script

```text
1. Problem        (30s): who is this for and what does it do?
2. Architecture   (2m):  diagram, data flow, key trade-offs.
3. Live demo      (3m):  happy path + one failure path.
4. Depth          (2m):  the hardest bug and how you found it.
5. Operations     (1m):  metrics, SLO, backup/restore proof.
6. Retrospective  (1m):  what you learned and what is next.
```

Rehearse it. "It demos badly" is a soft skill gap, and soft skills are part of the job.

### F.4 Checkpoint

- [ ] Your README passes the sixty-second test with a stranger.
- [ ] You can deliver the six-section demo without notes.

## Part G — 🟡 Assessment

### G.1 Capstone rubric (100 points)

| Criterion | Weight | What "good" looks like |
|---|---|---|
| Correctness | 20 | Constraints, transactions, idempotency proven by tests |
| Security | 15 | Object-level authz, secrets out of code, safe defaults |
| Architecture | 15 | Clear boundaries; ADRs explain the trade-offs |
| Testing | 15 | Unit + integration + one failure-injection test, in CI |
| Performance | 10 | A load report with a measured before/after |
| Operability | 15 | Logs, metrics, traces, SLOs, runbook, restore drill |
| Documentation & demo | 10 | Sixty-second README and a ten-minute demo |

### G.2 Project retrospective (active recall)

For **each** capstone, answer from memory before reading your notes:

1. What was the hardest bug, and what was its **root cause**?
2. Which constraint or index saved you, and what happens without it?
3. Where is the authorization check, and how did you test it with two users?
4. What happens when the database, the cache, or a dependency is down?
5. Which endpoint was slowest, and how did you measure the improvement?
6. What would you change if traffic grew 100×?
7. What did you deploy, and how would you roll it back?
8. Which design decision would you defend in a review, and why?

### G.3 Checkpoint

- [ ] You scored your own capstone against the rubric, honestly.
- [ ] You recorded a five-minute walkthrough and re-watched it once.

## When to use / when not to

**Use a capstone when:**

- You have finished the learning chapters and need production-shaped evidence.
- You are preparing for interviews that ask "walk me through a system you built".
- You want to discover the gaps that tutorials hide.

**Do not start a capstone when:**

- You have not finished the prerequisite chapters; you will copy without understanding.
- Docker and a real database are not available; you will build a toy.
- You cannot commit the time; a rushed capstone teaches the wrong habits.

## Production considerations

- **Constraints are the spec.** If the database cannot represent an illegal state, the app cannot create one.
- **Evidence beats claims.** A number from a load test outranks a paragraph saying "it is fast".
- **Operability is a feature.** If you cannot see it, alert on it, and restore it, it is not production-ready.
- **Scope is a decision.** A small, complete system is a stronger portfolio piece than a large, broken one.
- **Cost is real.** A managed replica and a dashboard have a bill; mention it in the docs.
- **Documentation is part of the deliverable**, not an afterthought.

## Security notes

- **Tenant isolation is the top risk** in a SaaS. Enforce it in the database (RLS + `FORCE`), the repository layer, and the auth token, and test it with two tenants.
- **Never put secrets in the repo.** Use environment variables or a secret manager; `.env.example` only.
- **Object-level authorization** on every resource; roles do not stop ID swaps.
- **Validate outbound URLs** in webhooks and shorteners to prevent SSRF.
- **Sanitize and parameterize** all SQL; never string-format queries.
- **Rate-limit and quota** per tenant; protects availability and the bill.
- **Least privilege** for database roles; the app role should not be a superuser.
- **Encrypt backups and enable object lock** so ransomware cannot delete your recovery.

## Common errors

**1. Isolation enforced only in application code**
- *Symptom:* an integration test with a crafted tenant id leaks another tenant's rows.
- *Cause:* scoping done in one repository but missing in a raw query or a new endpoint.
- *Fix:* add RLS with `FORCE ROW LEVEL SECURITY`, keep repository scoping, and test isolation on every read path.

**2. Read-your-writes broken by replica lag**
- *Symptom:* a user creates a record and immediately gets 404.
- *Cause:* the read went to a lagging replica.
- *Fix:* route recent writes to the primary, or wait for a replica at least as fresh as the write timestamp; document the staleness budget.

**3. Double charge on webhook replay**
- *Symptom:* the payment provider retries a webhook and the customer is charged twice.
- *Cause:* the handler is not idempotent.
- *Fix:* store the provider event id with a unique constraint; process each event once; make the charge itself idempotent with a key.

**4. Lost or duplicated event between DB and broker**
- *Symptom:* an order exists but no `OrderCreated` event was published (or two were).
- *Cause:* the database write and the broker publish are separate, non-atomic steps.
- *Fix:* the transactional outbox with a relay and an idempotent consumer.

**5. Distributed monolith**
- *Symptom:* extracting a service requires changing three others and reaching into the monolith's database.
- *Cause:* boundaries were drawn by layer, not by capability.
- *Fix:* define contracts first, give the service its own data, and extract one capability at a time behind a flag.

**6. No failure path in the demo**
- *Symptom:* the system looks fine until a dependency is down, then it hangs or leaks errors.
- *Cause:* only the happy path was built and tested.
- *Fix:* add timeouts, bounded retries, graceful degradation, and a failure-injection test.

## Practice

> Attempt each exercise for the time-box **before** opening a hint.

### Exercise 1 — Isolation test with two tenants (time-box: 30 minutes)
**Problem:** Write a pytest case that proves tenant B cannot read tenant A's project, and that a direct SQL query under tenant B's session returns zero rows. Acceptance: the test fails if you remove the RLS policy.

<details><summary>Hint 1 — direction</summary> Create two tenants and one project each; authenticate as B; call the read endpoint with A's project id; also run a raw `SELECT` after `SET LOCAL app.tenant_id` to B.</details>
<details><summary>Hint 2 — specific approach</summary> Use a fixture that seeds two tenants and sets the session variable inside a transaction. Assert the API returns 404 (not 403) for A's id when acting as B, and that the raw query returns no rows.</details>
<details><summary>Full solution</summary>

```python
import pytest

@pytest.mark.asyncio
async def test_tenant_isolation(session, client):
    tenant_a, project_a = await seed_tenant_with_project(session, "a")
    tenant_b, _ = await seed_tenant_with_project(session, "b")
    token_b = await login_as(client, tenant_b.owner_email)

    resp = await client.get(
        f"/api/v1/projects/{project_a.id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert resp.status_code == 404

    await session.execute(text("SET LOCAL app.tenant_id = :t"), {"t": str(tenant_b.id)})
    rows = (await session.execute(text("SELECT id FROM projects"))).scalars().all()
    assert project_a.id not in rows
```

Expected: both assertions hold; deleting the `CREATE POLICY` line makes the raw query return `project_a.id` and the test fails. Common wrong turn: asserting 403 for a cross-tenant id — 404 avoids leaking existence.
</details>

### Exercise 2 — Read-your-writes (time-box: 40 minutes)
**Problem:** After `POST /projects`, an immediate `GET /projects/{id}` must not 404 even with replica lag. Acceptance: inject a fake replica delay of two seconds and the test still passes.

<details><summary>Hint 1 — direction</summary> Record the primary's current WAL position (or a commit timestamp) on write, and make the read wait until the replica is at least that fresh, or route that user's reads to the primary briefly.</details>
<details><summary>Hint 2 — specific approach</summary> Simplest defensible fix: for N seconds after a tenant's write, route that tenant's reads to the primary using a short Redis key `rw:{tenant_id}` with TTL.</details>
<details><summary>Full solution</summary>

```python
async def get_projects_db(tenant_id: str, *, replica_ok: bool):
    if replica_ok and not await redis.exists(f"rw:{tenant_id}"):
        return replica_session
    return primary_session

async def on_write(tenant_id: str):
    await redis.set(f"rw:{tenant_id}", "1", ex=5)  # 5s read-your-writes window
```

Expected: with a 2s injected replica lag, reads in the 5s window hit the primary and succeed; outside it they hit the replica. Document the window in `docs/architecture.md`. Common wrong turn: a global read-your-writes window for all tenants — it hammers the primary.
</details>

### Exercise 3 — Idempotent webhook (time-box: 40 minutes)
**Problem:** Handle a provider webhook that is delivered twice; charge once. Acceptance: two identical deliveries produce one charge and one processed event.

<details><summary>Hint 1 — direction</summary> Store the provider event id with a unique constraint, and make the charge call use an idempotency key.</details>
<details><summary>Hint 2 — specific approach</summary> Insert the event id in the same transaction as the state change; if the insert conflicts, return 200 without recharging.</details>
<details><summary>Full solution</summary>

```python
async def handle_event(session, event_id: str, order_id: str):
    try:
        await session.execute(
            text("INSERT INTO processed_events (provider_event_id) VALUES (:e)"),
            {"e": event_id},
        )
    except IntegrityError:
        await session.rollback()
        return {"status": "duplicate"}
    await charge(order_id, idempotency_key=f"order:{order_id}")
    # payment provider also dedupes on idempotency_key
    await session.commit()
    return {"status": "processed"}
```

Expected: first call processes, second returns `duplicate` and no second charge. Common wrong turn: checking existence with a `SELECT` first — a race lets both through; the unique constraint is the guard.
</details>

### Exercise 4 — Outbox relay with SKIP LOCKED (time-box: 45 minutes)
**Problem:** Build a relay that publishes unpublished outbox rows and marks them sent, safe to run as two instances. Acceptance: two concurrent relays never publish the same row twice.

<details><summary>Hint 1 — direction</summary> Claim rows with `FOR UPDATE SKIP LOCKED`, publish, then set `published_at` in the same transaction.</details>
<details><summary>Hint 2 — specific approach</summary> Select a batch, publish each, update `published_at` and `attempts`; on error leave the row unpublished for retry.</details>
<details><summary>Full solution</summary>

```python
async def relay_once(session, publisher, batch=100):
    rows = (await session.execute(text("""
        SELECT id, topic, payload FROM outbox
        WHERE published_at IS NULL
        ORDER BY id
        LIMIT :n
        FOR UPDATE SKIP LOCKED
    """), {"n": batch})).all()
    for row in rows:
        await publisher.publish(row.topic, row.payload)
        await session.execute(text(
            "UPDATE outbox SET published_at = now() WHERE id = :id"), {"id": row.id})
    await session.commit()
    return len(rows)
```

Expected: with two relay loops, each row is published exactly once because `SKIP LOCKED` hands different rows to different workers. Common wrong turn: publishing outside the transaction, then marking—crash between them can double-publish, so consumers must still be idempotent (at-least-once).
</details>

### Exercise 5 — Saga compensation (time-box: 45 minutes)
**Problem:** Implement charge → reserve; if reserve returns `OutOfStock`, refund and move the order to `cancelled`. Acceptance: an injected `OutOfStock` produces a refund and a terminal state; a duplicate compensation does not refund twice.

<details><summary>Hint 1 — direction</summary> Model the order as a state machine; each step records its completion; compensation is itself idempotent (refund keyed by order id).</details>
<details><summary>Hint 2 — specific approach</summary> Keep a `saga_steps` table with `(order_id, step, status)`; only compensate a step marked `succeeded` and not already `compensated`.</details>
<details><summary>Full solution</summary>

```python
async def run_saga(session, order_id):
    if await step_succeeded(session, order_id, "charge"):
        try:
            await reserve_stock(order_id)
            await mark(session, order_id, "reserve", "succeeded")
            await complete(order_id)
        except OutOfStock:
            if not await step_compensated(session, order_id, "charge"):
                await refund(order_id, idempotency_key=f"refund:{order_id}")
                await mark(session, order_id, "charge", "compensated")
            await cancel(order_id)
```

Expected: `OutOfStock` → refund once → order `cancelled`; replaying the saga sees the `compensated` marker and skips the second refund. Common wrong turn: refunding regardless of whether the charge succeeded — never compensate a step that did not complete.
</details>

### Exercise 6 — Write ADRs and an architecture doc (time-box: 40 minutes)
**Problem:** Write `docs/architecture.md` (one Mermaid diagram) and two ADRs: (a) RLS vs app-only isolation, (b) outbox vs direct publish. Acceptance: each ADR has context, decision, consequences, and at least one rejected alternative.

<details><summary>Hint 1 — direction</summary> Use the ADR template: Title, Status, Context, Decision, Consequences, Alternatives. Keep each under one page.</details>
<details><summary>Hint 2 — specific approach</summary> State the rejected alternative and why it lost; that is the part reviewers actually read.</details>
<details><summary>Full solution</summary>

```markdown
# ADR-001: Enforce tenant isolation with RLS plus repository scoping

## Status
Accepted

## Context
One deployment serves many tenants. App-only scoping has leaked in raw queries before.

## Decision
Scope every query by tenant in the repository layer AND enable RLS with FORCE on tenant tables.

## Consequences
+ Defense in depth; a missed filter cannot leak data.
- RLS adds policy maintenance; some admin operations need a privileged role.

## Alternatives
- App-only scoping: rejected, a single missed WHERE leaks another tenant.
- Separate database per tenant: rejected, operationally heavy for this scale.
```

Expected: two ADRs and one diagram that a reviewer can read standalone. Common wrong turn: an ADR that only says "we chose X" with no consequences or alternatives.
</details>

### Exercise 7 — Load report and demo script (time-box: 60 minutes)
**Problem:** Run a load test against your read path, then add a cache and re-run. Produce `docs/load-test-report.md` with a before/after table and a ten-minute demo script. Acceptance: the report has p50/p95/p99, RPS, and error rate for both runs.

<details><summary>Hint 1 — direction</summary> Use k6 or Locust with a fixed scenario; keep the dataset and duration identical across runs.</details>
<details><summary>Hint 2 — specific approach</summary> Read the p95 and error rate from the tool's summary; change exactly one variable (add caching) so the comparison is honest.</details>
<details><summary>Full solution</summary>

```markdown
## Load test — GET /projects/{id}

| Run | RPS | p50 | p95 | p99 | errors |
|---|---|---|---|---|---|
| Before cache | 420 | 40ms | 180ms | 420ms | 0.2% |
| After cache  | 900 | 12ms | 55ms  | 120ms | 0.0% |

Scenario: 100 VUs, 5 minutes, same seed data. Change: cache-aside with 60s TTL + jitter.
```

Expected: a table with both runs and a one-line explanation of the change. Common wrong turn: changing dataset, duration, and caching at once — you cannot attribute the win.
</details>

## Active recall

1. What is a capstone, and why is it different from a chapter lab?
2. What are the three kinds of evidence a capstone must produce?
3. What is multi-tenancy, and what is tenant isolation?
4. Why enforce isolation in the database and not only in code?
5. What is RLS, and what does `FORCE ROW LEVEL SECURITY` change?
6. What is a noisy neighbor, and how do rate limits and quotas help?
7. What is the outbox pattern, and what failure does it prevent?
8. Why must a relay use `FOR UPDATE SKIP LOCKED`?
9. What is a saga, and what is a compensating action?
10. Why must consumers be idempotent under at-least-once delivery?
11. What is the difference between at-least-once and exactly-once effects?
12. What is a distributed monolith, and why is it dangerous?
13. What does a contract test pin down?
14. What is a DLQ, and what do you do with its messages?
15. What belongs in a runbook?
16. What are the six sections of the day-90 demo?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Capstone | An end-to-end project judged as a whole |
| 2 | Portfolio | The curated set of projects and evidence you show |
| 3 | Multi-tenancy | One deployment serving many isolated customers |
| 4 | Tenant isolation | Guarantee tenant A cannot read or affect tenant B |
| 5 | RLS | Database-enforced row filtering by tenant/user |
| 6 | `FORCE ROW LEVEL SECURITY` | Makes RLS apply even to the table owner |
| 7 | Noisy neighbor | One tenant's load degrading others |
| 8 | Metering | Recording usage per tenant for billing/limits |
| 9 | Outbox | Events written in the same transaction as data |
| 10 | `SKIP LOCKED` | Lets relay workers claim disjoint rows |
| 11 | Saga | Multi-step workflow with compensating actions |
| 12 | Compensation | The undo step for a completed saga step |
| 13 | Idempotent consumer | Same message twice yields the same effect once |
| 14 | Exactly-once effects | At-least-once delivery plus idempotent handles |
| 15 | DLQ | Holding area for repeatedly failing messages |
| 16 | Contract test | Pins the shape two components agree on |
| 17 | Distributed monolith | Separately deployed but tightly coupled |
| 18 | Strangler extraction | Move one capability out behind a contract |
| 19 | Runbook | Steps to handle one operational event |
| 20 | Evidence | Measured proof, not a claim |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Re-read the capstone rubric and write your project goal in one paragraph. |
| 3 | Re-explain your architecture out loud without notes for five minutes. |
| 7 | Re-run one test suite and one load test; compare to your report. |
| 14 | Review the two ADRs; would you still make the same decision? |
| 30 | Re-run the restore drill; confirm the measured RTO still holds. |
| 60 | Revisit the project and ship one improvement, then update the retro. |

## Further resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [System Design Primer](https://github.com/donnemartin/system-design-primer) | End-to-end design | The classic interview companion | Medium |
| [microservices.io patterns](https://microservices.io/patterns/) | Outbox, saga, gateway | Canonical pattern catalog | Medium |
| [The Twelve-Factor App](https://12factor.net/) | Operable services | Config, logs, disposability | Easy |
| [Google SRE Book](https://sre.google/sre-book/table-of-contents/) | SLOs, error budgets | Defines what "production" means | Medium |
| [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/) | Security defaults | Authz, tenancy, secrets | Medium |
| [PostgreSQL RLS docs](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) | Row-level security | The isolation safety net | Medium |
| [Locust](https://locust.io/) / [k6](https://k6.io/docs/) | Load testing | Produce real before/after numbers | Easy |

## Quick reference

| Decision | Recommended default |
|---|---|
| Microservices vs monolith | Modular monolith first; extract one capability when proven |
| Tenant isolation | RLS + repository scoping + token claim, tested with two tenants |
| Replica reads | Document a staleness budget; protect read-your-writes |
| Database → broker consistency | Transactional outbox + idempotent consumer |
| Distributed workflow | Saga with explicit, idempotent compensation |
| Failed messages | DLQ + replay tooling + alert |
| Service extraction | Contract first, own the data, extract behind a flag |
| Evidence | Test output, load report, measured RTO/RPO, traces |
| Portfolio | 5–7 repos, sixty-second README, ten-minute demo |
| Done | A stranger can clone, run, and understand it |

## Next

You have reached the end of the guided course. For the full index, project files, and appendix links, return to the [book index](README.md).

If you want to keep going:

- Take the optional specialization chapters that match your next job.
- Run a **game day** from Chapter 17 against a deployed capstone and write the postmortem.
- Re-read Appendix B (glossary) and let the terms you still cannot explain define your next study block.

> 🏁 **The real finish line is not "I read the book". It is "a stranger can use, trust, and operate what I built".** Ship the capstone, write the evidence, and tell the story.
