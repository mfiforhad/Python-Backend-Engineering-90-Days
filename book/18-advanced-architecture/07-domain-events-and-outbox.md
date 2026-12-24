# 18.7 — Domain Events and Outbox

Record business events atomically and publish them without dual writes.

## Part G — 🟡 Domain events and the outbox

### G.1 Events describe what happened

```python
# FILE: app/domain/events.py
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4


@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    # Generate a fresh identity and timestamp for every event instance.
    event_id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class TaskCompleted(DomainEvent):
    task_id: UUID
    owner_id: UUID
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
