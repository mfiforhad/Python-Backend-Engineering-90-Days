# 09 — Async Python & Concurrency

> **You are here:** Stage 3 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals.md) → [07 Professional FastAPI](07-professional-fastapi.md) → [08 Auth, Authorization & Security](08-auth-authorization-security.md) → **09 Async Python & Concurrency** → 10 Caching, Jobs & Messaging
>
> **Roadmap reference:** [Part 9 — Async Python and Concurrency](../archive/Python-Backend-Engineering-90-Days.md#part-9-async-python-and-concurrency)
>
> **Tier:** 🟢 Core · **Time:** 5–7 hours · **Prerequisite chapters:** `05`, `06`, `07`, `08`

## What you will build

You will keep the authenticated Task API from Chapter 08 and change **how it waits**:

```text
task-api/
├── app/
│   ├── api/
│   │   ├── deps.py                  # async session + async current-user dependency
│   │   └── v1/
│   │       ├── auth.py              # async routes; Argon2 and SMTP offloaded
│   │       ├── health.py            # async database probe
│   │       ├── integrations.py      # NEW: concurrent service fan-out
│   │       ├── jobs.py
│   │       ├── tasks.py             # async CRUD, streaming export, background import
│   │       └── users.py
│   ├── core/
│   │   └── config.py                # async database URLs + integration settings
│   ├── db/
│   │   └── session.py               # create_async_engine + async_sessionmaker
│   ├── schemas/
│   │   └── integration.py           # NEW: ServiceStatus
│   └── services/
│       ├── integrations.py          # NEW: HTTPX fan-out, timeout, semaphore
│       └── jobs.py                  # asyncio.sleep import worker
├── migrations/versions/
│   └── 5a1c9e7d2b30_make_core_timestamps_timezone_aware.py
└── tests/
    ├── conftest.py                  # async session override
    ├── test_async.py                # NEW: concurrency + timeout tests
    └── ...                          # the Chapter 06–08 suites still pass
```

The finished API exposes one new route:

| Method | Path | Purpose | Success |
|---|---|---|---|
| `GET` | `/api/v1/integrations/status` | Ask several external services for health at the same time | `200` |

Every existing route keeps its contract and status codes. The difference is that a worker can serve other requests while a route waits for PostgreSQL, SMTP, or an HTTP service.

By the end you will:

- Explain the event loop, coroutines, tasks, `await`, cancellation, and timeouts.
- Distinguish concurrency from parallelism, and I/O-bound work from CPU-bound work.
- Convert a synchronous SQLAlchemy/FastAPI app to `AsyncSession` and `asyncpg`.
- Stream results and run background jobs without blocking the loop.
- Fan out to multiple HTTP services with HTTPX, bounded concurrency, and partial failures.
- Offload blocking libraries such as Argon2 and `smtplib` to a thread pool.
- Reason about the GIL and when a process pool is the right tool.
- Test async behaviour deterministically with a mocked transport and an async test engine.
- Practice with five hint-ladder exercises and a full test suite.

## Why it matters

Imagine one barista in a small café. A customer orders a latte. The barista starts the espresso machine, then **stands and watches the cup fill** until it is done. Ten customers wait in line. The barista is busy the whole time, but almost none of that time is useful work: it is waiting for hot water.

A better barista starts the espresso, turns to the next customer, takes another order, starts the next drink, and comes back when the machine beeps. One barista now serves many customers because the **waiting overlaps**.

That is the event loop. A web worker is the barista, a request is a customer, and database or network calls are the espresso machine:

- **Synchronous** code waits in place. One worker handles one request at a time.
- **Asynchronous** code registers a callback and yields the worker while it waits. One worker can have many requests in flight.
- **Parallelism** is hiring more baristas (more processes or threads). **Concurrency** is one barista juggling waits (the event loop).

Async is not automatically faster for every workload:

- If the job waits on I/O (PostgreSQL, HTTP, SMTP, disk), concurrency wins because the waiting overlaps.
- If the job burns CPU (image resizing, encryption, parsing a huge file), the event loop cannot help. The CPU is already busy; use a process pool.
- If the library is blocking (`time.sleep`, `requests`, `smtplib`, synchronous SQLAlchemy), calling it inside `async def` **blocks everyone**. Offload it or use an async client.

> **The event loop is a single thread with a queue of ready work.** Every `await` is a promise: "I am waiting; run someone else until my result is ready." Break that promise with a blocking call and the whole queue stalls.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Event loop** | The scheduler that runs ready coroutines on one thread | Uvicorn's loop |
| **Coroutine** | A function declared with `async def`; calling it returns an awaitable | `async def get_task()` |
| **Awaitable** | Something you can `await`: coroutine, task, or future | `await db.get(Task, id)` |
| **Task** | A coroutine scheduled to run concurrently | `asyncio.create_task()` |
| **`await`** | Pause this coroutine until the awaitable finishes | `await client.get(url)` |
| **Concurrency** | Making progress on many tasks by overlapping waits | one worker, many requests |
| **Parallelism** | Doing many things at the same instant on many cores | four worker processes |
| **I/O-bound** | Work dominated by waiting for input/output | database, HTTP, disk |
| **CPU-bound** | Work dominated by computation | hashing, image processing |
| **GIL** | The default CPython build's global lock; one thread executes Python bytecode at a time. Free-threaded builds can disable it | threads help I/O, not pure Python CPU on the default build |
| **Thread pool** | A set of worker threads for blocking calls | `run_in_threadpool` |
| **Process pool** | Separate Python processes for CPU work | `ProcessPoolExecutor` |
| **`AsyncSession`** | SQLAlchemy session whose methods are awaitable | `await db.commit()` |
| **`asyncpg`** | Fast PostgreSQL driver with strict type handling | `postgresql+asyncpg://` |
| **Connection pool** | Reusable database connections with a size limit | `pool_size=10` |
| **HTTPX** | HTTP client with sync and async APIs | `httpx.AsyncClient` |
| **Structured concurrency** | Child tasks are managed as a group; failures propagate | `asyncio.TaskGroup` |
| **Cancellation** | Stopping a task because the caller went away or timed out | client disconnect |
| **Timeout** | A deadline after which an operation is cancelled | `asyncio.wait_for` |
| **Semaphore** | A counter that limits how many tasks run at once | max 5 HTTP calls |
| **Backpressure** | Slowing producers when consumers are saturated | bounded queue / semaphore |
| **Latency** | Time for one request | p95 = 120 ms |
| **Throughput** | Requests completed per second | 900 req/s |
| **Fan-out / fan-in** | Start many calls, then combine their results | service health dashboard |
| **Partial failure** | One dependency fails while the rest succeed | payments down, shipping up |

## Analogies

**The event loop is a restaurant pass.** One expediter reads tickets, starts dishes, and moves to the next ticket while the grill cooks. The expediter never stands still waiting for a steak. If the expediter personally chops onions for ten minutes, every ticket waits — that is a blocking call.

**`await` is a promise ticket.** The coroutine says "I am waiting for PostgreSQL" and hands the loop a ticket. The loop runs other tickets until the database calls back. The coroutine resumes exactly where it paused.

**A semaphore is a limited number of parking spaces.** Ten tasks may want to call a partner API, but only five spaces exist. The other five wait outside; the system does not melt the partner's rate limit.

**The GIL is one kitchen knife.** Many cooks (threads) can wait for ovens, but only one can chop with the shared knife (execute Python bytecode) at a time. For chopping, hire another kitchen (process).

**Async is not a performance switch.** It is a way to stop paying for waiting. If there is no waiting, there is nothing to overlap.

## Before you start

You need:

- Python 3.12 and the `task-api` project from Chapter 08.
- PostgreSQL 19 running on `localhost:5433` with the `app` and `ch06_test` databases.
- The project's virtual environment managed by `uv`.
- Git Bash or WSL2 Bash for the commands in this chapter.

Add the async runtime pieces:

```bash
cd projects/backend-journey/task-api
uv add "sqlalchemy[asyncio]" "asyncpg>=0.31.0" "httpx>=0.29.0"
```

The verified versions in this chapter are:

| Package | Verified version |
|---|---|
| Python | 3.12 |
| SQLAlchemy | 2.1.9 |
| asyncpg | 0.32.0 |
| HTTPX | 0.29.0 |
| FastAPI | 0.165.0 |
| PostgreSQL | 19 |

`psycopg` stays installed because Alembic and the test schema setup use a synchronous connection. The application runtime uses `asyncpg`.

### Shell audit

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv run python -c "import asyncio, asyncpg, httpx, sqlalchemy; print('async stack ok')"
uv run pytest -q
```

Expected before the upgrade:

```text
39 passed, 1 warning
```

PowerShell external-executable execution was blocked in the authoring environment, so it remains `NOT YET RUN` where commands differ; the Git Bash/WSL2 path is the verified path (sign-off waiver D16).

## Part A — The event loop mental model

### A.1 One thread, many waits

A normal Python function runs start to finish on the caller's thread. A coroutine can pause at `await` and let the loop run something else:

```python
import asyncio


async def fetch(name: str, seconds: float) -> str:
    print(f"start {name}")
    await asyncio.sleep(seconds)
    print(f"done  {name}")
    return name


async def main() -> None:
    await asyncio.gather(
        fetch("payments", 0.3),
        fetch("inventory", 0.2),
        fetch("shipping", 0.1),
    )


asyncio.run(main())
```

Expected:

```text
start payments
start inventory
start shipping
done  shipping
done  inventory
done  payments
```

All three start before any finishes. The total wait is about 0.3 seconds, not 0.6.

The event loop is not magic. It switches only at `await` points (and at some library boundaries). Between awaits, ordinary Python code runs without interruption.

```mermaid
sequenceDiagram
    participant Loop as Event loop
    participant A as Request A
    participant B as Request B
    participant DB as PostgreSQL
    Loop->>A: run until await
    A->>DB: query
    A-->>Loop: yield
    Loop->>B: run until await
    B->>DB: query
    B-->>Loop: yield
    DB-->>A: rows ready
    Loop->>A: resume
    DB-->>B: rows ready
    Loop->>B: resume
```

### A.2 Sequential versus concurrent

```python
import asyncio
import time


async def work(name: str, seconds: float) -> str:
    await asyncio.sleep(seconds)
    return name


async def sequential() -> None:
    started = time.perf_counter()
    await work("a", 0.2)
    await work("b", 0.2)
    await work("c", 0.2)
    print("sequential", round(time.perf_counter() - started, 2))


async def concurrent() -> None:
    started = time.perf_counter()
    await asyncio.gather(work("a", 0.2), work("b", 0.2), work("c", 0.2))
    print("concurrent", round(time.perf_counter() - started, 2))


asyncio.run(sequential())
asyncio.run(concurrent())
```

Expected:

```text
sequential 0.6
concurrent 0.2
```

The concurrent version is not doing three things on three cores. It is one thread with three timers. The gain comes from overlapping waits.

### A.3 Tasks, cancellation, and timeouts

A **task** is a coroutine scheduled on the loop:

```python
import asyncio


async def slow() -> str:
    await asyncio.sleep(10)
    return "late"


async def main() -> None:
    task = asyncio.create_task(slow())
    await asyncio.sleep(0.1)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("cancelled")


asyncio.run(main())
```

Expected:

```text
cancelled
```

A timeout is cancellation with a deadline:

```python
import asyncio


async def slow() -> str:
    await asyncio.sleep(10)
    return "late"


async def main() -> None:
    try:
        await asyncio.wait_for(slow(), timeout=0.2)
    except TimeoutError:
        print("timed out")


asyncio.run(main())
```

Expected:

```text
timed out
```

`asyncio.TaskGroup` is the structured-concurrency version. If one child raises, the group cancels the others and re-raises:

```python
import asyncio


async def fail() -> None:
    await asyncio.sleep(0.1)
    raise RuntimeError("payments unavailable")


async def main() -> None:
    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(asyncio.sleep(1))
            group.create_task(fail())
    except* RuntimeError as errors:
        print("group failed:", errors.exceptions[0])


asyncio.run(main())
```

Expected:

```text
group failed: payments unavailable
```

Use `TaskGroup` when the work is one unit and a failure should stop the unit. Use `gather(return_exceptions=True)` when partial success is acceptable, as in a health dashboard.

> **Never call `asyncio.run()` inside a FastAPI route.** FastAPI already runs the route inside an event loop. Calling `asyncio.run()` there tries to start a nested loop and raises `RuntimeError: asyncio.run() cannot be called from a running event loop`. Use `await`, `create_task`, or a background task instead.

### A.4 Blocking the loop

This is the most important failure mode:

```python
import asyncio
import time


async def bad() -> None:
    time.sleep(1)


async def good() -> None:
    await asyncio.sleep(1)


async def heartbeat() -> None:
    for _ in range(4):
        await asyncio.sleep(0.25)
        print("heartbeat")


async def main() -> None:
    print("--- blocking ---")
    await asyncio.gather(bad(), heartbeat())
    print("--- non-blocking ---")
    await asyncio.gather(good(), heartbeat())


asyncio.run(main())
```

Expected:

```text
--- blocking ---
heartbeat
heartbeat
heartbeat
heartbeat
--- non-blocking ---
heartbeat
heartbeat
heartbeat
heartbeat
```

The timestamps are the lesson. In the blocking run, all heartbeats arrive after the one-second sleep. In the non-blocking run, they arrive every 0.25 seconds.

Blocking calls in an async app include:

- `time.sleep()` instead of `asyncio.sleep()`.
- `requests.get()` instead of `httpx.AsyncClient.get()`.
- `smtplib.SMTP()` instead of an async mail client or a thread offload.
- Synchronous SQLAlchemy `Session` instead of `AsyncSession`.
- Argon2/bcrypt hashing, which deliberately burns CPU.

If you must call a blocking function, move it off the loop:

```python
import asyncio
import time


def blocking_hash() -> str:
    time.sleep(0.2)
    return "hash"


async def main() -> None:
    result = await asyncio.to_thread(blocking_hash)
    print(result)


asyncio.run(main())
```

Expected:

```text
hash
```

FastAPI projects commonly use `starlette.concurrency.run_in_threadpool`, which is what this chapter uses for Argon2 and `smtplib`.

### A.5 The GIL, threads, and processes

CPython has a **Global Interpreter Lock**. Only one thread executes Python bytecode at a time. That sounds like threads are useless; they are not:

| Workload | Best tool | Why |
|---|---|---|
| Waiting on PostgreSQL | async / event loop | no CPU while waiting |
| Waiting on HTTP | async HTTPX | no CPU while waiting |
| Blocking C library or SDK | thread pool | releases the GIL while blocked |
| Pure-Python CPU work | process pool | separate interpreters, real cores |
| NumPy/Polars heavy math | thread pool or process pool | many libraries release the GIL |

A thread is a good place for *blocking* work because the operating system can park it. A process is a good place for *CPU* work because each process has its own interpreter and GIL.

Do not spawn a process per request. Process startup is expensive. Use a bounded executor or a job queue (Chapter 10).

### A.6 Free-threaded CPython: the GIL is not permanent

Everything above describes the **default CPython build**, which has the GIL enabled. That is still the normal default interpreter. Free-threaded CPython is a separate build: starting with Python 3.13, the official macOS and Windows installers optionally support installing free-threaded binaries, and in Python 3.15 the official macOS binaries now install free-threading support by default. Even then, the regular GIL-enabled interpreter remains the default execution mode; the free-threaded build is still optional and must be selected explicitly. The GIL is not a law of Python; it is a property of the build you run.

| Question | Default build | Free-threaded build |
|---|---|---|
| Is the GIL enabled? | Yes | Usually no, but it can be re-enabled |
| Python bytecode on many cores at once? | No | Yes, when the GIL is disabled and the code is thread-safe |
| Availability | Every CPython install | Optional build; included by default in the 3.15 macOS installer |
| Maturity | Long-standing default | Python 3.13 experimental, official but optional from 3.14 |

Timeline and behavior:

- **Python 3.13** introduced a free-threaded build (PEP 703) as an **experimental** option. It is a separate binary, often named `python3.13t`.
- **Python 3.14** makes the free-threaded build **officially supported but still optional**; the GIL-enabled build remains the default. Single-threaded overhead depends on workload and hardware: the official free-threading HOWTO reports an average of about **1% on macOS aarch64 to 8% on x86-64 Linux** on the pyperformance benchmark suite. That is an average benchmark result, not a universal guarantee for your code.
- A free-threaded interpreter can run with the GIL **enabled or disabled** at runtime. Use `PYTHON_GIL=0` or `-X gil=0` to keep it disabled; the GIL may also be enabled automatically when importing a C-API extension module that is not marked as supporting free threading, in which case Python prints a warning.
- Third-party extension compatibility is the practical limit. A package whose compiled extension is not built for the free-threaded ABI may not load, may require the GIL, or may not be thread-safe. Check the package's documentation and the free-threading compatibility trackers before assuming parallel speedups in a real backend.

Why this matters for a backend engineer:

- **Async is still the right default for I/O.** `asyncio` overlaps waits on one thread; it does not need or replace free-threading. Most FastAPI bottlenecks are database or network waits, not Python bytecode.
- **Free-threading is about CPU parallelism.** It lets threads execute Python code on multiple cores, which the default build cannot do. It does not make a process pool obsolete, and it does not make unsafe shared mutable state safe: you still need locks or immutability.
- **Do not assume threads are parallel.** On the default build, a pure-Python CPU loop in a thread still contends for one GIL. Profile before choosing threads, processes, or a free-threaded interpreter.

You can inspect a running interpreter:

```python
import sys
import sysconfig

print(sysconfig.get_config_var("Py_GIL_DISABLED"))  # 1 on a free-threaded build
print(sys._is_gil_enabled())  # False when the GIL is actually disabled (3.13+)
```

See the official [free-threading HOWTO](https://docs.python.org/3/howto/free-threading-python.html), the [Python 3.15 What's New](https://docs.python.org/3.15/whatsnew/3.15.html) for installer changes, and PEP 779 for the supported-status criteria.

### Checkpoint A

- You can explain why `asyncio.gather` makes three 0.2-second sleeps finish in about 0.2 seconds.
- You can identify the blocking call in a route.
- You know that `asyncio.run()` belongs in scripts and tests, not inside a running loop.
- You can choose async, thread pool, or process pool for a given workload.
- You can explain that the GIL belongs to the default build, and that free-threaded CPython is optional, not the default execution mode, and still needs thread-safe code.

### Active recall — Part A

1. What does `await` actually do to the event loop?
2. Why is `time.sleep()` inside `async def` worse than `time.sleep()` inside a normal route?
3. When does a thread pool help despite the GIL, and what changes with a free-threaded build?
4. What is the difference between `TaskGroup` and `gather(return_exceptions=True)`?
5. What happens to a database transaction when its task is cancelled?

### Production considerations — Part A

- Uvicorn workers are processes. Each worker has its own event loop and connection pool.
- Size the pool for workers × connections. Four workers with `pool_size=10` can open forty connections; PostgreSQL has a limit.
- Set timeouts on every network call. An unbounded await is an outage waiting to happen.
- Monitor event-loop lag. A rising lag means someone is blocking the loop.
- Do not use async to hide a slow query. Async improves waiting; it does not make a bad plan fast.

### Security notes — Part A

- A cancelled request may still have performed side effects. Make writes idempotent and commit at clear boundaries.
- Timeouts must fail closed for authorization checks. A timed-out permission call is not permission.
- Do not log tokens or full request bodies when adding concurrency. Logs multiply under fan-out.
- Bound concurrency so one caller cannot exhaust your outbound connections or a partner's quota.

## Part B — Upgrade the Task API to async SQLAlchemy

### B.1 The async engine and session

The synchronous version from Chapter 07 used `create_engine`, `Session`, and `sessionmaker`. The async version uses `create_async_engine`, `AsyncSession`, and `async_sessionmaker`:

```python
# app/db/session.py
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings


def build_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        settings.async_database_url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=1800,
        echo=False,
    )


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

