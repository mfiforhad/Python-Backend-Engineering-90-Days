# 11.4 — Resilient Third-party APIs

Set time budgets, retry only safe operations, and use circuit breakers, bulkheads, and fallbacks.

## Part D — Third-party APIs that fail gracefully

### D.1 Every call needs a budget

An external call without a timeout is a slow-motion outage. Set a total deadline and a connect deadline, and keep them short enough that a normal request still fits inside your own SLA:

```python
import httpx

timeout = httpx.Timeout(5.0, connect=2.0)
client = httpx.AsyncClient(timeout=timeout, limits=httpx.Limits(max_connections=20))
```

The Chapter 09 fan-out already does this with `asyncio.wait_for` and a semaphore. Reuse that pattern instead of inventing a second one.

### D.2 Retries only where they are safe

| Call | Safe to retry? |
|---|---|
| `GET` | yes |
| `PUT` / `DELETE` | yes (idempotent by definition) |
| `POST` with an idempotency key | yes, if the provider honours the key |
| `POST` without a key (for example a charge) | **no** |

Retry on connection errors, timeouts, `429`, and `5xx`. Do **not** retry `400`, `401`, `403`, `404`, or `422`; the request is wrong and will stay wrong. Honour `Retry-After` on `429`.

Backoff should be exponential with jitter, so a hundred clients do not retry in lockstep:

```python
import asyncio
import random


async def retry_delay(attempt: int, base: float = 0.5, cap: float = 8.0) -> None:
    delay = min(cap, base * (2 ** attempt))
    await asyncio.sleep(delay * random.uniform(0.5, 1.0))
```

### D.3 Circuit breaker

Retries handle a blip. A circuit breaker handles a dependency that is down for minutes:

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: failure threshold reached
    Open --> HalfOpen: cool-down elapsed
    HalfOpen --> Closed: probe succeeds
    HalfOpen --> Open: probe fails
```

- **Closed:** calls pass; count failures.
- **Open:** fail fast without calling; return a cached or degraded result.
- **Half-open:** allow one or two probes; close on success.

Implement it with a Redis counter and a timestamp, or use a small library. Keep the state **per dependency**, not global: email being down should not stop webhook delivery.

### D.4 Bulkheads and fallbacks

A bulkhead gives each dependency its own connection pool and concurrency limit, so one slow service cannot exhaust every worker. A fallback is a deliberate, business-approved answer when the dependency is unavailable:

- exchange rates: last known cached rate, marked stale;
- shipping estimate: "calculated at checkout";
- recommendation widget: empty list.

A fallback must never pretend a **write** succeeded. If a payment provider is down, fail the request; do not silently queue a charge that may never happen.

### D.5 What to record

Log one structured line per external call: dependency name, method, URL **without secrets**, status, latency, attempt, and the request id from Chapter 07. Emit a metric for latency and error rate. You cannot debug a dependency you cannot see.

### D.6 Checkpoint

- [ ] Connect and read timeouts are set.
- [ ] Only idempotent calls are retried.
- [ ] `Retry-After` is honoured.
- [ ] Backoff has jitter and a cap.
- [ ] A breaker isolates each dependency.
- [ ] Fallbacks never fake a successful write.

---
