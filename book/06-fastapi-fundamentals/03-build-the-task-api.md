# 06.3 — Build the Task API

Implement the Task API's registration, CRUD, pagination, filtering, sorting, error handling, and OpenAPI contract.

## Part C — Build the Task API

### C.1 User registration

`app/api/v1/users.py`:

```python
from fastapi import APIRouter, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import DbSession, PaginationDep
from app.core.exceptions import ConflictError
from app.core.security import hash_password
from app.models import User
from app.schemas.common import Page
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/users", tags=["users"])


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a user",
    description="Creates a user. Chapter 08 adds authentication and email verification.",
)
def create_user(payload: UserCreate, db: DbSession) -> User:
    user = User(
        email=str(payload.email),
        hashed_password=hash_password(payload.password),
        display_name=payload.display_name,
        full_name=payload.full_name,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("A user with this email already exists") from None
    db.refresh(user)
    return user


@router.get("", response_model=Page[UserRead], summary="List users")
def list_users(pagination: PaginationDep, db: DbSession) -> Page[UserRead]:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    users = db.scalars(
        select(User)
        .order_by(User.created_at.desc())
        .limit(pagination.limit)
        .offset(pagination.offset)
    ).all()
    return Page[UserRead](
        items=[UserRead.model_validate(user) for user in users],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
```

Key details:

- `response_model=UserRead` prevents the hash from leaking.
- `hash_password` uses Argon2 through `pwdlib`; this is a preview, not the full auth design.
- The `IntegrityError` path handles a **race** between two simultaneous registrations. Checking `SELECT` first is not enough; the unique index is the final authority.
- `db.rollback()` is mandatory after an integrity error; the session is unusable until rolled back.
- `db.refresh(user)` reloads database-generated values such as `id`, `created_at`, and `is_active`.

Try it:

`RUN IN: Any shell`:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","display_name":"Demo User","password":"a-long-password"}'
```

`EXPECTED` (IDs and timestamps vary):

```json
{"email":"demo@example.com","display_name":"Demo User","full_name":null,"id":"602fabe4-c70b-4539-ab03-e146f9082a5c","is_active":true,"created_at":"2026-12-01T23:04:02.151514"}
```

Send the same email again:

```bash
curl -s -o /tmp/conflict.json -w "%{http_code}\n" -X POST http://127.0.0.1:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","display_name":"Another","password":"a-long-password"}'
cat /tmp/conflict.json
```

`EXPECTED:`

```text
409
{"detail":"A user with this email already exists","code":"conflict"}
```

### C.2 Task CRUD

`app/api/v1/tasks.py`:

```python
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.sql.elements import ColumnElement

from app.api.deps import DbSession, PaginationDep, TaskDep
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Task, User
from app.schemas.common import Page
from app.schemas.task import TaskCreate, TaskRead, TaskStatus, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])

SORT_COLUMNS = {
    "created_at": Task.created_at,
    "updated_at": Task.updated_at,
    "title": Task.title,
}


def _conditions(
    owner_id: UUID | None,
    status_filter: TaskStatus | None,
    q: str | None,
) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = [Task.deleted_at.is_(None)]
    if owner_id is not None:
        conditions.append(Task.owner_id == owner_id)
    if status_filter is not None:
        conditions.append(Task.status == status_filter)
    if q:
        pattern = f"%{q}%"
        conditions.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))
    return conditions


def _order_by(sort: str):
    descending = sort.startswith("-")
    field = sort.removeprefix("-")
    column = SORT_COLUMNS.get(field)
    if column is None:
        raise BadRequestError(
            "sort must be one of: title, created_at, updated_at; prefix with '-' for descending"
        )
    return column.desc() if descending else column.asc()


@router.post(
    "",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
)
def create_task(payload: TaskCreate, db: DbSession) -> Task:
    if db.get(User, payload.owner_id) is None:
        raise NotFoundError("Owner not found")

    task = Task(
        owner_id=payload.owner_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=Page[TaskRead], summary="List tasks")
