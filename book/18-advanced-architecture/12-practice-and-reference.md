# 18.12 — Practice and Reference

Consolidate architecture decisions, troubleshooting, exercises, recall, flashcards, and resources.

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

Deck export: [`book/revision/18-advanced-architecture.tsv`](../revision/18-advanced-architecture.tsv).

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
