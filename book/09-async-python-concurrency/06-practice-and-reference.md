# 09.6 — Practice and Reference

Apply async patterns through a mini-project, troubleshooting, exercises, active recall, flashcards, and quick references.

## When to use / when not to

Use async when:

- The workload is dominated by waiting: database, HTTP, object storage, email, cache.
- You need many concurrent connections per worker.
- You can use async-native libraries end to end: SQLAlchemy `AsyncSession`, HTTPX, asyncpg, async Redis.
- You need cancellation and timeouts as first-class behaviour.

Stay synchronous when:

- The app is small and latency is already acceptable.
- The libraries you depend on are blocking and cannot be offloaded cleanly.
- The team is not ready to reason about event loops and connection lifetimes.
- The workload is CPU-bound; async is the wrong tool.

A mixed design is normal: async routes plus a thread pool for a blocking SDK, or async HTTP plus a process pool for image work. The mistake is pretending a blocking call is async because the function has `async def`.

## Mini-project — Concurrent service dashboard

Build a small dashboard endpoint that answers: *are our dependencies healthy?*

Requirements:

1. Configure at least three targets with a name and URL.
2. Call all targets concurrently with `httpx.AsyncClient`.
3. Apply a per-call timeout and a global concurrency limit.
4. Return a result per target, including latency and error.
5. Require authentication.
6. Never fail the whole dashboard because one target is down.
7. Test concurrency, timeout, and partial success without the network.

Milestones:

- **M1:** Add the settings model and the `ServiceStatus` schema.
- **M2:** Implement `fetch_statuses()` with `gather` and a semaphore.
- **M3:** Add the route and lifespan-owned client.
- **M4:** Add the two tests with `MockTransport`.
- **M5:** Add a p95 latency field or a simple in-process cache (Chapter 10).

Extensions:

- Add retries for `5xx` responses with jitter.
- Add a circuit breaker that skips a target for 30 seconds after three failures.
- Add a global semaphore shared across requests.
- Add a `/integrations/status` CLI command for on-call use.

## Common errors and fixes

### 1. `RuntimeError: asyncio.run() cannot be called from a running event loop`

**Symptom:** A route or dependency calls `asyncio.run(...)`.

**Cause:** FastAPI already runs inside an event loop.

**Fix:** `await` the coroutine. Use `asyncio.run()` only in a script or test entry point.

### 2. `AttributeError: 'coroutine' object has no attribute 'all'`

**Symptom:** `await db.scalars(...).all()` fails.

**Cause:** Attribute access binds before `await`; `.all()` is called on the coroutine.

**Fix:** `(await db.scalars(...)).all()`.

### 3. `MissingGreenlet: greenlet_spawn has not been called`

**Symptom:** Lazy-loading a relationship outside an async context.

**Cause:** Async SQLAlchemy cannot perform implicit I/O during attribute access.

**Fix:** Eager-load with `selectinload()` or `joinedload()` in the query, or `await` an explicit refresh.

### 4. `invalid input for query argument ... can't subtract offset-naive and offset-aware datetimes`

**Symptom:** A write fails only after switching to asyncpg.

**Cause:** Aware Python datetime into a naive PostgreSQL timestamp.

**Fix:** Use `DateTime(timezone=True)` and a migration; do not silently strip tzinfo in one route.

### 5. The whole app freezes under load

**Symptom:** Health checks time out while one endpoint is busy.

**Cause:** A blocking call on the event loop: `time.sleep`, `requests`, `smtplib`, sync `Session`.

**Fix:** Use the async client, `asyncio.sleep`, or `run_in_threadpool`.

### 6. `TimeoutError` escapes the endpoint

**Symptom:** One slow dependency returns `500`.

**Cause:** `wait_for` was not caught per target.

**Fix:** Convert timeout/HTTP errors into a per-service failure object.

### 7. `Task was destroyed but it is pending`

**Symptom:** Shutdown logs a pending task warning.

**Cause:** A fire-and-forget `create_task()` was not tracked or awaited.

**Fix:** Use `TaskGroup`, keep a reference and await it, or use a durable background queue.

## Practice

### Exercise 1 — Prove the loop is blocked (time-box: 12 minutes)

Write a script with a heartbeat task and two workers: one uses `time.sleep(0.5)`, one uses `asyncio.sleep(0.5)`. Print timestamps. Explain the difference.

<details><summary>Hint 1 — direction</summary> Run the heartbeat concurrently with the worker and record `time.perf_counter()` around each print. </details>

<details><summary>Hint 2 — specific approach</summary> Use `asyncio.gather(worker(), heartbeat())`. The blocking worker prevents the heartbeat from running until it returns. </details>

<details><summary>Full solution</summary>