The URL changes from `postgresql+psycopg://` to `postgresql+asyncpg://`. Keep one synchronous URL for Alembic and the test schema bootstrap:

```python
# app/core/config.py (database additions)
database_url: str = "postgresql+psycopg://app:app@localhost:5433/app"
test_database_url: str = "postgresql+psycopg://app:app@localhost:5433/ch06_test"

@property
def async_database_url(self) -> str:
    return _async_database_url(self.database_url)

@property
def test_async_database_url(self) -> str:
    return _async_database_url(self.test_database_url)
```

`_async_database_url()` replaces the driver prefix. This keeps one source of truth and avoids two environment variables that can drift.

### B.2 Lifespan creates the engine and HTTP client

The app factory's lifespan owns long-lived resources:

```python
# app/main.py (lifespan)
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = build_engine(settings)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = build_session_factory(engine)
    app.state.http_client = httpx.AsyncClient(
        timeout=settings.integration_timeout_seconds
    )
    yield
    await app.state.http_client.aclose()
    await engine.dispose()
```

Two details matter:

- `create_async_engine()` does not connect until first use. Startup stays fast.
- Disposal is awaited. Closing an async pool is an async operation.

Never create an engine per request. That defeats pooling and leaks connections.

### B.3 The async dependency

The dependency now yields an `AsyncSession`:

```python
# app/api/deps.py
async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with factory() as db:
        yield db


DbSession = Annotated[AsyncSession, Depends(get_db)]
```

The current-user dependency becomes async because it performs a query:

```python
async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DbSession,
    settings: SettingsDep,
) -> User:
    # ... decode the token ...
    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User is not active")
    return user
```

`get_task_or_404()` is async for the same reason. FastAPI resolves async dependencies before calling an async route.

### B.4 Converting a route

The conversion is mechanical, but the precedence of `await` matters:

```python
# Before: synchronous
def list_users(pagination: PaginationDep, db: DbSession, admin: AdminUser) -> Page[UserRead]:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    users = db.scalars(
        select(User).order_by(User.created_at.desc()).limit(pagination.limit)
    ).all()
    return Page[UserRead](items=[UserRead.model_validate(user) for user in users], total=total)


# After: asynchronous
async def list_users(
    pagination: PaginationDep, db: DbSession, admin: AdminUser
) -> Page[UserRead]:
    total = await db.scalar(select(func.count()).select_from(User)) or 0
    users = (
        await db.scalars(
            select(User).order_by(User.created_at.desc()).limit(pagination.limit)
        )
    ).all()
    return Page[UserRead](items=[UserRead.model_validate(user) for user in users], total=total)
```

