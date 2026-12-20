# 06.5 — Practice and Reference

Consolidate FastAPI fundamentals with debugging, exercises, active recall, flashcards, and reference material.

## When to use / when not to

| Decision | Use it when… | Avoid it when… |
|---|---|---|
| **FastAPI** | You want typed validation, dependency injection, and OpenAPI with minimal boilerplate | Your team is standardized on Django/Flask and the migration cost outweighs the benefit |
| **Sync `def` + `Session`** | You are learning, or your workload is mostly CRUD and blocking database calls | You need very high concurrency per process and have async drivers — see Chapter 09 |
| **Pydantic schemas** | Data crosses a trust boundary (HTTP, queue, config) | You are passing trusted internal objects between two functions in the same module |
| **`response_model`** | The response must be stable, documented, and safe | You are streaming a file or returning a deliberately open payload |
| **Offset pagination** | Small/admin tables, page numbers, stable data | Deep pages on large, changing feeds — use cursor pagination |
| **Soft delete** | History, audit, or restore matters | The data is truly disposable and storage is a concern |
| **URL versioning** | Public clients need a migration window | A private API with one coordinated client can use additive changes |
| **File uploads in the app** | Small files, local development, a prototype | Production scale, untrusted files, or multi-instance deployments — use object storage |

---

## Debugging with breakpoints

`print()` shows only what you thought to print. A debugger pauses the program so you can inspect every variable.

**In the terminal.** Add `breakpoint()` inside a `def` endpoint, run the server without `--reload`, and send a request. The server terminal opens a `(Pdb)` prompt.

| Command | Does |
|---|---|
| `p name` | Print a variable |
| `n` | Run the next line |
| `s` | Step into a function |
| `c` | Continue running |
| `q` | Quit |

Remove `breakpoint()` before you commit.

**In VS Code.** `NOT YET RUN:` install the Python extension, create `.vscode/launch.json` in your project folder, click left of a line number to set a breakpoint, then press **F5**.

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": ["app.main:app"]
    }
  ]
}
```

Never leave a debugger enabled in production: a paused request blocks, and the prompt can read secrets.

## Common errors and fixes

### 1. `ModuleNotFoundError: No module named 'app'`

You ran `uvicorn main:app` or `python app/main.py` from the wrong folder.

**Fix:** run from the `task-api` project root:

```bash
uv run uvicorn app.main:app --reload
```

### 2. `sqlalchemy.exc.OperationalError: connection failed`

The database is not running, the port is wrong, or the URL uses the wrong driver.

**Fix:** start Docker, confirm port `5433`, and check the URL starts with `postgresql+psycopg://`:

```bash
docker compose ps
docker compose exec db psql -U app -d app -c "SELECT 1;"
```

### 3. `422 Unprocessable Entity` with `loc` and `msg`

The request body or query does not match the schema. This is a client error, not a server crash.

**Fix:** read `loc` to find the field and `msg` for the rule. Example: a blank title fails the custom validator. Do not “fix” this by catching `422` and returning `500`.

### 4. `ResponseValidationError`

The route returned an object that does not match `response_model`.

**Common causes:**

- Missing `model_config = ConfigDict(from_attributes=True)` on a `Read` schema.
- Returning a dict with a different shape.
- A database value outside a `Literal` (for example `status="urgent"`).

**Fix:** make the schema and the data agree; do not remove the response model to hide the mismatch.

### 5. `duplicate key value violates unique constraint` / `IntegrityError`

A unique index rejected the insert, usually a duplicate email. The session is now aborted.

**Fix:** roll back, then return `409`:

```python
except IntegrityError:
    db.rollback()
    raise ConflictError("A user with this email already exists") from None
```

### 6. `RuntimeError: Form data requires "python-multipart"`

You used `UploadFile` or `Form(...)` without the parser dependency.

**Fix:**

```bash
uv add python-multipart
```

### 7. `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)`

Another process already uses port 8000.

**Fix:** stop the old server with `Ctrl+C`, or use another port:

```bash
uv run uvicorn app.main:app --reload --port 8001
```

---

## Practice

Attempt each exercise for the time-box before opening a hint. Solutions assume the Chapter 06 API is running and the tests pass.

### Exercise 1 — Add a user detail endpoint (time-box: 8 minutes)

**Problem:** Add `GET /api/v1/users/{user_id}`. Return `200` with `UserRead` for an existing user, and `404` with `code="not_found"` for a missing user.

