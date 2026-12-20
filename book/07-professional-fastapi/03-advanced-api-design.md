# 07.3 — Advanced API Design

Design robust pagination, idempotency, bounded bulk operations, long-running jobs, deprecation, versioning, and OpenAPI contracts.

## Part C — API design depth

### C.1 Offset vs cursor pagination

Offset pagination is easy:

```sql
SELECT ... ORDER BY created_at DESC LIMIT 20 OFFSET 10000;
```

The database still has to walk the rows it skips. On a large, changing table it is also unstable: a new row can shift every page.

Cursor pagination remembers the last row you saw:

```sql
SELECT ... WHERE (created_at, id) < (:last_created_at, :last_id)
ORDER BY created_at DESC, id DESC
LIMIT 21;
```

The `(created_at, id)` pair is the cursor. `id` breaks ties when two rows share a timestamp.

| Question | Offset | Cursor |
|---|---|---|
| Can jump to page 50? | Yes | No |
| Stable while rows change? | No | Yes |
| Deep-page cost | Grows with offset | Stays bounded by index |
| Good for admin tables? | Often | Sometimes |
| Good for feeds/exports? | No | Yes |

Add the cursor response schema next to `Page` in `app/schemas/common.py`:

```python
# app/schemas/common.py
from pydantic import BaseModel


class CursorPage[T](BaseModel):
    items: list[T]
    next_cursor: str | None = None
    has_more: bool
```

Add cursor helpers and endpoint to `app/api/v1/tasks.py`:

```python
import base64
import json
from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, or_, select

from app.schemas.common import CursorPage


def _encode_cursor(task: Task) -> str:
    payload = json.dumps(
        {"created_at": task.created_at.isoformat(), "id": str(task.id)},
        separators=(",", ":"),
    )
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")


def _decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        return datetime.fromisoformat(payload["created_at"]), UUID(payload["id"])
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise BadRequestError("Invalid cursor") from exc


@router.get("/cursor", response_model=CursorPage[TaskRead], summary="List tasks with a cursor")
def list_tasks_cursor(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(description="Opaque cursor from next_cursor")] = None,
    owner_id: Annotated[UUID | None, Query(description="Filter by owner")] = None,
    status_filter: Annotated[
        TaskStatus | None, Query(alias="status", description="Filter by status")
    ] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> CursorPage[TaskRead]:
    conditions = _conditions(owner_id, status_filter, q)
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
    next_cursor = _encode_cursor(items[-1]) if has_more and items else None
    return CursorPage[TaskRead](
        items=[TaskRead.model_validate(task) for task in items],
        next_cursor=next_cursor,
        has_more=has_more,
    )
```

Fetch `limit + 1` rows to learn whether another page exists without a second query.

Real first page:

```bash
curl.exe -sS "http://127.0.0.1:8011/api/v1/tasks/cursor?owner_id=$USER_ID&limit=2"
```

```json
{"items":[{"id":"b71e1d91-176d-4560-849d-6548420a67d5","title":"Import jobs","status":"todo","created_at":"2026-12-01T23:18:17.446735","is_open":true},{"id":"2701f7b5-b123-4cb8-92fc-b8c494d9057c","title":"Export CSV","status":"todo","created_at":"2026-12-01T23:18:17.363555","is_open":true}],"next_cursor":"eyJjcmVhdGVkX2F0IjoiMjAyNi0xMi0wMVQyMzoxODoxNy4zNjM1NTUiLCJpZCI6IjI3MDFmN2I1LWIxMjMtNGNiOC05MmZjLWI4YzQ5NGQ5MDU3YyJ9","has_more":true}
```

Use the `next_cursor` value as the next `cursor`. Treat it as opaque; clients should not decode it.

### C.2 Idempotency keys stop duplicate creates

A client sends `POST /tasks`, the server creates the task, and the response is lost in a network timeout. The client retries. Without protection, you now have two tasks.

An idempotency key says: “This is the same logical request. Return the first result.”

Add the model in `app/models/idempotency.py`:

```python
from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
```

The create endpoint accepts the header and stores the first response:

