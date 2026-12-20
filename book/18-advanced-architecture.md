# 18 — Advanced Architecture

> **You are here:** Stage 5 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → [13 Deployment & DevOps](13-deployment-devops/README.md) → [14 Observability](14-observability/README.md) → [15 Performance & Load Testing](15-performance-load-testing.md) → [16 Database Scaling & HA](16-database-scaling-ha.md) → [17 Disaster Recovery](17-disaster-recovery.md) → **18 Advanced Architecture** → 19 System Design & Distributed Systems
>
> **Roadmap reference:** [Part 18 — Advanced Architecture](../archive/Python-Backend-Engineering-90-Days.md#part-18-advanced-architecture)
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

## Part A — 🟡 Why boundaries, and the dependency rule

### A.1 The cost of no boundaries

Symptoms that a codebase has lost its boundaries:

- A route imports the ORM model, the email client, and the payment SDK.
- The same business rule (for example, "a task cannot be completed twice") appears in three handlers.
- A unit test for trivial logic needs a database, Redis, and an SMTP server.
- Changing the database vendor touches HTTP code.
- Nobody can say what a module is allowed to depend on.

Each of these makes the next change more expensive. Architecture fights that trend.

### A.2 The dependency rule

```mermaid
flowchart TD
    API["🌐 API / Routers / CLI"] --> UC["⚙️ Services / Use cases"]
    UC --> DOM["🧠 Domain (entities, value objects)"]
    UC --> PORTS["🔌 Ports (repository interfaces)"]
    INFRA["🗄️ Infrastructure (SQLAlchemy, Redis, HTTP)"] -.implements.-> PORTS
    INFRA -.depends on.-> DOM
```

*Caption: arrows point inward; the domain knows nothing about FastAPI, SQLAlchemy, Redis, or HTTP, so it can be tested and reasoned about in isolation.*

| Layer | Contains | May import |
|---|---|---|
| **Domain** | entities, value objects, invariants | standard library only |
| **Services (use cases)** | orchestration, transaction boundary | domain + ports |
| **Ports** | interfaces/protocols | domain |
| **Adapters (API, repositories, infrastructure)** | FastAPI, SQLAlchemy, clients | services, ports, domain |
| **Composition root** | wiring concrete implementations | everything |

If you remember one rule: **the domain must never import the framework.** That single constraint makes business logic testable without infrastructure and keeps the core stable while technology changes.

### A.3 Checkpoint

- [ ] You can list the layers and what each may import.
- [ ] You can name three symptoms of lost boundaries in your own code.
- [ ] You can state the dependency rule from memory.

---

## Part B — 🟡 The layered default

### B.1 A practical layout

You do not need full clean architecture to get most of the benefit. The **layered default** is enough for a growing backend:

```text
app/
├── api/              # HTTP: routers, schemas, dependencies
│   └── v1/tasks.py
├── services/         # use cases: business workflows + transaction boundaries
│   └── tasks.py
├── repositories/     # persistence interfaces + implementations
│   ├── tasks.py
│   └── uow.py
├── domain/           # pure business rules (optional but valuable for money)
│   ├── task.py
│   ├── money.py
│   └── events.py
├── models/           # SQLAlchemy persistence models
│   └── task.py
└── core/             # config, security, logging, errors
```

**Rules**

- **Routers** do HTTP: parse, validate, call a service, map results/errors to status codes. No SQL, no business rules.
- **Services** own business rules, orchestration, and the transaction boundary. No HTTP status codes.
- **Repositories** own queries. They expose methods named after business operations, not generic CRUD.
- **Models** are persistence details. Do not let `api` import `models` directly.
- **Domain** holds invariants that must hold regardless of storage or transport.
- **`core/`** holds cross-cutting concerns.

### B.2 The shape of a request

```text
HTTP request
  → router (schema validation)
    → service (business rules, unit of work)
      → repository (query/persist)
        → SQLAlchemy model + database
    ← service returns a domain result
  ← router maps to response schema
```

Every layer has one reason to change: transport, policy, persistence, or storage.

### B.3 Checkpoint

- [ ] You can describe the request flow through the layers.
- [ ] Your routers contain no SQL and no business rules.
- [ ] Your services contain no HTTP status codes.

---

## Part C — 🟡 The repository pattern

### C.1 Define intent, not CRUD

A repository hides persistence behind methods that express **business operations**:

```python
# FILE: app/repositories/tasks.py (interface)
from typing import Protocol
from uuid import UUID

from app.models.task import Task


class TaskRepository(Protocol):
    async def get(self, task_id: UUID) -> Task | None: ...

    async def list_for_owner(
        self, owner_id: UUID, *, status: str | None = None
    ) -> list[Task]: ...

    async def add(self, task: Task) -> Task: ...

    async def delete(self, task: Task) -> None: ...
```

`Protocol` gives structural typing: any object with these methods satisfies the interface, so a fake in a test needs no inheritance. Prefer this over an abstract base class unless you need shared implementation.

### C.2 A SQL implementation

```python
# FILE: app/repositories/tasks.py (implementation)
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, task_id: UUID) -> Task | None:
        return await self._session.get(Task, task_id)

    async def list_for_owner(
        self, owner_id: UUID, *, status: str | None = None
    ) -> list[Task]:
        stmt = select(Task).where(Task.owner_id == owner_id)
        if status is not None:
            stmt = stmt.where(Task.status == status)
        stmt = stmt.order_by(Task.created_at.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def add(self, task: Task) -> Task:
        self._session.add(task)
        await self._session.flush()
        return task

    async def delete(self, task: Task) -> None:
        await self._session.delete(task)
        await self._session.flush()
```

### C.3 What a repository is not

- **Not a generic `BaseRepository` with 20 methods.** That becomes a leaky abstraction every entity fights. Write specific repositories.
- **Not a place for business rules.** "A completed task cannot be reopened" belongs in the domain or service, not in `update()`.
- **Not a transaction owner by itself.** The service (via the unit of work) decides when to commit.
- **Not a wrapper around every ORM call "for purity."** Wrap queries that represent business operations; do not wrap `session.add` for its own sake.

### C.4 Why it helps

- **Testability**: a fake repository lets you test business rules without a database.
- **Replaceability**: you can change how tasks are stored without touching the service.
- **Centralized queries**: one place owns the tricky `WHERE`/`ORDER BY`/pagination logic.

### C.5 Checkpoint

- [ ] Repository methods are named after business intent.
- [ ] The interface is defined separately from the SQL implementation.
- [ ] No business rule lives in a repository.
- [ ] A test can substitute a fake repository.

---

## Part D — 🟡 Service layer and unit of work

### D.1 Put policy in one place

```python
# FILE: app/services/tasks.py
from uuid import UUID

from app.domain.task import Task
from app.repositories.tasks import TaskRepository
from app.repositories.uow import UnitOfWork
from app.core.errors import DomainError


class TaskService:
    def __init__(self, repo: TaskRepository, uow: UnitOfWork) -> None:
        self._repo = repo
        self._uow = uow

    async def create_task(
        self, owner_id: UUID, title: str, *, priority: str = "normal"
    ) -> Task:
        title = title.strip()
        if not title:
            raise DomainError("title_required", "Title must not be empty.")
        task = Task.create(owner_id=owner_id, title=title, priority=priority)
        async with self._uow:
            await self._repo.add(task)
        return task

    async def complete_task(self, task_id: UUID, owner_id: UUID) -> Task:
        task = await self._repo.get(task_id)
        if task is None or task.owner_id != owner_id:
            raise DomainError("task_not_found", "Task not found.")
        task.complete()          # invariant lives on the entity
        async with self._uow:
            await self._repo.add(task)
        return task
```

The service:

- enforces business invariants,
- coordinates repositories,
- defines the transaction boundary (`async with self._uow`),
- raises domain errors that the API maps to RFC 9457 problems (Chapter 07).

It does **not** know about HTTP, JSON, status codes, or SQL strings.

### D.2 The unit of work

The unit of work groups repository work into one transaction and commits or rolls back as a whole:

```python
# FILE: app/repositories/uow.py
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession


class UnitOfWork(Protocol):
    async def __aenter__(self) -> "UnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...


class SqlAlchemyUnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            await self._session.commit()
        else:
            await self._session.rollback()
```

**Why a unit of work instead of committing in the service?**

- One transaction boundary instead of scattered `commit()` calls.
- Rollback on any exception, automatically.
- Easy to make atomic across several repositories (future modules).
- Tests can use an in-memory or nested-transaction unit of work.

> **Rule:** only one layer commits. In this course that is the **unit of work used by the service**, never the router and never the repository.

### D.3 Checkpoint

- [ ] One layer owns the transaction boundary.
- [ ] A service failure rolls back cleanly.
- [ ] Business errors are domain errors, not HTTP exceptions.
- [ ] Repositories never commit on their own.

---

## Part E — 🟡 Dependency injection and the composition root

### E.1 Pass dependencies in

Dependency injection means a class receives its collaborators rather than constructing them:

```python
# BAD: hard-wired dependency
class TaskService:
    def __init__(self):
        self._repo = SqlTaskRepository(SessionLocal())
```

```python
# GOOD: injected dependency
class TaskService:
    def __init__(self, repo: TaskRepository, uow: UnitOfWork) -> None:
        self._repo = repo
        self._uow = uow
```

The good version can be tested with a fake repository and is independent of how the session is created.

### E.2 Compose at the edge

Wire concrete implementations in one place, using FastAPI dependencies:

```python
# FILE: app/composition.py
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.tasks import SqlTaskRepository
from app.repositories.uow import SqlAlchemyUnitOfWork
from app.services.tasks import TaskService


def get_task_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TaskService:
    return TaskService(
        repo=SqlTaskRepository(session),
        uow=SqlAlchemyUnitOfWork(session),
    )


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
```

`Depends` is a lightweight inversion-of-control container: it constructs the session, the repository, the unit of work, and the service per request, and tears them down cleanly. For larger apps a container library is optional; the **composition root** matters more than the tool.

### E.3 The composition root

Every application has exactly one place that knows the concrete implementations. That place is the composition root:

- FastAPI dependency functions (`composition.py`).
- Worker startup that builds a service.
- CLI entry points.

Business code never imports concrete infrastructure. It imports the ports. The composition root is the only file allowed to import both sides.

### E.4 Checkpoint

- [ ] Business classes receive dependencies through constructors.
- [ ] Concrete wiring lives in one composition root.
- [ ] The service can be constructed with a fake in a test.
- [ ] `Depends` is used at the boundary, not inside the domain.

---

## Part F — 🟡 Domain modelling: entities, value objects, aggregates

### F.1 Value objects

A value object is immutable and defined by its values. It makes invalid states unrepresentable:

```python
# FILE: app/domain/money.py
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Money:
    amount_cents: int
    currency: str

    def __post_init__(self) -> None:
        if self.amount_cents < 0:
            raise ValueError("Money cannot be negative")
        if len(self.currency) != 3 or not self.currency.isupper():
            raise ValueError("Currency must be a 3-letter uppercase code")

    def add(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("Cannot add different currencies")
        return Money(self.amount_cents + other.amount_cents, self.currency)

    @classmethod
    def zero(cls, currency: str) -> "Money":
        return cls(0, currency)
```

```python
# RUN IN: Any shell
from app.domain.money import Money
Money(1_050, "USD").add(Money(950, "USD"))   # Money(amount_cents=2000, currency='USD')
Money(-1, "USD")                             # ValueError
```

`frozen=True` prevents mutation; `__post_init__` enforces invariants at construction and on every new instance. There is no way to hold a negative `Money` — the type protects the rule for you.

### F.2 Entities and invariants

An entity has identity that persists across changes. Put its invariants inside it:

```python
# FILE: app/domain/task.py
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.domain.events import DomainEvent, TaskCompleted


@dataclass
class Task:
    id: UUID
    owner_id: UUID
    title: str
    status: str
    priority: str
    created_at: datetime
    events: list[DomainEvent] = field(default_factory=list)

    @classmethod
    def create(cls, owner_id: UUID, title: str, *, priority: str = "normal") -> "Task":
        if priority not in {"low", "normal", "high"}:
            raise ValueError("invalid priority")
        return cls(
            id=uuid4(),
            owner_id=owner_id,
            title=title,
            status="todo",
            priority=priority,
            created_at=datetime.now(timezone.utc),
        )

    def complete(self) -> None:
        if self.status == "done":
            raise ValueError("Task is already complete")
        self.status = "done"
        self.events.append(TaskCompleted(task_id=self.id, owner_id=self.owner_id))
```

Now "a task cannot be completed twice" is enforced in **one** place, whether it is called by an API, a worker, or a CLI.

### F.3 Aggregates

An aggregate is a cluster of objects treated as one consistency boundary, accessed only through a root. For `Order`:

- **Aggregate root**: `Order`.
- **Members**: `OrderLine`s.
- **Invariant**: the sum of line totals equals the order total; changing a line goes through the order.

Do not load and mutate aggregate members from outside. The root enforces consistency. Keep aggregates small; large aggregates lock too much and hurt concurrency.

### F.4 DDD without the ceremony

You do not need full domain-driven design:

- Use **value objects** for money, email, and identifiers.
- Use **entities** for things with identity and lifecycle.
- Use **aggregates** for invariants that must hold atomically.
- Use **ubiquitous language** so code says `Shipment`, not `ShipmentRecordDto`.
- Skip aggregates and bounded contexts where they do not pay for themselves.

### F.5 Checkpoint

- [ ] A value object prevents an invalid value at construction.
- [ ] Entity invariants live on the entity, not in routes.
- [ ] You can name an aggregate and its root.
- [ ] You are not forcing DDD everywhere.

---

## Part G — 🟡 Domain events and the outbox

### G.1 Events describe what happened

```python
# FILE: app/domain/events.py
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4


@dataclass(frozen=True)
class DomainEvent:
    event_id: UUID = uuid4()
    occurred_at: datetime = datetime.now(timezone.utc)


@dataclass(frozen=True)
class TaskCompleted(DomainEvent):
    task_id: UUID = None  # type: ignore[assignment]
    owner_id: UUID = None  # type: ignore[assignment]
```

Phrase events in the past tense: `TaskCompleted`, `OrderPlaced`, `PaymentCaptured`. They are facts, not commands.

### G.2 Publish through the outbox, not dual writes

Writing the row and publishing the event in two separate transactions creates drift: one succeeds and the other fails. Chapter 10 solved this with the **transactional outbox**:

1. In the same transaction as the business write, insert an `outbox_events` row.
2. A relay polls the outbox and publishes to the broker/topic.
3. Consumers are idempotent (dedupe by `event_id`).

```python
# service sketch: write task + outbox atomically
async with self._uow:
    await self._repo.add(task)
    await self._outbox.add(task.events)   # same transaction
```

If you cannot write the event in the same transaction, you have a distributed write and must compensate. Do not paper over it with a `try/except publish`.

### G.3 Keep domain events pure

The domain records **what happened**. Infrastructure delivers it. Do not import the Redis client into `Task.complete()`. The service or a dispatcher translates domain events into outbox rows, and the worker (Chapter 10) delivers them.

### G.4 Checkpoint

- [ ] Events are past-tense and describe facts.
- [ ] Events are written to the outbox in the same transaction as the change.
- [ ] Consumers dedupe by event ID.
- [ ] The domain does not import a broker client.

---

## Part H — 🟡 The modular monolith and enforced boundaries

### H.1 One deployable, strong modules

The modular monolith is the recommended default (D6, and Chapter 19's P5):

```text
app/
├── modules/
│   ├── identity/
│   │   ├── api.py          # HTTP routes (public)
│   │   ├── service.py      # public: other modules may call this
│   │   ├── repository.py   # private
│   │   └── models.py       # private
│   ├── tasks/
│   │   ├── api.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   └── models.py
│   ├── payments/
│   │   ├── api.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   └── models.py
│   └── shared/
│       ├── db.py
│       └── events.py
└── composition.py
```

**Rules**

- A module exposes a small public API (`service.py` and maybe `schemas.py`).
- Other modules **must not** import another module's `models` or `repository`.
- Cross-module communication goes through the public service or an event.
- Each module owns its tables; no cross-module joins in queries.

### H.2 Enforce boundaries in CI

Conventions rot. Make the boundary executable with `import-linter`:

```ini
# FILE: pyproject.toml (addition)
[tool.importlinter]
root_package = "app"

[[tool.importlinter.contracts]]
name = "Domain has no infrastructure imports"
type = "forbidden"
source_modules = ["app.domain"]
forbidden_modules = [
  "app.api",
  "app.repositories",
  "app.models",
  "fastapi",
  "sqlalchemy",
]

[[tool.importlinter.contracts]]
name = "Modules do not import each other's internals"
type = "forbidden"
source_modules = ["app.modules.tasks"]
forbidden_modules = ["app.modules.identity.models", "app.modules.identity.repository"]

[[tool.importlinter.contracts]]
name = "Layered architecture"
type = "layers"
layers = [
  "app.api",
  "app.services",
  "app.repositories",
  "app.models",
]
```

```bash
# RUN IN: Any shell
uv run lint-imports
```

**Expected output** (shape):

```text
=============
Import Linter
=============
---------
Contracts
---------
Analyzed 42 files, 128 dependencies.
Domain has no infrastructure imports    KEPT
Modules do not import each other's internals   KEPT
Layered architecture                     KEPT
Contracts: 3 kept, 0 broken.
```

If someone imports `sqlalchemy` into `app.domain`, the contract breaks and CI fails. That is a boundary with teeth.

### H.3 When a module should be its own service

Only when you have a concrete trigger:

- **Independent scaling**: one module's load dwarfs the rest.
- **Independent deployment**: a separate team ships on its own cadence.
- **Different data store**: a genuinely different access pattern (search, time series).
- **Fault isolation**: a critical path must survive another module's failure.
- **Compliance**: data or access boundaries require physical separation.

If none apply, keep it a module. You get clear boundaries without network calls, distributed transactions, and multiple on-call rotations.

### H.4 Checkpoint

- [ ] Modules expose only a public service/schemas.
- [ ] No module imports another module's models or repositories.
- [ ] `import-linter` runs in CI and fails on a violation.
- [ ] You can state a trigger that would justify extraction.

---

## Part I — 🟡 Architecture tests

### I.1 Rules as tests

Boundary checks are tests. Besides `import-linter`, write targeted tests for the rules that matter:

```python
# FILE: tests/test_architecture.py
import ast
from pathlib import Path

FORBIDDEN = {"sqlalchemy", "fastapi", "redis"}


def test_domain_has_no_infrastructure_imports() -> None:
    domain = Path("app/domain")
    offenders: list[str] = []
    for path in domain.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [(node.module or "").split(".")[0]]
            else:
                continue
            for name in names:
                if name in FORBIDDEN:
                    offenders.append(f"{path}: imports {name}")
    assert offenders == [], offenders
```

Run it like any test:

```bash
# RUN IN: Any shell
uv run pytest tests/test_architecture.py -q
```

### I.2 What to test

- Domain independence (no framework imports).
- No cross-module internal imports.
- Services do not import `app.api`.
- Repositories do not import `app.api`.
- The composition root is the only file importing both ports and adapters.

These rules are cheap to check and expensive to fix after they rot.

### I.3 Checkpoint

- [ ] Architecture rules run in CI.
- [ ] A deliberate violation fails the build.
- [ ] The tests are fast (no database).
- [ ] The rules are documented next to the code.

---

## Part J — 🟡 Architecture Decision Records (ADRs)

### J.1 Record the "why"

An ADR is a short, dated Markdown file that captures one decision, the context, the options, the choice, and the consequences. It is immutable: you supersede it with a new ADR rather than editing history.

```markdown
# FILE: docs/adr/0001-modular-monolith-first.md
# 1. Build the order system as a modular monolith first

- Status: Accepted
- Date: 2026-12-13
- Deciders: backend team, engineering manager

## Context
We need Orders, Payments, Inventory, and Notifications. One team owns the
codebase. Traffic is moderate and predictable. We have no platform team to
operate a service mesh.

## Options
1. Microservices from day one.
2. Modular monolith with strict module boundaries.
3. Traditional layered monolith without module boundaries.

## Decision
Option 2. One deployable with modules that expose a public service and own
their tables, enforced by import-linter.

## Consequences
- Positive: single deploy, simple local dev, boundaries can be extracted later.
- Negative: one deploy blast radius; we must invest in architecture tests.
- Follow-up: extract Notifications first if independent scaling is needed.
- Revisit: when a module needs an independent deploy cadence or data store.

## Supersedes
None.
```

### J.2 When to write one

- Choosing a database, broker, or framework.
- Setting a boundary or module policy.
- Accepting a trade-off (synchronous vs asynchronous).
- Changing an earlier decision (supersede, do not rewrite).

ADRs prevent the classic meeting where the team re-argues a decision nobody remembers making.

### J.3 Checkpoint

- [ ] Every significant decision has an ADR.
- [ ] ADRs are immutable and superseded, not edited.
- [ ] Each ADR lists consequences and a revisit trigger.
- [ ] ADRs live next to the code.

---

## Part K — 🟡 Patterns and microservices trade-offs

### K.1 Patterns you will actually use

| Pattern | Problem it solves | Example |
|---|---|---|
| **Factory** | Complex creation by type | choose a payment provider |
| **Strategy** | Swap algorithms | pricing/tax calculators |
| **Adapter** | Wrap a third-party API | `StripeAdapter`, `S3Storage` |
| **Observer** | React to events | domain-event subscribers |
| **Decorator** | Add behavior without editing | caching, retries, auth |
| **Unit of Work** | One transaction across repositories | checkout |
| **Circuit breaker** | Stop calling a failing dependency | payment gateway |
| **Outbox** | Reliable event publishing | order events |
| **Saga** | Distributed workflow with compensation | order → payment → stock |

Patterns are **vocabulary for trade-offs**, not collectibles. Introduce one when it removes a real, recurring pain. A pattern added "for the future" is complexity with no current justification.

### K.2 Microservices: what they cost

**They help when:**

- workloads need independent scaling;
- separate teams need independent deploys;
- a component needs fault isolation;
- a component genuinely needs a different data store.

**They cost:**

- network latency and partial failure on every call;
- distributed transactions and eventual consistency;
- service discovery, gateways, tracing, and retries;
- multiple deployments, databases, and on-call rotations;
- much harder local development and testing.

**Service boundary heuristics**

- Align with **business capabilities** (Orders, Payments, Inventory).
- **Own your data**: no shared database tables across services.
- Communicate through APIs or events, never direct DB access.
- Small enough to own, large enough to be useful.

### K.3 Avoid the distributed monolith

A distributed monolith is the worst of both worlds: microservice operational complexity with monolith coupling. Signs:

- services share tables;
- a single request synchronously calls six services in a chain;
- a change requires deploying many services together;
- one service's outage takes down the rest.

**Boundaries first, deployment split second.** A clean modular monolith can be extracted into services later; a tangled set of microservices rarely untangles.

### K.4 Extracting a service safely (strangler fig)

1. **Modularize** the monolith: boundaries, public services, no cross-module DB access.
2. Pick a **low-risk, high-value seam** (for example, Notifications).
3. Define an **API or event contract** and a separate data store.
4. Run **both paths** temporarily and compare behavior (shadow reads).
5. **Move data ownership** and cut reads over.
6. **Delete the old path**.
7. Repeat only when justified.

Do not split by technical layer ("the database service", "the auth service") unless it is genuinely a business capability. Split by business boundary.

### K.5 Checkpoint

- [ ] You can name a pattern's problem before adopting it.
- [ ] You can list three microservice costs and a mitigation.
- [ ] You can describe a safe extraction order.
- [ ] You can recognize a distributed monolith.

---

## When to use / when not to

**Use layered architecture when:**
- business rules are growing and duplicated across handlers;
- you need to test logic without a database.

**Add a domain layer when:**
- money, identity, or invariants must be protected;
- the same rule is enforced in several places.

**Use repositories when:**
- queries represent business operations and you want them centralized and fakeable.

**Use a modular monolith when:**
- one team owns the system and you want clear boundaries without distributed systems.

**Split into services when:**
- a concrete scaling, ownership, deployment, or data-store trigger exists.

**Do not:**
- apply full clean architecture to a three-endpoint prototype;
- build a generic `BaseRepository` with 20 methods;
- put business rules in routers or repositories;
- commit in multiple layers;
- import `sqlalchemy` into the domain;
- extract microservices because they are fashionable;
- create a distributed monolith by sharing tables.

## Production considerations

- **Enforce boundaries in CI** so they do not decay; `import-linter` plus architecture tests.
- **One transaction boundary** per use case; avoid nested commits.
- **Idempotent events** via the outbox and dedupe; consumers must tolerate redelivery.
- **Keep aggregates small** to reduce lock contention under concurrency.
- **Version public service APIs** (module interfaces) as carefully as HTTP APIs.
- **Measure module coupling** and review it; a growing dependency fan-out predicts pain.
- **Document decisions as ADRs** so the next engineer inherits the reasoning.
- **Test the composition root** so wiring errors fail fast at startup, not in production.
- **Prefer composition over inheritance** for behavior variants; strategies and decorators age better than deep hierarchies.

## Security notes

- **Boundaries are also trust boundaries.** Do not let a public module reach into another module's private data to bypass an authorization check.
- **Authorization belongs in the service layer**, next to the business rule it protects, not only in the router.
- **Domain invariants protect business correctness.** A `Money` object that rejects invalid amounts/currencies prevents invalid domain states and arithmetic mistakes. It does not prevent SQL injection. Use parameterized queries/bound SQL parameters so untrusted input is never parsed as SQL code.
- **ADRs can contain sensitive trade-offs.** Avoid storing secrets, credentials, or vendor keys in them.
- **Repository interfaces must not hide authorization.** Passing a `tenant_id` into a query is not a substitute for verifying the caller may act on that tenant.
- **Composition root is privileged.** It wires credentials; keep it out of request handlers and out of the domain.
- **Logs and errors from the domain** must not leak internal queries or personal data; map domain errors to safe problem responses (Chapter 07).

## Common errors and fixes

### 1. `ImportError: cannot import name 'SqlTaskRepository' from partially initialized module (most likely due to a circular import)`

**Symptom:** the app fails at import time after moving code into layers.

**Cause:** two layers import each other, often the service importing the router or the model importing the service.

**Fix:** enforce the dependency rule. Services import ports/domain, not `api`. Wire the concrete implementation in the composition root. Let `import-linter` find the cycle.

### 2. Business logic still duplicated after the refactor

**Symptom:** the same rule exists in a route and a service.

**Cause:** the refactor moved code but did not delete the old path.

**Fix:** delete the route-level rule, route through the service only, and add a test that exercises the rule through the service.

### 3. `InvalidRequestError: This session is in 'committed' state`

**Symptom:** a second operation fails after an earlier commit.

**Cause:** committing in multiple layers, or a repository committing mid-service.

**Fix:** only the unit of work commits, once per use case. Repositories `flush()`; services call the unit of work.

### 4. Tests need a database for trivial logic

**Symptom:** domain tests take seconds and need PostgreSQL.

**Cause:** the domain imports SQLAlchemy models or the service constructs a real repository.

**Fix:** keep the domain framework-free, define a repository protocol, inject a fake, and test the pure rule without infrastructure.

### 5. `import-linter` contract breaks on a legitimate shared type

**Symptom:** CI fails because a module imports another module's enum.

**Cause:** the shared type lives inside a module instead of `shared/`.

**Fix:** move genuinely shared types to `app/modules/shared/`, or communicate through a public service instead of reaching into internals.

### 6. A `BaseRepository` keeps growing

**Symptom:** every entity forces awkward methods onto a generic repository.

**Cause:** a leaky generic abstraction.

**Fix:** write specific repositories with intention-revealing methods; share helpers, not a giant base interface.

### 7. Domain event published but the database rolled back

**Symptom:** consumers react to an event that never committed.

**Cause:** publishing before the transaction commits (dual write).

**Fix:** write the event to the outbox inside the same transaction; relay after commit with idempotent consumers.

### 8. Microservices extracted too early

**Symptom:** every change requires deploying several services; latency and incidents rise.

**Cause:** boundaries were unclear, so services call each other synchronously and share tables.

**Fix:** merge back into a modular monolith, draw boundaries, then extract one seam at a time behind a contract.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — Move a rule into a service (time-box: 45 minutes)

Take "a task cannot be completed twice" out of a route and into a `TaskService`. Add a unit test with a fake repository that proves a second completion raises a domain error.

<details><summary>Hint 1 — direction</summary>
Create the entity method `Task.complete()` that raises on an already-done task, and a service method that loads, calls it, and commits through a unit of work.
</details>

<details><summary>Hint 2 — specific approach</summary>
Inject a fake repository that returns the same task on each `get`. Call `complete_task` twice and assert the second call raises. No database needed.
</details>

<details><summary>Full solution</summary>

```python
# app/domain/task.py (excerpt)
def complete(self) -> None:
    if self.status == "done":
        raise ValueError("Task is already complete")
    self.status = "done"


# tests/test_task_service.py
import pytest
from app.services.tasks import TaskService
from app.domain.task import Task
from app.core.errors import DomainError


class FakeRepo:
    def __init__(self, task): self.task = task
    async def get(self, task_id): return self.task
    async def add(self, task): self.task = task; return task


class FakeUoW:
    async def __aenter__(self): return self
    async def __aexit__(self, *exc): return None


async def test_double_complete_raises():
    task = Task.create(owner_id=__import__("uuid").uuid4(), title="x")
    service = TaskService(FakeRepo(task), FakeUoW())
    await service.complete_task(task.id, task.owner_id)
    with pytest.raises(DomainError):
        await service.complete_task(task.id, task.owner_id)
```

**Expected output:** the test passes without a database and the second completion is rejected. **Runs pure Python.**

**Common wrong turns:** leaving the old route rule in place, and testing through HTTP instead of the service.
</details>

### Exercise 2 — Value object for money (time-box: 30 minutes)

Implement `Money` so a negative amount or a wrong currency code cannot be constructed. Add `add` with a same-currency check and prove it with three assertions.

<details><summary>Hint 1 — direction</summary>
Use a frozen dataclass with `__post_init__` validation. `add` must reject mismatched currencies.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `slots=True`; validate `amount_cents >= 0` and a three-letter uppercase `currency`. Test construction, valid addition, and both invalid cases.
</details>

<details><summary>Full solution</summary>

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Money:
    amount_cents: int
    currency: str

    def __post_init__(self):
        if self.amount_cents < 0:
            raise ValueError("Money cannot be negative")
        if len(self.currency) != 3 or not self.currency.isupper():
            raise ValueError("Currency must be a 3-letter uppercase code")

    def add(self, other):
        if self.currency != other.currency:
            raise ValueError("Cannot add different currencies")
        return Money(self.amount_cents + other.amount_cents, self.currency)
```

**Expected output:** `Money(100,"USD").add(Money(50,"USD"))` yields `Money(150,"USD")`; negative amounts and mixed currencies raise `ValueError`. **Runs pure Python.**

**Common wrong turns:** mutable dataclass, integer cents mixed with floats, and validating only on `add` instead of construction.
</details>

### Exercise 3 — Repository interface and fake (time-box: 45 minutes)

Define `TaskRepository` as a `Protocol`, implement `SqlTaskRepository`, and build a fake used by a service test. Prove the service works with both without changing service code.

<details><summary>Hint 1 — direction</summary>
The protocol has `get`, `list_for_owner`, `add`, and `delete`. The fake stores tasks in a dict.
</details>

<details><summary>Hint 2 — specific approach</summary>
Type-hint the service against the protocol. The SQL implementation takes an `AsyncSession`; the fake takes no DB. Run the same service test with the fake.
</details>

<details><summary>Full solution</summary>
Use Parts C.1–C.2 and D.1. The service depends on `TaskRepository`, not `SqlTaskRepository`.

```python
class FakeTaskRepo:
    def __init__(self): self.items = {}
    async def get(self, task_id): return self.items.get(task_id)
    async def list_for_owner(self, owner_id, *, status=None):
        return [t for t in self.items.values() if t.owner_id == owner_id]
    async def add(self, task): self.items[task.id] = task; return task
    async def delete(self, task): self.items.pop(task.id, None)
```

**Expected output:** the same service test passes with the fake and, separately, against PostgreSQL. **Fake runs pure Python; SQL path NOT YET RUN.**

**Common wrong turns:** typing the service against the concrete class, and putting SQL in the service.
</details>

### Exercise 4 — Unit of work and transaction boundary (time-box: 40 minutes)

Show that a service exception rolls back and that a success commits exactly once. Count commits in a fake unit of work.

<details><summary>Hint 1 — direction</summary>
The unit of work commits only in `__aexit__` when there is no exception; otherwise it rolls back.
</details>

<details><summary>Hint 2 — specific approach</summary>
Instrument a fake unit of work with commit/rollback counters. Run a success and a failure through the service and assert the counters.
</details>

<details><summary>Full solution</summary>

```python
class CountingUoW:
    def __init__(self): self.commits = 0; self.rollbacks = 0
    async def __aenter__(self): return self
    async def __aexit__(self, exc_type, exc, tb):
        if exc_type is None: self.commits += 1
        else: self.rollbacks += 1
```

**Expected output:** success → `commits == 1, rollbacks == 0`; failure → `commits == 0, rollbacks == 1`. **Runs pure Python.**

**Common wrong turns:** committing inside the repository, and swallowing exceptions so the rollback never happens.
</details>

### Exercise 5 — Enforce a boundary with import-linter (time-box: 40 minutes)

Add an `import-linter` contract that forbids `sqlalchemy`, `fastapi`, and `redis` in `app.domain`. Prove it passes, then add a temporary forbidden import and prove it fails.

<details><summary>Hint 1 — direction</summary>
Configure `[tool.importlinter]` in `pyproject.toml` with a `forbidden` contract. Run `uv run lint-imports`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Add `from sqlalchemy import select` inside a domain module, run the checker, confirm `BROKEN`, then remove it.
</details>

<details><summary>Full solution</summary>

```ini
[tool.importlinter]
root_package = "app"

[[tool.importlinter.contracts]]
name = "Domain has no infrastructure imports"
type = "forbidden"
source_modules = ["app.domain"]
forbidden_modules = ["fastapi", "sqlalchemy", "redis"]
```

```bash
# RUN IN: Any shell
uv run lint-imports
```

**Expected output:** `Domain has no infrastructure imports KEPT`; after adding a forbidden import, `BROKEN` and a non-zero exit code. **Depends on import-linter install; the pure-Python AST test in Part I can substitute if the tool is unavailable.**

**Common wrong turns:** checking only at runtime, and excluding the exact modules that violate the rule.
</details>

### Exercise 6 — Write an ADR (time-box: 35 minutes)

Write `docs/adr/0002-layered-architecture.md` recording the decision to adopt layered architecture, the options you rejected, the consequences, and a revisit trigger.

<details><summary>Hint 1 — direction</summary>
Follow the template in Part J.1: status, context, options, decision, consequences, revisit trigger.
</details>

<details><summary>Hint 2 — specific approach</summary>
Name the pain (duplicated rules, DB-coupled tests) and the alternative (full clean architecture) you rejected as too much ceremony for now.
</details>

<details><summary>Full solution</summary>

```markdown
# 2. Adopt layered architecture with an optional domain layer

- Status: Accepted
- Date: 2026-12-13

## Context
Business rules are duplicated across routes and tests need a database.

## Options
1. Keep the current handler-centric code.
2. Layered architecture (api/services/repositories/domain).
3. Full clean architecture with use-case classes and mappers.

## Decision
Option 2. It removes the duplication and enables fake-based tests without the
mapping overhead of Option 3.

## Consequences
- Positive: testable rules, centralized queries, clear transaction boundary.
- Negative: more files and a composition root to maintain.
- Revisit when a second delivery mechanism (CLI, worker) needs the same rules;
  a use-case layer may then be worth the extra mapping.
```

**Expected output:** a complete ADR with options, consequences, and a revisit trigger. **Runs as a document; no infrastructure needed.**

**Common wrong turns:** writing an ADR that only says "we chose X" without consequences or a revisit trigger.
</details>

### Exercise 7 — Recognize a distributed monolith (time-box: 30 minutes)

Review a hypothetical "microservices" design that shares one database, calls six services synchronously per request, and deploys all services together. List the symptoms, the costs, and a safer first step.

<details><summary>Hint 1 — direction</summary>
Use the symptoms in Part K.3. The safe first step is to merge into a modular monolith and draw boundaries.
</details>

<details><summary>Hint 2 — specific approach</summary>
Map each symptom to a cost (coupling, latency, blast radius) and recommend modules with public services and one deploy before any extraction.
</details>

<details><summary>Full solution</summary>
Symptoms: shared tables, synchronous chain, deploy-together coupling. Costs: one outage takes all down, latency adds up, no independent scaling benefit. Safer first step: consolidate to a modular monolith with owned tables and `import-linter` boundaries, then extract one low-risk seam behind a contract.

**Expected output:** a written diagnosis and a concrete first step. **Runs as an analysis; no infrastructure needed.**

**Common wrong turns:** proposing "add a message queue" without fixing the shared-database coupling.
</details>

## Active recall

Answer before opening the details.

**Basic (1–5)**

<details><summary>1. What is the dependency rule?</summary>
Source-code dependencies point inward: the domain depends on nothing external; outer layers (API, repositories, infrastructure) depend on the inner domain and ports.
</details>

<details><summary>2. What does each layer own?</summary>
API: HTTP. Services: business rules and transaction boundaries. Repositories: queries. Models: persistence. Domain: invariants. Core: cross-cutting concerns. Composition root: wiring.
</details>

<details><summary>3. What is a repository?</summary>
Persistence behind an intention-revealing interface (for example `list_for_owner`), so business code is testable and storage is replaceable.
</details>

<details><summary>4. What is a unit of work?</summary>
One transaction boundary across repositories that commits on success and rolls back on failure.
</details>

<details><summary>5. What is a value object?</summary>
An immutable object defined by its values that enforces its invariants at construction (for example `Money`).
</details>

**Conceptual (6–10)**

<details><summary>6. Why should only one layer commit?</summary>
Scattered commits break atomicity and make rollback unpredictable. One unit of work per use case gives a single, correct transaction boundary.
</details>

<details><summary>7. Why is a modular monolith the recommended default?</summary>
It gives most boundary benefits (clear modules, independent reasoning) with one deployable, avoiding network latency, distributed transactions, and multiple on-call rotations.
</details>

<details><summary>8. What makes a good module boundary?</summary>
It aligns with a business capability, owns its data, exposes a small public service, and forbids other modules from importing its internals.
</details>

<details><summary>9. Why enforce architecture with tests?</summary>
Conventions decay. An executable rule (`import-linter`, AST tests) fails CI when someone crosses a boundary, so the design survives turnover and deadlines.
</details>

<details><summary>10. What is a distributed monolith?</summary>
Separately deployed services that are tightly coupled (shared tables, synchronous chains, deploy-together), getting microservice costs without benefits.
</details>

**Coding (11–13)**

<details><summary>11. How do you inject dependencies into a service?</summary>
Pass them through the constructor (`TaskService(repo, uow)`), then construct the concrete instances in the composition root or a FastAPI dependency function.
</details>

<details><summary>12. How do you record a domain event reliably?</summary>
Write it to the outbox in the same transaction as the business change, then relay it to consumers who dedupe by event ID.
</details>

<details><summary>13. How do you make an invalid value unrepresentable?</summary>
Put validation in `__post_init__` of a frozen dataclass (or a custom `__new__`/factory) so every instance is valid by construction.
</details>

**Real-world scenario (14–15)**

<details><summary>14. A feature needs "a task cannot be completed twice" in three places. Where does the rule go?</summary>
On the entity (`Task.complete()`), enforced by the service and reused by API, worker, and CLI. One rule, one place, tested once.
</details>

<details><summary>15. Orders are getting slow while payments are fine. Do you extract a microservice?</summary>
Only if independent scaling is the real trigger and boundaries are clean. First confirm it is a query/index/pool problem (Chapters 15–16), then extract the Orders seam behind a contract; do not split because of one slow query.
</details>

**Explain it to a child (16)**

<details><summary>16. Explain architecture <span aria-hidden="true">🧸</span></summary>
Architecture is how you organize a big Lego build. If every brick is glued to every other brick, changing one thing breaks everything. Good architecture puts related bricks in modules with clear connections, so you can replace a wall without demolishing the whole house.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Move one business rule from a route into a service; write the test. |
| **Day 3** | Define a repository protocol and a fake; run the service test without a DB. |
| **Day 7** | Implement a value object with invariants; add three assertions. |
| **Day 14** | Add `import-linter` contracts and break one on purpose. |
| **Day 30** | Write an ADR for a real decision and list its consequences. |
| **Day 60** | Map your project into modules, enforce boundaries, and plan one safe extraction. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 18-001 | Dependency rule | Source dependencies point inward to the domain |
| 18-002 | Layered architecture | Group code by responsibility: api/services/repositories/models |
| 18-003 | Clean architecture | Concentric layers with a framework-free core |
| 18-004 | Ports and adapters | Business core behind interfaces with infrastructure adapters |
| 18-005 | Repository | Persistence behind an intention-revealing interface |
| 18-006 | Unit of work | One transaction across repositories |
| 18-007 | Composition root | The single place that wires concrete implementations |
| 18-008 | Dependency injection | Pass collaborators in instead of constructing them |
| 18-009 | Inversion of control | The framework/container supplies dependencies |
| 18-010 | Entity | Object whose identity persists across changes |
| 18-011 | Value object | Immutable object defined by its values and invariants |
| 18-012 | Aggregate | Consistency boundary accessed through a root |
| 18-013 | Domain event | A past-tense fact that something happened |
| 18-014 | Bounded context | A model valid within a boundary |
| 18-015 | Modular monolith | One deployable with strong internal module boundaries |
| 18-016 | Architecture test | An executable boundary rule enforced in CI |
| 18-017 | ADR | Architecture Decision Record capturing why |
| 18-018 | Anemic model | Data-only object with logic living elsewhere |
| 18-019 | Distributed monolith | Separately deployed but tightly coupled services |
| 18-020 | Strangler fig | Replace a monolith incrementally seam by seam |

Deck export: [`book/revision/18-advanced-architecture.tsv`](revision/18-advanced-architecture.tsv).

## Quick reference

### The layers

| Layer | Owns | Must not |
|---|---|---|
| Domain | invariants, value objects | import frameworks |
| Services | business rules, transaction boundary | know HTTP status codes |
| Repositories | queries | commit, hold business rules |
| API | HTTP, validation, mapping | contain SQL or rules |
| Composition root | wiring | be imported by the domain |

### Boundary rules to enforce

- [ ] Domain imports only the standard library.
- [ ] No module imports another module's `models` or `repository`.
- [ ] Only the unit of work commits.
- [ ] Only the composition root wires ports to adapters.
- [ ] `import-linter` and architecture tests run in CI.

### ADR checklist

- [ ] Status, date, deciders.
- [ ] Context and the problem.
- [ ] Options considered.
- [ ] Decision and rationale.
- [ ] Positive and negative consequences.
- [ ] Revisit trigger; supersedes/superseded-by.

### Pattern selection

| Smell | Consider |
|---|---|
| complex creation by type | Factory |
| swap an algorithm | Strategy |
| wrap a third-party API | Adapter |
| react to something that happened | Observer + events |
| add behavior around a call | Decorator |
| many repositories, one transaction | Unit of Work |
| failing dependency | Circuit breaker |
| reliable event publishing | Outbox |
| multi-step distributed workflow | Saga |

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Martin Fowler — PresentationDomainDataLayering](https://martinfowler.com/bliki/PresentationDomainDataLayering.html) | Layering basics | The default structure | 🟢 |
| [Martin Fowler — Repository](https://martinfowler.com/eaaCatalog/repository.html) | Repository pattern | The original intent | 🟡 |
| [Martin Fowler — Unit of Work](https://martinfowler.com/eaaCatalog/unitOfWork.html) | Transaction boundary | The commit model | 🟡 |
| [Cosmic Python](https://www.cosmicpython.com/) | Architecture patterns with Python | Repositories, UoW, events in Python | 🟡 |
| [Architecture Patterns with Python (O'Reilly)](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/) | Patterns in depth | The book behind Cosmic Python | 🟡 |
| [Clean Architecture — Robert C. Martin](https://www.oreilly.com/library/view/clean-architecture-a/9780134494272/) | The dependency rule | Canonical reference | 🟡 |
| [Hexagonal architecture — Alistair Cockburn](https://alistair.cockburn.us/hexagonal-architecture/) | Ports and adapters | Why the core is isolated | 🟡 |
| [Martin Fowler — Microservices](https://martinfowler.com/articles/microservices.html) | Microservice trade-offs | Costs and benefits | 🟡 |
| [microservices.io — Patterns](https://microservices.io/patterns/) | Saga, outbox, gateway | Pattern catalog | 🟡 |
| [import-linter documentation](https://import-linter.readthedocs.io/) | Import contracts | Enforcing boundaries | 🟢 |
| [Microsoft — Architecture styles](https://learn.microsoft.com/en-us/azure/architecture/guide/architecture-styles/) | N-tier, microservices, modular | Comparison | 🟢 |
| [AWS — Modular monolith](https://docs.aws.amazon.com/prescriptive-guidance/latest/modular-monoliths/) | Modular monolith guidance | Practical default | 🟡 |
| [ADRs — Michael Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) | Recording decisions | ADR origin | 🟢 |
| [adr.github.io](https://adr.github.io/) | ADR templates and tooling | Standard formats | 🟢 |
| [12 Factor App](https://12factor.net/) | Operational architecture | Config, statelessness | 🟢 |
| [Domain-Driven Design — Eric Evans](https://www.domainlanguage.com/ddd/) | DDD fundamentals | Vocabulary source | 🟡 |
| [Vaughn Vernon — Effective Aggregate Design](https://www.dddcommunity.org/library/vernon_2011/) | Aggregate boundaries | Small-aggregate guidance | 🟡 |
| [Google — API design guide](https://cloud.google.com/apis/design) | Interface design | Stable public surfaces | 🟡 |
| [Martin Fowler — Strangler Fig](https://martinfowler.com/bliki/StranglerFigApplication.html) | Incremental replacement | Safe migration | 🟢 |
| [Sam Newman — Monolith to Microservices](https://samnewman.io/books/monolith-to-microservices/) | Extraction strategies | Not splitting too early | 🟡 |

## Next

Chapter 19 moves from code architecture to **system design and distributed systems**: the seven-step design framework, back-of-the-envelope estimation, load balancing, caching and rate limiting at scale, backpressure and graceful degradation, CAP/PACELC and consistency models, sagas and compensation, and the URL shortener, news feed, chat, checkout, and distributed-order-processing case studies. Architecture keeps one codebase changeable; system design keeps many services understandable.
