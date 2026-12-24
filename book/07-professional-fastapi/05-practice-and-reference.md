# 07.5 — Practice and Reference

Consolidate professional FastAPI patterns with decision guidance, troubleshooting, exercises, recall, flashcards, and resources.

## When to use / when not to

| Technique | Use when | Avoid when |
|---|---|---|
| App factory | Tests, multiple environments, CLI tools | A one-file throwaway demo |
| `pydantic-settings` | Any app with environment-specific config | Hard-coded constants that never change |
| RFC 9457 | Public or multi-client APIs | A tiny internal script with one caller |
| Request IDs | Any service with logs or multiple instances | A local script with no requests |
| Cursor pagination | Feeds, large tables, exports | Small admin tables that need page numbers |
| Idempotency keys | Creates, payments, retried writes | Read-only endpoints |
| Bulk endpoints | Known batches with a bounded size | Unbounded “send everything” uploads |
| `202` + polling | Work longer than a request timeout | Work that finishes in milliseconds |
| Deprecation headers | Public contracts with external clients | Internal code you can change atomically |
| Streaming CSV | Large exports | Tiny responses that fit comfortably in memory |

## Common errors and fixes

### 1. `AttributeError: 'State' object has no attribute 'session_factory'`

**Symptom:** a request fails before reaching the route, or a background job crashes.

**Cause:** the app was created but the lifespan did not run, or a test built the app without entering `TestClient` as a context manager.

**Fix:** use `with TestClient(app) as client:` so lifespan runs. For tests that need background jobs, set `app.state.session_factory = TestingSessionFactory` after entering the context.

### 2. `ValidationError: SECRET_KEY must be set to a non-default value in production`

**Symptom:** the container exits at startup.

**Cause:** `ENVIRONMENT=production` with the development default secret.

**Fix:** set a real secret from the platform secret store. Do not weaken the guard.

### 3. `content-type: application/json` on an error

**Symptom:** a client expecting `application/problem+json` does not parse the error.

**Cause:** the route raised `HTTPException` or a validation error before the custom handlers were installed, or a handler returned a plain `JSONResponse`.

**Fix:** install handlers in `create_app`, and always return `problem_response(...)`. Check the response content type in a contract test.

### 4. `Invalid cursor` on a valid-looking cursor

**Symptom:** the second page returns `400`.

**Cause:** the cursor was copied with surrounding quotes, URL-decoded twice, or generated from a different sort order.

**Fix:** treat the cursor as opaque, pass it with `--data-urlencode`, and keep the sort order stable between pages.

### 5. `409 idempotency_conflict`

**Symptom:** a retry with the same key fails.

**Cause:** the request body changed between attempts, or a client reused one key for different operations.

**Fix:** generate a new key per logical operation; reuse the key only for an exact retry of the same body.

### 6. Background job stays `queued`

**Symptom:** the import endpoint returns `202`, but polling never advances.

**Cause:** the worker process is not running, the queue is not configured, or `BackgroundTasks` was used in a multi-process deployment and the request process restarted.

**Fix:** for production, use a durable queue and a separate worker. For local learning, confirm the background task ran and check the server log.

### 7. `ModuleNotFoundError: No module named 'app.services'`

**Symptom:** the app imports fail after adding the worker.

**Cause:** `app/services/` is missing `__init__.py`, or the command is run from the wrong directory.

**Fix:** add `app/services/__init__.py` and run commands from the `task-api` project root.

## Practice

Attempt each exercise for the time box before opening a hint.

### Exercise 1 — Add an `X-API-Version` header (time-box: 8 minutes)

**Problem:** Every response should advertise `X-API-Version: 1.1`.

**Acceptance criteria:**

- The header appears on success and problem responses.
- The value comes from one constant, not a literal in five places.
- An existing test proves the header.

<details>
<summary>Hint 1 — direction</summary>

The request middleware already adds headers after `call_next`. Add one more line there.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Define `API_VERSION = "1.1"` in `app/core/config.py` or a small `app/core/version.py`, import it in the middleware, and set `response.headers["X-API-Version"] = API_VERSION`.