```python
@router.post("", response_model=TaskRead, status_code=201)
def create_task(
    payload: TaskCreate,
    db: DbSession,
    settings: SettingsDep,
    idempotency_key: Annotated[
        str | None,
        Header(alias="Idempotency-Key", min_length=8, max_length=255),
    ] = None,
) -> Task | JSONResponse:
    now = datetime.now(UTC)
    request_hash = _request_hash(payload)

    if idempotency_key:
        record = db.get(IdempotencyRecord, idempotency_key)
        if record is not None:
            if record.expires_at <= now:
                db.delete(record)
                db.flush()
            elif record.request_hash != request_hash:
                raise IdempotencyConflictError(
                    "This Idempotency-Key was already used with a different request body"
                )
            else:
                return JSONResponse(
                    status_code=record.status_code,
                    content=record.response_body,
                    headers={"Idempotent-Replayed": "true"},
                )

    if db.get(User, payload.owner_id) is None:
        raise NotFoundError("Owner not found")

    task = Task(
        owner_id=payload.owner_id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
    )
    db.add(task)
    db.flush()

    if idempotency_key:
        db.add(
            IdempotencyRecord(
                key=idempotency_key,
                request_hash=request_hash,
                status_code=201,
                response_body=TaskRead.model_validate(task).model_dump(mode="json"),
                expires_at=now + timedelta(seconds=settings.idempotency_ttl_seconds),
            )
        )

    try:
        db.commit()
    except IntegrityError:
        # Two concurrent requests can both pass the read above and race to
        # insert the same primary key. The loser rolls back its task and
        # replays the winner's stored response instead of returning a 500.
        db.rollback()
        if idempotency_key is None:
            raise
        record = db.get(IdempotencyRecord, idempotency_key)
        if record is None:
            raise
        if record.request_hash != request_hash:
            raise IdempotencyConflictError(
                "This Idempotency-Key was already used with a different request body"
            ) from None
        return JSONResponse(
            status_code=record.status_code,
            content=record.response_body,
            headers={"Idempotent-Replayed": "true"},
        )

    db.refresh(task)
    return task
```

Add `from sqlalchemy.exc import IntegrityError` to `app/api/v1/tasks.py`. The race is real even with the read-first check: two requests can read "no record" at the same time. The database primary key is the final arbiter; the loser catches the conflict and replays the winner's response.

The request hash is:

```python
def _request_hash(payload: TaskCreate) -> str:
    raw = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()
```

Real replay:

```http
HTTP/1.1 201 Created
idempotent-replayed: true
x-request-id: c9790a7d-7cce-48e4-b0f4-fa3b6beb1c27
x-process-time-ms: 10.34

{"id":"b14222f2-8ebb-4894-94c5-d55d85e8014c","title":"Ship chapter 07","status":"todo","is_open":true}
```

The body is the original response; only the `Idempotent-Replayed` header is new.

Rules:

- The key belongs to one client and one logical operation.
- Store the request hash; the same key with a different body is a conflict, not a replay.
- Give records a TTL; do not keep keys forever.
- In a multi-instance deployment, store keys in PostgreSQL or Redis, not process memory.
- Do not use idempotency keys as authentication.

### C.3 Bulk operations are bounded

A bulk endpoint is not “a loop with no limit.” It needs a maximum, one transaction, and a clear partial-failure policy.

Add schemas:

```python
class TaskBulkItem(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus = "todo"


class BulkTaskCreate(BaseModel):
    owner_id: UUID
    tasks: list[TaskBulkItem] = Field(min_length=1, max_length=100)
```

Add the endpoint:

```python
@router.post("/bulk", response_model=list[TaskRead], status_code=201)
def bulk_create_tasks(
    payload: BulkTaskCreate,
    db: DbSession,
    settings: SettingsDep,
) -> list[Task]:
    if len(payload.tasks) > settings.max_bulk_tasks:
        raise PayloadTooLargeError(f"At most {settings.max_bulk_tasks} tasks per request")
    if db.get(User, payload.owner_id) is None:
        raise NotFoundError("Owner not found")

    tasks = [
        Task(
            owner_id=payload.owner_id,
            title=item.title,
            description=item.description,
            status=item.status,
        )
        for item in payload.tasks
    ]
    db.add_all(tasks)
    db.commit()
    for task in tasks:
        db.refresh(task)
    return tasks
```

This version is all-or-nothing: one failure rolls back the batch. For partial success, return a result per item and document that `207 Multi-Status` is unusual for JSON APIs; many teams prefer an explicit `results` array with `201` or `200`.

### C.4 Long-running operations return `202` and a status URL

An import that takes minutes should not hold a connection. Return `202 Accepted`, a job ID, and a URL to poll.

Add the job model in `app/models/job.py`:

```python
class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False)
    total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)
    result: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
```

Add the request and response schemas in `app/schemas/job.py`:

```python
# app/schemas/job.py
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TaskImport(BaseModel):
    owner_id: UUID
    titles: list[str] = Field(min_length=1, max_length=100)


class JobAccepted(BaseModel):
    job_id: UUID
    status: str
    status_url: str


class JobRead(BaseModel):
    id: UUID
    kind: str
    status: str
    total: int
    processed: int
    error: str | None = None
    result: dict | None = None

    model_config = ConfigDict(from_attributes=True)
```

The endpoint creates the job and schedules work:

```python
@router.post("/import", response_model=JobAccepted, status_code=202)
def import_tasks(
    payload: TaskImport,
    background_tasks: BackgroundTasks,
    request: Request,
    db: DbSession,
    settings: SettingsDep,
) -> JobAccepted:
    if len(payload.titles) > settings.max_bulk_tasks:
        raise PayloadTooLargeError(f"At most {settings.max_bulk_tasks} titles per import")
    if db.get(User, payload.owner_id) is None:
        raise NotFoundError("Owner not found")

    job = Job(
        owner_id=payload.owner_id,
        kind="task_import",
        status="queued",
        total=len(payload.titles),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(
        run_import_job,
        job.id,
        payload.owner_id,
        payload.titles,
        request.app.state.session_factory,
        settings.job_step_delay_seconds,
    )
    return JobAccepted(
        job_id=job.id,
        status="queued",
        status_url=f"/api/v1/jobs/{job.id}",
    )
```

The worker opens its own session:

```python
def run_import_job(
    job_id: UUID,
    owner_id: UUID,
    titles: list[str],
    session_factory: sessionmaker[Session],
    delay_seconds: float,
) -> None:
    with session_factory() as db:
        job = db.get(Job, job_id)
        if job is None:
            return
        try:
            job.status = "running"
            db.commit()
            for title in titles:
                db.add(Task(owner_id=owner_id, title=title))
                job.processed += 1
                db.commit()
                time.sleep(delay_seconds)
            job.status = "succeeded"
            job.result = {"created": len(titles)}
            db.commit()
        except Exception as exc:
            db.rollback()
            failed = db.get(Job, job_id)
            if failed is not None:
                failed.status = "failed"
                failed.error = str(exc)
                db.commit()
```

Real import and poll:

```bash
curl.exe -sS -X POST http://127.0.0.1:8011/api/v1/tasks/import \
  -H "Content-Type: application/json" \
  -d "{\"owner_id\":\"$USER_ID\",\"titles\":[\"Imported A\",\"Imported B\",\"Imported C\"]}"
```

```json
{"job_id":"6eb9a628-c11f-4846-bab1-4f37e30ec24c","status":"queued","status_url":"/api/v1/jobs/6eb9a628-c11f-4846-bab1-4f37e30ec24c"}
```

```bash
curl.exe -sS http://127.0.0.1:8011/api/v1/jobs/6eb9a628-c11f-4846-bab1-4f37e30ec24c
```

```json
{"id":"6eb9a628-c11f-4846-bab1-4f37e30ec24c","kind":"task_import","status":"succeeded","total":3,"processed":3,"error":null,"result":{"created":3}}
```

The poll route lives in `app/api/v1/jobs.py`:

```python
# app/api/v1/jobs.py
from uuid import UUID

from fastapi import APIRouter

from app.api.deps import DbSession
from app.core.exceptions import NotFoundError
from app.models import Job
from app.schemas.job import JobRead

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=JobRead, summary="Get job status")
def get_job(job_id: UUID, db: DbSession) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise NotFoundError("Job not found")
    return job
```

This route is open in Chapter 07 because authentication arrives in Chapter 08. Chapter 08 adds the owner check; do not ship the open version.

`BackgroundTasks` is a teaching seam, not a production queue. In production, use a durable worker (Celery, RQ, Dramatiq, Arq, or a managed queue) so a restart does not lose the job.

### C.5 Deprecation is a contract with a deadline

The legacy endpoint reuses the offset query you wrote in Chapter 06. That chapter inlined the query in `list_tasks`; pull it into one helper so the deprecated route and the current route cannot drift:

```python
def _offset_page(
    db: DbSession,
    conditions: list[ColumnElement[bool]],
    limit: int,
    offset: int,
    sort: str,
) -> Page[TaskRead]:
    total = db.scalar(select(func.count()).select_from(Task).where(*conditions)) or 0
    tasks = db.scalars(
        select(Task)
        .where(*conditions)
        .order_by(_order_by(sort), Task.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return Page[TaskRead](
        items=[TaskRead.model_validate(task) for task in tasks],
        total=total,
        limit=limit,
        offset=offset,
    )
```

`_offset_page` uses `_conditions`, `_order_by`, `Page`, `TaskRead`, `func`, and `ColumnElement` from Chapter 06, so it adds no imports.

A deprecated endpoint should keep working for a known window and tell clients what to do.

```python
@router.get(
    "/legacy",
    response_model=Page[TaskRead],
    deprecated=True,
    summary="Deprecated offset-paginated task list",
)
def legacy_list_tasks(
    pagination: PaginationDep,
    db: DbSession,
    response: Response,
) -> Page[TaskRead]:
    response.headers["Deprecation"] = "true"
    response.headers["Sunset"] = "Wed, 31 Dec 2026 23:59:59 GMT"
    response.headers["Link"] = '</api/v1/tasks>; rel="successor-version"'
    return _offset_page(db, _conditions(None, None, None), pagination.limit, pagination.offset, "created_at")
```