The parentheses around `await db.scalars(...)` are required. `await db.scalars(...).all()` tries to call `.all()` on a coroutine and fails. This is the most common conversion bug.

The full mapping:

| Synchronous | Asynchronous |
|---|---|
| `db.get(...)` | `await db.get(...)` |
| `db.scalar(...)` | `await db.scalar(...)` |
| `db.scalars(...).all()` | `(await db.scalars(...)).all()` |
| `db.execute(...)` | `await db.execute(...)` |
| `db.flush()` | `await db.flush()` |
| `db.commit()` | `await db.commit()` |
| `db.rollback()` | `await db.rollback()` |
| `db.refresh(obj)` | `await db.refresh(obj)` |
| `db.delete(obj)` | `await db.delete(obj)` |

Do not add `await` to `db.add()`. It is synchronous and only stages the object.

### B.5 Streaming without holding a dependency open

The Chapter 07 CSV export used a request-scoped session. For an async stream, open an explicit session inside the generator:

```python
# app/api/v1/tasks.py (export)
async def rows():
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "owner_id", "title", "status", "created_at"])
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)

    async with session_factory() as db:
        result = await db.stream_scalars(
            select(Task)
            .where(*conditions)
            .order_by(Task.created_at.asc())
            .execution_options(yield_per=100)
        )
        async for task in result:
            writer.writerow([task.id, task.owner_id, task.title, task.status, task.created_at])
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate(0)
```

