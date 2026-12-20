# 14.2 — Structured Logging and Redaction

Design queryable structured logs, treat levels as a contract, redact sensitive data, and manage correlation and retention.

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
