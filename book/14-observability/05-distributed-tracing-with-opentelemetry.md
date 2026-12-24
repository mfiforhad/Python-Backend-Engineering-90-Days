# 14.5 — Distributed Tracing with OpenTelemetry

Instrument services and workers, correlate logs with traces, and control tracing overhead.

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