```python
import asyncio
import time


async def heartbeat() -> None:
    for _ in range(4):
        print("heartbeat", round(time.perf_counter() % 10, 2))
        await asyncio.sleep(0.125)


async def blocking() -> None:
    time.sleep(0.5)
    print("blocking done", round(time.perf_counter() % 10, 2))


async def non_blocking() -> None:
    await asyncio.sleep(0.5)
    print("non-blocking done", round(time.perf_counter() % 10, 2))


async def main() -> None:
    print("blocking run")
    await asyncio.gather(blocking(), heartbeat())
    print("non-blocking run")
    await asyncio.gather(non_blocking(), heartbeat())


asyncio.run(main())
```

In the blocking run the heartbeats bunch up after the sleep. In the non-blocking run they are spaced out. The loop could not run the heartbeat while `time.sleep` held the thread.

</details>

### Exercise 2 — Add a route timeout (time-box: 15 minutes)

Add a dependency or helper that wraps a slow service call with `asyncio.wait_for` and returns `504` when it exceeds 300 ms.

<details><summary>Hint 1 — direction</summary> Raise a FastAPI `HTTPException(status_code=504)` from the timeout branch. </details>

<details><summary>Hint 2 — specific approach</summary> Keep the timeout in settings so tests can lower it. Catch `TimeoutError`, not `Exception`, so bugs are not hidden. </details>

<details><summary>Full solution</summary>

```python
from fastapi import HTTPException


async def call_with_deadline(coro, seconds: float):
    try:
        return await asyncio.wait_for(coro, timeout=seconds)
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Upstream timed out") from exc
```

Use it only for work that is safe to cancel. A write with side effects needs an idempotency key before it is retried.

</details>

### Exercise 3 — Convert a sync query (time-box: 10 minutes)

Convert this route to async:

```python
def count_tasks(db: Session, owner_id: UUID) -> int:
    return db.scalar(select(func.count()).select_from(Task).where(Task.owner_id == owner_id)) or 0
```

<details><summary>Hint 1 — direction</summary> Change the session type, the function, and the call. Do not add `await` to `db.add`. </details>

<details><summary>Hint 2 — specific approach</summary> `AsyncSession.scalar()` is awaitable. The expression still returns an int. </details>

<details><summary>Full solution</summary>

```python
async def count_tasks(db: AsyncSession, owner_id: UUID) -> int:
    return (
        await db.scalar(
            select(func.count()).select_from(Task).where(Task.owner_id == owner_id)
        )
    ) or 0
```

</details>

### Exercise 4 — Bound the fan-out (time-box: 20 minutes)

Add a global semaphore so no more than 20 outbound integration calls run across all requests, not 20 per request.

<details><summary>Hint 1 — direction</summary> A per-request semaphore resets on every request. A module-level semaphore is shared. </details>

<details><summary>Hint 2 — specific approach</summary> Create `asyncio.Semaphore(20)` once at import time. Do not create it at module import if the loop is not running; `Semaphore` binds lazily on first use. </details>

<details><summary>Full solution</summary>

```python
GLOBAL_OUTBOUND = asyncio.Semaphore(20)


async def guarded_call(client, target, timeout):
    async with GLOBAL_OUTBOUND:
        return await _fetch_one(client, target, timeout)
```

The limit is per process. Four Uvicorn workers give four independent limits. A distributed limit needs Redis (Chapter 10).

</details>

### Exercise 5 — Make cancellation safe (time-box: 20 minutes)

Write an async function that inserts a task, commits, then sends an email. Add cancellation handling so the email is not sent if the transaction did not commit.

<details><summary>Hint 1 — direction</summary> Commit first, then check nothing was cancelled before the side effect. Do not catch cancellation and continue. </details>

<details><summary>Hint 2 — specific approach</summary> Re-raise `CancelledError` after cleanup. In a real system, the email belongs in an outbox row committed with the task. </details>

<details><summary>Full solution</summary>

```python
async def create_and_notify(db, task, send) -> None:
    db.add(task)
    try:
        await db.commit()
    except asyncio.CancelledError:
        await db.rollback()
        raise
    await send(task)


async def send(task) -> None:
    try:
        await run_in_threadpool(send_email, settings, task.owner_email, "Task created", task.title)
    except asyncio.CancelledError:
        # The email may or may not have been sent; make the operation idempotent.
        raise
```

The stronger design is an outbox: write the task and an outbox row in one transaction, then let a worker send the email. Chapter 11 builds that.

</details>

## Active recall

