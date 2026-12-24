# 10.3 — Durable PostgreSQL Job Queue

Build a durable worker queue with SKIP LOCKED, retries, backoff, dead-letter handling, and idempotent job processing.

## Part C — A durable job queue with `SKIP LOCKED`

### C.1 Extend the job table

The Chapter 07 `jobs` table recorded status but had no payload or claim columns. Add them in `app/models/job.py`:

```python
payload: Mapped[dict | None] = mapped_column(JSON)
attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
max_attempts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
run_after: Mapped[datetime] = mapped_column(
    DateTime(timezone=True), server_default=func.now(), nullable=False
)
locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
locked_by: Mapped[str | None] = mapped_column(String(100))
finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

Add a claim index:

```python
__table_args__ = (
    Index("ix_jobs_claim", "status", "run_after", "created_at"),
)
```

Create the migration:

```python
# migrations/versions/91c2ab7d4e10_add_durable_queue_and_outbox.py (upgrade excerpt)
op.add_column("jobs", sa.Column("payload", sa.JSON(), nullable=True))
op.add_column("jobs", sa.Column("attempts", sa.Integer(), server_default="0", nullable=False))
op.add_column("jobs", sa.Column("max_attempts", sa.Integer(), server_default="5", nullable=False))
op.add_column(
    "jobs",
    sa.Column(
        "run_after",
        sa.DateTime(timezone=True),
        server_default=sa.text("now()"),
        nullable=False,
    ),
)
op.add_column("jobs", sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True))
op.add_column("jobs", sa.Column("locked_by", sa.String(length=100), nullable=True))
op.add_column("jobs", sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True))
op.create_index("ix_jobs_claim", "jobs", ["status", "run_after", "created_at"])
```

What each column buys you:

| Column | Purpose |
|---|---|
| `payload` | Everything the worker needs, without joining the request |
| `attempts` / `max_attempts` | Retry budget |
| `run_after` | Delayed retry and scheduling |
| `locked_at` / `locked_by` | Who owns the job and when the lease started |
| `finished_at` | Terminal timestamp for reports |
| `ix_jobs_claim` | Makes "next due job" cheap |

Run it:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run alembic upgrade head
uv run alembic downgrade -1
uv run alembic upgrade head
uv run alembic current
```

Expected:

```text
91c2ab7d4e10 (head)
```

### C.2 Enqueue instead of spawn

Replace the `BackgroundTasks` call in `POST /tasks/import` with an enqueue:

```python
# app/api/v1/tasks.py (import route excerpt)
from app.services.queue import enqueue_job

job = await enqueue_job(
    db,
    kind="task_import",
    owner_id=owner_id,
    payload={"titles": payload.titles},
    total=len(payload.titles),
    max_attempts=settings.job_max_attempts,
)
return JobAccepted(
    job_id=job.id,
    status="queued",
    status_url=f"/api/v1/jobs/{job.id}",
)
```

The request now does one `INSERT` and returns. No task creation happens inside the request, so a slow import cannot hold a connection or a worker.

### C.3 Claim with `FOR UPDATE SKIP LOCKED`

Create `app/services/queue.py`:

```python
# app/services/queue.py (claim excerpt)
async def claim_job(db: AsyncSession, worker_id: str) -> Job | None:
    stmt = (
        select(Job)
        .where(Job.status == "queued", Job.run_after <= func.now())
        .order_by(Job.run_after, Job.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        return None
    job.status = "running"
    job.locked_by = worker_id
    job.locked_at = now()
    job.attempts += 1
    await db.commit()
    await db.refresh(job)
    return job
```

Why not `SELECT ... LIMIT 1` and then `UPDATE`?

- Two workers can select the same row, then both mark it running. The job runs twice concurrently.
- `FOR UPDATE` takes a row lock, so the second worker waits. Waiting is wasted time.
- `SKIP LOCKED` tells the second worker to ignore the locked row and take the next one.

```mermaid
sequenceDiagram
    participant W1 as Worker 1
    participant W2 as Worker 2
    participant DB as jobs table
    W1->>DB: SELECT ... FOR UPDATE SKIP LOCKED
    DB-->>W1: row A (locked)
    W2->>DB: SELECT ... FOR UPDATE SKIP LOCKED
    DB-->>W2: row B (A skipped)
    W1->>DB: COMMIT (A running)
    W2->>DB: COMMIT (B running)
```

The lock lives only until the transaction commits. The durable ownership record is `status = running`, `locked_by`, and `locked_at`.

### C.4 The worker loop

Create `app/worker.py`. The important parts:

```python
# app/worker.py (excerpt)
async def run_one_job(session_factory, settings, worker_id, cache=None) -> bool:
    async with session_factory() as db:
        job = await claim_job(db, worker_id)
        if job is None:
            return False
        job_id = job.id

    try:
        async with session_factory() as db:
            claimed = await db.get(Job, job_id)
            if claimed is None:
                return False
            result = await execute_job(claimed.kind)(claimed, db, settings, cache)
        async with session_factory() as db:
            await complete_job(db, job_id, result)
    except Exception as exc:
        async with session_factory() as db:
            await fail_job(db, job_id, exc, settings)
    return True
```

`execute_job` is a small allowlist. A kind that is not in the table is a bug or an attack, so it raises instead of guessing:

```python
# app/services/jobs.py (excerpt)
def execute_job(kind: str):
    if kind == "task_import":
        return run_import_job
    raise ValueError(f"unknown job kind: {kind}")
```

The `cache` argument is the worker's own Redis cache. Parts B and C use it to invalidate the stats keys after an import finishes.

Each step opens its own short session:

1. Claim and commit the lock.
2. Run the work in a session that is not holding the claim transaction.
3. Mark success or failure in a third transaction.

If the process dies during step 2, the row stays `running` with an old `locked_at`. On startup, `recover_stale_jobs` resets rows older than `WORKER_STALE_AFTER_SECONDS` back to `queued`:

```python
# app/services/queue.py (excerpt)
async def recover_stale_jobs(db: AsyncSession, stale_after_seconds: int) -> int:
    cutoff = now() - timedelta(seconds=stale_after_seconds)
    result = await db.execute(
        update(Job)
        .where(Job.status == "running", Job.locked_at < cutoff)
        .values(status="queued", locked_by=None, locked_at=None, run_after=func.now())
    )
    await db.commit()
    return cast(CursorResult, result).rowcount or 0
```

`cast` comes from `typing`; `CursorResult` comes from `sqlalchemy.engine`. It tells the type checker what async SQLAlchemy returns for `UPDATE`.

The lease is a guess. If a job legitimately takes longer than the stale threshold, a second worker can claim it while the first is still running. Set the threshold above your slowest job, or renew the lease with a heartbeat.

Run the worker:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv run python -m app.worker --once
uv run python -m app.worker
```

`--once` drains the current queue and exits, which is useful in tests and cron. Without it, the worker polls forever.

### C.5 Commit progress with the work

An import creates many tasks. If task 7 fails, you do not want to recreate tasks 1–6 on retry. Put the progress counter in the same transaction as each created task:

```python
# app/services/jobs.py (core loop)
payload = job.payload or {}
titles = list(payload.get("titles", []))
if len(titles) != job.total:
    raise ValueError("job payload does not match the recorded total")
if job.owner_id is None:
    raise ValueError("import job has no owner")

skipped = job.processed
for index in range(skipped, len(titles)):
    db.add(Task(owner_id=job.owner_id, title=titles[index]))
    job.processed = index + 1
    await db.commit()
    await asyncio.sleep(settings.job_step_delay_seconds)

if cache is not None:
    await invalidate_task_stats(cache, job.owner_id)
return {"created": len(titles) - skipped, "skipped": skipped}
```

`invalidate_task_stats` is the cache-level helper from `app/core/cache.py`; the request routes in B.5 use `_invalidate_stats` for the same keys. The validation is what turns a malformed row into a retry and then a dead letter instead of a silent partial import. Two rows change in one commit: the new task and `jobs.processed`. There is no window where the task exists but the counter does not. A retry starts at `job.processed` and skips the work that already happened.

This is why the job result includes `skipped`. It makes the guarantee visible:

```text
{"created":1,"skipped":2}
```

The transaction is the unit of progress. If you instead committed all tasks at the end, a failure would roll everything back and a retry would start over (safe but wasteful). If you committed the task and updated the counter in a second transaction, a crash between them would duplicate work (unsafe). One transaction per item gives you resumability.

### C.6 Retries, backoff, and dead letter

When a job raises, `fail_job` decides the next state:

```python
# app/worker.py (excerpt)
job.error = str(exc)[:2000]
job.locked_at = None
job.locked_by = None
if job.attempts >= job.max_attempts:
    job.status = "dead"
    job.finished_at = now()
else:
    delay = backoff_seconds(settings.job_retry_backoff_seconds, job.attempts)
    job.status = "queued"
    job.run_after = now() + timedelta(seconds=delay)
```

```python
# app/services/queue.py (excerpt)
MAX_BACKOFF_SECONDS = 300

