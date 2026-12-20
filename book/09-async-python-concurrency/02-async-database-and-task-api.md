# 09.2 — Async Database and Task API

Upgrade the Task API to async SQLAlchemy, manage async resources through lifespan, and test the async database stack.

## Part B — Upgrade the Task API to async SQLAlchemy

### B.1 The async engine and session

The synchronous version from Chapter 07 used `create_engine`, `Session`, and `sessionmaker`. The async version uses `create_async_engine`, `AsyncSession`, and `async_sessionmaker`:

```python
# app/db/session.py
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings


def build_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(
        settings.async_database_url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=1800,
        echo=False,
    )


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

The URL changes from `postgresql+psycopg://` to `postgresql+asyncpg://`. Keep one synchronous URL for Alembic and the test schema bootstrap:

```python
# app/core/config.py (database additions)
database_url: str = "postgresql+psycopg://app:app@localhost:5433/app"
test_database_url: str = "postgresql+psycopg://app:app@localhost:5433/ch06_test"

@property
def async_database_url(self) -> str:
    return _async_database_url(self.database_url)

@property
def test_async_database_url(self) -> str:
    return _async_database_url(self.test_database_url)
```

`_async_database_url()` replaces the driver prefix. This keeps one source of truth and avoids two environment variables that can drift.

### B.2 Lifespan creates the engine and HTTP client

The app factory's lifespan owns long-lived resources:

```python
# app/main.py (lifespan)
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = build_engine(settings)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = build_session_factory(engine)
    app.state.http_client = httpx.AsyncClient(
        timeout=settings.integration_timeout_seconds
    )
    yield
    await app.state.http_client.aclose()
    await engine.dispose()
```

Two details matter:

- `create_async_engine()` does not connect until first use. Startup stays fast.
- Disposal is awaited. Closing an async pool is an async operation.

Never create an engine per request. That defeats pooling and leaks connections.

### B.3 The async dependency

The dependency now yields an `AsyncSession`:

```python
# app/api/deps.py
async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with factory() as db:
        yield db


DbSession = Annotated[AsyncSession, Depends(get_db)]
```

The current-user dependency becomes async because it performs a query:

```python
async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DbSession,
    settings: SettingsDep,
) -> User:
    # ... decode the token ...
    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User is not active")
    return user
```

`get_task_or_404()` is async for the same reason. FastAPI resolves async dependencies before calling an async route.

### B.4 Converting a route

The conversion is mechanical, but the precedence of `await` matters:

```python
# Before: synchronous
def list_users(pagination: PaginationDep, db: DbSession, admin: AdminUser) -> Page[UserRead]:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    users = db.scalars(
        select(User).order_by(User.created_at.desc()).limit(pagination.limit)
    ).all()
    return Page[UserRead](items=[UserRead.model_validate(user) for user in users], total=total)


# After: asynchronous
async def list_users(
    pagination: PaginationDep, db: DbSession, admin: AdminUser
) -> Page[UserRead]:
    total = await db.scalar(select(func.count()).select_from(User)) or 0
    users = (
        await db.scalars(
            select(User).order_by(User.created_at.desc()).limit(pagination.limit)
        )
    ).all()
    return Page[UserRead](items=[UserRead.model_validate(user) for user in users], total=total)
```

The parentheses around `await db.scalars(...)` are required. `await db.scalars(...).all()` tries to call `.all()` on a coroutine and fails. This is the most common conversion bug.

The full mapping:

| Synchronous | Asynchronous |
|---|---|
| `db.get(...)` | `await db.get(...)` |
| `db.scalar(...)` | `await db.scalar(...)` |
| `db.scalars(...).all()` | `(await db.scalars(...)).all()` |
| `db.execute(...)` | `await db.execute(...)` |
| `db.flush()` | `await db.flush()` |
| `db.commit()` | `await db.commit()` |
| `db.rollback()` | `await db.rollback()` |
| `db.refresh(obj)` | `await db.refresh(obj)` |
| `db.delete(obj)` | `await db.delete(obj)` |

Do not add `await` to `db.add()`. It is synchronous and only stages the object.

### B.5 Streaming without holding a dependency open

The Chapter 07 CSV export used a request-scoped session. For an async stream, open an explicit session inside the generator:

```python
# app/api/v1/tasks.py (export)
async def rows():
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "owner_id", "title", "status", "created_at"])
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)

    async with session_factory() as db:
        result = await db.stream_scalars(
            select(Task)
            .where(*conditions)
            .order_by(Task.created_at.asc())
            .execution_options(yield_per=100)
        )
        async for task in result:
            writer.writerow([task.id, task.owner_id, task.title, task.status, task.created_at])
            yield buffer.getvalue()
            buffer.seek(0)
            buffer.truncate(0)
```

Why not reuse the route's `DbSession`? FastAPI closes `yield` dependencies before a streaming response finishes sending in current versions. The stream would outlive its session. Opening a session inside the generator ties the connection lifetime to the stream, and `async with` closes it even if the client disconnects.

### B.6 Background jobs without `time.sleep`