1. What is the event loop responsible for?
2. What does `await` yield to the loop?
3. Why does async help an I/O-bound service but not a CPU-bound one?
4. What is the difference between concurrency and parallelism?
5. Why is `time.sleep()` dangerous in `async def`?
6. When should you use `run_in_threadpool`?
7. Why is a process pool better for pure-Python CPU work?
8. What does `AsyncSession.scalar()` return?
9. Why does `(await db.scalars(...)).all()` need parentheses?
10. Why does the CSV export create its own session?
11. What does `asyncpg` do differently from `psycopg` with timezones?
12. Why does the test engine use `NullPool`?
13. What does a semaphore limit?
14. What is partial failure in a fan-out?
15. Why should a timeout be caught per target?
16. What happens to a transaction when a request is cancelled?
17. Why is `asyncio.run()` wrong inside a route?
18. What is event-loop lag and what causes it?
19. Why can retries make an outage worse?
20. When is async the wrong choice?

## Spaced repetition

| Day | Review |
|---|---|
| 1 | Event loop, `await`, concurrency vs parallelism; re-run the blocking demo |
| 3 | Convert one sync query and explain each `await`; review the timezone error |
| 7 | Rebuild the integration endpoint from memory; add a semaphore |
| 14 | Explain the GIL, thread pool, and process pool without notes; run the suite |
| 30 | Load-test `/integrations/status` and explain the p95; review cancellation |
| Day 60 | Design a durable version of the import worker; compare with Chapter 10 |

## Flashcards

Deck export: [`book/revision/09-async-python-concurrency.tsv`](../revision/09-async-python-concurrency.tsv), cards `09-001` to `09-025`.

| ID | Front | Back |
|---|---|---|
| 09-001 | Event loop | Single-threaded scheduler that runs ready coroutines |
| 09-002 | Coroutine | Function defined with `async def`; calling returns an awaitable |
| 09-003 | `await` | Pause this coroutine and let the loop run other work |
| 09-004 | Task | A coroutine scheduled to run concurrently |
| 09-005 | Concurrency | Overlapping waits on one or more workers |
| 09-006 | Parallelism | Simultaneous execution on multiple cores |
| 09-007 | I/O-bound | Work dominated by waiting |
| 09-008 | CPU-bound | Work dominated by computation |
| 09-009 | GIL | Default-build lock allowing one thread of bytecode at a time; free-threaded builds can disable it |
| 09-010 | Thread pool | Workers for blocking calls such as SMTP or Argon2 |
| 09-011 | Process pool | Separate interpreters for CPU-heavy work |
| 09-012 | `AsyncSession` | SQLAlchemy session with awaitable database methods |
| 09-013 | `asyncpg` | Async PostgreSQL driver used by the app runtime |
| 09-014 | HTTPX | HTTP client with async support and pooling |
| 09-015 | `TaskGroup` | Structured concurrency: one failure cancels siblings |
| 09-016 | `gather` | Start many awaitables and collect results |
| 09-017 | Semaphore | Counter that bounds concurrent work |
| 09-018 | Timeout | Deadline that cancels an operation |
| 09-019 | Cancellation | Cooperative stop of a task |
| 09-020 | Partial failure | One dependency fails while others succeed |
| 09-021 | Fan-out / fan-in | Start many calls, then combine results |
| 09-022 | Event-loop lag | Delay between scheduled and actual loop execution |
| 09-023 | `NullPool` | No connection reuse; used for cross-loop tests |
| 09-024 | Outbox | Transactional row that a worker later delivers |
| 09-025 | Backpressure | Slowing producers when consumers are saturated |

## Quick reference

### Commands

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv add "sqlalchemy[asyncio]" "asyncpg>=0.31.0" "httpx>=0.29.0"
uv run alembic upgrade head
uv run pytest -q
uv run ruff check app tests
uv run mypy app tests
uv run uvicorn app.main:app --reload --port 8000
```

### Conversion checklist

- [ ] Replace `create_engine` with `create_async_engine`.
- [ ] Replace `Session` with `AsyncSession`.
- [ ] Replace `sessionmaker` with `async_sessionmaker`.
- [ ] Change the URL to `postgresql+asyncpg://`.
- [ ] Make every route and dependency that touches the DB `async def`.
- [ ] Await `get`, `scalar`, `scalars`, `execute`, `flush`, `commit`, `rollback`, `refresh`.
- [ ] Wrap `scalars(...).all()` in parentheses around the await.
- [ ] Open a separate session for streaming responses.
- [ ] Replace `time.sleep` with `asyncio.sleep`.
- [ ] Offload Argon2 and SMTP with `run_in_threadpool`.
- [ ] Configure HTTPX timeouts and a bounded client.
- [ ] Add a per-target timeout and partial-failure result.
- [ ] Test with `NullPool` and a mocked transport.
- [ ] Run the migration and the full suite.

### Timeout ladder

| Layer | Example |
|---|---|
| Per HTTP call | `asyncio.wait_for(..., timeout=2)` |
| Client defaults | `httpx.Timeout(connect=1, read=2, write=2, pool=1)` |
| SQL statement | `SET statement_timeout = '2s'` |
| Pool wait | `pool_timeout=5` |
| Proxy | 30 s |
| Application request | shorter than the proxy |