</details>

<details>
<summary>Full solution</summary>

In `app/core/config.py`:

```python
API_VERSION = "1.1"
```

In `app/core/middleware.py`:

```python
from app.core.config import API_VERSION

response.headers["X-API-Version"] = API_VERSION
```

Test:

```python
def test_api_version_header(client: TestClient) -> None:
    response = client.get("/")
    assert response.headers["X-API-Version"] == "1.1"
```

**Common wrong turn:** adding the header only to the root route. Middleware covers every response, including errors produced inside the app.

</details>

### Exercise 2 — Add an `updated_since` cursor filter (time-box: 15 minutes)

**Problem:** Allow clients to fetch only tasks updated after a timestamp, while keeping cursor pagination.

**Acceptance criteria:**

- `GET /api/v1/tasks/cursor?updated_since=2026-01-01T00:00:00Z` works.
- The filter is applied before the cursor condition.
- An invalid timestamp returns `422`.

<details>
<summary>Hint 1 — direction</summary>

Add a `datetime | None` query parameter. FastAPI parses ISO 8601 automatically.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Append `Task.updated_at >= updated_since` to `conditions` before adding the cursor condition. Keep the sort as `created_at`; the filter and the sort can use different columns.

</details>

<details>
<summary>Full solution</summary>

```python
@router.get("/cursor", response_model=CursorPage[TaskRead])
def list_tasks_cursor(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query()] = None,
    updated_since: Annotated[datetime | None, Query()] = None,
    owner_id: Annotated[UUID | None, Query()] = None,
) -> CursorPage[TaskRead]:
    conditions = _conditions(owner_id, None, None)
    if updated_since is not None:
        conditions.append(Task.updated_at >= updated_since)
    if cursor:
        created_at, task_id = _decode_cursor(cursor)
        conditions.append(
            or_(
                Task.created_at < created_at,
                and_(Task.created_at == created_at, Task.id < task_id),
            )
        )

    tasks = db.scalars(
        select(Task)
        .where(*conditions)
        .order_by(Task.created_at.desc(), Task.id.desc())
        .limit(limit + 1)
    ).all()
    has_more = len(tasks) > limit
    items = tasks[:limit]
    return CursorPage[TaskRead](
        items=[TaskRead.model_validate(task) for task in items],
        next_cursor=_encode_cursor(items[-1]) if has_more and items else None,
        has_more=has_more,
    )
```

Test:

```python
def test_cursor_updated_since(client: TestClient, user: dict) -> None:
    _create_task(client, user, "Old")
    response = client.get(
        "/api/v1/tasks/cursor",
        params={"owner_id": user["id"], "updated_since": "2999-01-01T00:00:00Z"},
    )
    assert response.status_code == 200
    assert response.json()["items"] == []
```

**Common wrong turn:** replacing the cursor condition with the time filter. They solve different problems: one filters, one paginates.

</details>

### Exercise 3 — Add idempotency cleanup (time-box: 15 minutes)

**Problem:** Expired idempotency records should be removable without waiting for a client to reuse the key.

**Acceptance criteria:**

- Add `DELETE /api/v1/admin/idempotency/expired`.
- It deletes records whose `expires_at` is in the past.
- It returns the number deleted.
- It is hidden from the public schema or protected in a real deployment.

<details>
<summary>Hint 1 — direction</summary>

Use a `DELETE ... WHERE expires_at < now()` statement and return `rowcount`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Create a small admin router. Use `db.execute(delete(IdempotencyRecord).where(IdempotencyRecord.expires_at < datetime.now(UTC)))`, commit, and return `{"deleted": result.rowcount}`.

</details>

<details>
<summary>Full solution</summary>

