# 14.1 — Observability Signals and Design

> **You are here:** Stage 4 → [00 Setup].../00-setup.md) → [01 Web Fundamentals].../01-web-fundamentals/README.md) → [02 Git & First Deployment].../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells].../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design].../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering].../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic].../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals].../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI].../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security].../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency].../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging].../10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE].../10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search].../11-files-email-integrations-search/README.md) → [12 Testing & Code Quality].../12-testing-code-quality/README.md) → [13 Deployment & DevOps].../13-deployment-devops/README.md) → **14 Observability** → [15 Performance & Load Testing](../15-performance-load-testing.md)
>
> **Roadmap reference:** [Part 14 — Observability].../../archive/Python-Backend-Engineering-90-Days.md#part-14-observability)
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
│   │   ├── telemetry.py               # NEW: OpenTelemetry setup .optional)
│   │   └── middleware.py              # extend: metrics middleware
│   ├── api/v1/
│   │   ├── health.py                  # extend: /livez and /readyz
│   │   └── metrics.py                 # NEW: /metrics .or a separate port)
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
- Write an alert that fires on **symptoms** .users are failing) rather than causes .CPU is 81%).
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
| **Prometheus** | Metrics store and query language | `rate....[5m])` |
| **Grafana** | Dashboards over metrics/logs | RED dashboard |
| **OpenTelemetry** | Vendor-neutral telemetry standard | traces, metrics, logs |
| **Sentry** | Error tracking with grouping and releases | exception + stack |
| **py-spy** | Sampling profiler for a running Python process | `py-spy top --pid` |
| **Synthetic check** | A fake user from outside your network | login every minute |

## Before you start

Use the `task-api` project from Chapters 05–13. It already has JSON logging .`app/core/logging.py`), a request-ID context variable, and a request middleware that logs method, path, status, and duration. This chapter extends that foundation; it does not replace it.

Environment during authoring: Windows, Python 3.13.7, uv 0.12.7, Docker 29.8.2 installed but **not running**. Prometheus, Grafana, a collector, Sentry, and the container stack could not run here, so those steps are labeled **NOT YET RUN**. The logging/metrics code below is written against the pinned FastAPI/Starlette/SQLAlchemy versions in the project.

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv run python --version
uv run pytest -q -m "not e2e"
```

Add the optional observability tools .skip any you cannot run; the core metrics code has no new dependency):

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

**NOT YET RUN** in this environment .Docker daemon unavailable). If Docker is unavailable, you can still complete the metrics and logging code by running a request against `/livez`; the database-backed readiness check will fail, which is itself a useful observation.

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

1. Are users failing right now? .error rate, status codes)
2. Are users waiting? .latency percentiles, queue age)
3. Is a dependency unhealthy? .DB/Redis/SMTP errors, pool saturation)
4. What changed? .deploy marker, flag flip, config change)
5. Which request was it, and where did it spend time? .trace + logs by ID)

A signal that answers none of these is decoration.

### A.3 Checkpoint

- [ ] You can name the three pillars and the question each answers.
- [ ] You have deploy markers on a time axis.
- [ ] You know which signal you will use for alerts .metrics, not logs).

---