<details>
<summary>Hint 1 — direction</summary>
Add a route to the users router. Use `db.get(User, user_id)`. Raise `NotFoundError` when the result is `None`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Import `UUID`, `DbSession`, `NotFoundError`, and `User`. Put the route before any catch-all route. Use `response_model=UserRead`.
</details>

<details>
<summary>Full solution</summary>

Add to `app/api/v1/users.py`:

```python
from uuid import UUID

from app.api.deps import DbSession
from app.core.exceptions import NotFoundError
from app.models import User


@router.get("/{user_id}", response_model=UserRead, summary="Get one user")
def get_user(user_id: UUID, db: DbSession) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user
```

Test:

```bash
curl -s -o /tmp/user.json -w "%{http_code}\n" \
  http://127.0.0.1:8000/api/v1/users/00000000-0000-0000-0000-000000000000
cat /tmp/user.json
```

**Expected output:**

```text
404
{"detail":"User not found","code":"not_found"}
```

**Common wrong turns:** using `User.id == user_id` in a `select` when `db.get` is simpler; returning the ORM object without `response_model` and leaking `hashed_password`.

</details>

### Exercise 2 — Add nested comments (time-box: 15 minutes)

**Problem:** Add `POST /api/v1/tasks/{task_id}/comments` and `GET /api/v1/tasks/{task_id}/comments`. Creating a comment returns `201`; listing returns comments oldest first. A missing task or author returns `404`.

<details>
<summary>Hint 1 — direction</summary>
Create a comments router with prefix `/tasks/{task_id}/comments`. Reuse `TaskDep` so the task 404 is automatic. Check the author with `db.get(User, author_id)`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Use `CommentCreate` and `CommentRead`. In the create route, set `task_id=task.id` from the dependency, not from the client. Commit, refresh, return.
</details>

<details>
<summary>Full solution</summary>

`app/api/v1/comments.py`:

```python
from fastapi import APIRouter, status
from sqlalchemy import select

from app.api.deps import DbSession, TaskDep
from app.core.exceptions import NotFoundError
from app.models import Comment, User
from app.schemas.comment import CommentCreate, CommentRead

router = APIRouter(prefix="/tasks/{task_id}/comments", tags=["comments"])


@router.post("", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
def create_comment(payload: CommentCreate, task: TaskDep, db: DbSession) -> Comment:
    if db.get(User, payload.author_id) is None:
        raise NotFoundError("Author not found")
    comment = Comment(
        task_id=task.id,
        author_id=payload.author_id,
        content=payload.content,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("", response_model=list[CommentRead])
def list_comments(task: TaskDep, db: DbSession) -> list[Comment]:
    return list(
        db.scalars(
            select(Comment)
            .where(Comment.task_id == task.id)
            .order_by(Comment.created_at.asc())
        ).all()
    )
```

Register it in `app/api/v1/router.py`:

```python
from app.api.v1 import comments, health, tasks, users

router.include_router(comments.router)
```

**Expected output:** `201` for a valid comment, `200` with a JSON array for the list, `404` for an unknown task or author.

**Common wrong turns:** accepting `task_id` in the body (a client could attach a comment to a different task); forgetting to include the router; ordering by `created_at` without a tiebreaker in a real feed.

</details>

### Exercise 3 — Add `PUT` replacement (time-box: 10 minutes)

**Problem:** Add `PUT /api/v1/tasks/{task_id}` that replaces `title`, `description`, and `status`. Omitted optional fields are reset to their defaults (`description=None`, `status="todo"`). Compare it with PATCH.

<details>
<summary>Hint 1 — direction</summary>
Create a `TaskReplace` schema with required `title` and defaulted `description`/`status`. Assign every field, not only the provided ones.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`PUT` is a full replacement and should be idempotent. `PATCH` uses `exclude_unset=True`; `PUT` does not.
</details>

<details>
<summary>Full solution</summary>

Add to `app/schemas/task.py`:

```python
class TaskReplace(TaskBase):
    status: TaskStatus = "todo"
```

Add to `app/api/v1/tasks.py`:

```python
@router.put("/{task_id}", response_model=TaskRead, summary="Replace a task")
def replace_task(payload: TaskReplace, task: TaskDep, db: DbSession) -> Task:
    task.title = payload.title
    task.description = payload.description
    task.status = payload.status
    db.commit()
    db.refresh(task)
    return task
```

**Expected behavior:** sending `{"title": "New"}` resets `description` to `null` and `status` to `"todo"`; sending the same body twice produces the same result.

**Common wrong turns:** using `exclude_unset=True` in PUT (that makes it a PATCH); forgetting that PUT is a full representation, not a partial update.