```python
from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import delete

from app.api.deps import DbSession
from app.models import IdempotencyRecord

router = APIRouter(prefix="/admin", tags=["admin"])


@router.delete("/idempotency/expired")
def delete_expired_idempotency(db: DbSession) -> dict[str, int]:
    result = db.execute(
        delete(IdempotencyRecord).where(IdempotencyRecord.expires_at < datetime.now(UTC))
    )
    db.commit()
    return {"deleted": result.rowcount or 0}
```

In production, protect this route with an admin role and consider a scheduled database job instead of an HTTP endpoint.

**Common wrong turn:** deleting all records. The TTL exists so a recent retry can still replay.

</details>

### Exercise 4 — Add job cancellation (time-box: 20 minutes)

**Problem:** Allow a client to cancel a queued or running import.

**Acceptance criteria:**

- `POST /api/v1/jobs/{job_id}/cancel` returns `202` or `200`.
- A cancelled job stops before creating the next task.
- A finished job returns `409`.
- The worker checks the status between items.

<details>
<summary>Hint 1 — direction</summary>

Add a `cancelled` status and have the worker refresh the job before each item.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

In the worker, after each commit, `db.refresh(job)` and break if `job.status == "cancelled"`. The cancel endpoint sets the status and commits.

</details>

<details>
<summary>Full solution</summary>

Endpoint:

```python
@router.post("/{job_id}/cancel", response_model=JobRead)
def cancel_job(job_id: UUID, db: DbSession) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise NotFoundError("Job not found")
    if job.status in {"succeeded", "failed", "cancelled"}:
        raise ConflictError("Job is already finished")
    job.status = "cancelled"
    db.commit()
    db.refresh(job)
    return job
```

Worker loop:

```python
for title in titles:
    db.refresh(job)
    if job.status == "cancelled":
        break
    db.add(Task(owner_id=owner_id, title=title))
    job.processed += 1
    db.commit()
    time.sleep(delay_seconds)
```

**Common wrong turn:** only checking cancellation before the loop. A long job needs a check between items.

</details>

### Exercise 5 — Deprecate the old user list (time-box: 12 minutes)

**Problem:** Add a deprecated alias `GET /api/v1/users/legacy` that returns the same page as `/users`, with `Deprecation`, `Sunset`, and `Link` headers.

**Acceptance criteria:**

- The alias works.
- The headers are present.
- The OpenAPI schema marks it `deprecated`.

<details>
<summary>Hint 1 — direction</summary>

Copy the list handler, add a `Response` parameter, and set headers.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `@router.get("/legacy", response_model=Page[UserRead], deprecated=True)` and call the same query helper or duplicate the query.

</details>

<details>
<summary>Full solution</summary>

```python
@router.get(
    "/legacy",
    response_model=Page[UserRead],
    deprecated=True,
    summary="Deprecated user list",
)
def legacy_list_users(
    pagination: PaginationDep,
    db: DbSession,
    response: Response,
) -> Page[UserRead]:
    response.headers["Deprecation"] = "true"
    response.headers["Sunset"] = "Wed, 31 Dec 2026 23:59:59 GMT"
    response.headers["Link"] = '</api/v1/users>; rel="successor-version"'
    total = db.scalar(select(func.count()).select_from(User)) or 0
    users = db.scalars(
        select(User).order_by(User.created_at.desc()).limit(pagination.limit).offset(pagination.offset)
    ).all()
    return Page[UserRead](
        items=[UserRead.model_validate(user) for user in users],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
```

Test the headers, not just the body.

**Common wrong turn:** deleting the old route immediately. Deprecation means a migration window.

</details>

## Active recall

**Basic (5)**
1. What does `create_app` return?
2. What does `SecretStr` protect?
3. What is RFC 9457?
4. What is an idempotency key?
5. What status code starts a long-running operation?

**Conceptual (5)**
6. Why is an app factory better than a module-level app?
7. Why does a request ID belong in a `ContextVar`?
8. Why is cursor pagination more stable than offset pagination?
9. Why should a problem response include a `request_id`?
10. Why is `BackgroundTasks` not a durable queue?

**Coding (3)**
11. Write a `ProblemDetail` model with the five RFC 9457 members.
12. Write a cursor encoder for `(created_at, id)`.
13. Write a test that reuses an idempotency key and expects the same ID.

