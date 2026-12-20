# 10.4 — Transactional Outbox

Solve the dual-write problem by recording business state and events atomically, then relaying with leases.

## Part D — The transactional outbox

### D.1 The dual-write problem

After an import succeeds, you want to tell another system (email, webhook, analytics). The naive version writes twice:

```python
await db.commit()          # task rows
await send_email(...)      # another system
```

If the email call fails, the database is already committed but the email is lost. If you send first and the commit fails, the email describes work that never happened. Two systems, no shared transaction.

The outbox pattern fixes this with one rule: **write the event in the same transaction as the business change.** A separate relay delivers it later.

### D.2 The outbox table

Create `app/models/outbox.py`:

```python
# app/models/outbox.py
class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (
        Index(
            "ix_outbox_claim",
            "processed_at",
            "dead_at",
            "available_at",
            "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    topic: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(String(100))
    dead_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

The same migration as Part C creates the table and `ix_outbox_claim`. The index includes `dead_at`, because a dead event must not be claimed again.

### D.3 Write the event with the success state

In `complete_job`, the job status and the event are one commit:

```python
job.status = "succeeded"
job.result = result
job.finished_at = now()
job.locked_at = None
job.locked_by = None
db.add(
    OutboxEvent(
        topic="task.import.completed",
        payload={
            "job_id": str(job.id),
            "owner_id": str(job.owner_id) if job.owner_id else None,
            "created": result["created"],
        },
    )
)
await db.commit()
```

There is no intermediate state where the job is succeeded but the event is missing, or the event exists but the job failed.

### D.4 Relay with `SKIP LOCKED` and a lease

The relay uses `SKIP LOCKED`, but that is not enough on its own: the claim commits before delivery, so the row would be claimable again while the first relay is still working. The outbox needs the same ownership record as the job queue. A lease is `locked_at` plus `locked_by`; a stale lease can be reclaimed:

```python
# app/services/queue.py (excerpt)
async def claim_outbox(db, worker_id, stale_after_seconds):
    claimed_at = now()
    cutoff = claimed_at - timedelta(seconds=stale_after_seconds)
    stmt = (
        select(OutboxEvent)
        .where(
            OutboxEvent.processed_at.is_(None),
            OutboxEvent.dead_at.is_(None),
            OutboxEvent.available_at <= func.now(),
            or_(OutboxEvent.locked_at.is_(None), OutboxEvent.locked_at < cutoff),
        )
        .order_by(OutboxEvent.available_at, OutboxEvent.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    event = (await db.execute(stmt)).scalar_one_or_none()
    if event is None:
        return None
    event.locked_at = claimed_at
    event.locked_by = worker_id
    event.attempts += 1
    await db.commit()
    await db.refresh(event)
    return event
```

`or_` comes from SQLAlchemy; `now()` and `timedelta` are the same helpers the job claim uses. `SKIP LOCKED` stops two relays from taking the same row at the same instant. The lease stops a second relay from taking it **after** the first claim commits. On startup, `recover_stale_outbox` clears locks older than `WORKER_STALE_AFTER_SECONDS`; the claim filter also accepts a stale lock, so a crash does not strand the event.

Delivery is intentionally boring in this lab:

```python
# app/worker.py (excerpt)
async def deliver_event(event: OutboxEvent) -> None:
    if event.topic == "task.import.completed":
        logger.info(
            "outbox delivered",
            extra={"topic": event.topic, "event_id": str(event.id), "payload": event.payload},
        )
        return
    raise ValueError(f"unknown outbox topic: {event.topic}")
```

The success and failure paths mirror jobs. Success clears the lease and records delivery:

```python
event.processed_at = now()
event.locked_at = None
event.locked_by = None
event.last_error = None
```

Failure either backs off or moves to a terminal dead state:

```python
event.last_error = str(exc)[:2000]
event.locked_at = None
event.locked_by = None
if event.attempts >= event.max_attempts:
    event.dead_at = now()
else:
    event.available_at = now() + timedelta(
        seconds=backoff_seconds(settings.job_retry_backoff_seconds, event.attempts)
    )
```

`dead_at` is what makes `drain()` terminate. Without it, a permanently failing event stays due forever and the relay claims it in a tight loop.

The four outbox states are:

| State | Meaning | Next |
|---|---|---|
| pending | Not delivered, not dead, no live lease | delivering |
| delivering | Leased by a relay | delivered / pending / dead |
| delivered | `processed_at` set | none |
| dead | `dead_at` set after the retry budget | manual requeue |

In a real system `deliver_event` sends an email, posts a webhook, or publishes to a broker. The consumer must be idempotent: the relay may send the event, crash before setting `processed_at`, and send it again. Use the event `id` as an idempotency key at the consumer.

### D.5 Verify

After a successful import, query the table:

```sql
-- RUN IN: psql
SELECT topic, attempts, processed_at IS NOT NULL AS delivered, dead_at, payload
FROM outbox_events
ORDER BY created_at DESC
LIMIT 1;
```

Expected:

```text
         topic         | attempts | delivered | dead_at |                       payload
-----------------------+----------+-----------+---------+------------------------------------------------------
 task.import.completed |        1 | t         |         | {"job_id": "...", "owner_id": "...", "created": 3}
```

To force a dead event, insert an unknown topic and run the worker twice, waiting out the backoff between runs (or set `JOB_RETRY_BACKOFF_SECONDS=0`):

```sql
-- RUN IN: psql
INSERT INTO outbox_events (id, topic, payload, attempts, max_attempts, available_at)
VALUES (gen_random_uuid(), 'unknown.topic', '{}', 0, 2, now());
```

```text
 topic         | attempts | dead_at
---------------+----------+----------------------------
 unknown.topic |        2 | 2026-12-08 10:15:00.123+00
```

The second run must finish; it must not spin on the dead row.

### Checkpoint D

- [ ] The outbox row and the succeeded job commit together.
- [ ] The relay claims with `SKIP LOCKED` and holds a lease.
- [ ] A delivery failure retries and eventually sets `dead_at`; `drain()` terminates.
- [ ] The consumer can handle the same event twice.

### Active recall — Part D

1. What problem does the outbox solve?
2. Why must the event be in the same transaction as the business row?
3. What does the relay do?
4. Why must the consumer be idempotent?
5. What happens if the relay crashes after delivery but before `processed_at`?