### New environment settings

| Setting | Default | Purpose |
|---|---|---|
| `INTEGRATION_TIMEOUT_SECONDS` | `2.0` | Per-target HTTP deadline |
| `INTEGRATION_MAX_CONCURRENCY` | `5` | Per-request fan-out limit |
| `INTEGRATION_TARGETS` | three example targets | Name + URL pairs |

### File map

| File | Responsibility |
|---|---|
| `app/db/session.py` | Async engine and session factory |
| `app/api/deps.py` | Async DB, current user, HTTP client dependencies |
| `app/services/jobs.py` | Async import worker |
| `app/services/integrations.py` | Fan-out, timeout, semaphore |
| `app/api/v1/integrations.py` | Authenticated status route |
| `app/schemas/integration.py` | `ServiceStatus` response model |
| `tests/test_async.py` | Concurrency and timeout tests |

## What just happened

You changed the runtime shape of the Task API without changing its contract:

- Every database call now goes through `AsyncSession` and `asyncpg`, so a worker can serve other requests while PostgreSQL works.
- The lifespan owns one async engine, one session factory, and one HTTPX client; disposal is awaited.
- The CSV export opens its own session so the stream cannot outlive the request dependency.
- Background imports use `asyncio.sleep` and an async session factory instead of blocking the loop.
- Argon2 and `smtplib` run in the thread pool because they are intentionally blocking.
- The integration route fans out with `gather`, bounds work with a semaphore, and converts timeouts into partial failures.
- A migration makes core timestamps timezone-aware, fixing the first real asyncpg-only bug.
- The suite grew from 39 to 41 tests: 39 existing contracts plus concurrency and timeout coverage.

The important shift is not the syntax. It is knowing where the app waits, which waits can overlap, and which calls must leave the loop.

## Next

Chapter 10 adds the durable layer: Redis, caching, Celery or a lighter queue, PostgreSQL `SKIP LOCKED`, outbox delivery, retries, and dead-letter queues. The in-process `BackgroundTasks` import worker from this chapter becomes a real job system that survives a restart.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Python docs — asyncio](https://docs.python.org/3/library/asyncio.html) | Event loop, tasks, streams, synchronization | The primary reference | 🟢 |
| [Python docs — Coroutines and tasks](https://docs.python.org/3/library/asyncio-task.html) | `create_task`, `gather`, `TaskGroup`, timeouts | The exact APIs used here | 🟢 |
| [SQLAlchemy — asyncio](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html) | `AsyncSession`, `async_sessionmaker`, lazy-loading rules | The async ORM contract | 🟡 |
| [SQLAlchemy — asyncio pitfalls](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-multiprocessing-or-os-fork) | Greenlet and loop boundaries | Avoids the hard failures | 🟡 |
| [HTTPX — async support](https://www.python-httpx.org/async/) | `AsyncClient`, timeouts, connection pooling | The client in this chapter | 🟢 |
| [HTTPX — timeouts](https://www.python-httpx.org/advanced/timeouts/) | Connect/read/write/pool timeouts | Timeout design | 🟡 |
| [Starlette — background tasks](https://www.starlette.io/background/) | In-process post-response work | What `BackgroundTasks` does | 🟢 |
| [AnyIO — cancellation](https://anyio.readthedocs.io/en/stable/cancellation.html) | Structured cancellation semantics | Cancellation safety | 🟡 |
| [Python docs — `concurrent.futures`](https://docs.python.org/3/library/concurrent.futures.html) | Thread and process pools | CPU vs blocking work | 🟡 |
| [Real Python — GIL](https://realpython.com/python-gil/) | What the GIL does and does not prevent | Mental model | 🟢 |
| [Python — free-threading HOWTO](https://docs.python.org/3/howto/free-threading-python.html) | Free-threaded builds, `PYTHON_GIL`, extension compatibility | Modern GIL qualification | 🟡 |
| [PEP 779](https://peps.python.org/pep-0779/) | Supported-status criteria for free-threading | Why 3.14 is official but optional | 🔵 |
| [FastAPI — async](https://fastapi.tiangolo.com/async/) | When FastAPI runs async vs sync | Framework behaviour | 🟢 |
| [PostgreSQL — `statement_timeout`](https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-STATEMENT-TIMEOUT) | Server-side query deadlines | Timeout ladder | 🟡 |

> **Live verification (2026-12-03):** `41 passed, 1 warning`; ruff and mypy clean (54 source files); `alembic current` = `5a1c9e7d2b30 (head)`; live Uvicorn `/api/v1/health` returned `{"status":"ok","environment":"development","version":"1.3.0"}` through asyncpg. The concurrency test uses a mocked transport; no real partner service was called.
