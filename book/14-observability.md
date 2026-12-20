# 14 — Observability

> **You are here:** Stage 4 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → [13 Deployment & DevOps](13-deployment-devops.md) → **14 Observability** → 15 Performance & Load Testing
>
> **Roadmap reference:** [Part 14 — Observability](../archive/Python-Backend-Engineering-90-Days.md#part-14-observability)
>
> **Tier:** 🟢 Core + 🟡 Professional · **Time:** 12–16 hours · **Core prerequisites:** `07`, `12`, and the 🟢 sections of `13`. **Professional extension prerequisites:** `10`, `10a`, `11`, and the 🟡 sections of `13` for queue, real-time, integration, tracing, SLO, and incident drills.

## What you will build

The Core path instruments the API and deployment from Chapters 07, 12, and the 🟢 parts of 13. The Professional extension adds the queue, real-time, and integration signals introduced in Chapters 10, 10a, and 11, plus the 🟡 deployment path. This chapter makes the system **explain itself** when something goes wrong:

1. **Structured logs** — one JSON object per event, with request and trace IDs, honest levels, and redaction before a secret is written.
2. **Metrics** — RED metrics for requests, USE metrics for resources, a `/metrics` endpoint, histogram percentiles, and the label discipline that keeps cardinality sane.
3. **Health and synthetic checks** — shallow liveness, dependency-aware readiness, and a check that runs from outside the network.
4. **Distributed traces** — OpenTelemetry spans across the API, the database, HTTP calls, and the worker, correlated with logs.
5. **Error tracking** — Sentry-style grouping, releases, breadcrumbs, and PII scrubbing.
6. **SLIs, SLOs, and alerts** — an error budget, a burn-rate alert that pages a human, and runbooks that say what to do at 3 a.m.
7. **Incident practice** — severity levels, roles, communication, a blameless postmortem template, and a game day.
8. **Production profiling** — `py-spy` to see where a live process is actually spending time, and the cost controls that keep observability affordable.

```text
task-api/
├── app/
│   ├── core/
│   │   ├── logging.py                 # extend: redaction + trace/request fields
│   │   ├── metrics.py                 # NEW: counters, gauges, histogram exposition
│   │   ├── telemetry.py               # NEW: OpenTelemetry setup (optional)
│   │   └── middleware.py              # extend: metrics middleware
│   ├── api/v1/
│   │   ├── health.py                  # extend: /livez and /readyz
│   │   └── metrics.py                 # NEW: /metrics (or a separate port)
│   └── worker.py                      # extend: spans + job metrics
├── deploy/
│   ├── prometheus.yml                 # NEW: scrape config
│   ├── grafana/dashboard.json         # NEW: RED dashboard
│   └── alerts.yml                     # NEW: symptom alerts
├── docs/
│   ├── slo.md                         # NEW: SLIs, SLOs, error budget
│   ├── runbooks/                      # NEW: one runbook per alert
│   └── postmortems/                   # NEW: template + one example
└── tests/
    └── test_observability.py          # NEW: redaction + metric labels
```

By the end you will:

- Read a JSON log line and reconstruct the request without opening the source.
- Explain why `user_id` is a terrible metric label and `route` is a tolerable one.
- Compute a p95 from a histogram and say why an average hides the problem.
- Write an alert that fires on **symptoms** (users are failing) rather than causes (CPU is 81%).
- State an SLO, compute the error budget, and alert on burn rate.
- Correlate a slow request's log, trace, and metric by one ID.
- Capture a live Python profile without restarting the process.
- Run a blameless postmortem that produces owned, dated actions.

## Why it matters

A hospital patient has monitors: heart rate, oxygen, blood pressure, and an alarm that wakes a nurse. The monitors do not cure anything. They make a problem **visible while it is still small**, and they let a stranger take over the shift without asking, "How is this patient doing?"

Your API is the patient.

- **Logs** are the patient's diary: discrete events, rich detail, expensive to read in bulk.
- **Metrics** are the monitors: cheap numbers over time, perfect for "how is it" and "is it getting worse".
- **Traces** are the patient's journey through the hospital: which departments, in what order, where the wait was.
- **Alerts** are the nurse call: a small, deliberate signal that someone must act now.
- **Runbooks and postmortems** are the shift handover: what this alarm means, what to try, and what we learned.

The failure mode this chapter prevents is **silent breakage**. An API that returns `500` to 4% of users is not "down", so a naive uptime check says green. A queue that lags 40 minutes still answers `200`. A p99 that triples while the average is flat looks fine on a dashboard built by someone who only plotted the mean. Observability is the difference between *"users say it is slow"* and *"checkout p95 rose from 240 ms to 1.9 s at 14:02, after deploy `sha-abc123`, and the trace shows the payment call waiting on a database lock."*

The second failure mode is **data you cannot afford**. Logging every request body, labelling metrics with user IDs, and tracing 100% of traffic can cost more than the servers. Good observability is deliberately sampled, redacted, and retained.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Observability** | Ability to understand internal state from external signals | logs + metrics + traces |
| **Structured log** | A log event as key/value data, usually JSON | `{"event":"request",...}` |
| **Correlation ID** | One ID linking all events for a request | `request_id` |
| **Trace ID** | ID linking all spans in one distributed transaction | W3C `traceparent` |
| **Span** | One timed operation inside a trace | `db.query tasks` |
| **Metric** | A number recorded over time | request count, latency |
| **Counter** | A metric that only increases | `http_requests_total` |
| **Gauge** | A metric that goes up and down | in-flight requests |
| **Histogram** | Bucketed distribution used for percentiles | latency ≤ 100 ms, 250 ms, … |
| **Label** | A key/value dimension on a metric | `route="/tasks"` |
| **Cardinality** | The number of unique label combinations | user-id labels explode it |
| **RED** | Rate, Errors, Duration | request health |
| **USE** | Utilization, Saturation, Errors | resource health |
| **SLI** | The measurement | 99.95% of requests < 300 ms |
| **SLO** | The target for an SLI | 99.9% success per 30 days |
| **SLA** | A contract with consequences | refund if below 99.5% |
| **Error budget** | Allowed unreliability = 1 − SLO | 43.2 min/month at 99.9% |
| **Burn rate** | How fast budget is being spent | 1× = budget lasts the window |
| **Alert** | A signal that a human must act | p95 latency SLO burning |
| **Symptom vs cause** | What users feel vs why | 5xx rate vs high CPU |
| **Runbook** | Steps for a known alert | check pool, restart worker |
| **Incident** | An unplanned degradation requiring coordination | payment failures |
| **Postmortem** | A blameless review after an incident | timeline + actions |
| **Sampling** | Keeping a fraction of data | 10% of traces |
| **Redaction** | Removing secrets/PII before storage | mask tokens |
| **Exporter** | Sends telemetry to a backend | OTLP, Prometheus scrape |
| **Prometheus** | Metrics store and query language | `rate(...[5m])` |
| **Grafana** | Dashboards over metrics/logs | RED dashboard |
| **OpenTelemetry** | Vendor-neutral telemetry standard | traces, metrics, logs |
| **Sentry** | Error tracking with grouping and releases | exception + stack |
| **py-spy** | Sampling profiler for a running Python process | `py-spy top --pid` |
| **Synthetic check** | A fake user from outside your network | login every minute |

## Before you start

Use the `task-api` project from Chapters 05–13. It already has JSON logging (`app/core/logging.py`), a request-ID context variable, and a request middleware that logs method, path, status, and duration. This chapter extends that foundation; it does not replace it.

Environment during authoring: Windows, Python 3.13.7, uv 0.12.7, Docker 29.8.2 installed but **not running**. Prometheus, Grafana, a collector, Sentry, and the container stack could not run here, so those steps are labeled **NOT YET RUN**. The logging/metrics code below is written against the pinned FastAPI/Starlette/SQLAlchemy versions in the project.

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv run python --version
uv run pytest -q -m "not e2e"
```

Add the optional observability tools (skip any you cannot run; the core metrics code has no new dependency):

```bash
# RUN IN: Any shell
uv add prometheus-client
uv add --dev sentry-sdk
```

For tracing, add the OpenTelemetry distribution and instrumentation:

```bash
# RUN IN: Any shell
uv add "opentelemetry-distro[otlp]" "opentelemetry-instrumentation-fastapi" "opentelemetry-instrumentation-sqlalchemy" "opentelemetry-instrumentation-httpx"
uv run opentelemetry-bootstrap -a install
```

**NOT YET RUN.** If the last command cannot reach the network on your machine, install the instrumentations explicitly with `uv add`; pin versions in `uv.lock` as always.

Start the lab dependencies for the parts that need them:

```bash
# RUN IN: Any shell
docker compose up -d db redis
```

**NOT YET RUN** in this environment (Docker daemon unavailable). If Docker is unavailable, you can still complete the metrics and logging code by running a request against `/livez`; the database-backed readiness check will fail, which is itself a useful observation.

---

## Part A — 🟢 Signals, and the cost of collecting them

### A.1 The three pillars, plus events

```mermaid
flowchart LR
    R[Request] --> L[Logs\nevents with context]
    R --> M[Metrics\nnumbers over time]
    R --> T[Traces\ncausal spans]
    L --> B[Backend]
    M --> B
    T --> B
    B --> D[Dashboards]
    B --> A[Alerts]
    B --> I[Incident review]
```

*Caption: logs, metrics, and traces answer different questions; correlation IDs let you move between them.*

| Signal | Answers | Cost shape | Best at |
|---|---|---|---|
| Log | *What exactly happened?* | grows with events and detail | debugging a specific failure |
| Metric | *How much, how often, how bad?* | grows with label cardinality | dashboards and alerts |
| Trace | *Where did the time go?* | grows with traffic × spans | slow requests, distributed calls |
| Event | *What changed?* | small, bursty | deploys, flags, config changes |

A deploy marker on a dashboard is worth more than most dashboards. When latency changes, the first question is "what shipped?" — and the answer should already be on the graph.

### A.2 The questions to design for

Before adding a signal, write down the question it answers:

1. Are users failing right now? (error rate, status codes)
2. Are users waiting? (latency percentiles, queue age)
3. Is a dependency unhealthy? (DB/Redis/SMTP errors, pool saturation)
4. What changed? (deploy marker, flag flip, config change)
5. Which request was it, and where did it spend time? (trace + logs by ID)

A signal that answers none of these is decoration.

### A.3 Checkpoint

- [ ] You can name the three pillars and the question each answers.
- [ ] You have deploy markers on a time axis.
- [ ] You know which signal you will use for alerts (metrics, not logs).

---

## Part B — 🟢 Logs that survive an incident

### B.1 The existing pipeline

`app/core/logging.py` already emits one JSON object per log record, including a request ID from a `ContextVar`. That is a strong start: logs are machine-parseable, and the request ID is available anywhere in the call chain without passing it as an argument.

```python
# FILE: app/core/logging.py (existing shape)
payload = {
    "timestamp": datetime.now(UTC).isoformat(),
    "level": record.levelname,
    "logger": record.name,
    "message": record.getMessage(),
    "request_id": request_id_ctx.get(),
}
for key, value in record.__dict__.items():
    if key not in _RESERVED and not key.startswith("_"):
        payload[key] = value
```

Use `logger.info("event name", extra={"key": value})`; do **not** format data into the message string. A message like `"task 42 created for user 7"` is unqueryable; `{"event":"task_created","task_id":"42","user_id":"7"}` is a filter.

### B.2 Levels are a contract

| Level | Use | Example |
|---|---|---|
| `DEBUG` | local diagnosis, off in production | cache key choice |
| `INFO` | significant normal events | request completed, job finished |
| `WARNING` | degraded but handled | retry, fallback, lockout |
| `ERROR` | a request/job failed, needs attention | unhandled exception |
| `CRITICAL` | the service cannot do its job | startup invariant broken |

Rules:

- Do not log an `ERROR` for every 4xx; a `422` is the client's problem. Log validation failures at `INFO`/`WARNING` with a count, not a stack trace.
- Do not log the same exception twice (middleware + handler + service). Pick one boundary.
- Keep `INFO` volume bounded. If a log line fires on every request, it must be cheap and useful.

### B.3 Redaction before the write

A logger that writes `Authorization`, `Cookie`, passwords, tokens, or full request bodies is a credential leak with retention. Add a filter that rewrites known-sensitive keys:

```python
# FILE: app/core/logging.py (addition)
SENSITIVE_KEYS = {
    "authorization",
    "cookie",
    "password",
    "new_password",
    "access_token",
    "refresh_token",
    "secret",
    "api_key",
    "jwt",
    "set-cookie",
}


def _redact(value: object) -> object:
    if isinstance(value, dict):
        return {
            key: ("***" if key.lower() in SENSITIVE_KEYS else _redact(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    return value
```

Use it in the formatter for extra fields that may contain structured data, and never pass raw headers as a single string. A denylist is a backstop, not permission to log anything you like.

Add a unit test so the redaction cannot be quietly removed:

```python
# FILE: tests/test_observability.py
import json
import logging

from app.core.logging import JsonFormatter


def test_sensitive_fields_are_redacted() -> None:
    record = logging.LogRecord(
        name="app.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="auth attempt",
        args=(),
        exc_info=None,
    )
    record.extra_payload = {"authorization": "Bearer secret", "user": "alice"}
    output = json.loads(JsonFormatter().format(record))
    assert output["extra_payload"]["authorization"] == "***"
    assert output["extra_payload"]["user"] == "alice"
```

### B.4 Correlation IDs and trace IDs

The request ID is already set by middleware and echoed in `X-Request-ID`. For distributed tracing, add the trace ID to every log line. With OpenTelemetry active, the current span's context knows it:

```python
# FILE: app/core/logging.py (concept, not a hard dependency)
def _trace_id() -> str:
    try:
        from opentelemetry import trace

        span = trace.get_current_span()
        context = span.get_span_context()
        if context.is_valid:
            return format(context.trace_id, "032x")
    except Exception:
        pass
    return "-"
```

Then include `"trace_id": _trace_id()` in the payload. Now a log line links to a trace, and a trace links back to logs. If you do not adopt tracing yet, the request ID alone is still enough to correlate one service; add a `traceparent` header to outbound calls when you do.

**Never trust a client-supplied correlation ID.** Chapter 07's `clean_request_id` already rejects control characters and long values; keep that validation. A header echoed into logs is an injection vector for log forging.

### B.5 Sampling and retention

- **Errors and slow requests: keep 100%.** They are the ones you debug.
- **Routine INFO: sample or aggregate.** Counters belong in metrics, not one log line per request.
- **Trace sampling: start at 10% and tail-sample errors/slow spans** at the collector if supported.
- **Retention by value:** debug 3–7 days, application logs 30 days, audit logs per policy (often months/years). Audit and debug have different jobs.

### B.6 Checkpoint

- [ ] Logs are JSON with `request_id` and, when tracing is on, `trace_id`.
- [ ] No secret, token, cookie, or password can reach a log through a known field.
- [ ] 4xx client errors do not page anyone.
- [ ] Retention is a documented decision, not the default.

---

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

## Part D — 🟢 Health, readiness, and synthetic checks

Chapter 13 separated liveness from readiness. Observability adds the outside view.

| Check | Runs from | Question | On failure |
|---|---|---|---|
| `/livez` | orchestrator | process alive? | restart |
| `/readyz` | load balancer | can serve traffic? | remove instance |
| `/api/v1/health` | deploy/smoke | API + DB reachable? | fail deploy |
| Synthetic | outside the network | can a user complete a journey? | page |

```python
# FILE: app/api/v1/health.py (addition)
@router.get("/livez", include_in_schema=False)
async def livez() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz", include_in_schema=False)
async def readyz(db: DbSession) -> dict[str, str]:
    await db.execute(text("SELECT 1"))
    return {"status": "ready"}
```

`/readyz` touches the database; `/livez` does not. A readiness failure removes the instance from rotation; it does not restart it.

A synthetic check is a tiny script (or a hosted monitor) that logs in and reads one record every minute:

```bash
# RUN IN: Any shell
curl -fsS https://api.example.com/api/v1/health
```

**NOT YET RUN** against a real deployment. A health endpoint that only checks "the process is up" cannot catch a broken login flow, a full disk that has not yet failed writes, or a DNS change that makes SMTP unreachable. Synthetic checks catch what internal checks cannot see: the path a user actually takes.

Health endpoints are also a security surface: they must not leak versions, stack traces, or configuration. Return `{"status":"ok"}` publicly; keep detail in logs.

### D.1 Checkpoint

- [ ] Liveness is shallow; readiness checks dependencies.
- [ ] One synthetic journey runs from outside the network.
- [ ] Health responses leak no internals.

---

## Part E — 🟡 Tracing with OpenTelemetry

### E.1 What a trace gives you

A trace is a tree of **spans**, each with a start, duration, attributes, and status. One incoming request becomes a root span; the database call, the Redis call, the HTTP call to a payment provider, and the enqueued job are children. When a request is slow, you see which child owns the time.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API span
    participant D as DB span
    participant P as Payment span
    C->>A: GET /tasks (root)
    A->>D: SELECT tasks (child)
    A->>P: POST /charge (child)
    A-->>C: 200 (root ends)
```

*Caption: the root span contains child spans; the widest child is where the request spent its time.*

### E.2 Auto-instrumentation first

OpenTelemetry's zero-code path instruments FastAPI, SQLAlchemy, HTTPX, and Redis when you launch through the wrapper:

```bash
# RUN IN: Any shell
export OTEL_SERVICE_NAME=task-api
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
export OTEL_TRACES_SAMPLER=parentbased_traceidratio
export OTEL_TRACES_SAMPLER_ARG=0.1
opentelemetry-instrument uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**NOT YET RUN** (no collector). The environment variables:

- **`OTEL_SERVICE_NAME`**: the name you see in the trace UI.
- **`OTEL_EXPORTER_OTLP_ENDPOINT`**: where spans go (a collector, usually).
- **Sampling**: `0.1` keeps 10% of fresh traces; parent-based keeps a sampled trace sampled across services. Increase for staging, lower for high-volume production, always keep errors/slow ones via tail sampling.

### E.3 One manual span where it matters

Auto-instrumentation cannot know that "process this job" is a unit of work. Add a span around the worker's job boundary:

```python
# FILE: app/worker.py (shape)
from opentelemetry import trace

tracer = trace.get_tracer(__name__)


async def execute_job(job) -> None:
    with tracer.start_as_current_span("worker.execute_job") as span:
        span.set_attribute("job.id", str(job.id))
        span.set_attribute("job.kind", job.kind)
        try:
            await run_job(job)
        except Exception as exc:
            span.record_exception(exc)
            span.set_status(trace.Status(trace.StatusCode.ERROR))
            raise
```

Rules:

- **Attributes are low-cardinality** (`job.kind`), not unbounded (`job.payload`).
- **Never put secrets or PII in span attributes**; a trace store is another database with retention.
- **Record exceptions and set error status**, or your error rate in traces lies.
- **Propagate context** to outbound calls (HTTPX instrumentation does this); otherwise the downstream service starts a new trace and the chain breaks.

### E.4 Correlate logs and traces

Include `trace_id` in every log line (B.4), and link the trace back to the request ID as a span attribute. Then the workflow is: alert fires → open the dashboard → find a slow trace → copy the trace ID → search logs for that ID → read the exact event.

Without correlation, you have three piles of data and a detective story.

### E.5 Tracing cost

Every span is storage. A request with 40 database calls produces 40+ spans; at 1,000 requests/second, that is tens of millions per hour. Control it:

- Sample head or tail; keep 100% of errors if the backend supports it.
- Instrument libraries, not every function.
- Set attribute limits and drop large payloads.
- Set retention by environment (days for traces, not months).

### E.6 Checkpoint

- [ ] One request produces a trace with DB/HTTP children.
- [ ] A worker job has a span, and failures are marked.
- [ ] Logs carry the trace ID.
- [ ] Sampling is deliberate, not accidental 100%.

---

## Part F — 🟡 Error tracking with Sentry

Traces show time; error tracking shows **the exception, its grouping, its release, and how often it happened**. Sentry (or an equivalent) answers "is this new?", "which release?", and "which users?".

```python
# FILE: app/main.py (addition, before create_app)
import sentry_sdk

sentry_sdk.init(
    dsn=settings.sentry_dsn,
    environment=settings.environment,
    release=settings.release,
    traces_sample_rate=0.05,
    send_default_pii=False,
    ignore_errors=[KeyboardInterrupt],
)
```

**NOT YET RUN** (no Sentry project during authoring). Notes:

- **`release`** must match your image tag/SHA. Without it, "new in this deploy" is guesswork.
- **`send_default_pii=False`** plus a scrubber for known fields. A stack trace can include local variables with tokens.
- **Grouping** is by exception type and stack; noisy groups get merged or filtered.
- **Ignore expected errors** (validation, `404`) or the signal drowns.
- **Do not duplicate**: capture at the boundary (middleware/handler), not in every service function.

A scrubber example:

```python
def before_send(event, hint):
    request = event.get("request", {})
    headers = request.get("headers", {})
    headers.pop("Authorization", None)
    headers.pop("Cookie", None)
    return event
```

Use `before_send=before_send` in `init`. Test it with a deliberate exception in staging, not production.

### F.1 Checkpoint

- [ ] Errors are grouped by release.
- [ ] PII and credentials are scrubbed before send.
- [ ] Expected errors are filtered.
- [ ] A deliberate test error appears once, with a release tag.

---

## Part G — 🟡 SLIs, SLOs, and alerts that deserve a page

### G.1 Define the SLI and the SLO

An **SLI** is a measurement. An **SLO** is a target over a window. An **SLA** is a contract with consequences. Do not put the SLA in the dashboard; put the SLO there and keep the SLA in the contract.

Example for the Task API:

| SLI | Definition | SLO |
|---|---|---|
| Availability | non-5xx responses / all responses | 99.9% / 30 days |
| Latency | p95 `GET /api/v1/tasks` | < 300 ms / 30 days |
| Job freshness | pending job age | < 60 s at p95 |
| Delivery | webhook delivered within 5 min | 99% / 7 days |

Write it down:

```markdown
# FILE: docs/slo.md
# Task API SLOs

## Availability
- SLI: proportion of HTTP responses that are not 5xx.
- SLO: 99.9% over a rolling 30 days.
- Error budget: 0.1% = 43.2 minutes of full outage per 30 days.
- Owner: platform team.
- Consequence: freeze risky deploys when the budget is exhausted.

## Latency
- SLI: p95 server-side duration for GET /api/v1/tasks.
- SLO: under 300 ms over a rolling 30 days.
- Measurement: histogram_quantile over the request histogram.
- Exclusions: health and metrics endpoints.
```

### G.2 The error budget

At 99.9%, the monthly budget is `0.001 × 30 × 24 × 60 = 43.2` minutes of full unavailability, or an equivalent mixture of partial failures. The budget is not an excuse to fail; it is a decision tool:

- Budget healthy: ship features, take measured risks.
- Budget spent: prioritize reliability, freeze risky changes, review the biggest contributors.
- Budget nearly gone: incident review before any new risky deploy.

### G.3 Burn-rate alerts

Alerting on "5xx > 0" pages you for every minute of noise. Alert on **budget burn**, which combines rate and duration:

- **Fast burn**: 14.4× the sustainable rate over 1 hour consumes 2% of a 30-day budget. Page immediately.
- **Slow burn**: 6× over 6 hours consumes 5%. Ticket, not a page.
- **Very slow burn**: 1× over days. Dashboard only.

PromQL for error ratio (5-minute window):

```promql
sum(rate(http_requests_total{status=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))
```

A fast-burn page (conceptual; thresholds depend on your budget math):

```yaml
# FILE: deploy/alerts.yml
groups:
  - name: task-api
    rules:
      - alert: HighErrorBurnRate
        expr: |
          (
            sum(rate(http_requests_total{status=~"5.."}[1h]))
            /
            sum(rate(http_requests_total[1h]))
          ) > (14.4 * 0.001)
        for: 5m
        labels:
          severity: page
        annotations:
          summary: "Error budget burning fast"
          runbook: "docs/runbooks/high-error-rate.md"

      - alert: HighLatencyP95
        expr: |
          histogram_quantile(
            0.95,
            sum by (le) (rate(http_request_duration_seconds_bucket[5m]))
          ) > 0.3
        for: 10m
        labels:
          severity: page
        annotations:
          summary: "p95 latency above 300 ms"
          runbook: "docs/runbooks/high-latency.md"
```

**NOT YET RUN** (no Prometheus). The exact constants come from your SLO window and burn window; do the arithmetic in `docs/slo.md` so the alert is traceable to a promise.

### G.4 Alert quality

A good alert is:

- **Symptom-based**: users are failing or waiting. CPU is a cause; page on it only when it directly predicts user pain.
- **Actionable**: there is something to do, written in a runbook.
- **Owned**: a team, not "someone".
- **Rare enough to trust**: if it fires daily and nothing happens, it is noise.
- **Tied to a runbook** with a first check, a mitigation, and an escalation.

Alert on causes only as **tickets** (disk 75%, certificate expiring in 14 days), not pages. Page for symptoms (5xx burn, p95 latency, queue age beyond SLO, synthetic failing).

### G.5 Runbooks

One file per alert, short and executable:

```markdown
# FILE: docs/runbooks/high-error-rate.md
# High error rate

## Symptom
The HighErrorBurnRate alert fired. Users are receiving 5xx responses.

## First checks (2 minutes)
1. Open the RED dashboard; note the affected route and status.
2. Check the latest deploy marker; if it lines up, roll back.
3. Search logs for `level=ERROR` in the last 15 minutes; group by message.
4. Check `/readyz` and the database/Redis health.

## Mitigation
- Bad deploy: roll back to the previous image tag.
- Database down: fail over / restore per the DR runbook.
- Dependency down: enable the circuit breaker/fallback; disable the feature flag.
- Pool exhausted: raise the pool within limits, or shed load.

## Escalate
If not mitigated in 15 minutes, page the on-call lead and open an incident channel.
```

A runbook that says "investigate" is not a runbook.

### G.6 Checkpoint

- [ ] Each SLO has an SLI, a window, and an owner.
- [ ] The error budget math is written down.
- [ ] Pages are symptom-based; causes are tickets.
- [ ] Every alert links to a runbook with a mitigation.

---

## Part H — 🟡 Incidents and blameless postmortems

### H.1 Severity and roles

| Severity | Meaning | Response |
|---|---|---|
| **SEV1** | major outage or data risk | page immediately, incident channel, exec comms |
| **SEV2** | significant degradation | page on-call, incident channel |
| **SEV3** | limited impact, workaround exists | ticket, next business day |
| **SEV4** | cosmetic or minor | backlog |

Roles during a SEV1/2:

- **Incident commander (IC)**: coordinates, does not debug.
- **Operations lead**: changes systems, runs mitigations.
- **Communications lead**: updates users and stakeholders on a cadence.
- **Scribe**: timeline, decisions, links.

The IC's first job is **mitigation**, not root cause. Restore service, then investigate.

### H.2 Communication

- Open a channel named for the incident and timestamp.
- Post a first update within 5–10 minutes, even if it is "investigating, no user impact confirmed".
- Update on a fixed cadence (every 15–30 minutes) or when status changes.
- Separate **internal** detail from **external** status messages. External: what users experience, what you are doing, when the next update is.
- Say "we do not know yet" rather than guessing. Wrong reassurance costs trust.

### H.3 Blameless postmortem

Blameless does not mean accountability-free. It means the review targets **systems and decisions**, not a person's character. People act rationally given the information they had; the job is to change the system so the next person has better information.

Template:

```markdown
# FILE: docs/postmortems/TEMPLATE.md
# Incident: <short title>

- **Date / duration:**
- **Severity:**
- **Author:**
- **Status:** draft / reviewed

## Summary
Two or three sentences a non-engineer can understand.

## Impact
Users affected, requests failed, data lost or at risk, money/reputation.

## Timeline (UTC)
- 14:02 deploy sha-abc123
- 14:05 error rate alert fires
- 14:09 IC opens incident
- 14:12 rollback starts
- 14:18 error rate normal
- 14:40 incident closed

## Detection
How did we find out? Alert, synthetic, user report? Time to detect.

## Root cause
The technical cause, stated without blame. Include the contributing factors.

## What went well
Be specific. Fast rollback, clear runbook, good logging.

## What went poorly
Detection delay, missing metric, unclear ownership.

## Action items
| Action | Owner | Due | Type |
|---|---|---|---|
| add queue-age alert | @alice | 2026-12-19 | prevent |
| test rollback in staging | @bob | 2026-12-20 | mitigate |
| add p95 bucket at 250 ms | @cara | 2026-12-22 | detect |
```

Action items should be **owned, dated, and typed** (prevent / detect / mitigate). An action with no owner and no date is a wish. Review the actions at the next incident review; close them or explain why not.

### H.4 Game day

Chapter 17's X1 project is a game day: break a deployed system on purpose, diagnose from alerts and runbooks, and write the postmortem. You can start smaller now:

- Kill the worker and watch queue age; does an alert fire?
- Fill the DB pool with `pg_sleep` calls; does readiness fail and traffic leave?
- Deploy a bad image; does the rollback runbook work under pressure?
- Block SMTP; does the webhook/email job fail visibly without blocking requests?

A drill that has never been run is a hypothesis. Chapter 17 makes it a program.

### H.5 Checkpoint

- [ ] Severity levels are defined.
- [ ] Roles are assigned before the next incident.
- [ ] The postmortem template exists and has one filled example.
- [ ] Action items have owners and dates.
- [ ] At least one failure drill has been run.

---

## Part I — 🟡 Production profiling and cost

### I.1 Profile the live process

Metrics tell you *that* a route is slow; a profile tells you *where* the Python process spends time. `py-spy` samples without changing the code:

```bash
# RUN IN: WSL2 (Bash) on the host, with permission to inspect the process
py-spy top --pid <PID>
py-spy dump --pid <PID>
py-spy record -o profile.svg --pid <PID> --duration 30
```

**NOT YET RUN** (tool not installed in the authoring environment). Notes:

- **Permissions**: on Linux, attaching needs `ptrace` capability; in a container, the process and host must allow it.
- **Security**: a profile exposes stack and local state; restrict access and never ship `py-spy` in the public image.
- **Use it under real load**: profiling an idle process tells you nothing.
- **`py-spy dump`** is the fast triage for a stuck worker; `record` is for a flame graph.

Complement with `cProfile` for a reproducible local benchmark and the database's own tools (`pg_stat_statements`, `EXPLAIN (ANALYZE, BUFFERS)`). The next chapter uses both systematically.

### I.2 Observability cost control

| Cost | Driver | Control |
|---|---|---|
| Metrics | label cardinality × scrape frequency | bounded labels, longer scrape interval |
| Logs | volume × retention | sample routine events, keep errors, tiered retention |
| Traces | spans × traffic × retention | head/tail sampling, limit attributes |
| APM/Sentry | events × users × retention | quota, filters, ignore expected errors |
| Dashboards | number of queries × refresh | fewer panels, longer refresh |

Practical rules:

- Delete dashboards nobody opens. They still query the backend.
- Do not log full request/response bodies; log identifiers and lengths.
- Alert on metrics, not on log patterns you pay to store.
- Set quotas and budget alerts on the observability backend itself.
- Revisit sampling after a growth spurt; a setting that was fine at 10 rps is not fine at 1,000.

### I.3 Checkpoint

- [ ] You can capture a live profile and read the top frames.
- [ ] Metrics, logs, and traces have explicit retention and sampling.
- [ ] There is a named budget/owner for observability spend.

---

## When to use / when not to

**Add a log when:**
- you need the specifics of one event (IDs, error, decision).

**Add a metric when:**
- you need a trend, an alert, or a dashboard, and the label set is bounded.

**Add a trace when:**
- a request crosses components or dependencies and you need to see where time went.

**Page a human when:**
- users are failing or waiting, and a runbook exists.

**Ticket instead of page when:**
- the signal predicts future pain (disk 75%, cert expiring) but nothing is broken now.

**Do not:**
- log secrets, tokens, cookies, or full personal data;
- label metrics with user IDs or raw paths;
- alert on CPU alone unless it directly predicts user pain;
- run 100% tracing at high volume without a cost decision;
- call a postmortem blameless and then assign action items to "the team" with no owner;
- add a dashboard nobody will use.

## Production considerations

- **Telemetry must never take down the app.** Exporters should be non-blocking and fail open; a full collector should not block requests. Queue with a bounded buffer and drop oldest.
- **Time is UTC.** Logs, traces, and dashboards in UTC remove offset bugs during incidents.
- **Clock sync matters.** Traces with skewed clocks look impossible; enable NTP.
- **Retention is a policy.** Match it to privacy law and audit needs, not the cheapest default.
- **Cardinality review** is a recurring chore as new routes and labels land.
- **Dashboards are code.** Version them (JSON/YAML) so they survive a Grafana rebuild.
- **Alert routing** has an owner and a quiet-hours policy; a page that goes to a dead channel is worse than no page.
- **Multi-process and multi-instance** aggregation must be deliberate; per-process counters summed naively can double-count.
- **Correlate with deploys and flags.** Emit deploy/flag events to the same time series.
- **Test the pager** quarterly, and test that alerts recover (not just fire).

## Security notes

- **Redact before write.** Tokens, cookies, passwords, `Authorization`, API keys, and personal data never belong in logs, spans, or error reports.
- **Treat telemetry as a data store.** It has access controls, retention, and breach impact.
- **Validate correlation headers.** Reject control characters and length abuse to prevent log forging.
- **Protect `/metrics`.** It reveals internal route names and traffic; bind it to a private port or require auth.
- **Profile tools are privileged.** Do not expose `py-spy` or debug endpoints publicly.
- **Limit error-report payloads.** Local variables and request bodies can contain secrets.
- **Dashboards can leak.** Shared external dashboards must not include user data or internal hostnames.
- **Audit access** to logs and traces, especially for regulated data.
- **Synthetic credentials** should be scoped and rotated; never reuse a real admin token in a monitor.

## Common errors and fixes

### 1. Logs are JSON but cannot be queried

**Symptom:** the log store shows one opaque `message` field; filtering by `request_id` or `route` finds nothing.

**Cause:** data was formatted into the message string instead of `extra` fields, or the aggregator parsed the line as plain text.

**Fix:** log event names in `message` and structured fields via `extra`; confirm the collector's JSON parser; index the fields you actually filter on.

### 2. A secret appears in the log store

**Symptom:** an `Authorization` header or password is searchable in logs.

**Cause:** raw headers/body were logged, or a nested object bypassed the denylist.

**Fix:** rotate the leaked credential immediately, add redaction for that path, and add a test that fails if the sensitive key is not masked. Treat this as a security incident, not a cleanup.

### 3. Metrics cardinality explodes

**Symptom:** memory and storage grow without traffic growth; query latency climbs.

**Cause:** labels contain user IDs, task IDs, raw paths, or error messages.

**Fix:** use route templates and bounded enums; move high-cardinality detail to logs/traces; find the worst label with `topk(10, count by (__name__)(...))` or the metric store's own tools.

### 4. `histogram_quantile` returns nonsense (0 or +Inf)

**Symptom:** the p95 graph is flat at zero or infinite.

**Cause:** rates are computed without `sum by (le)`, buckets are missing `+Inf`, or the interval has no samples.

**Fix:** always aggregate with `sum by (le, route)`, ensure the `+Inf` bucket, and use a window with samples. Check the raw bucket series before trusting the quantile.

### 5. Multi-worker metrics double count

**Symptom:** request rate is roughly N× the proxy's count.

**Cause:** each Uvicorn worker has its own in-process registry and every worker is scraped, or a counter is incremented twice.

**Fix:** use multiprocess mode, one process per container with per-container scrape, or aggregate deliberately. Verify by comparing against the proxy's request count.

### 6. Alerts fire constantly and nobody looks

**Symptom:** a page every hour; the team muted the channel.

**Cause:** cause-based thresholds (CPU, memory) or a too-sensitive symptom threshold with no `for:` window.

**Fix:** alert on SLO burn with a sustained window; move causes to tickets; delete alerts with no runbook. An ignored alert is a broken control.

### 7. Traces are broken across services

**Symptom:** each service shows a separate trace; the payment call is not a child span.

**Cause:** context was not propagated, or the outbound client is not instrumented.

**Fix:** instrument HTTPX/requests, propagate W3C `traceparent`, and verify the downstream service's parent span ID matches the caller's span ID.

### 8. The collector outage takes down the app

**Symptom:** when the telemetry backend is unavailable, requests slow down or time out.

**Cause:** synchronous export on the request path or an unbounded buffer.

**Fix:** use batched, non-blocking exporters with a bounded queue and drop policy; never block a request on telemetry. Test by stopping the collector.

### 9. Health check restarts a healthy service

**Symptom:** pods/containers restart during a database blip.

**Cause:** the liveness probe checks the database.

**Fix:** liveness checks only the process; readiness checks dependencies. Adjust probe timeouts so a brief blip removes an instance instead of restarting it.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — RED metrics end to end (time-box: 55 minutes)

Add the metrics module, middleware, and `/metrics` endpoint. Make ten requests to two routes, then read the exposition text and verify the counter labels use route templates, not raw paths.

<details><summary>Hint 1 — direction</summary>
Instrument after `call_next` so you know the status, and read `request.scope["route"].path` for the template. Increment in a `finally` for in-flight; catch exceptions to record a `500`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `TestClient` for the traffic. Parse the exposition text by hand or with `prometheus_client.parser.text_string_to_metric_families`. Assert the `route` label is `"/api/v1/tasks/{task_id}"`, not a UUID.
</details>

<details><summary>Full solution</summary>
Use C.2–C.3, then:

```python
# FILE: tests/test_metrics.py
from fastapi.testclient import TestClient

from app.main import app


def test_metrics_use_route_templates() -> None:
    with TestClient(app) as client:
        for _ in range(3):
            client.get("/api/v1/livez")
        body = client.get("/metrics").text
    assert 'http_requests_total{' in body
    assert 'route="/api/v1/livez"' in body
    assert "+Inf" in body
```

**Expected output:** the exposition contains `http_requests_total`, the histogram buckets, and no UUID in a `route` label. **NOT YET RUN** here (app startup may require settings); run it after wiring the middleware.

**Common wrong turns:** using `request.url.path` as the label, forgetting the `+Inf` bucket, and incrementing an in-flight gauge without a decrement on exception.
</details>

### Exercise 2 — Redaction and correlation test (time-box: 35 minutes)

Add the redaction filter and a test that proves a nested `authorization` field becomes `***`, while a non-sensitive field survives. Add a log line with `request_id` and assert it appears.

<details><summary>Hint 1 — direction</summary>
Test the formatter, not the whole middleware. Set the context variable, build a `LogRecord`, attach a payload via `extra`, and parse the JSON.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `request_id_ctx.set("test-123")`; remember to reset it. Assert both the mask and the request ID in the output.
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/test_observability.py (continued)
import json
import logging

from app.core.logging import JsonFormatter, request_id_ctx


def test_log_has_request_id_and_redacts() -> None:
    token = request_id_ctx.set("test-123")
    try:
        record = logging.LogRecord(
            "app.test", logging.INFO, __file__, 1, "event", (), None
        )
        record.payload = {"authorization": "Bearer x", "route": "/tasks"}
        output = json.loads(JsonFormatter().format(record))
    finally:
        request_id_ctx.reset(token)
    assert output["request_id"] == "test-123"
    assert output["payload"]["authorization"] == "***"
    assert output["payload"]["route"] == "/tasks"
```

**Expected output:** `1 passed`. **NOT YET RUN** here only because the test file is not yet in the repository; the pure formatter code does not need a database.

**Common wrong turns:** redacting only top-level keys, mutating the caller's dict instead of returning a copy, and asserting the exact timestamp.
</details>

### Exercise 3 — Compute p95 and an error ratio (time-box: 30 minutes)

Write the PromQL for p95 latency per route and for the 5xx ratio. Explain why averaging the per-route averages is wrong.

<details><summary>Hint 1 — direction</summary>
Percentiles come from histogram buckets with `histogram_quantile(0.95, ...)`. Always aggregate with `sum by (le, route)` before the quantile.
</details>

<details><summary>Hint 2 — specific approach</summary>
`rate(..._bucket[5m])` then `sum by (le, route)`. Error ratio is 5xx rate divided by total rate. An average of averages weights a quiet route equally with a busy one.
</details>

<details><summary>Full solution</summary>

```promql
# p95 per route
histogram_quantile(
  0.95,
  sum by (le, route) (rate(http_request_duration_seconds_bucket[5m]))
)

# 5xx ratio
sum(rate(http_requests_total{status=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))
```

Averages of averages are wrong because each route has a different volume; you want a volume-weighted result. Percentiles are not additive at all — you must compute them from the merged distribution (the buckets), not by averaging p95s.

**Expected output:** a p95 time series per route and a single error-ratio line. **NOT YET RUN** (no Prometheus). Verify against a known traffic shape before trusting an alert.

**Common wrong turns:** omitting `sum by (le)`, using the raw path label, and mixing `rate` windows between numerator and denominator.
</details>

### Exercise 4 — Trace a request and a worker job (time-box: 60 minutes)

Run the app through `opentelemetry-instrument` against a local collector, make one request, and find the trace. Add a manual span around a worker job and confirm it is a child of the enqueue trace if you propagate context (or a new root if you do not).

<details><summary>Hint 1 — direction</summary>
Start with the zero-code wrapper and the OTLP HTTP endpoint. Use the Jaeger or Grafana Tempo UI (or the collector's debug exporter) to inspect spans.
</details>

<details><summary>Hint 2 — specific approach</summary>
Install the FastAPI/SQLAlchemy/HTTPX instrumentations, set `OTEL_SERVICE_NAME` and `OTEL_EXPORTER_OTLP_ENDPOINT`, and run the app. For the worker, use `tracer.start_as_current_span` and set `job.id`/`job.kind` attributes.
</details>

<details><summary>Full solution</summary>
Use E.2 and E.3.

```bash
# RUN IN: Any shell (with a collector listening on 4318)
export OTEL_SERVICE_NAME=task-api
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
uv run opentelemetry-instrument uvicorn app.main:app --port 8012
```

**Expected output:** a trace with a root `GET /api/v1/tasks` span and database child spans; a worker job span with `job.kind` and error status on failure. **NOT YET RUN** (no collector).

Context propagation across a queue is **not automatic**: the job payload or a header must carry the trace context, or the worker starts a new trace. Document which one you chose.

**Common wrong turns:** instrumenting only the API (worker invisible), putting payloads in attributes (cost/PII), and forgetting `record_exception`.
</details>

### Exercise 5 — Write the SLO, budget, and a burn alert (time-box: 45 minutes)

Define availability and latency SLOs for this API, compute the monthly error budget, and write one fast-burn alert with `for: 5m` and a runbook link. Explain when it should page versus ticket.

<details><summary>Hint 1 — direction</summary>
99.9% over 30 days = 43.2 minutes of budget. The 14.4× multiplier over 1 hour corresponds to 2% of a 30-day budget. Put the math in `docs/slo.md`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Compute `budget_minutes = (1 - SLO) * 30 * 24 * 60`. Compare the observed 5xx ratio to `14.4 * (1 - SLO)` with a sustained `for:` window. The alert annotation links the runbook.
</details>

<details><summary>Full solution</summary>
Use G.1–G.3.

- Availability SLO 99.9% / 30 days → 43.2 minutes.
- Latency SLO p95 < 300 ms / 30 days.
- Fast burn: 14.4× for 1 hour (2% budget) → page.
- Slow burn: 6× for 6 hours (5% budget) → ticket.
- Very slow: 1× over days → dashboard only.

**Expected output:** a `docs/slo.md` with the arithmetic and an `alerts.yml` whose threshold is traceable to the SLO. **NOT YET RUN** against Prometheus.

**Common wrong turns:** alerting on each 5xx, using a 1-minute window (noisy), and setting an SLO you cannot measure with the SLI you actually have.
</details>

### Exercise 6 — Run an incident and write the postmortem (time-box: 60 minutes)

Break the worker (stop it) or deploy a bad image. Detect from a dashboard/alert, mitigate with a runbook, and write a blameless postmortem with a timeline and three owned actions.

<details><summary>Hint 1 — direction</summary>
Do this in staging or locally. Decide severity, assign the IC, and keep a timeline as you go — memory rewrites history.
</details>

<details><summary>Hint 2 — specific approach</summary>
Stop the worker, watch the oldest pending job age rise, then restart. If no alert fires, that is a detection gap and an action item. Fill the template from H.3.
</details>

<details><summary>Full solution</summary>

```bash
# RUN IN: WSL2 (Bash) / any shell with Docker running
docker compose -f compose.prod.yaml stop worker
# watch queue age in the app or a SQL query
docker compose -f compose.prod.yaml start worker
```

A strong postmortem includes: impact in user terms, detection time, root cause plus contributing factors, what went well, what went poorly, and actions with owner/due/type. Example action: "add queue-age alert at 60 s p95 — @owner — 2026-12-19 — detect".

**Expected output:** a reviewed postmortem markdown file and at least one alert or runbook change. **NOT YET RUN** here (no stack).

**Common wrong turns:** "human error" as a root cause, action items with no owner, and a postmortem written a month later from memory.
</details>

## Active recall

Answer before opening the details.

<details><summary>1. What question does each pillar answer?</summary>
Logs: what exactly happened. Metrics: how much/how often/how bad over time. Traces: where the time went across components. Events: what changed.
</details>

<details><summary>2. Why is a structured log better than a formatted sentence?</summary>
Fields are queryable and stable. You can filter by `request_id`, `route`, or `status` without parsing prose, and a copy edit does not break dashboards.
</details>

<details><summary>3. What must be redacted before a log is written?</summary>
Authorization headers, cookies, passwords, access/refresh tokens, API keys, and personal data. A denylist is a backstop; do not log raw headers or bodies.
</details>

<details><summary>4. What is RED?</summary>
Rate, Errors, Duration — the request-health triplet used for services. Pair it with USE (Utilization, Saturation, Errors) for resources.
</details>

<details><summary>5. Why are percentiles better than an average?</summary>
An average hides the tail: a small group can wait seconds while the mean looks fine. p95/p99 show the experience of unlucky users.
</details>

<details><summary>6. Why must histogram buckets be cumulative?</summary>
Prometheus `histogram_quantile` reads cumulative `le` buckets. A 120 ms request must be counted in every bucket at or above 120 ms.
</details>

<details><summary>7. Why is `user_id` a bad metric label?</summary>
It creates one time series per user, so cardinality and cost explode. High-cardinality detail belongs in logs or traces.
</details>

<details><summary>8. What is the difference between liveness and readiness?</summary>
Liveness decides restart; readiness decides traffic. Liveness must not depend on the database, or a blip restarts every healthy instance.
</details>

<details><summary>9. What is a span?</summary>
A timed operation inside a trace, with a name, start/duration, attributes, and status. The root span is the request; children are database/HTTP/work units.
</details>

<details><summary>10. Why does a worker often start a new trace?</summary>
Trace context must be propagated through the queue (payload or headers). Without it, the worker has no parent span and starts a new root.
</details>

<details><summary>11. What is an error budget?</summary>
1 − SLO expressed as allowed unreliability. At 99.9% over 30 days, it is 43.2 minutes; spending it is a decision, not an accident.
</details>

<details><summary>12. Why alert on burn rate instead of raw error count?</summary>
A single 5xx is noise; sustained budget consumption is user pain. Burn rate combines magnitude and duration and maps to the SLO.
</details>

<details><summary>13. What makes a good alert?</summary>
Symptom-based, actionable, owned, rare enough to trust, and linked to a runbook with a first check and a mitigation.
</details>

<details><summary>14. What does "blameless" mean in a postmortem?</summary>
The review targets systems and decisions, not a person's character. People acted on the information they had; change the system so the next person has better information.
</details>

<details><summary>15. What is the main cost risk in observability?</summary>
Cardinality in metrics, volume/retention in logs, and span volume × retention in traces. Sampling and bounded labels control it.
</details>

<details><summary>16. Explain observability to a child <span aria-hidden="true">🧸</span></summary>
Your body has a heartbeat, a thermometer, and a diary. The heartbeat is a number that shows you are okay (metrics). The diary says what you did today (logs). If you feel sick, the doctor follows your path through the hospital to see where it hurt (traces). If something is wrong, a monitor beeps so a grown-up comes (alert).
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Add the RED middleware; make ten requests and read the exposition text. |
| **Day 3** | Break redaction on purpose; restore it and keep the test. |
| **Day 7** | Write the SLO file and compute the budget for 99.9% and 99.95%. |
| **Day 14** | Trace one request with OpenTelemetry; find it in the UI by trace ID. |
| **Day 30** | Run a failure drill (stop the worker) and write a postmortem with owned actions. |
| **Day 60** | Profile a slow route with `py-spy` and correlate the profile with a trace and a metric. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 14-001 | Structured log | Log event emitted as key/value data, usually JSON |
| 14-002 | Correlation ID | ID linking all events for one request |
| 14-003 | Trace | Tree of spans for one distributed transaction |
| 14-004 | Span | One timed operation inside a trace |
| 14-005 | Counter | Metric that only increases |
| 14-006 | Gauge | Metric that goes up and down |
| 14-007 | Histogram | Bucketed distribution used for percentiles |
| 14-008 | Cardinality | Number of unique label combinations |
| 14-009 | RED | Rate, Errors, Duration |
| 14-010 | USE | Utilization, Saturation, Errors |
| 14-011 | SLI | The measurement used to judge reliability |
| 14-012 | SLO | Target for an SLI over a window |
| 14-013 | Error budget | Allowed unreliability: 1 − SLO |
| 14-014 | Burn rate | Speed of error-budget consumption |
| 14-015 | Symptom alert | Alert on user-visible failure, not a cause |
| 14-016 | Runbook | Executable steps for a known alert |
| 14-017 | OpenTelemetry | Vendor-neutral telemetry standard |
| 14-018 | Sampling | Keeping a fraction of telemetry data |
| 14-019 | Redaction | Masking secrets/PII before storage |
| 14-020 | py-spy | Sampling profiler for a running Python process |

Deck export: [`book/revision/14-observability.tsv`](revision/14-observability.tsv).

## Quick reference

### Signals

| Need | Signal | Bounded? |
|---|---|---|
| trend/alert | metric | yes, if labels are bounded |
| exact event | log | no, but cheap per event |
| where time went | trace | span volume |
| what changed | event marker | tiny |

### PromQL starters

```promql
# request rate
sum by (route) (rate(http_requests_total[5m]))

# 5xx ratio
sum(rate(http_requests_total{status=~"5.."}[5m]))
/ sum(rate(http_requests_total[5m]))

# p95 latency
histogram_quantile(0.95, sum by (le, route) (rate(http_request_duration_seconds_bucket[5m])))

# in-flight
max(http_requests_in_flight)
```

### Alert checklist

- [ ] Fires on a user symptom.
- [ ] Threshold traceable to an SLO.
- [ ] Has `for:` to avoid a single-spike page.
- [ ] Links to a runbook with a mitigation.
- [ ] Has an owner and a route.
- [ ] Recovery is tested, not just firing.

### Incident checklist

- [ ] Severity assigned; IC named.
- [ ] Mitigate before root cause.
- [ ] Status updates on a cadence.
- [ ] Timeline kept during the incident.
- [ ] Postmortem within a few days.
- [ ] Actions owned, dated, and typed.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Google SRE — Monitoring distributed systems](https://sre.google/sre-book/monitoring-distributed-systems/) | Symptoms vs causes | The philosophy of alerts | 🟡 |
| [Google SRE — Implementing SLOs](https://sre.google/workbook/implementing-slos/) | SLIs, SLOs, budgets | The SLO chapter | 🟡 |
| [Google SRE — Postmortem culture](https://sre.google/sre-book/postmortem-culture/) | Blameless reviews | Incident practice | 🟢 |
| [Prometheus — Histograms and summaries](https://prometheus.io/docs/practices/histograms/) | Buckets and quantiles | Why p95 is hard | 🟡 |
| [Prometheus — Alerting practices](https://prometheus.io/docs/practices/alerting/) | Alert quality | Fewer, better pages | 🟢 |
| [Prometheus — Instrumentation](https://prometheus.io/docs/practices/instrumentation/) | Naming and labels | Cardinality discipline | 🟢 |
| [Grafana — Dashboards](https://grafana.com/docs/grafana/latest/dashboards/) | Panels and variables | The visual layer | 🟢 |
| [OpenTelemetry — Python](https://opentelemetry.io/docs/languages/python/) | SDK and instrumentation | Zero-code tracing | 🟡 |
| [OpenTelemetry — Sampling](https://opentelemetry.io/docs/concepts/sampling/) | Head/tail sampling | Cost control | 🟡 |
| [Sentry — Python/FastAPI](https://docs.sentry.io/platforms/python/integrations/fastapi/) | Error tracking | Grouping and releases | 🟢 |
| [Sentry — Scrubbing sensitive data](https://docs.sentry.io/platforms/python/data-management/sensitive-data/) | PII filtering | Safe error reports | 🟡 |
| [Python — Logging cookbook](https://docs.python.org/3/howto/logging-cookbook.html) | Structured logging patterns | The formatter | 🟢 |
| [OWASP — Logging cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) | What to log and avoid | Security of logs | 🟡 |
| [py-spy](https://github.com/benfred/py-spy) | Live profiling | Production diagnosis | 🟡 |
| [Brendan Gregg — USE method](https://www.brendangregg.com/usemethod.html) | Resource metrics | The resource half of RED/USE | 🟡 |
| [Grafana — Loki](https://grafana.com/docs/loki/latest/) | Log aggregation | Centralized logs | 🟡 |
| [Prometheus — `pg_stat_statements`](https://www.postgresql.org/docs/current/pgstatstatements.html) | Query statistics | Database observability | 🟡 |
| [Google — Incident management](https://sre.google/resources/practices-and-processes/incident-management/) | Roles and comms | Running an incident | 🟡 |
| [PagerDuty — Incident response](https://response.pagerduty.com/) | Practical process | Templates and drills | 🟢 |
| [OpenTelemetry — Semantic conventions](https://opentelemetry.io/docs/specs/semconv/) | Attribute naming | Consistent telemetry | 🟡 |

## Next

Chapter 15 uses these signals to answer a harder question: **how much can this system take, and where does it break first?** You will profile, load-test with Locust and k6, read percentiles under stress, find database bottlenecks, tune pools, and produce a before/after capacity report instead of a vibe.
