# Appendix F — Python Bridge

> **You are here:** Reference → [Book index](../README.md) → **Appendix F · Python Bridge**
>
> **Use for:** the intermediate Python a backend needs, taught just in time across the chapters and summarized here. This is not a language tutorial; it is the bridge between "knows basic Python" and "reads a FastAPI codebase".

## 1. Type hints

Type hints document intent and let tools like `mypy` find bugs before runtime.

```python
from collections.abc import Sequence
from uuid import UUID

def total_cents(prices: Sequence[int]) -> int:
    return sum(prices)

def find_user(user_id: UUID) -> dict[str, object] | None:
    ...
```

- Hints are **not enforced at runtime**; `mypy`/`pyright` enforce them at check time.
- Prefer concrete types in signatures; avoid `Any`.
- `str | None` (3.10+) is the modern `Optional[str]`.

## 2. Dataclasses

For plain data carriers, `@dataclass` removes boilerplate.

```python
from dataclasses import dataclass, field

@dataclass(frozen=True, slots=True)
class Money:
    amount_cents: int
    currency: str = "USD"

    def __post_init__(self) -> None:
        if self.amount_cents < 0:
            raise ValueError("Money cannot be negative")
        if len(self.currency) != 3 or not self.currency.isupper():
            raise ValueError("Currency must be a 3-letter uppercase code")

    def add(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("Cannot add different currencies")
        return Money(self.amount_cents + other.amount_cents, self.currency)
```

- `frozen=True` makes it immutable; `slots=True` saves memory.
- Pydantic models are for **validation at the edge**; dataclasses are for internal values.

## 3. Decorators

A decorator wraps a function to add behavior.

```python
import functools
import time

def timed(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"{fn.__name__} took {time.perf_counter() - start:.3f}s")
    return wrapper

@timed
def load_report() -> None:
    ...
```

- Always use `functools.wraps` to preserve metadata.
- FastAPI decorators (`@app.get`) and dependency injection build on this pattern.
- Decorators are how frameworks register routes, middleware, and fixtures.

## 4. Generators and iterators

Generators yield lazily, which matters for large data and streaming.

```python
def chunked(lines: list[str], size: int):
    for i in range(0, len(lines), size):
        yield lines[i:i + size]

for batch in chunked(rows, 1000):
    insert_many(batch)
```

- Use generators for streaming CSV/JSON and batching inserts.
- An iterator is exhausted after use; recreate or use `itertools.tee` if needed.
- `yield` in a FastAPI dependency means "setup before, teardown after".

## 5. Context managers

`with` guarantees cleanup even on error.

```python
from contextlib import contextmanager

@contextmanager
def transaction(session):
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
```

- File handles, DB sessions, and locks are context managers.
- Prefer `contextlib.asynccontextmanager` for async resources.
- Use them to make transaction and lock boundaries obvious.

## 6. Comprehensions and functional tools

```python
active = [u for u in users if u.is_active]
by_id = {u.id: u for u in users}

from itertools import islice
first_ten = list(islice(gen, 10))
```

- Comprehensions are fine for simple transforms; a loop is clearer for complex logic.
- Avoid nested comprehensions with side effects.

## 7. Error handling

```python
class DomainError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code

try:
    service.complete(task_id)
except DomainError as exc:
    raise HTTPException(status_code=409, detail=exc.code)
```

- Define domain exceptions; translate them at the API boundary.
- Do not catch `Exception` broadly unless you re-raise or log with context.
- Never use exceptions for normal control flow.

## 8. Logging

```python
import logging

logger = logging.getLogger(__name__)

logger.info("task_completed", extra={"task_id": str(task_id), "actor_id": str(actor_id)})
```

- Configure logging once at startup; do not `logging.basicConfig` in libraries.
- Log structured fields (`extra`/JSON), not f-strings with secrets.
- Use levels meaningfully: `info` for events, `warning` for degraded, `error` for failures.

## 9. Modules and packages

```text
app/
├── __init__.py
├── main.py
├── api/
│   ├── __init__.py
│   └── routes.py
├── services/
└── repositories/
```

- One responsibility per module; avoid circular imports by drawing a dependency direction.
- Use absolute imports (`from app.services.tasks import TaskService`).
- `__init__.py` can re-export a public API, but keep it small.

## 10. Environment and dependencies

```bash
uv add fastapi
uv add --dev pytest
uv run python -c "print('ok')"
```

- Pin runtime and dev dependencies; separate them.
- Never import from a virtualenv path directly.
- Read settings from the environment, not hard-coded constants.

## 11. Async essentials

```python
import asyncio

async def fetch_all(client, urls):
    tasks = [client.get(u) for u in urls]
    return await asyncio.gather(*tasks)

# bound concurrency
sem = asyncio.Semaphore(10)
async def fetch_one(client, url):
    async with sem:
        return await client.get(url)
```

- `async def` with no `await` still needs the event loop to call it.
- A blocking call inside `async def` stalls everything; use async libraries or `await asyncio.to_thread(...)`.
- `gather` runs concurrently but does not cap concurrency; add a `Semaphore`.

## 12. Common Python traps in backend code

| Trap | Symptom | Fix |
|---|---|---|
| Mutable default argument | Shared state across calls | Use `None` then create inside |
| Blocking in `async def` | Stalls the event loop | Async lib or `to_thread` |
| Catching `Exception` broadly | Hidden bugs | Catch specific types |
| Using `assert` for validation | Disabled under `-O` | Raise explicit errors |
| Timezone-naive datetimes | Wrong ordering/dedupe | Use timezone-aware UTC |
| Float money | Rounding errors | Integer cents or `Decimal` |
| Bare `except: pass` | Silent failures | Handle or re-raise |

## 13. Quick reference

| Need | Idiom |
|---|---|
| Immutable value | `@dataclass(frozen=True, slots=True)` |
| Lazy sequence | Generator with `yield` |
| Guaranteed cleanup | `with` / context manager |
| Wrap behavior | Decorator with `functools.wraps` |
| Concurrency limit | `asyncio.Semaphore` |
| Translate errors | Domain exception → `HTTPException` |
| Structured log | `logger.info(msg, extra={...})` |

## See also

- [09 — Async Python & Concurrency](../09-async-python-concurrency/README.md) for the async chapter.
- [18 — Advanced Architecture](../18-advanced-architecture.md) for where these patterns live.