**Real-world scenario (2)**
14. A client retries a create after a timeout and gets two tasks. What went wrong?
15. A production API returns a 500 with a stack trace. What should it return instead?

**Explain it to a child (1)**
16. How would you explain the difference between Chapter 06 and Chapter 07?

<details>
<summary>Show answers</summary>

1. A configured `FastAPI` application.
2. The secret value in logs and reprs.
3. A standard format for HTTP API error responses.
4. A client-supplied key that makes retries return the original result.
5. `202 Accepted`.
6. It separates building from running and allows test/deployment configuration.
7. It follows the request through nested functions without threading a parameter everywhere.
8. It continues after a stable row, so inserts do not shift the next page.
9. Support can search logs for the exact occurrence.
10. It runs in the web process and is lost on restart; it has no retry or dead-letter handling.
11. `class ProblemDetail(BaseModel): type: str; title: str; status: int; detail: str; instance: str`.
12. `base64.urlsafe_b64encode(json.dumps({"created_at": task.created_at.isoformat(), "id": str(task.id)}).encode()).decode().rstrip("=")`.
13. Send the same JSON and header twice; assert `first.json()["id"] == second.json()["id"]`.
14. The create was not idempotent; the retry created a second row.
15. A `500` problem+json with a request ID and no internal details.
16. Chapter 06 made the restaurant work; Chapter 07 made it safe to run every day, diagnose complaints, and handle repeat orders.

</details>

## Spaced repetition

| Review | What to do |
|---|---|
| Day +1 | Rebuild `create_app` and `Settings` from memory. |
| Day +3 | Add a new problem type and a handler test. |
| Day +7 | Explain cursor pagination and idempotency to someone else. |
| Day +14 | Implement a small durable job queue or read the Celery chapter preview. |
| Day +30 | Review the deprecation policy before changing a public endpoint. |
| Day +60 | Re-run the full API suite and inspect the OpenAPI diff. |

## Flashcards

Deck export: [`book/revision/07-professional-fastapi.tsv`](../revision/07-professional-fastapi.tsv), cards `07-001` to `07-014`.

| ID | Front | Back |
|---|---|---|
| 07-001 | What is an app factory? | A function that builds and returns a configured `FastAPI` app, usually `create_app(settings)`. |
| 07-002 | Why use `SecretStr`? | It hides secrets in logs, reprs, and error messages while still allowing explicit access. |
| 07-003 | What is a `ContextVar` used for in this chapter? | Carrying the request ID through nested async code without passing it as a parameter. |
| 07-004 | What is RFC 9457? | Problem Details for HTTP APIs: `type`, `title`, `status`, `detail`, `instance`. |
| 07-005 | What does `application/problem+json` signal? | The response body is a standard Problem Details error. |
| 07-006 | What is an idempotency key? | A client key that makes repeated identical requests return the original result. |
| 07-007 | What does `Idempotent-Replayed: true` mean? | The response came from a stored idempotent result, not a new write. |
| 07-008 | Offset vs cursor pagination? | Offset skips rows and gets slower/unstable; cursor continues after a stable `(created_at, id)` position. |
| 07-009 | Why fetch `limit + 1` rows? | To learn whether another page exists without a second query. |
| 07-010 | What is a long-running operation? | Work that returns `202 Accepted` plus a job/status URL instead of blocking the request. |
| 07-011 | Why is `BackgroundTasks` not production-grade? | It runs in the web process and has no durability, retries, or dead-letter handling. |
| 07-012 | What headers announce deprecation? | `Deprecation`, `Sunset`, and often `Link` with `rel="successor-version"`. |
| 07-013 | Why stream a CSV export? | It keeps memory bounded and lets the client receive rows incrementally. |
| 07-014 | What is a dependency override used for? | Replacing a dependency such as `get_db` with a test seam. |

## Quick reference

