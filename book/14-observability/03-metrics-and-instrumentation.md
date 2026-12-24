# 14.3 — Metrics and Instrumentation

Instrument RED/USE signals, interpret histograms and percentiles, and control label cardinality.

## Part C — 🟢 Metrics: RED, USE, and honesty about percentiles

### C.1 What to measure

**RED** for every request path:

- **Rate**: requests per second.
- **Errors**: failures per second (5xx; and separately 4xx to see client bugs).
- **Duration**: latency distribution.

**USE** for every resource:

- **Utilization**: how busy (CPU, DB pool, disk).
- **Saturation**: how much work is waiting (queue length, pool wait time).
- **Errors**: resource failures.

Plus business signals that matter more than any infrastructure graph: jobs processed, webhook deliveries pending/dead, import rows failed, emails bounced.

### C.2 A minimal metrics module

You do not need a framework to learn the shape. This module emits Prometheus text format:

```python
# FILE: app/core/metrics.py
from __future__ import annotations

import threading
import time
from collections import Counter
from collections.abc import Iterable

_LOCK = threading.Lock()

_requests: Counter[tuple[str, str, str]] = Counter()
_in_flight = 0

_BUCKETS = (0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)
_DURATION_SUM = 0.0
_DURATION_COUNT = 0
_DURATION_BUCKETS: Counter[float] = Counter()

_JOB_RESULTS: Counter[str] = Counter()


def observe_request(method: str, route: str, status: int, seconds: float) -> None:
    global _in_flight, _DURATION_SUM, _DURATION_COUNT
    with _LOCK:
        _requests[(method, route, str(status))] += 1
        _DURATION_SUM += seconds
        _DURATION_COUNT += 1
        for bound in _BUCKETS:
            if seconds <= bound:
                _DURATION_BUCKETS[bound] += 1


def inc_in_flight(delta: int) -> None:
    global _in_flight
    with _LOCK:
        _in_flight += delta


def observe_job(result: str) -> None:
    with _LOCK:
        _JOB_RESULTS[result] += 1


def _labels(items: Iterable[tuple[str, str]]) -> str:
    return ",".join(f'{key}="{value}"' for key, value in items)


def render() -> str:
    lines: list[str] = []
    with _LOCK:
        lines.append("# HELP http_requests_total Total HTTP requests.")
        lines.append("# TYPE http_requests_total counter")
        for (method, route, status), count in sorted(_requests.items()):
            labels = _labels(
                [("method", method), ("route", route), ("status", status)]
            )
            lines.append(f"http_requests_total{{{labels}}} {count}")

        lines.append("# HELP http_requests_in_flight Requests currently running.")
        lines.append("# TYPE http_requests_in_flight gauge")
        lines.append(f"http_requests_in_flight {_in_flight}")

        lines.append(
            "# HELP http_request_duration_seconds Request duration."
        )
        lines.append("# TYPE http_request_duration_seconds histogram")
        for bound in _BUCKETS:
            lines.append(
                f'http_request_duration_seconds_bucket{{le="{bound}"}} '
                f"{_DURATION_BUCKETS[bound]}"
            )
        lines.append(
            f'http_request_duration_seconds_bucket{{le="+Inf"}} {_DURATION_COUNT}'
        )
        lines.append(
            f"http_request_duration_seconds_sum {_DURATION_SUM}"
        )
        lines.append(
            f"http_request_duration_seconds_count {_DURATION_COUNT}"
        )

        lines.append("# HELP jobs_processed_total Jobs finished, by result.")
        lines.append("# TYPE jobs_processed_total counter")
        for result, count in sorted(_JOB_RESULTS.items()):
            lines.append(
                f'jobs_processed_total{{result="{result}"}} {count}'
            )
    return "\n".join(lines) + "\n"
```

The histogram buckets are **cumulative**: a 120 ms request increments every bucket from 250 ms upward. That is why `le="+Inf"` equals the count.

### C.3 Middleware and the endpoint