Why not reuse the route's `DbSession`? FastAPI closes `yield` dependencies before a streaming response finishes sending in current versions. The stream would outlive its session. Opening a session inside the generator ties the connection lifetime to the stream, and `async with` closes it even if the client disconnects.

### B.6 Background jobs without `time.sleep`

The Chapter 07 import worker slept with `time.sleep()`. In an async process that blocks the loop for every step:

```python
# app/services/jobs.py
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Job, Task


async def run_import_job(
    job_id: UUID,
    owner_id: UUID,
    titles: list[str],
    session_factory: async_sessionmaker[AsyncSession],
    delay_seconds: float,
) -> None:
    async with session_factory() as db:
        job = await db.get(Job, job_id)
        if job is None:
            return
        try:
            job.status = "running"
            await db.commit()
            for title in titles:
                db.add(Task(owner_id=owner_id, title=title))
                job.processed += 1
                await db.commit()
                await asyncio.sleep(delay_seconds)
            job.status = "succeeded"
            job.result = {"created": len(titles)}
            await db.commit()
        except Exception as exc:
            await db.rollback()
            failed = await db.get(Job, job_id)
            if failed is not None:
                failed.status = "failed"
                failed.error = str(exc)
                await db.commit()
```

`BackgroundTasks` accepts an async callable. Starlette schedules it on the loop after the response is sent, so the client gets its `202` immediately.

This is still in-process work. If the worker crashes, the job is lost. Chapter 10 replaces it with a durable queue.

### B.7 The asyncpg timezone surprise

Asyncpg is stricter than psycopg about Python/database types. After the conversion, deleting a task failed with:

```text
invalid input for query argument $1: datetime.datetime(..., tzinfo=UTC)
(can't subtract offset-naive and offset-aware datetimes)
```

The application wrote an aware UTC datetime into a `TIMESTAMP WITHOUT TIME ZONE` column. Psycopg coerced it; asyncpg refused.

The safe fix is to make the core timestamps timezone-aware at the schema level, not to strip tzinfo in one route:

```python
# migrations/versions/5a1c9e7d2b30_make_core_timestamps_timezone_aware.py
COLUMNS = (
    ("tasks", "created_at"),
    ("tasks", "updated_at"),
    ("tasks", "deleted_at"),
    ("users", "created_at"),
    ("comments", "created_at"),
)


def upgrade() -> None:
    for table, column in COLUMNS:
        op.alter_column(
            table,
            column,
            type_=sa.DateTime(timezone=True),
            existing_type=sa.DateTime(timezone=False),
            postgresql_using=f"{column} AT TIME ZONE 'UTC'",
        )
```

The models change to `DateTime(timezone=True)` for those columns. Run the migration:

```bash
uv run alembic upgrade head
uv run alembic current
```

Expected:

```text
5a1c9e7d2b30 (head)
```

This is a real lesson: an async driver is not just a different spelling of the same driver. It can expose assumptions that a permissive driver hid.

### B.8 Test the async stack

The tests keep using `TestClient`, but the dependency override must yield an `AsyncSession`:

```python
# tests/conftest.py (async additions)
test_engine = create_engine(settings.test_database_url)
test_async_engine = create_async_engine(settings.test_async_database_url, poolclass=NullPool)
TestingSessionLocal = async_sessionmaker(
    bind=test_async_engine,
    autoflush=False,
    expire_on_commit=False,
)


def _install_db_override() -> None:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
```

Two test-design choices:

- Schema create/drop stays synchronous. It is setup work, not application work, and a sync engine keeps the fixture simple.
- The async test engine uses `NullPool`. A pooled asyncpg connection is bound to the event loop that created it; `TestClient` starts a fresh loop per test. `NullPool` avoids cross-loop reuse failures.