def backoff_seconds(base: float, attempts: int) -> float:
    return min(MAX_BACKOFF_SECONDS, base * (2 ** max(0, attempts - 1)))
```

With `JOB_RETRY_BACKOFF_SECONDS=2`, the delays are 2, 4, 8, 16, 32, … capped at 300 seconds. The cap prevents a long outage from scheduling a retry hours later.

Two production refinements:

- **Jitter:** add `random.uniform(0, 1)` seconds so thousands of jobs do not retry at the same instant.
- **Error classes:** retry timeouts, connection errors, and `503`s. Do not retry a validation error; send it straight to `dead`.

A dead job is not deleted. It is evidence. Query it, fix the data or code, then requeue manually:

```sql
-- RUN IN: psql
UPDATE jobs
SET status = 'queued',
    attempts = 0,
    run_after = now(),
    locked_at = NULL,
    locked_by = NULL,
    finished_at = NULL,
    error = NULL
WHERE id = '<job-id>';
```

Keep `processed` so the retry resumes. If you want a full replay, reset `processed = 0` **and** remove the tasks the previous run created, or you will duplicate them.

### C.7 Run it

Queue an import:

```bash
# RUN IN: Git Bash / WSL2 Bash
curl -s -X POST http://127.0.0.1:8000/api/v1/tasks/import \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"owner_id":"<uuid>","titles":["Durable A","Durable B","Durable C"]}'
```

Expected:

```json
{"job_id":"9ea4f4ba-...","status":"queued","status_url":"/api/v1/jobs/9ea4f4ba-..."}
```

Before the worker runs, the job stays queued. That is the point: the request is done, the work is durable.

Drain it:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run python -m app.worker --once
```

Expected log shape:

```text
{"level": "INFO", "logger": "app.worker", "message": "outbox delivered", ...}
{"level": "INFO", "logger": "app.worker", "message": "worker drained", ..., "processed": 1}
```

Check the job:

```json
{
  "id": "9ea4f4ba-...",
  "status": "succeeded",
  "total": 3,
  "processed": 3,
  "attempts": 1,
  "max_attempts": 5,
  "result": {"created": 3, "skipped": 0}
}
```

Force a dead letter by inserting a job whose payload does not match `total`:

```sql
-- RUN IN: psql
INSERT INTO jobs (id, owner_id, kind, status, payload, total, processed, attempts, max_attempts, run_after)
VALUES (gen_random_uuid(), '<uuid>', 'task_import', 'queued', '{"titles":["Only one"]}', 2, 0, 0, 2, now());
```

Run the worker twice (the second run after the backoff):

```text
{"level": "WARNING", "logger": "app.worker", "message": "job will retry", "attempt": 1, "delay": 2.0}
{"level": "ERROR", "logger": "app.worker", "message": "job moved to dead letter", ...}
```

```text
 status | attempts | max_attempts |                  error
--------+----------+--------------+-----------------------------------------
 dead   |        2 |            2 | job payload does not match the recorded total
```

### Checkpoint C

- [ ] `POST /tasks/import` writes a `queued` row and returns `202`.
- [ ] No task is created until the worker runs.
- [ ] Two workers can run without claiming the same job.
- [ ] A crashed job is recovered after the stale threshold.
- [ ] A job that keeps failing ends in `dead`, not `running`.
- [ ] A resumed job reports `created` and `skipped`.

### Active recall — Part C

1. What does `SKIP LOCKED` prevent?
2. Why commit the claim before doing the work?
3. What is a visibility timeout?
4. Why is `processed` updated in the same transaction as each task?
5. What is the difference between `queued`, `running`, `succeeded`, and `dead`?
6. Why cap the backoff?
7. Why add jitter?
8. Why is a dead job kept instead of deleted?

### Production considerations — Part C

- **Throughput:** workers are independent; add more processes to drain faster.
- **Isolation:** run workers separately from the API so a CPU-heavy job does not starve requests.
- **Polling:** a 1-second poll is fine at low volume. At high volume, use `LISTEN/NOTIFY` or a broker to wake workers.
- **Metrics:** queue depth, age of the oldest due job, retries, dead letters, and job duration.
- **Shutdown:** finish the current item, stop claiming, then exit. Do not kill a worker mid-transaction.
- **Retention:** archive `succeeded` and `dead` rows after a retention window.

### Security notes — Part C

- Validate `kind` against an allowlist; never `eval` a payload.
- Validate payload size before enqueueing; a huge JSON blob is a denial-of-service vector.
- Do not put passwords, tokens, or personal data in `payload`; store an ID and fetch the record.
- Restrict who can requeue dead jobs; that is an operational privilege.