Real headers:

```http
HTTP/1.1 200 OK
deprecation: true
sunset: Wed, 31 Dec 2026 23:59:59 GMT
link: </api/v1/tasks>; rel="successor-version"
```

Policy:

1. Announce the replacement and the sunset date.
2. Add `Deprecation` and `Sunset` headers.
3. Keep the old behavior during the window.
4. Monitor usage by client.
5. Remove only after the window and after contacting heavy users.

### C.6 Versioning and OpenAPI

The API is versioned in the path (`/api/v1`). That is a major-version boundary, not a place to hide every small change.

- Additive changes (new optional field, new endpoint) are usually safe.
- Breaking changes (rename, remove, type change, stricter validation) need a new version or a migration plan.
- Keep `openapi.json` in CI and diff it on pull requests.
- Generate typed clients from the schema; do not hand-write a second contract.
- Disable docs in production if the surface is private, but publish the schema artifact internally.

### Checkpoint C

- [ ] `GET /api/v1/tasks/cursor?limit=2` returns `items`, `next_cursor`, and `has_more`.
- [ ] Using `next_cursor` returns the next page with no duplicates.
- [ ] Repeating a create with the same `Idempotency-Key` returns the same task.
- [ ] Reusing a key with a different body returns `409 idempotency_conflict`.
- [ ] `POST /tasks/import` returns `202` and a `status_url`.
- [ ] Polling the job eventually shows `succeeded` and `processed`.
- [ ] The legacy endpoint sends `Deprecation`, `Sunset`, and `Link` headers.

### Active recall — Part C

**Basic (5)**
1. What is the difference between offset and cursor pagination?
2. What two columns form the cursor in this chapter?
3. What header carries an idempotency key?
4. What status code means “accepted for later processing”?
5. What header announces an endpoint’s removal date?

**Conceptual (5)**
6. Why is cursor pagination stable when rows are inserted?
7. Why hash the request body for idempotency?
8. Why must a bulk endpoint have a maximum size?
9. Why is `BackgroundTasks` not a production job queue?
10. Why is a deprecation date better than deleting an endpoint immediately?

**Coding (3)**
11. Add a `status` filter to the cursor endpoint.
12. Add a `GET /jobs` list endpoint for one owner.
13. Add a `Content-Disposition` header to the CSV export.

**Real-world scenario (2)**
14. A mobile client retries a create after a timeout. What happens with and without an idempotency key?
15. A dashboard shows page 4,000 of a task feed. Which pagination style should it use, and why?

**Explain it to a child (1)**
16. How would you explain an idempotency key to a 10-year-old?

<details>
<summary>Show answers</summary>

1. Offset skips a number of rows; cursor continues after a stable position.
2. `created_at` and `id`.
3. `Idempotency-Key`.
4. `202 Accepted`.
5. `Sunset`.
6. The cursor points at a row, so inserts before it do not shift the next page.
7. To detect the same key used with a different request body.
8. It bounds memory, transaction time, and abuse.
9. It runs in the web process and can be lost on restart; it has no retries or durability.
10. It gives clients time to migrate and makes removal predictable.
11. Add `status_filter` to `_conditions` and the endpoint signature.
12. Query `Job` by `owner_id`, order by `created_at`, return `list[JobRead]`.
13. `headers={"Content-Disposition": "attachment; filename=tasks.csv"}`.
14. Without a key: duplicate tasks. With a key: the original response is replayed.
15. Cursor pagination; deep offsets get slower and can duplicate or skip rows.
16. It is a receipt number: if you hand in the same receipt, the kitchen does not cook the order twice.

</details>

### Production considerations — Part C

- Index the cursor columns together: `(created_at, id)` or `(owner_id, created_at, id)`.
- Store idempotency records in a shared store with a TTL and a unique key constraint.
- Put bulk limits in settings, not in a comment.
- Use a durable queue for jobs, with retries, dead-letter handling, and idempotent workers.
- Expose job progress and failure reason; a job that disappears is worse than a slow job.
- Track deprecated endpoint usage before removing it.
- Keep OpenAPI diffs in CI.

### Security notes — Part C

- Do not let a client choose another user’s `owner_id` without authorization; Chapter 08 adds identity.
- Cap bulk and import sizes to prevent memory and database abuse.
- Validate cursor contents; a forged cursor should return `400`, not a database error.
- Do not put secrets in job IDs or status URLs.
- A job status endpoint must check ownership; otherwise it leaks other users’ work.
- Deprecation headers are not a security control; old endpoints still need the same authorization.

---