### Commands

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
uv run pytest -q
uv run ruff check app tests
uv run mypy app
```

### Error contract

```json
{
  "type": "https://task-api.example/problems/not_found",
  "title": "Not found",
  "status": 404,
  "detail": "Task not found",
  "instance": "/api/v1/tasks/...",
  "code": "not_found",
  "request_id": "..."
}
```

### Settings checklist

- [ ] `.env` is ignored; `.env.example` is committed.
- [ ] `environment` is a `Literal`.
- [ ] `secret_key` is a `SecretStr`.
- [ ] production rejects the development default.
- [ ] docs and CORS are explicit switches.
- [ ] pool sizes and timeouts are settings.

### API design checklist

- [ ] Offset pagination for small admin tables.
- [ ] Cursor pagination for feeds and large tables.
- [ ] Idempotency keys on retryable creates.
- [ ] Bounded bulk operations.
- [ ] `202` + polling for long work.
- [ ] Deprecation headers with a real sunset date.
- [ ] OpenAPI diff in CI.

### File map

| File | Responsibility |
|---|---|
| `app/core/config.py` | validated settings |
| `app/core/logging.py` | JSON logs + request ID context |
| `app/core/middleware.py` | request ID, timing, access log |
| `app/core/problems.py` | problem+json builder |
| `app/api/errors.py` | exception handlers |
| `app/api/v1/tasks.py` | cursor, idempotency, bulk, import, export |
| `app/api/v1/jobs.py` | job polling |
| `app/services/jobs.py` | background import worker |
| `app/models/idempotency.py` | idempotency records |
| `app/models/job.py` | job state |
| `tests/test_professional.py` | contract tests |

## What just happened

You turned a correct CRUD API into an operable one:

- `create_app` and `Settings` make configuration explicit and testable.
- Request IDs and JSON logs make one request traceable across code and services.
- RFC 9457 gives every failure the same machine-readable shape.
- Cursor pagination keeps large feeds stable and bounded.
- Idempotency keys make retries safe.
- Bulk limits and `202` jobs keep large work from overwhelming a request.
- Deprecation headers let a public contract change without a flag day.
- Streaming keeps exports memory-bounded.
- Tests cover the contracts, not just the happy path.

The API is still sync-first. Chapter 08 adds authentication and authorization; Chapter 09 upgrades the data layer to async. The professional boundaries you built here stay the same.

## Next

Next chapter: [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md). You will add password hashing, JWT access and refresh rotation, email verification, password reset, RBAC and object-level authorization, OWASP controls, threat modeling, audit logging, and privacy basics to the same Task API.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [FastAPI — Settings](https://fastapi.tiangolo.com/advanced/settings/) | `pydantic-settings` and dependency injection | The official settings pattern used here | Beginner |
| [FastAPI — Lifespan](https://fastapi.tiangolo.com/advanced/events/) | startup/shutdown resources | Explains the app factory lifecycle | Beginner |
| [FastAPI — Middleware](https://fastapi.tiangolo.com/advanced/middleware/) | request/response wrappers | The request ID and timing layer | Beginner |
| [FastAPI — Custom Response](https://fastapi.tiangolo.com/advanced/custom-response/) | `StreamingResponse`, `FileResponse` | The CSV export pattern | Intermediate |
| [FastAPI — Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/) | exception handlers | The RFC 9457 handler family | Beginner |
| [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) | Problem Details standard | The exact error member semantics | Intermediate |
| [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | env files and validation | The settings source of truth | Intermediate |
| [ASGI Specification](https://asgi.readthedocs.io/en/latest/specs/main.html) | The async server/app contract | The protocol underneath FastAPI middleware | Advanced |
| [Python `contextvars`](https://docs.python.org/3/library/contextvars.html) | per-task context | The request ID mechanism | Intermediate |
| [FastAPI — Testing Dependencies](https://fastapi.tiangolo.com/advanced/testing-dependencies/) | dependency overrides | The test seam for `get_db` | Beginner |
| [IETF Idempotency-Key draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/) | idempotency header semantics | Background for the retry contract | Advanced |