</details>

### Exercise 4 — Add a request ID middleware (time-box: 10 minutes)

**Problem:** Every response must include `X-Request-ID`. If the client sends one, echo it; otherwise generate a UUID. Add a test that proves the header is present.

<details>
<summary>Hint 1 — direction</summary>
Use `@app.middleware("http")`. Read `request.headers.get("X-Request-ID")`. Set the header on the response.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Generate with `uuid.uuid4()`. Keep the middleware before the route returns. Chapter 07 adds validation, logging, and correlation across services.
</details>

<details>
<summary>Full solution</summary>

Add to `app/main.py`:

```python
import uuid


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
```

Test:

```python
def test_request_id_is_echoed(client):
    response = client.get("/api/v1/health", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"
```

**Expected output:** the response header is `abc-123`; without the request header, a UUID is generated.

**Common wrong turns:** generating a new ID even when the client supplied one (breaks tracing); putting the middleware after the route (it will not run).

</details>

### Exercise 5 — Add cursor pagination (time-box: 20 minutes)

**Problem:** Add `GET /api/v1/tasks/cursor?limit=2&cursor=...` that pages by `(created_at, id)` newest first. Return `items` and `next_cursor`. Explain why `/cursor` must be declared before `/{task_id}`.

<details>
<summary>Hint 1 — direction</summary>
Fetch `limit + 1` rows. If you get more than `limit`, there is a next page. Build the cursor from the last returned row.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Use `or_(Task.created_at < created_at, and_(Task.created_at == created_at, Task.id < last_id))`. Declare `/cursor` before `/{task_id}` or FastAPI will try to parse `"cursor"` as a UUID.
</details>

<details>
<summary>Full solution</summary>

Add to `app/schemas/task.py`:

```python
class TaskCursorPage(BaseModel):
    items: list[TaskRead]
    next_cursor: str | None
```

Add to `app/api/v1/tasks.py` (before `@router.get("/{task_id}")`):

```python
from fastapi import Query
from sqlalchemy import and_, or_


@router.get("/cursor", response_model=TaskCursorPage, summary="Cursor-paginated tasks")
def list_tasks_cursor(
    db: DbSession,
    limit: int = Query(20, ge=1, le=100),
    cursor: str | None = None,
) -> TaskCursorPage:
    stmt = (
        select(Task)
        .where(Task.deleted_at.is_(None))
        .order_by(Task.created_at.desc(), Task.id.desc())
        .limit(limit + 1)
    )
    if cursor:
        created_at_raw, id_raw = cursor.split("|", 1)
        created_at = datetime.fromisoformat(created_at_raw)
        last_id = UUID(id_raw)
        stmt = stmt.where(
            or_(
                Task.created_at < created_at,
                and_(Task.created_at == created_at, Task.id < last_id),
            )
        )

    rows = list(db.scalars(stmt).all())
    next_cursor = None
    if len(rows) > limit:
        rows = rows[:limit]
        last = rows[-1]
        next_cursor = f"{last.created_at.isoformat()}|{last.id}"

    return TaskCursorPage(
        items=[TaskRead.model_validate(task) for task in rows],
        next_cursor=next_cursor,
    )
```

**Expected output:** the first page returns two items and a cursor; the second call with that cursor returns the next two. The last page returns `next_cursor: null`.

**Why route order matters:** FastAPI matches routes in declaration order. If `/{task_id}` is declared first, `/cursor` is treated as a `task_id` and fails UUID validation with `422`.

**Common wrong turns:** using only `created_at` (ties duplicate/skip rows); using `OFFSET` (that is not cursor pagination); forgetting to fetch `limit + 1` to detect the next page.

> **Chapter 07 hardens this:** the raw `created_at|id` cursor is readable. Chapter 07 Base64-encodes it, decodes it defensively, and treats it as opaque. Neither version is a security boundary; the encoding just stops clients from depending on the internal format.

</details>

---

## Active recall

Answer with the book closed.

**Basic (5)**
1. What is the difference between ASGI and WSGI?
2. What does `response_model` do?
3. What does `Depends(get_db)` provide?
4. What does `APIRouter` group?
5. What does `204 No Content` mean?

**Conceptual (5)**
6. Why does FastAPI run sync routes in a threadpool?
7. Why is a per-request database session safer than a global session?
8. Why does `TaskUpdate` use `extra="forbid"`?
9. Why is offset pagination a poor fit for a large, changing feed?
10. Why should `owner_id` come from authentication instead of the request body?