The client fixture seeds an admin with a short synchronous session, then overrides the app's session factory:

```python
with sync_session_factory() as seed:
    seed.add(admin)
    seed.commit()

_install_db_override()
with TestClient(app) as test_client:
    app.state.session_factory = TestingSessionLocal
    # login and attach the bearer token
```

### Checkpoint B

- The app imports `AsyncSession`, not `Session`.
- Every database call in a route is awaited.
- `scalars(...).all()` is wrapped in parentheses around the await.
- The CSV export opens its own session.
- `alembic current` reports `5a1c9e7d2b30 (head)`.
- The existing 39 tests still pass.

### Active recall — Part B

1. Why does `await db.scalars(...).all()` fail?
2. Why does the export stream create its own session?
3. What breaks when an aware datetime hits a naive PostgreSQL column?
4. Why does the test async engine use `NullPool`?
5. Which calls stay synchronous even on `AsyncSession`?

### Production considerations — Part B

- Set `pool_size` from concurrency and worker count, not from a copied snippet.
- Use `pool_pre_ping`; a stale connection after a database failover is common.
- Keep transactions short. An `await` between writes can hold row locks while other requests run.
- Add a statement timeout in PostgreSQL so a runaway query cannot pin a connection forever.
- Run Alembic with the sync driver in a separate release job. Do not run migrations from every app worker.

### Security notes — Part B

- Cancellation does not automatically roll back a committed transaction. Commit once, at a known boundary.
- Do not log SQL parameters that contain tokens or password hashes.
- The async driver still needs parameterized queries; async is not an injection defence.
- Pool exhaustion is a denial-of-service vector. Bound concurrency and add request timeouts.

## Part C — Fan out with HTTPX

### C.1 One slow dependency is not an emergency

A status page that calls three services sequentially pays the sum of their latencies:

```text
payments 300 ms + inventory 250 ms + shipping 200 ms = 750 ms
```

If the calls are independent, run them concurrently:

```text
max(300, 250, 200) ≈ 300 ms
```

HTTPX provides an async client with connection pooling, timeouts, and a familiar request API:

```python
import httpx


async def fetch(client: httpx.AsyncClient, url: str) -> int:
    response = await client.get(url)
    return response.status_code
```

Always configure a timeout. The default is generous, and an unbounded call can hang a worker indefinitely:

```python
client = httpx.AsyncClient(timeout=2.0)
```

### C.2 `gather` for partial results

```python
import asyncio


async def statuses(client, urls):
    return await asyncio.gather(*(client.get(url) for url in urls))
```

By default, the first exception cancels the gather and propagates. For a dashboard, one broken partner should not hide the healthy ones. The project's service catches failures per target and returns a `ServiceStatus` for each.

### C.3 Bound concurrency with a semaphore

Fan-out can overwhelm a dependency. If the API has 100 targets or 100 callers, 100 simultaneous outbound requests is a self-inflicted outage:

```python
semaphore = asyncio.Semaphore(max_concurrency)


async def guarded(target):
    async with semaphore:
        return await fetch_one(client, target)
```

The semaphore is a **backpressure** mechanism. It says: at most N calls are in flight; everyone else waits their turn.

### C.4 Timeouts and partial failure

`asyncio.wait_for()` cancels the call when the deadline passes:

```python
try:
    response = await asyncio.wait_for(client.get(target.url), timeout=timeout)
except TimeoutError:
    return ServiceStatus(name=target.name, ok=False, error="timeout", latency_ms=...)
except httpx.HTTPError as exc:
    return ServiceStatus(name=target.name, ok=False, error=str(exc), latency_ms=...)
```

A timeout is not an exception the whole dashboard should inherit. Convert it into a per-service result and keep going.

### C.5 The integration service and route

```python
# app/schemas/integration.py
from pydantic import BaseModel


class ServiceStatus(BaseModel):
    name: str
    ok: bool
    status_code: int | None = None
    latency_ms: float
    error: str | None = None
```

```python
# app/services/integrations.py
import asyncio
import time

import httpx

from app.core.config import IntegrationTarget
from app.schemas.integration import ServiceStatus


async def _fetch_one(
    client: httpx.AsyncClient,
    target: IntegrationTarget,
    timeout: float,
) -> ServiceStatus:
    started = time.perf_counter()
    try:
        response = await asyncio.wait_for(client.get(target.url), timeout=timeout)
    except TimeoutError:
        return ServiceStatus(
            name=target.name,
            ok=False,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            error="timeout",
        )
    except httpx.HTTPError as exc:
        return ServiceStatus(
            name=target.name,
            ok=False,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            error=str(exc),
        )
    return ServiceStatus(
        name=target.name,
        ok=response.is_success,
        status_code=response.status_code,
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
    )


async def fetch_statuses(
    client: httpx.AsyncClient,
    targets: list[IntegrationTarget],
    timeout: float,
    max_concurrency: int,
) -> list[ServiceStatus]:
    semaphore = asyncio.Semaphore(max_concurrency)

    async def guarded(target: IntegrationTarget) -> ServiceStatus:
        async with semaphore:
            return await _fetch_one(client, target, timeout)

    return list(await asyncio.gather(*(guarded(target) for target in targets)))
```

```python
# app/api/v1/integrations.py
from fastapi import APIRouter

from app.api.deps import CurrentUser, HttpClient, SettingsDep
from app.schemas.integration import ServiceStatus
from app.services.integrations import fetch_statuses

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get(
    "/status",
    response_model=list[ServiceStatus],
    summary="Fan out to external services concurrently",
)
async def integration_status(
    client: HttpClient,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> list[ServiceStatus]:
    return await fetch_statuses(
        client,
        settings.integration_targets,
        settings.integration_timeout_seconds,
        settings.integration_max_concurrency,
    )
```

