# 20 — Capstone Projects

> **You are here:** Stage 5 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment/README.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](../10a-realtime-websockets-sse/README.md) → [11 Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](../12-testing-code-quality/README.md) → [13 Deployment & DevOps](../13-deployment-devops/README.md) → [14 Observability](../14-observability/README.md) → [15 Performance & Load Testing](../15-performance-load-testing/README.md) → [16 Database Scaling & HA](../16-database-scaling-ha/README.md) → [17 Disaster Recovery](../17-disaster-recovery/README.md) → [18 Advanced Architecture](../18-advanced-architecture/README.md) → [19 System Design & Distributed Systems](../19-system-design-distributed-systems/README.md) → **20 Capstone Projects**
>
> **Roadmap reference:** [Part 20 — Capstone Projects](../../archive/Python-Backend-Engineering-90-Days.md#part-20-capstone-projects)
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
| Python 3.13, `uv`, Git | Build and version the project | [00](../00-setup.md) |
| Docker + Compose | PostgreSQL, Redis, a broker, load tooling | [13](../13-deployment-devops/README.md), [16](../16-database-scaling-ha.md) |
| PostgreSQL 19 (container) | Primary database for both capstones | [03](../03-sql-and-database-design/README.md), [04](../04-postgresql-engineering/README.md) |
| `pytest`, `httpx`, `ruff`, `mypy` | Quality gate | [12](../12-testing-code-quality/README.md) |
| Locust or k6, `cProfile`/py-spy | Performance evidence | [15](../15-performance-load-testing.md) |
| Prometheus/Grafana, OpenTelemetry, Sentry | Observability evidence | [14](../14-observability/README.md) |
| A load balancer / Nginx, TLS | Deployment realism | [13](../13-deployment-devops/README.md) |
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


## Learning path

This is the final Professional chapter. Choose a capstone only after completing its prerequisite chapters and project milestones. Read Parts A and B first, then complete the relevant project lessons and finish with the portfolio, assessment, and reference material.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [How capstones work](01-how-capstones-work.md) | Choose a project based on evidence, define deliverables, and use a clear definition of done. |
| 2 | [The project ladder](02-project-ladder.md) | Compare the course projects and select an appropriate capstone scope. |
| 3 | [Project P4 — Scalable multi-tenant SaaS](03-project-p4-scalable-multitenant-saas.md) | Build a tenant-safe SaaS backend with isolation, replica reads, caching, observability, and SLOs. |
| 4 | [Project P5 — Distributed order processing](04-project-p5-distributed-order-processing.md) | Design and build a modular-monolith order system with an outbox, saga, and extracted services. |
| 5 | [Projects P6 and P7](05-projects-p6-and-p7.md) | Extend the portfolio with a URL shortener at scale and a production-hardening game day. |
| 6 | [Portfolio and demo](06-portfolio-and-demo.md) | Package evidence, documentation, architecture decisions, and a concise day-90 demonstration. |
| 7 | [Assessment and rubric](07-assessment-and-rubric.md) | Evaluate capstone quality with a transparent rubric and structured retrospective. |
| 8 | [Practice and reference](08-practice-and-reference.md) | Consolidate capstone execution, troubleshooting, exercises, recall, and final project resources. |

## Chapter outcome

You will ship one or two portfolio-quality backend systems with documented requirements, architecture, tests, operations evidence, measured performance/recovery, and a clear demonstration.

## Return to the book index

[Book index](../README.md) · [Project catalog](../projects/README.md)

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