The Chapter 07 import worker slept with `time.sleep()`. In an async process that blocks the loop for every step:

```python
# app/services/jobs.py
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Job, Task


async def run_import_job(
    job_id: UUID,
    owner_id: UUID,
    titles: list[str],
    session_factory: async_sessionmaker[AsyncSession],
    delay_seconds: float,
) -> None:
    async with session_factory() as db:
        job = await db.get(Job, job_id)
        if job is None:
            return
        try:
            job.status = "running"
            await db.commit()
            for title in titles:
                db.add(Task(owner_id=owner_id, title=title))
                job.processed += 1
                await db.commit()
                await asyncio.sleep(delay_seconds)
            job.status = "succeeded"
            job.result = {"created": len(titles)}
            await db.commit()
        except Exception as exc:
            await db.rollback()
            failed = await db.get(Job, job_id)
            if failed is not None:
                failed.status = "failed"
                failed.error = str(exc)
                await db.commit()
```

`BackgroundTasks` accepts an async callable. Starlette schedules it on the loop after the response is sent, so the client gets its `202` immediately.

This is still in-process work. If the worker crashes, the job is lost. Chapter 10 replaces it with a durable queue.

### B.7 The asyncpg timezone surprise

Asyncpg is stricter than psycopg about Python/database types. After the conversion, deleting a task failed with:

```text
invalid input for query argument $1: datetime.datetime(..., tzinfo=UTC)
(can't subtract offset-naive and offset-aware datetimes)
```

The application wrote an aware UTC datetime into a `TIMESTAMP WITHOUT TIME ZONE` column. Psycopg coerced it; asyncpg refused.

The safe fix is to make the core timestamps timezone-aware at the schema level, not to strip tzinfo in one route:

```python
# migrations/versions/5a1c9e7d2b30_make_core_timestamps_timezone_aware.py
COLUMNS = (
    ("tasks", "created_at"),
    ("tasks", "updated_at"),
    ("tasks", "deleted_at"),
    ("users", "created_at"),
    ("comments", "created_at"),
)


def upgrade() -> None:
    for table, column in COLUMNS:
        op.alter_column(
            table,
            column,
            type_=sa.DateTime(timezone=True),
            existing_type=sa.DateTime(timezone=False),
            postgresql_using=f"{column} AT TIME ZONE 'UTC'",
        )
```

The models change to `DateTime(timezone=True)` for those columns. Run the migration:

```bash
uv run alembic upgrade head
uv run alembic current
```

Expected:

```text
5a1c9e7d2b30 (head)
```

This is a real lesson: an async driver is not just a different spelling of the same driver. It can expose assumptions that a permissive driver hid.

### B.8 Test the async stack

The tests keep using `TestClient`, but the dependency override must yield an `AsyncSession`:

```python
# tests/conftest.py (async additions)
test_engine = create_engine(settings.test_database_url)
test_async_engine = create_async_engine(settings.test_async_database_url, poolclass=NullPool)
TestingSessionLocal = async_sessionmaker(
    bind=test_async_engine,
    autoflush=False,
    expire_on_commit=False,
)


def _install_db_override() -> None:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
```

Two test-design choices:

- Schema create/drop stays synchronous. It is setup work, not application work, and a sync engine keeps the fixture simple.
- The async test engine uses `NullPool`. A pooled asyncpg connection is bound to the event loop that created it; `TestClient` starts a fresh loop per test. `NullPool` avoids cross-loop reuse failures.

The client fixture seeds an admin with a short synchronous session, then overrides the app's session factory:

```python
with sync_session_factory() as seed:
    seed.add(admin)
    seed.commit()

_install_db_override()
with TestClient(app) as test_client:
    app.state.session_factory = TestingSessionLocal
    # login and attach the bearer token
```

### Checkpoint B

- The app imports `AsyncSession`, not `Session`.
- Every database call in a route is awaited.
- `scalars(...).all()` is wrapped in parentheses around the await.
- The CSV export opens its own session.
- `alembic current` reports `5a1c9e7d2b30 (head)`.
- The existing 39 tests still pass.

### Active recall — Part B

1. Why does `await db.scalars(...).all()` fail?
2. Why does the export stream create its own session?
3. What breaks when an aware datetime hits a naive PostgreSQL column?
4. Why does the test async engine use `NullPool`?
5. Which calls stay synchronous even on `AsyncSession`?

### Production considerations — Part B

- Set `pool_size` from concurrency and worker count, not from a copied snippet.
- Use `pool_pre_ping`; a stale connection after a database failover is common.
- Keep transactions short. An `await` between writes can hold row locks while other requests run.
- Add a statement timeout in PostgreSQL so a runaway query cannot pin a connection forever.
- Run Alembic with the sync driver in a separate release job. Do not run migrations from every app worker.

### Security notes — Part B

- Cancellation does not automatically roll back a committed transaction. Commit once, at a known boundary.
- Do not log SQL parameters that contain tokens or password hashes.
- The async driver still needs parameterized queries; async is not an injection defence.
- Pool exhaustion is a denial-of-service vector. Bound concurrency and add request timeouts.