def list_tasks(
    pagination: PaginationDep,
    db: DbSession,
    owner_id: Annotated[UUID | None, Query(description="Filter by owner")] = None,
    status_filter: Annotated[
        TaskStatus | None, Query(alias="status", description="Filter by status")
    ] = None,
    q: Annotated[
        str | None, Query(max_length=100, description="Search title and description")
    ] = None,
    sort: Annotated[
        str, Query(description="created_at, -created_at, title, updated_at")
    ] = "created_at",
) -> Page[TaskRead]:
    conditions = _conditions(owner_id, status_filter, q)
    total = db.scalar(select(func.count()).select_from(Task).where(*conditions)) or 0
    tasks = db.scalars(
        select(Task)
        .where(*conditions)
        .order_by(_order_by(sort), Task.id.desc())
        .limit(pagination.limit)
        .offset(pagination.offset)
    ).all()
    return Page[TaskRead](
        items=[TaskRead.model_validate(task) for task in tasks],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/{task_id}", response_model=TaskRead, summary="Get one task")
def get_task(task: TaskDep) -> Task:
    return task


@router.patch("/{task_id}", response_model=TaskRead, summary="Update a task")
def update_task(payload: TaskUpdate, task: TaskDep, db: DbSession) -> Task:
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("title") is None and "title" in updates:
        raise BadRequestError("title cannot be null")
    if updates.get("status") is None and "status" in updates:
        raise BadRequestError("status cannot be null")
    for field, value in updates.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Soft-delete a task")
def delete_task(task: TaskDep, db: DbSession) -> Response:
    task.deleted_at = datetime.now(UTC)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

Why the code is shaped this way:

| Line / choice | Reason |
|---|---|
| `TaskDep` | Reuses the 404 dependency for GET, PATCH, and DELETE |
| `db.get(User, ...)` | Prevents a foreign-key error from becoming a `500` |
| `db.commit()` in the route | The transaction ends before the response is serialized |
| `db.refresh(task)` | Loads server defaults such as `created_at` and `updated_at` |
| `model_dump(exclude_unset=True)` | PATCH only changes fields the client actually sent |
| `extra="forbid"` | Unknown fields are rejected, not silently ignored |
| `Task.id.desc()` tiebreaker | Stable ordering when timestamps collide |
| `deleted_at` | Soft delete keeps history and avoids cascading hard deletes |

### C.3 Pagination, filtering, and sorting

The list endpoint accepts:

| Query | Type | Default | Example |
|---|---|---|---|
| `limit` | `1..100` | `20` | `?limit=10` |
| `offset` | `>=0` | `0` | `?offset=20` |
| `owner_id` | UUID | none | `?owner_id=...` |
| `status` | `todo`, `in_progress`, `done`, `cancelled` | none | `?status=done` |
| `q` | string, max 100 | none | `?q=docs` |
| `sort` | allowlist | `created_at` | `?sort=-updated_at` |

The response is a page:

```json
{
  "items": [],
  "total": 42,
  "limit": 20,
  "offset": 0
}
```

`total` is computed with a separate `COUNT` query using the same filters. That is two queries per page, which is normal for offset pagination. For large, changing datasets, Chapter 07 replaces this with **cursor pagination**.

Sorting uses an allowlist. Never pass user input directly to `order_by`:

```python
SORT_COLUMNS = {"created_at": Task.created_at, "updated_at": Task.updated_at, "title": Task.title}
```

An allowlist prevents SQL injection and prevents a client from ordering by an unindexed or private column.

### C.4 Errors: validation, domain, and conflict

The API has four error shapes:

| Situation | Status | Body |
|---|---|---|
| Field validation fails | `422` | FastAPI/Pydantic `detail` list |
| Task does not exist / is soft-deleted | `404` | `{"detail":"Task not found","code":"not_found"}` |
| Duplicate email | `409` | `{"detail":"A user with this email already exists","code":"conflict"}` |
| Invalid sort field | `400` | `{"detail":"sort must be ...","code":"bad_request"}` |

Try a missing task:

```bash
curl -s -o /tmp/not-found.json -w "%{http_code}\n" \
  http://127.0.0.1:8000/api/v1/tasks/00000000-0000-0000-0000-000000000000
cat /tmp/not-found.json
```

`EXPECTED:`

```text
404
{"detail":"Task not found","code":"not_found"}
```

Try a blank title:

```bash
curl -s -o /tmp/validation.json -w "%{http_code}\n" -X POST http://127.0.0.1:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"owner_id":"00000000-0000-0000-0000-000000000000","title":"   "}'
cat /tmp/validation.json
```

`EXPECTED:` `422` with `loc: ["body","title"]` and `msg: "Value error, title cannot be blank"`.

### C.5 OpenAPI and Swagger UI

FastAPI generates the OpenAPI schema from your routes, schemas, status codes, and docstrings.

- `/docs` — Swagger UI: try requests, inspect schemas.
- `/redoc` — ReDoc: a reference-style view.
- `/openapi.json` — the machine-readable contract.

The app metadata in `main.py` adds:

- `title`, `version`, and `description`.
- `openapi_tags` with descriptions for `meta`, `health`, `users`, and `tasks`.
- `summary` and `description` on individual routes.
- `response_model` and `status_code` on every endpoint.

Inspect the paths:

```bash
curl -s http://127.0.0.1:8000/openapi.json | python -c "import sys,json; print(sorted(json.load(sys.stdin)['paths']))"
```

`EXPECTED:`

```text
['/', '/api/v1/health', '/api/v1/tasks', '/api/v1/tasks/{task_id}', '/api/v1/users', '/version']
```

### C.6 Preview: file uploads and downloads

File handling is part of the FastAPI fundamentals, but production storage belongs in Chapter 11. This preview is intentionally small: one file, a size cap, an extension allowlist, and a safe download path.

`RUN IN: Any shell`:

```bash
uv add python-multipart
```

`app/api/v1/files.py` (optional preview):

```python
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

router = APIRouter(prefix="/files", tags=["files"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_BYTES = 1_000_000
ALLOWED_SUFFIXES = {".txt", ".md", ".png", ".jpg", ".jpeg"}


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_file(file: UploadFile = File(...)) -> dict[str, str]:
    contents = await file.read(MAX_BYTES + 1)
    if len(contents) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File is too large")
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Unsupported file type")
    stored_name = f"{uuid4().hex}{suffix}"
    (UPLOAD_DIR / stored_name).write_bytes(contents)
    return {"stored_name": stored_name, "size": str(len(contents))}


@router.get("/{stored_name}", response_class=FileResponse)
def download_file(stored_name: str) -> FileResponse:
    path = (UPLOAD_DIR / stored_name).resolve()
    if path.parent != UPLOAD_DIR.resolve() or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, filename=stored_name)
```

Security notes for this preview:

- Read at most `MAX_BYTES + 1`; do not trust `Content-Length`.
- Never use the client's filename as the stored path; generate a UUID.
- Resolve the final path and check its parent to block `../` traversal.
- Store uploads outside the source tree in production, preferably object storage with virus scanning and content-type validation.
- Chapter 11 covers S3, pre-signed URLs, quotas, and cleanup.

### C.7 What Chapter 07 adds

Chapter 06 gives you a correct, tested CRUD API. Chapter 07 turns it into a professional service:

| Topic | Chapter 06 | Chapter 07 |
|---|---|---|
| Project structure | Routers + dependencies | App factory, settings, state seams |
| Errors | Simple `{detail, code}` | RFC 9457 problem details |
| Request tracing | Timing header | Request IDs, correlation IDs, structured logs |
| Pagination | Offset/limit | Cursor/keyset for feeds |
| Retries | None | Idempotency keys for unsafe operations |
| Long jobs | Synchronous request | `202 Accepted` + polling/status endpoint |
| Bulk work | One item per request | Bounded all-or-nothing bulk creates |
| Deprecation | None | Versioning and sunset policy |
| Files | Local preview | Streaming CSV export; object storage in Chapter 11 |

Do not skip the fundamentals to reach those features. A cursor endpoint that leaks secrets, returns `500` on a blank title, or has no tests is not “professional.”

### Checkpoint C

- [ ] You can create a user and see `201`.
- [ ] Duplicate email returns `409`, not `500`.
- [ ] You can create a task for a real owner.
- [ ] Unknown owner returns `404`.
- [ ] `GET /api/v1/tasks?status=todo&q=docs` filters correctly.
- [ ] PATCH updates only the sent fields.
- [ ] DELETE returns `204`, then GET returns `404`.
- [ ] `/openapi.json` lists all six API paths.

### Active recall — Part C

**Basic (5)**
1. Which status code means a resource was created?
2. Which status code means a resource was not found?
3. What does `exclude_unset=True` do?
4. What does soft delete store?
5. What is `total` in a page response?

**Conceptual (5)**
6. Why is `db.get(User, ...)` better than letting the foreign key fail?
7. Why must `rollback()` follow an `IntegrityError`?
8. Why use an allowlist for sort fields?
9. Why is a separate `COUNT` query needed for pagination?
10. Why does `response_model` matter even if the ORM object has extra fields?

**Coding (3)**
11. Write a query for tasks owned by `owner_id` with status `todo`.
12. Write a PATCH route that only updates provided fields.
13. Write a delete route that returns `204` and sets `deleted_at`.

**Real-world scenario (2)**
14. Two users register the same email at the same instant. What happens, and which layer prevents duplicates?
15. A client sends `sort=password`. What should happen, and why?

**Explain it to a child (1)**
16. How would you explain a soft delete to a 10-year-old?

<details>
<summary>Show answers</summary>

1. `201 Created`.
2. `404 Not Found`.
3. It includes only fields the client explicitly sent, so PATCH does not overwrite omitted fields.
4. A timestamp in `deleted_at` instead of physically removing the row.
5. The number of rows matching the filters, independent of the current page size.
6. It returns a clean `404` instead of a database foreign-key error and a `500`.
7. The transaction is aborted; further statements fail until the session is rolled back.
8. It prevents injection and restricts ordering to known, safe, indexable columns.
9. The page contains at most `limit` rows; the client still needs to know how many rows match.
10. It filters output to the public contract and prevents accidental leaks such as password hashes.
11. `select(Task).where(Task.owner_id == owner_id, Task.status == "todo", Task.deleted_at.is_(None))`.
12. `updates = payload.model_dump(exclude_unset=True)`, set each field, commit, refresh.
13. `task.deleted_at = datetime.now(UTC)`, commit, return `Response(status_code=204)`.
14. The unique index allows one insert; the other raises `IntegrityError` and the API returns `409`.
15. It returns `400` because `password` is not in the allowlist; accepting it would leak information or fail unpredictably.
16. It is like putting a book in the recycle bin instead of burning it: it disappears from normal shelves but can be restored.

</details>

### Production considerations — Part C

- Every list endpoint needs a hard maximum `limit`; an unbounded list is a denial-of-service vector.
- `OFFSET` becomes slower on deep pages; use cursor pagination for large feeds (Chapter 07).
- Keep `total` only if the client needs it; counting a huge table can be expensive.
- Add indexes for the filters you actually expose (`owner_id`, `status`, `deleted_at`).
- Soft deletes need a retention policy and a purge job; otherwise the table grows forever.
- Use `409` for conflicts, not `400`; clients can retry or show a specific message.

### Security notes — Part C

- **`owner_id` in the create body is temporary.** Without authentication, a client can create a task for another user. Chapter 08 replaces it with the authenticated current user.
- Every read/update/delete must eventually be scoped to the current user; otherwise you have horizontal privilege escalation.
- Do not expose `hashed_password`, internal IDs you do not need, or database error text.
- Validate file size, type, and path; never trust the client's filename.
- Log enough to debug (request ID, route, status) but never log passwords, tokens, or full PII.

---
