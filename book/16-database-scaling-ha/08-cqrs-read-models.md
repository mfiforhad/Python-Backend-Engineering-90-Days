# 16.8 — CQRS Read Models

Build projections with explicit consistency and idempotency rules, and understand when CQRS is unnecessary.

## Part H — 🟡 CQRS read models

### H.1 Separate the read shape from the write shape

The write model is normalized and enforces invariants. Dashboards often need a cheap aggregate:

```sql
-- RUN IN: psql
CREATE TABLE task_stats (
  owner_id   uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  total      integer NOT NULL DEFAULT 0,
  todo       integer NOT NULL DEFAULT 0,
  done       integer NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now(),
  last_event_id uuid
);
```

A projection updates `task_stats` from the outbox events created in Chapter 10, inside the worker:

```python
# FILE: app/services/projections.py (shape)
async def apply_task_event(db: AsyncSession, event) -> None:
    if await already_applied(db, event.id):
        return
    await db.execute(
        text(
            "INSERT INTO task_stats (owner_id, total, todo, done, updated_at, last_event_id) "
            "VALUES (:owner, 1, :todo, :done, now(), :event) "
            "ON CONFLICT (owner_id) DO UPDATE SET "
            "  total = task_stats.total + 1, "
            "  todo = task_stats.todo + EXCLUDED.todo, "
            "  done = task_stats.done + EXCLUDED.done, "
            "  updated_at = now(), "
            "  last_event_id = EXCLUDED.last_event_id"
        ),
        {
            "owner": event.payload["owner_id"],
            "todo": 1 if event.payload["status"] == "todo" else 0,
            "done": 1 if event.payload["status"] == "done" else 0,
            "event": event.id,
        },
    )
    await mark_applied(db, event.id)
```

### H.2 Correctness rules

- **Idempotent application**: retries happen; `last_event_id` plus a processed-events table prevents double counting.
- **Ordered per key**: process events for one aggregate in order, or include a version and ignore stale updates.
- **Outbox, not dual writes**: writing the row and the projection in separate transactions creates drift. Publish from the outbox (Chapter 10).
- **Lag is a product decision**: a dashboard 5 seconds stale is fine; a balance is not.
- **Rebuildable**: you must be able to drop the projection and replay from the source. If you cannot replay, it is not a projection; it is a second source of truth.

### H.3 When not to use CQRS

- One read shape, no aggregate cost: a plain query or materialized view is enough.
- Strong consistency is required and the read model cannot be version-checked.
- The team cannot operate two models and their reconciliation.

A materialized view refreshed on a schedule is a simpler read model for some dashboards; PostgreSQL full-text search (Chapter 11) and CQRS are both derived views with the same warning: **the primary remains the record.**

### H.4 Checkpoint

- [ ] The projection is built from outbox events, not dual writes.
- [ ] Application is idempotent and ordered per key.
- [ ] Lag is measured and bounded by product need.
- [ ] A rebuild path exists and has been run.

---