**Coding (3)**
11. Write a route that returns a task by UUID or raises `404`.
12. Write a Pydantic model for a task title with a 1–200 character limit and a blank-string check.
13. Write a dependency that reads `limit` and `offset` from the query string.

**Real-world scenario (2)**
14. A client retries `POST /tasks` after a timeout and creates two tasks. What design fixes this? (Name it; Chapter 07 implements it.)
15. Your API returns `500` for a duplicate email. Which layer should catch it, and what status should the client see?

**Explain it to a child (1)**
16. How would you explain an API contract to a 10-year-old?

<details>
<summary>Show answers</summary>

1. WSGI is the older synchronous gateway; ASGI is the asynchronous gateway used by FastAPI/Starlette and supports async I/O and WebSockets.
2. It validates, documents, and filters the response to the declared schema.
3. A database session created for the request and closed after the response.
4. Related routes that can be included with a shared prefix and tags.
5. The request succeeded and the response intentionally has no body, commonly after DELETE.
6. The route may block on the database; a threadpool keeps the event loop responsive.
7. Sessions are not thread-safe and a global session can leak uncommitted state across requests.
8. It turns unknown fields into `422` instead of silently ignoring a typo.
9. Deep offsets scan/discard rows and can skip or duplicate rows when data changes; cursor pagination is stable.
10. A client can spoof another user's ID; authentication proves who is making the request.
11. `task = db.get(Task, task_id)`; if `None` or soft-deleted, raise `NotFoundError`; otherwise return it.
12. `title: str = Field(min_length=1, max_length=200)` plus a `field_validator` that strips and rejects an empty string.
13. A class dependency with `limit: Annotated[int, Query(ge=1, le=100)] = 20` and `offset: Annotated[int, Query(ge=0)] = 0`.
14. An **idempotency key**: the client sends a unique key and the server returns the original result for a retry.
15. The API/database boundary catches `IntegrityError`, rolls back, and returns `409 Conflict`; the client should not see a `500`.
16. It is a promise about what you can ask for and what you will get back, like a restaurant menu that lists ingredients and prices.

</details>

---

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Rebuild the health route and run it with Uvicorn; open `/docs`. |
| Day 3 | Add a path parameter and a query parameter; prove a wrong type returns `422`. |
| Day 7 | Recreate `TaskCreate`, `TaskUpdate`, and `TaskRead` from memory. |
| Day 14 | Add a new router with `APIRouter`, a dependency, and a custom exception. |
| Day 30 | Rebuild the task list endpoint with filtering, sorting, and pagination. |
| Day 60 | Review the request lifecycle and test fixtures before starting Chapter 07. |

---

## Flashcards

Deck export: [`book/revision/06-fastapi-fundamentals.tsv`](../revision/06-fastapi-fundamentals.tsv), cards `06-001` to `06-014`.

| # | Front | Back |
|---|---|---|
| 1 | ASGI vs WSGI? | ASGI is asynchronous and supports async I/O/WebSockets; WSGI is the older synchronous gateway. |
| 2 | What does Uvicorn do? | It is the ASGI server that accepts connections and runs the FastAPI app. |
| 3 | Path vs query parameter? | Path is part of the URL path; query comes after `?` as key/value pairs. |
| 4 | What does Pydantic do at the API edge? | Validates, normalizes, and serializes request/response data. |
| 5 | What does `response_model` do? | Validates, documents, and filters the response to a schema. |
| 6 | What is dependency injection in FastAPI? | Declaring resources with `Depends()` so FastAPI creates and shares them per request. |
| 7 | Why one session per request? | Sessions are not thread-safe and per-request isolation prevents leaked state. |
| 8 | What does `APIRouter` do? | Groups related routes with a prefix/tags and includes them in the app. |
| 9 | What is lifespan? | Startup/shutdown code for the whole app, such as disposing the engine. |
| 10 | What does middleware do? | Wraps every request/response, e.g. timing, request IDs, logging. |
| 11 | Why version an API? | To evolve the contract without breaking existing clients. |
| 12 | Offset vs cursor pagination? | Offset skips N rows; cursor pages from the last `(created_at, id)` and is stable on large feeds. |
| 13 | Why soft delete? | Keep history/restore ability while hiding rows from normal queries. |
| 14 | What does `TestClient` do? | Calls the FastAPI app in tests without a real network. |

---

## Quick reference

### Run and test