```python
# FILE: app/core/middleware.py (addition)
import time

from app.core import metrics


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        metrics.inc_in_flight(1)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            elapsed = time.perf_counter() - started
            metrics.observe_request(
                request.method, _route(request), 500, elapsed
            )
            raise
        finally:
            metrics.inc_in_flight(-1)
        elapsed = time.perf_counter() - started
        metrics.observe_request(
            request.method, _route(request), response.status_code, elapsed
        )
        return response


def _route(request: Request) -> str:
    route = request.scope.get("route")
    return getattr(route, "path", "unmatched")
```

`_route` uses the **route template** (`/api/v1/tasks/{task_id}`), not the raw path. This is the single most important label decision in the chapter: a raw path with an ID creates one time series per object, and your metric store melts.

```python
# FILE: app/api/v1/metrics.py
from fastapi import APIRouter, Response

from app.core.metrics import render

router = APIRouter(tags=["metrics"])


@router.get("/metrics", include_in_schema=False)
def metrics_endpoint() -> Response:
    return Response(render(), media_type="text/plain; version=0.0.4")
```

Mount it in the router, or expose metrics on a **separate port** that is not routed through the public proxy. Metrics often include internal names; do not publish them to the internet by accident.

### C.4 Read a histogram: percentiles, not averages

An average of 100 ms can hide a 5% group waiting 3 seconds. Percentiles show the tail:

- **p50**: the typical user.
- **p95**: a mildly unlucky user (a good SLO target for most APIs).
- **p99**: the tail; watch it, but do not over-index on a single spike.

PromQL to compute p95 from the histogram:

```promql
histogram_quantile(
  0.95,
  sum by (le, route) (
    rate(http_request_duration_seconds_bucket[5m])
  )
)
```

Error ratio:

```promql
sum(rate(http_requests_total{status=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))
```

Throughput per route:

```promql
sum by (route) (rate(http_requests_total[5m]))
```

Why not just store per-request latency and query a percentile? Because that is expensive at scale. Histograms trade a little precision for bounded storage; choose bucket boundaries around your SLO (for a 300 ms SLO, have a 250 ms and a 500 ms bucket).

### C.5 Label discipline and cardinality

Every unique label combination is a **time series**. Cardinality is the cost driver.

| Label | Verdict | Why |
|---|---|---|
| `method` | good | ~5 values |
| `route` (template) | good | bounded by your API |
| `status` | good | ~20 values |
| `error_code` (enum) | good | bounded set |
| `user_id` / `email` | **bad** | one series per user |
| `task_id` / UUID | **bad** | unbounded |
| raw `path` | **bad** | unbounded |
| `region`, `version` | usually fine | small, useful dimensions |

Rule: if a label can take more than a few dozen values, it belongs in a **log or trace**, not a metric. If you need "per user" analytics, aggregate in the database or a warehouse, not in Prometheus.

Also count *multi-process* reality: with four Uvicorn workers, this in-process registry has four copies. `prometheus_client` has a multiprocess mode; or scrape each worker; or run one process per container and scrape each container. Do not add counters from different processes as if they were one.

### C.6 Resource and business metrics

- **DB pool**: SQLAlchemy exposes `engine.pool.checkedout()`, `checkedin()`, `overflow()`, and the pool size. Export checked-out and waiting as gauges. A pool at 100% utilization is a latency incident waiting to happen.
- **Queue age**: `max(now - created_at)` for pending jobs, or the oldest unlocked row. This is the metric that catches a stuck worker while the API looks healthy.
- **Webhook backlog**: pending deliveries, dead deliveries, oldest pending age.
- **Imports**: rows processed, rows failed, jobs dead.
- **Cache hit ratio**: hits / (hits + misses); a sudden drop means a cache key or eviction change.
- **Business**: tasks created per minute, logins, payments authorized vs declined. These catch bugs that infrastructure metrics miss.

### C.7 Checkpoint

- [ ] Requests produce rate, error, and duration metrics.
- [ ] Latency is a histogram with SLO-shaped buckets.
- [ ] Labels are bounded; route templates, not raw paths.
- [ ] Queue age and pool saturation are visible.
- [ ] You know how multi-process scraping works in your deployment.

---
