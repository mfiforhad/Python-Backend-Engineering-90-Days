# 14.6 — Error Tracking with Sentry

Capture actionable exceptions while controlling sensitive data and noisy reporting.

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
