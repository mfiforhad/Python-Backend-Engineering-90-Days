# 09.4 — CPU Work, Blocking, and Cancellation

Offload CPU/blocking work safely and preserve transaction boundaries when cancellation and timeouts occur.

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
