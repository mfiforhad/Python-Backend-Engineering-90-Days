from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    event_id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

@dataclass(frozen=True)
class TaskCompleted(DomainEvent):
    task_id: UUID
    owner_id: UUID

a = TaskCompleted(task_id=uuid4(), owner_id=uuid4())
b = TaskCompleted(task_id=uuid4(), owner_id=uuid4())
assert a.event_id != b.event_id, "event_id must be unique per instance"
assert a.occurred_at.tzinfo is not None, "occurred_at must be timezone-aware"
assert a.occurred_at.utcoffset() == timezone.utc.utcoffset(None)
print("event_a:", a.event_id, a.occurred_at.isoformat())
print("event_b:", b.event_id, b.occurred_at.isoformat())
print("unique_ids=", a.event_id != b.event_id, "tz_aware=", a.occurred_at.tzinfo is not None)
