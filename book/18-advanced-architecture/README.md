# 18 — Advanced Architecture

> **You are here:** Stage 5 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](../10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](../12-testing-code-quality/README.md) → [13 Deployment & DevOps](../13-deployment-devops/README.md) → [14 Observability](../14-observability/README.md) → [15 Performance & Load Testing](../15-performance-load-testing/README.md) → [16 Database Scaling & HA](../16-database-scaling-ha/README.md) → [17 Disaster Recovery](../17-disaster-recovery/README.md) → **18 Advanced Architecture** → 19 System Design & Distributed Systems
>
> **Roadmap reference:** [Part 18 — Advanced Architecture](../../archive/Python-Backend-Engineering-90-Days.md#part-18-advanced-architecture)
>
> **Tier:** 🟡 Professional · **Time:** 12–16 hours · **Prerequisite chapters:** `05`, `06`, `07`, `08`, `10`, `12`, `13`

## What you will build

You have a working Task API and an e-commerce schema. By now a pattern has appeared: business rules live in route functions, queries are scattered across handlers, and a small change to pricing or permissions touches several files. That is the pain architecture exists to remove.

This chapter refactors a slice of the system into **layers with enforced boundaries**, using the smallest structure that pays for itself:

1. **The dependency rule** — why source dependencies must point inward, and what breaks when they do not.
2. **Layered architecture** — `api`, `services`, `repositories`, `models`, `domain`, `core`, and the job of each.
3. **Repositories** — intention-revealing persistence interfaces, not a 20-method generic base class.
4. **A service layer and unit of work** — business rules and transaction boundaries in one place.
5. **Dependency injection and a composition root** — wiring implementations without importing them into business logic.
6. **Domain modelling** — entities, value objects, aggregates, and invariants that cannot be represented in an invalid state.
7. **Domain events** — publishing from the outbox, not dual writes.
8. **The modular monolith** — internal module boundaries enforced with `import-linter`.
9. **Architecture tests** — executable rules that fail CI when someone crosses a boundary.
10. **Architecture Decision Records (ADRs)** — recording *why*, so the next engineer does not relitigate it.
11. **Patterns and microservices trade-offs** — when to use each, and how to extract a service without a distributed monolith.

```text
task-api/
├── app/
│   ├── api/v1/tasks.py             # CHANGED: HTTP only, delegates to a service
│   ├── domain/
│   │   ├── money.py                # NEW: value object
│   │   ├── task.py                 # NEW: entity + invariants
│   │   └── events.py               # NEW: domain events
│   ├── repositories/
│   │   ├── base.py                 # NEW: UnitOfWork protocol
│   │   ├── tasks.py                # NEW: TaskRepository protocol + SQL impl
│   │   └── uow.py                  # NEW: SQLAlchemy unit of work
│   ├── services/
│   │   └── tasks.py                # NEW: TaskService (business rules)
│   ├── composition.py              # NEW: composition root / factories
│   └── modules/                    # NEW (modular monolith layout)
│       ├── identity/
│       ├── tasks/
│       └── shared/
├── docs/adr/
│   ├── 0001-modular-monolith-first.md
│   └── 0002-layered-architecture.md
├── pyproject.toml                  # CHANGED: import-linter contracts
└── tests/
    ├── test_task_service.py        # NEW: business rules with a fake repo
    └── test_architecture.py        # NEW: import boundaries
```

By the end you will:

- Move a business rule out of a route into a tested service.
- Hide SQL behind a repository whose interface expresses intent.
- Put a transaction boundary in exactly one place.
- Model a value so an invalid amount is unrepresentable.
- Publish domain events reliably through the outbox.
- Enforce module boundaries in CI, not by convention.
- Write an ADR that captures a decision and its consequences.
- Decide between a modular monolith and microservices with reasons, not fashion.

## Why it matters

Think of a city.

- **Clean architecture** is zoning: factories do not sit inside homes, and roads connect districts by defined routes. Move a factory and the houses do not fall down.
- **A repository** is a warehouse interface. The shop asks for "the order with ID 42"; it does not care which aisle or forklift is used.
- **A service layer** is the city department that enforces rules: permits, inspections, taxes. It is where policy lives.
- **A modular monolith** is one city with distinct districts and a shared road network. Each district is coherent; you can walk between them.
- **Microservices** are separate towns connected by highways. Each owns its land, but every journey is slower, can fail in transit, and needs customs.
- **An API gateway** is the main entrance to the city.
- **Event-driven communication** is a postal system: districts announce what happened and others react, instead of calling each other synchronously.

Without boundaries, a big application becomes a **big ball of mud**: every file knows every other file, a test needs the whole system, and each new feature is slower than the last. Architecture is not about drawing boxes on a slide; it is about **managing the cost of change** for the next person.

The trade-off is real. Clean architecture adds files and indirection. Applied to a three-endpoint prototype it is theatre. Applied to a growing system with real business rules, it is the difference between a codebase that survives a year and one that gets rewritten.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Architecture** | The decisions that are expensive to change later | module boundaries |
| **Big ball of mud** | A codebase with no boundaries | everything imports everything |
| **Dependency rule** | Source dependencies point inward | domain knows no frameworks |
| **Layered architecture** | Code grouped by responsibility | api/services/repositories |
| **Clean architecture** | Concentric layers with an inner domain | domain at the center |
| **Hexagonal / ports and adapters** | Business core behind interfaces (ports) with infrastructure adapters | repository port |
| **Domain layer** | Framework-free business rules | `Money`, `Task` |
| **Use case / service** | Orchestrates one business operation | `create_task` |
| **Adapter** | Connects the core to a technology | SQL repository |
| **Repository** | Persistence behind an intention-revealing interface | `TaskRepository` |
| **Unit of work** | One transaction across repositories | `SqlAlchemyUnitOfWork` |
| **Dependency injection (DI)** | Pass dependencies in | constructor args |
| **Inversion of control (IoC)** | The framework/container supplies dependencies | FastAPI `Depends` |
| **Composition root** | Where concrete implementations are wired | `composition.py` |
| **Entity** | Identity matters over time | `Task` with an `id` |
| **Value object** | Immutable, defined by its values | `Money(1000, "USD")` |
| **Aggregate** | Consistency boundary around a root | `Order` + lines |
| **Aggregate root** | The only entry point to an aggregate | `Order` |
| **Domain event** | Something meaningful happened | `TaskCreated` |
| **Bounded context** | A model valid inside a boundary | Billing vs Catalog |
| **Ubiquitous language** | Shared vocabulary with domain experts | "Shipment" |
| **Modular monolith** | One deployable, strong internal modules | `app/modules/*` |
| **Module boundary** | What a module may expose | public `service.py` |
| **Architecture test** | An executable boundary rule | import-linter |
| **ADR** | Architecture Decision Record | `0001-modular-monolith-first` |
| **Anemic model** | Data-only objects with logic elsewhere | DTOs everywhere |
| **Rich model** | Objects that protect their own invariants | `Task.complete()` |
| **Factory** | Creates complex objects by type | payment provider factory |
| **Strategy** | Swappable algorithm behind an interface | pricing rules |
| **Adapter pattern** | Wraps a third-party API | `StripeAdapter` |
| **Observer** | React to events | domain-event subscribers |
| **Decorator** | Add behavior without editing | caching, retries |
| **Circuit breaker** | Stop calling a failing dependency | payment gateway |
| **Saga** | Distributed workflow with compensation | order → payment → stock |
| **Distributed monolith** | Separately deployed but tightly coupled | shared tables |
| **Strangler fig** | Replace a monolith incrementally | extract one seam |

## Before you start

Use the `task-api` project from Chapters 05–16. You do not need a database for the pure-Python parts of this chapter; the domain, service, repository-interface, and architecture examples run with only Python and `pytest`. Database-backed repository tests need PostgreSQL 19 (Docker Compose, host port `5433`).

Environment during authoring: Windows, Python 3.13.7, uv 0.12.7, Docker installed but **not running**. The pure-Python domain/service and architecture-import probes ran and their output is recorded in `PROGRESS.md`; database-backed repository tests are labeled **NOT YET RUN**.

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv run python --version
uv run pytest -q -m "not e2e"
```

Add the boundary checker when you reach Part H:

```bash
# RUN IN: Any shell
uv add --dev import-linter
```

> **NOT YET RUN** for anything that touches the database or a container. The code below is written against Python 3.12+, SQLAlchemy 2.x async, and pytest.

---


## Learning path

This is a Professional chapter. Complete Chapters 05–08 and the production foundations in Chapters 10, 12, and 13 first. Read the lessons in order: start with dependency direction, then layer boundaries, then domain and event patterns, and finish with architecture tests and decision records.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [Boundaries and the dependency rule](01-boundaries-and-dependency-rule.md) | Understand why architecture needs explicit boundaries and how dependencies should point inward. |
| 2 | [The layered default](02-layered-architecture.md) | Organize API, services, repositories, models, domain, and core responsibilities around a request. |
| 3 | [The repository pattern](03-repository-pattern.md) | Design intention-revealing persistence interfaces and know when a repository abstraction helps. |
| 4 | [Service layer and unit of work](04-service-layer-and-unit-of-work.md) | Centralize business policy and make transaction boundaries explicit. |
| 5 | [Dependency injection and the composition root](05-dependency-injection-and-composition-root.md) | Pass dependencies explicitly and assemble the application at its edge. |
| 6 | [Domain modelling](06-domain-modelling.md) | Model value objects, entities, invariants, aggregates, and practical DDD boundaries. |
| 7 | [Domain events and the outbox](07-domain-events-and-outbox.md) | Record business events atomically and publish them without dual writes. |
| 8 | [The modular monolith](08-modular-monolith-and-enforced-boundaries.md) | Enforce module boundaries in CI and identify when a module deserves its own service. |
| 9 | [Architecture tests](09-architecture-tests.md) | Turn dependency and layering rules into automated tests. |
| 10 | [Architecture decision records](10-architecture-decision-records.md) | Record context, options, decisions, and consequences in lightweight ADRs. |
| 11 | [Patterns and microservices trade-offs](11-patterns-and-microservices-tradeoffs.md) | Choose useful patterns, avoid distributed monoliths, and extract services incrementally. |
| 12 | [Practice and reference](12-practice-and-reference.md) | Consolidate architecture decisions, troubleshooting, exercises, recall, flashcards, and resources. |

## Chapter outcome

You will refactor a Task API slice into a modular monolith with explicit dependency direction, testable domain rules, deliberate transaction boundaries, and recorded architecture decisions.

## Next

Continue to [Chapter 19 — System Design and Distributed Systems](../19-system-design-distributed-systems.md).

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