The client is a lifespan-owned resource:

```python
# app/api/deps.py
def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]
```

The targets and limits are settings, so tests and deployments can change them without touching code:

```python
integration_timeout_seconds: float = 2.0
integration_max_concurrency: int = 5
integration_targets: list[IntegrationTarget] = Field(
    default_factory=lambda: [
        IntegrationTarget(name="payments", url="https://example.test/payments/health"),
        IntegrationTarget(name="inventory", url="https://example.test/inventory/health"),
        IntegrationTarget(name="shipping", url="https://example.test/shipping/health"),
    ]
)
```

### C.6 Test fan-out without the network

A real test must not depend on a partner service. `httpx.MockTransport` runs the client against a Python handler:

```python
# tests/test_async.py
def test_integration_fan_out_runs_concurrently() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.15)
        return httpx.Response(200, json={"ok": True})

    async def scenario() -> tuple[float, list]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock:
            started = time.perf_counter()
            statuses = await fetch_statuses(
                mock,
                Settings().integration_targets,
                timeout=2.0,
                max_concurrency=5,
            )
            return time.perf_counter() - started, statuses

    elapsed, statuses = asyncio.run(scenario())
    assert [item.name for item in statuses] == ["payments", "inventory", "shipping"]
    assert all(item.ok for item in statuses)
    assert elapsed < 0.35, f"expected a concurrent fan-out, took {elapsed:.3f}s"
```

The timing assertion is deliberately loose. A CI runner is noisy; the test is checking the order of magnitude, not a benchmark. Three sequential 0.15-second calls would take about 0.45 seconds.

The timeout test overrides the settings dependency and makes one handler slower than the deadline:

```python
def test_integration_timeout_becomes_a_partial_failure(client: TestClient) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/payments"):
            await asyncio.sleep(0.2)
        return httpx.Response(200, json={"ok": True})

    fast_settings = app.state.settings.model_copy(
        update={"integration_timeout_seconds": 0.05}
    )
    mock = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    app.dependency_overrides[get_http_client] = lambda: mock
    app.dependency_overrides[get_app_settings] = lambda: fast_settings
    try:
        response = client.get("/api/v1/integrations/status")
    finally:
        app.dependency_overrides.pop(get_http_client, None)
        app.dependency_overrides.pop(get_app_settings, None)

    by_name = {item["name"]: item for item in response.json()}
    assert by_name["payments"]["ok"] is False
    assert by_name["payments"]["error"] == "timeout"
    assert by_name["inventory"]["ok"] is True
```

### Checkpoint C

- The endpoint returns one result per target.
- Three 0.15-second calls finish in well under 0.35 seconds.
- A slow target becomes `ok: false`, `error: "timeout"`; the rest still succeed.
- Tests do not touch the real network.
- The HTTPX client is created once in lifespan and closed on shutdown.

### Active recall — Part C

1. Why is `await` inside a comprehension of `client.get()` calls concurrent?
2. What does a semaphore protect?
3. Why catch `TimeoutError` per target instead of letting it fail the endpoint?
4. Why does `MockTransport` make a concurrency test deterministic?
5. What happens to in-flight requests when the client disconnects?

### Production considerations — Part C

- Set connect, read, write, and pool timeouts separately; one timeout for everything is usually wrong.
- Add retries only for idempotent calls, with jitter and a cap. A retry storm is worse than a failure.
- Use a circuit breaker for a dependency that is failing consistently.
- Reuse one `AsyncClient`; creating a client per request loses pooling and adds TLS handshakes.
- Bound total fan-out per request and globally. A semaphore per request is not a global limit.

### Security notes — Part C

- Validate outbound URLs. User-controlled URLs create SSRF risk (Chapter 08).
- Do not forward the caller's `Authorization` header to third parties.
- Treat external response bodies as untrusted input; validate and cap size.
- Log the target name and status, not secrets or full response bodies.

## Part D — CPU work, blocking libraries, and cancellation

### D.1 The GIL in one page

CPython runs one thread of Python bytecode at a time in the **default GIL-enabled build**. The GIL is released during many blocking system calls and inside libraries such as NumPy, but pure-Python number crunching does not scale with threads. A free-threaded CPython build (experimental in 3.13, officially supported but optional in 3.14) can run threads on multiple cores when the GIL is disabled; it does not change the advice to use async for I/O, and it still requires thread-safe code.

| Task | Event loop | Thread pool | Process pool |
|---|---|---|---|
| `await db.execute()` | yes | no | no |
| `await client.get()` | yes | no | no |
| `smtplib.send_message()` | no | yes | no |
| Argon2 password hash | no | yes | no |
| Resize 500 images in pure Python | no | no | yes |
| `pandas`/`numpy` heavy work | no | often yes | yes |
| Parse a 2 GB CSV with Python loops | no | no | yes |

`asyncio.to_thread()` and `run_in_threadpool()` use a bounded thread pool. That bound matters: a hundred simultaneous password hashes can exhaust the pool and slow every request.

### D.2 Offload Argon2 and SMTP

Passwords are deliberately expensive to hash. Do not run Argon2 on the event loop:

```python
from starlette.concurrency import run_in_threadpool

hashed = await run_in_threadpool(hash_password, payload.password)
valid = await run_in_threadpool(verify_password, payload.password, user.hashed_password)
```

Email uses blocking `smtplib`:

```python
await run_in_threadpool(send_email, settings, user.email, subject, body)
```

The route stays async; the blocking library runs on a worker thread.

