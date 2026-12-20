# 09.1 — Event Loop and Concurrency Model

> **You are here:** Stage 3 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → **09 Async Python & Concurrency** → 10 Caching, Jobs & Messaging
>
> **Roadmap reference:** [Part 9 — Async Python and Concurrency](../../archive/Python-Backend-Engineering-90-Days.md#part-9-async-python-and-concurrency)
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
