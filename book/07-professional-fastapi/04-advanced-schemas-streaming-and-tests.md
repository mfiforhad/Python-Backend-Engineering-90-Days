# 07.4 — Advanced Schemas, Streaming, and Tests

Use advanced Pydantic validation, stream large responses, and test contracts through dependency overrides.

## Part D — Advanced schemas, streaming, and tests

### D.1 Computed fields and cross-field validation

A response can expose a derived value without storing it:

```python
from pydantic import computed_field


class TaskRead(BaseModel):
    ...
    status: TaskStatus

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_open(self) -> bool:
        return self.status != "done"
```

A PATCH body can require at least one field:

```python
@model_validator(mode="after")
def at_least_one_field(self) -> "TaskUpdate":
    if not self.model_fields_set:
        raise ValueError("provide at least one field to update")
    return self
```

Both rules are about the contract, not the database. Keep business invariants that need multiple rows or external systems in a service layer, not in a schema.

### D.2 Stream a CSV without loading the table

```python
MAX_EXPORT_ROWS = 10_000


@router.get("/export.csv", summary="Stream tasks as CSV")
def export_tasks(
    request: Request,
    db: DbSession,
    owner_id: Annotated[UUID | None, Query()] = None,
    status_filter: Annotated[TaskStatus | None, Query(alias="status")] = None,
) -> StreamingResponse:
    conditions = _conditions(owner_id, status_filter, None)
    total = db.scalar(select(func.count()).select_from(Task).where(*conditions)) or 0
    if total > MAX_EXPORT_ROWS:
        raise PayloadTooLargeError(
            f"Export is limited to {MAX_EXPORT_ROWS} rows; narrow the filter"
        )
    session_factory = request.app.state.session_factory

    def rows():
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["id", "owner_id", "title", "status", "created_at"])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)

        with session_factory() as db:
            result = db.scalars(
                select(Task).where(*conditions).order_by(Task.created_at.asc())
            ).yield_per(100)
            for task in result:
                writer.writerow([task.id, task.owner_id, task.title, task.status, task.created_at])
                yield buffer.getvalue()
                buffer.seek(0)
                buffer.truncate(0)

    return StreamingResponse(
        rows(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=tasks.csv"},
    )
```

`yield_per(100)` fetches rows in batches. The client starts receiving data before the query finishes.

### D.3 Test seams: override the dependency, not the code

The test database fixture is unchanged in spirit:

```python
def override_get_db() -> Generator[Session, None, None]:
    yield db_session


app.dependency_overrides[get_db] = override_get_db
with TestClient(app) as test_client:
    app.state.session_factory = TestingSessionLocal
    yield test_client
app.dependency_overrides.clear()
```

`app.state.session_factory` matters for background jobs: they open a new session outside the request dependency. Pointing it at the test factory keeps jobs in the test database.

### D.4 The new contract tests

Representative tests from `tests/test_professional.py`:

```python
def test_problem_details_include_request_id(client: TestClient) -> None:
    response = client.get(
        "/api/v1/tasks/00000000-0000-0000-0000-000000000000",
        headers={"X-Request-ID": "req-demo-123"},
    )

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers["X-Request-ID"] == "req-demo-123"
    body = response.json()
    assert body["code"] == "not_found"
    assert body["request_id"] == "req-demo-123"


def test_idempotency_key_replays_same_task(client: TestClient, user: dict) -> None:
    headers = {"Idempotency-Key": "create-task-0001"}
    payload = {"owner_id": user["id"], "title": "Only once"}

    first = client.post("/api/v1/tasks", json=payload, headers=headers)
    second = client.post("/api/v1/tasks", json=payload, headers=headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert second.headers["Idempotent-Replayed"] == "true"
```

The full file also covers cursor pagination, conflicting idempotency keys, job polling, bulk creates, CSV export, legacy headers, and settings validation.

### D.5 Run the suite

```bash
uv run pytest -q
uv run ruff check app tests
uv run mypy app
```

Real output:

```text
.....................                                                    [100%]
21 passed, 1 warning in 4.32s
All checks passed!
Success: no issues found in 36 source files
```

Apply the migration:

```bash
DATABASE_URL="postgresql+psycopg://app:app@localhost:5433/app" \
  uv run alembic upgrade head
```

```text
INFO  [alembic.runtime.migration] Running upgrade 2f4c78e13aeb -> 8c40747324ff, add idempotency records and jobs
```

### Checkpoint D

- [ ] `TaskRead` includes `is_open`.
- [ ] An empty PATCH body returns `422`.
- [ ] `/tasks/export.csv` returns `text/csv` and an attachment header.
- [ ] The new tests pass against the test database.
- [ ] `ruff` and `mypy` are clean.
- [ ] `alembic current` shows the new revision as head.

### Active recall — Part D

**Basic (5)**
1. What is a computed field?
2. What does `yield_per(100)` do?
3. Why does the test fixture set `app.state.session_factory`?
4. What content type does the CSV export use?
5. What does `model_fields_set` tell you?

**Conceptual (5)**
6. Why is a streaming response useful for large exports?
7. Why should tests override `get_db` instead of monkeypatching SQLAlchemy?
8. Why does an empty PATCH body deserve a `422`?
9. Why is a computed field better than storing `is_open` in the database?
10. Why does the background worker need its own session?

**Coding (3)**
11. Add a `total` column to the CSV export.
12. Add a test that an invalid cursor returns `400`.
13. Add a `JobRead` field that computes `progress_percent`.

**Real-world scenario (2)**
14. A finance team exports 500,000 tasks. Why is `StreamingResponse` safer than building a list?
15. A test accidentally hits the development database for a background job. What seam was missed?

**Explain it to a child (1)**
16. How would you explain a streaming response to a 10-year-old?

<details>
<summary>Show answers</summary>

1. A value derived from other fields and included in serialization.
2. It fetches rows in batches instead of materializing the entire result.
3. Background jobs open sessions outside the request dependency; the state factory points them at the test database.
4. `text/csv`.
5. Which fields the client explicitly provided.
6. It keeps memory bounded and lets the client start receiving data sooner.
7. It replaces the boundary cleanly without changing production code or patching internals.
8. It is almost always a client bug; silently doing nothing hides it.
9. It cannot drift from `status`; there is one source of truth.
10. The request session may be closed after the response; the worker needs its own lifecycle.
11. Add `"total"` to the header and `task.total` to each row (if the model has it).
12. `response = client.get("/api/v1/tasks/cursor?cursor=not-a-cursor")`; assert `400` and `code == "bad_request"`.
13. `@computed_field @property def progress_percent(self) -> float: return 0 if self.total == 0 else round(self.processed / self.total * 100, 1)`.
14. It avoids loading hundreds of thousands of rows and a huge string into memory.
15. `app.state.session_factory` was not pointed at `TestingSessionLocal`.
16. It is a receipt roll that prints row by row instead of printing the whole roll before handing it to you.

</details>

### Production considerations — Part D

- Keep response schemas separate from ORM models.
- Test the contract, not the implementation detail.
- Use `yield_per` or server-side cursors for large exports.
- Put a timeout and a maximum row count on exports.
- Run `ruff` and `mypy` in CI, not only locally.
- Apply migrations before starting new app instances.

### Security notes — Part D

- Validate filenames and paths before any file response; never join user input directly.
- Set `Content-Disposition: attachment` for downloads.
- Do not expose another user’s rows in an export; authorization belongs in the query.
- Limit export size and rate.
- Do not log exported row contents.

---