Do not offload trivial operations. The thread hop has overhead. Offload work that actually blocks.

### D.3 Cancellation and transaction boundaries

When a client disconnects, Starlette cancels the request task. The coroutine may be interrupted at any `await`:

```python
async def create_task(...):
    db.add(task)
    await db.flush()
    await db.commit()
```

If cancellation lands between `flush()` and `commit()`, the transaction is rolled back when the session closes. That is usually correct. If it lands after `commit()`, the write happened even though the client saw no response.

Rules that keep cancellation safe:

- Make writes idempotent when the client can retry.
- Commit once, after all related writes.
- Do not perform external side effects (charge a card, send an email) after a commit unless the operation is retry-safe.
- Catch `asyncio.CancelledError` only to clean up, then re-raise it.

```python
try:
    await do_work()
except asyncio.CancelledError:
    await cleanup()
    raise
```

Never swallow cancellation. A swallowed cancel leaves the task running after its request is gone.

### D.4 Timeouts at every boundary

| Boundary | Control |
|---|---|
| HTTP client | `httpx.Timeout(connect=1, read=2, write=2, pool=1)` |
| Individual fan-out | `asyncio.wait_for()` |
| SQL statement | PostgreSQL `statement_timeout` |
| SQLAlchemy pool | `pool_timeout` |
| Whole request | reverse proxy timeout |
| Background job | job-level deadline and retry policy |

A timeout only helps if it cancels the underlying work. `wait_for` cancels the awaitable. A database statement timeout cancels server-side work. A proxy timeout may not cancel the app if the proxy simply hangs up; make the app's own timeout shorter than the proxy's.

### D.5 Process pools for CPU work

For CPU-bound work, use a bounded process pool outside the request path:

```python
from concurrent.futures import ProcessPoolExecutor

pool = ProcessPoolExecutor(max_workers=2)


def resize(path: str) -> str:
    # CPU-heavy pure-Python work
    return path


async def process(path: str) -> str:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(pool, resize, path)
```

On Windows, process pools need an importable module and the `if __name__ == "__main__":` guard. In a web app, prefer a job queue (Chapter 10) so a deploy or crash does not lose accepted work.

### Checkpoint D

- Argon2 and `smtplib` run off the event loop.
- You can explain why a thread pool does not speed up pure-Python CPU work.
- Cancellation rolls back uncommitted work and is re-raised.
- Every external boundary has a timeout.
- CPU-heavy work is not run per request without a bound.

### Active recall — Part D

1. Why does `run_in_threadpool` help `smtplib` but not a tight Python loop?
2. What happens if you swallow `CancelledError`?
3. Where can cancellation land between `flush()` and `commit()`?
4. Why is a process pool a poor fit for per-request work?
5. Which timeout should be shorter: the proxy or the application?

### Production considerations — Part D

- Cap the thread pool; unbounded hashing is a denial-of-service vector.
- Separate interactive requests from bulk CPU jobs.
- Make background jobs durable before adding more async.
- Watch pool wait time, not only query time.
- Use a load test to find the concurrency where p95 latency crosses the SLO.
- Treat free-threaded CPython as a deployment decision: pin the interpreter version, verify that every native extension loads without re-enabling the GIL, and benchmark the workload before and after. It is not a drop-in performance win for I/O-bound services.

### Security notes — Part D

- A cancelled authorization check is not an approval.
- Do not log full exception bodies from third-party services; they may echo credentials.
- Rate-limit password hashing endpoints; Argon2 is intentionally expensive.
- Treat process-pool inputs as untrusted; pickle-based IPC can execute code if misused.

## Part E — Test the async features

### E.1 Run the whole suite

```bash
cd projects/backend-journey/task-api
uv run pytest -q
```

Expected:

```text
.........................................                                [100%]
41 passed, 1 warning in 38.42s
```

The warning is the Starlette `httpx2` deprecation seen since Chapter 06. It does not affect the API.

### E.2 Static checks

```bash
uv run ruff check app tests
uv run mypy app tests
```

Expected:

```text
All checks passed!
Success: no issues found in 54 source files
```

### E.3 Live async server

```bash
uv run uvicorn app.main:app --reload --port 8000
```

In another terminal:

```bash
curl -sS http://127.0.0.1:8000/api/v1/health
curl -sS http://127.0.0.1:8000/version
```

Expected:

```json
{"status":"ok","environment":"development","version":"1.3.0"}
{"version":"1.3.0"}
```

The health route performs `await db.execute(text("SELECT 1"))`, so a successful response proves the async engine, asyncpg, and the event loop are working together.

### E.4 The new concurrency tests

`tests/test_async.py` contains two tests:

- `test_integration_fan_out_runs_concurrently` calls the service directly with a mocked transport and asserts the elapsed time is consistent with concurrent execution.
- `test_integration_timeout_becomes_a_partial_failure` drives the authenticated endpoint, makes payments slow, and asserts a per-service timeout without failing the whole response.

Run just those:

```bash
uv run pytest -q tests/test_async.py
```

Expected:

```text
2 passed, 1 warning
```

### E.5 Migration check

```bash
uv run alembic current
uv run alembic history --verbose | head -20
```

Expected current revision:

```text
5a1c9e7d2b30 (head)
```

### Checkpoint E

- `41 passed`.
- Ruff and mypy are clean.
- The live health route returns `200` through asyncpg.
- The timeout test reports a partial failure, not a 500.
- Alembic is on the timezone-aware migration.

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

Deck export: [`book/revision/09-async-python-concurrency.tsv`](revision/09-async-python-concurrency.tsv), cards `09-001` to `09-025`.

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
