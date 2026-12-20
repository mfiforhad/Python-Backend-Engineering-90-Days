# 18.6 — Domain Modelling

Model value objects, entities, invariants, aggregates, and practical DDD boundaries.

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