| Command | What it does |
|---|---|
| `uv run uvicorn app.main:app --reload` | Start the dev server with reload |
| `uv run uvicorn app.main:app --port 8001` | Use a different port |
| `uv run pytest -q` | Run tests quietly |
| `uv run pytest tests/test_api.py -k task -v` | Run matching tests verbosely |
| `uv run ruff check app tests` | Lint |
| `uv run mypy app` | Type-check |
| `curl -s http://127.0.0.1:8000/openapi.json` | Fetch the OpenAPI schema |

### HTTP status codes

| Code | Meaning | Typical use |
|---|---|---|
| `200` | OK | Read/update succeeded |
| `201` | Created | New resource |
| `204` | No Content | Delete succeeded |
| `400` | Bad Request | Invalid business request |
| `401` | Unauthorized | Not authenticated |
| `403` | Forbidden | Authenticated but not allowed |
| `404` | Not Found | Missing resource |
| `409` | Conflict | Duplicate/version conflict |
| `422` | Unprocessable Entity | Validation failure |
| `500` | Internal Server Error | Unexpected bug |

### Dependency patterns

```text
Session:        db: DbSession
Settings:       settings: SettingsDep
Pagination:     pagination: PaginationDep
Resource 404:   task: TaskDep
Custom:         Depends(my_dependency)
Override:       app.dependency_overrides[get_db] = override_get_db
```

### Pydantic patterns

```python
class ThingCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    status: Literal["todo", "done"] = "todo"

class ThingRead(BaseModel):
    id: UUID
    name: str
    model_config = ConfigDict(from_attributes=True)
```

### SQLAlchemy patterns

```text
Get by PK:      db.get(Task, task_id)
Filter:         select(Task).where(Task.status == "todo")
Search:         Task.title.ilike(f"%{q}%")
Count:          select(func.count()).select_from(Task).where(...)
Page:           .order_by(Task.created_at.desc(), Task.id.desc()).limit(n).offset(m)
Soft delete:    task.deleted_at = datetime.now(UTC)
```

### Curl examples

```bash
curl -s http://127.0.0.1:8000/api/v1/health
curl -s "http://127.0.0.1:8000/api/v1/tasks?status=todo&limit=10"
curl -s -X POST http://127.0.0.1:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","display_name":"Demo","password":"a-long-password"}'
```

---

## What just happened

You built a real HTTP API on top of the Chapter 05 data layer:

- Explained the ASGI → Uvicorn → Starlette → FastAPI path.
- Used path parameters, query parameters, JSON bodies, and Pydantic validators.
- Added response models that hide password hashes and document the contract.
- Injected a per-request SQLAlchemy session with `Depends()`.
- Split routes into versioned `APIRouter` modules.
- Added lifespan shutdown, timing middleware, domain exceptions, and OpenAPI tags.
- Implemented user registration and task CRUD with pagination, filtering, sorting, and soft delete.
- Tested the API with `TestClient`, a test database, and dependency overrides.

The key lesson: **FastAPI is thin, but the contract is thick.** The route function is small; the guarantees come from the schemas, dependencies, status codes, tests, and the database underneath.

## Next

Next chapter: [07 Professional FastAPI](../07-professional-fastapi/README.md). You will keep the same Task API and add the production layer: an app factory, validated settings, RFC 9457 problem details, structured logging, request/correlation IDs, cursor pagination, idempotency keys, long-running operations with `202 Accepted`, bounded bulk operations, and a deprecation policy.

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [FastAPI — Tutorial](https://fastapi.tiangolo.com/tutorial/) | The official step-by-step guide | Beginner |
| [FastAPI — Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) | `Depends()`, classes, sub-dependencies | Beginner–Intermediate |
| [FastAPI — SQL Databases](https://fastapi.tiangolo.com/tutorial/sql-databases/) | Sessions and CRUD patterns | Beginner |
| [FastAPI — Lifespan Events](https://fastapi.tiangolo.com/advanced/events/) | Startup/shutdown with lifespan | Intermediate |
| [Starlette — Documentation](https://www.starlette.io/) | The toolkit under FastAPI | Intermediate |
| [Uvicorn — Deployment](https://www.uvicorn.org/deployment/) | Workers, proxies, and production serving | Intermediate |
| [Pydantic — Models](https://docs.pydantic.dev/latest/concepts/models/) | Validation, serialization, `from_attributes` | Beginner |
| [SQLAlchemy 2.0 — Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) | Session lifecycle and transactions | Intermediate |
| [HTTPX — TestClient](https://www.python-httpx.org/) | The client library behind `TestClient` | Beginner |
| [pytest — Fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) | Fixture scopes and teardown | Beginner |
| [MDN — HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status) | The status-code reference | Beginner |

---
