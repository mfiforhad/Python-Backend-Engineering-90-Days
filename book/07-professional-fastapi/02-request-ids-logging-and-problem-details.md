# 07.2 — Request IDs, Structured Logging, and Problem Details

Trace requests with IDs and structured logs, then expose consistent failures using RFC 9457 Problem Details.

## Part B — Request IDs, structured logs, and RFC 9457 errors

### B.1 The request lifecycle

```mermaid
flowchart LR
    C[Client] --> U[Uvicorn]
    U --> M[RequestContextMiddleware]
    M --> R[Router]
    R --> D[Dependencies]
    D --> S[Service / SQLAlchemy]
    S --> P[(PostgreSQL)]
    P --> S
    S --> D
    D --> R
    R --> E[Exception handlers]
    E --> M
    M --> C
```

Two cross-cutting concerns sit around every route:

- **Observability:** who called, what happened, how long it took, and which log lines belong together.
- **Error contract:** every failure has the same machine-readable shape.

### B.2 A request ID that follows the request

Create `app/core/logging.py`:

```python
import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

_RESERVED = {
    "args", "asctime", "created", "exc_info", "exc_text", "filename",
    "funcName", "levelname", "levelno", "lineno", "module", "msecs",
    "message", "msg", "name", "pathname", "process", "processName",
    "relativeCreated", "stack_info", "thread", "threadName",
}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_ctx.get(),
        }
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
```

`ContextVar` is the key. The middleware sets it; every log call in the same request task reads it without passing `request` through every function.

### B.3 Structured logs are queryable

A normal log line is a sentence:

```text
INFO: 127.0.0.1:58453 - "GET / HTTP/1.1" 200 OK
```

A structured line is a record:

```json
{"timestamp":"2026-12-01T23:18:00.715760+00:00","level":"INFO","logger":"app.request","message":"request completed","request_id":"c2e3aa90-c009-4854-b554-9ee532c8e1ea","taskName":"Task-6","method":"GET","path":"/","status_code":200,"duration_ms":54.13}
```

The second form can be filtered by `request_id`, grouped by `status_code`, and counted by `path` without parsing prose.

### B.4 The middleware that ties it together

Create `app/core/middleware.py`:

```python
import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import request_id_ctx

logger = logging.getLogger("app.request")

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def clean_request_id(value: str | None) -> str:
    """Accept only a safe correlation id; otherwise generate one.

    The header is untrusted input. Reject control characters (CR/LF),
    path separators, and oversized values instead of echoing them into a
    response header or a log line.
    """
    if value is not None and REQUEST_ID_PATTERN.fullmatch(value):
        return value
    return str(uuid.uuid4())


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = clean_request_id(request.headers.get("X-Request-ID"))
        token = request_id_ctx.set(request_id)
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
            elapsed_ms = (time.perf_counter() - started) * 1000
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
            logger.info(
                "request completed",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": round(elapsed_ms, 2),
                },
            )
            return response
        except Exception:
            logger.exception(
                "request failed",
                extra={"method": request.method, "path": request.url.path},
            )
            raise
        finally:
            request_id_ctx.reset(token)
```

Rules:

- Accept a trusted `X-Request-ID` from a gateway only when it matches a safe pattern: letters, digits, `.`, `_`, `:`, or `-`, at most 128 characters.
- Reject control characters and path separators. A CR/LF in a response header is a header-injection bug; an oversized value is a log-flooding lever.
- Echo it back so clients can quote it in support tickets.
- Reset the context variable in `finally`, or the next request in the same task can inherit the wrong ID.
- Log the completion **after** the response is produced, so the status code is real.
- Propagate the same ID to outgoing HTTP calls and to background jobs; an ID that stops at the API boundary cannot correlate the work it started.

### B.5 RFC 9457 Problem Details

RFC 9457 defines a standard error body. The five core members are:

| Member | Meaning |
|---|---|
| `type` | A URI identifying the problem type |
| `title` | A short, human-readable summary |
| `status` | The HTTP status code |
| `detail` | A human-readable explanation for this occurrence |
| `instance` | A URI identifying this occurrence |

We add two application fields: `code` (stable machine identifier) and `request_id` (support correlation).

Create `app/core/problems.py`:

```python
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.logging import request_id_ctx

PROBLEM_CONTENT_TYPE = "application/problem+json"
PROBLEM_BASE = "https://task-api.example/problems/"


def problem_response(
    request: Request,
    *,
    status_code: int,
    title: str,
    detail: str,
    code: str,
    type_uri: str | None = None,
    extensions: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": type_uri or f"{PROBLEM_BASE}{code}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": request.url.path,
        "code": code,
        "request_id": getattr(request.state, "request_id", request_id_ctx.get()),
    }
    if extensions:
        body.update(extensions)
    return JSONResponse(
        status_code=status_code,
        content=body,
        media_type=PROBLEM_CONTENT_TYPE,
        headers=headers,
    )
```

Use a stable `type` URI per error class. Clients should branch on `code` or `type`, never on the English `detail`.

### B.6 One handler per failure family

First, upgrade the domain exceptions. Chapter 06's `AppError` carried only `detail`; the handler below needs a stable `title`, optional machine-readable `extensions`, and response `headers` (for `WWW-Authenticate`, `Retry-After`, and similar). Replace `app/core/exceptions.py` with:

```python
# app/core/exceptions.py
from typing import Any


class AppError(Exception):
    status_code = 400
    code = "app_error"
    title = "Application error"

    def __init__(
        self,
        detail: str,
        *,
        extensions: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.detail = detail
        self.extensions = extensions or {}
        self.headers = headers or {}
        super().__init__(detail)


class BadRequestError(AppError):
    status_code = 400
    code = "bad_request"
    title = "Bad request"


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"
    title = "Unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"
    title = "Forbidden"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    title = "Not found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
    title = "Conflict"


class IdempotencyConflictError(ConflictError):
    code = "idempotency_conflict"
    title = "Idempotency conflict"


class PayloadTooLargeError(AppError):
    status_code = 413
    code = "payload_too_large"
    title = "Payload too large"


class LockedError(AppError):
    status_code = 423
    code = "account_locked"
    title = "Account locked"


class TooManyRequestsError(AppError):
    status_code = 429
    code = "rate_limited"
    title = "Too many requests"
```

Chapter 08 uses the 401/403/423/429 subclasses; Chapter 07 uses the rest. Keeping them in one file means every later chapter has the same contract.

Now create `app/api/errors.py`:

```python
import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError
from app.core.problems import problem_response

logger = logging.getLogger("app.errors")


async def app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return problem_response(
        request,
        status_code=exc.status_code,
        title=exc.title,
        detail=exc.detail,
        code=exc.code,
        extensions=exc.extensions,
        headers=exc.headers,
    )


async def validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = [
        {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return problem_response(
        request,
        status_code=422,
        title="Request validation failed",
        detail="One or more request fields are invalid.",
        code="validation_error",
        extensions={"errors": errors},
    )


async def http_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = "not_found" if exc.status_code == 404 else f"http_{exc.status_code}"
    return problem_response(
        request,
        status_code=exc.status_code,
        title=HTTPStatus(exc.status_code).phrase,
        detail=str(exc.detail),
        code=code,
        headers=dict(exc.headers or {}),
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled exception", extra={"path": request.url.path})
    return problem_response(
        request,
        status_code=500,
        title="Internal server error",
        detail="An unexpected error occurred. Use the request_id to find the server log.",
        code="internal_error",
    )


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
```

The `assert isinstance` lines are for type checkers. FastAPI routes the exception by class; the assertion documents the contract and lets mypy narrow the type.

### B.7 Real error responses

Unknown task, with a client-supplied request ID:

```bash
curl.exe -sS -i http://127.0.0.1:8011/api/v1/tasks/00000000-0000-0000-0000-000000000000 \
  -H "X-Request-ID: ch07-trace-123"
```

Real output:

```http
HTTP/1.1 404 Not Found
content-type: application/problem+json
x-request-id: ch07-trace-123
x-process-time-ms: 11.08

{"type":"https://task-api.example/problems/not_found","title":"Not found","status":404,"detail":"Task not found","instance":"/api/v1/tasks/00000000-0000-0000-0000-000000000000","code":"not_found","request_id":"ch07-trace-123"}
```

Validation failure:

```bash
curl.exe -sS -i -X POST http://127.0.0.1:8011/api/v1/users \
  -H "Content-Type: application/json" -d '{}'
```

Real output:

```http
HTTP/1.1 422 Unprocessable Entity
content-type: application/problem+json
x-request-id: f8ca6d0c-b4f8-446e-8c1a-9440e7aaef0c
x-process-time-ms: 2.53

{"type":"https://task-api.example/problems/validation_error","title":"Request validation failed","status":422,"detail":"One or more request fields are invalid.","instance":"/api/v1/users","code":"validation_error","request_id":"f8ca6d0c-b4f8-446e-8c1a-9440e7aaef0c","errors":[{"loc":["body","email"],"msg":"Field required","type":"missing"},{"loc":["body","display_name"],"msg":"Field required","type":"missing"},{"loc":["body","password"],"msg":"Field required","type":"missing"}]}
```

### Checkpoint B

- [ ] A response includes `X-Request-ID` and `X-Process-Time-Ms`.
- [ ] A client-supplied `X-Request-ID` is echoed back.
- [ ] A missing task returns `404` with `application/problem+json`.
- [ ] An invalid body returns `422` with an `errors` array.
- [ ] The 404 body includes the same `request_id` as the response header.
- [ ] Logs are JSON lines with a `request_id` field.

### Active recall — Part B

**Basic (5)**
1. What is a request ID?
2. What is a `ContextVar` used for here?
3. What media type does RFC 9457 use?
4. Which five members are the core of Problem Details?
5. What header tells the client how long the server took?

**Conceptual (5)**
6. Why reset the context variable in `finally`?
7. Why should clients branch on `code` instead of `detail`?
8. Why does the middleware log after `call_next`?
9. Why is a request ID useful when a client reports a failure?
10. What is the difference between a validation error and a domain error?

**Coding (3)**
11. Add a `X-API-Version` response header in the middleware.
12. Add a `TooManyRequestsError` with status `429` and code `too_many_requests`.
13. Add a custom extension field `retry_after_seconds` to a `429` problem response.

**Real-world scenario (2)**
14. A user reports “it failed at 14:32.” How does the request ID shorten the investigation?
15. An attacker sends `X-Request-ID: ../../etc/passwd`. Why is echoing it back still safe, and what should you limit?

**Explain it to a child (1)**
16. How would you explain a request ID to a 10-year-old?

<details>
<summary>Show answers</summary>

1. A unique value attached to one request and its logs.
2. It stores the current request’s ID so nested code can read it without passing a parameter.
3. `application/problem+json`.
4. `type`, `title`, `status`, `detail`, `instance`.
5. `X-Process-Time-Ms`.
6. Otherwise a later request handled by the same task can inherit the previous ID.
7. `detail` may change or be translated; `code` is a stable machine contract.
8. The status code and duration are only known after the route runs.
9. It links the user’s report to the exact server logs and downstream calls.
10. Validation means the request shape is invalid; domain means the request is well-formed but the business rule failed.
11. `response.headers["X-API-Version"] = "1.1"`.
12. `class TooManyRequestsError(AppError): status_code = 429; code = "too_many_requests"; title = "Too many requests"`.
13. Raise `TooManyRequestsError("Slow down", extensions={"retry_after_seconds": 30})`.
14. Search logs for that ID and see the route, status, duration, and related errors.
15. Header values are data, not file paths; still cap length and strip control characters before logging.
16. It is the ticket number the restaurant gives you so every person can find your order.

</details>

### Production considerations — Part B

- Send logs to a central store; local JSON files disappear with the container.
- Add a retention policy and avoid logging secrets, tokens, passwords, or full request bodies.
- Sample high-volume access logs if cost matters, but keep errors.
- Propagate `X-Request-ID` to downstream HTTP calls and background jobs.
- Make the problem `type` URIs resolve to documentation you control.
- Do not include stack traces, SQL, or internal hostnames in `detail`.

### Security notes — Part B

- Treat `X-Request-ID` as untrusted input: cap its length and reject control characters.
- Never log authorization headers, cookies, passwords, or raw tokens.
- Do not reflect user input into `title` or `type`.
- A 500 response should reveal nothing beyond the request ID.
- Rate-limit error endpoints too; otherwise logs become an attack surface.

---
