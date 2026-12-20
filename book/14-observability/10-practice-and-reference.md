# 14.10 — Practice and Reference

Consolidate observability and incident response with usage guidance, troubleshooting, exercises, active recall, flashcards, and further resources.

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

Deck export: [`book/revision/14-observability.tsv`](../revision/14-observability.tsv).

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
