# 06.2 — Application Structure and Dependency Injection

Build a maintainable FastAPI application with settings, database dependencies, routers, versioning, lifespan, middleware, and handlers.

## Part B — Structure, settings, and dependency injection

A single `main.py` is fine for a demo. A real API needs boundaries:

- **Configuration** is loaded once and validated.
- **Database sessions** are created per request and always closed.
- **Schemas** define the public contract.
- **Routers** group related endpoints.
- **Dependencies** provide shared resources without global state.
- **The app factory** wires everything together.

### B.1 The project layout

```text
task-api/
├── .env
├── .env.example
├── alembic.ini
├── migrations/
├── pyproject.toml
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── router.py
│   │       ├── health.py
│   │       ├── users.py
│   │       └── tasks.py
│   ├── core/
│   │   ├── config.py
│   │   ├── exceptions.py
│   │   └── security.py
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   ├── models/
│   └── schemas/
└── tests/
```

Create the missing folders:

`RUN IN: PowerShell`

```powershell
New-Item -ItemType Directory -Force app\api\v1, app\core, app\db, app\models, app\schemas, tests | Out-Null
New-Item -ItemType File -Force app\__init__.py, app\api\__init__.py, app\api\v1\__init__.py, app\core\__init__.py, app\db\__init__.py, app\schemas\__init__.py, tests\__init__.py | Out-Null
```

`RUN IN: Git Bash / WSL2`

```bash
mkdir -p app/api/v1 app/core app/db app/models app/schemas tests
touch app/__init__.py app/api/__init__.py app/api/v1/__init__.py app/core/__init__.py app/db/__init__.py app/schemas/__init__.py tests/__init__.py
```

### B.2 Settings with Pydantic Settings

`app/core/config.py`:

```python
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Task API"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://app:app@localhost:5433/app"
    test_database_url: str = "postgresql+psycopg://app:app@localhost:5433/ch06_test"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

`.env.example` (safe to commit):

```dotenv
DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/app
TEST_DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/ch06_test
ENVIRONMENT=development
LOG_LEVEL=info
SECRET_KEY=replace-with-a-random-value
```

`.env` (local, never commit):

```dotenv
DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/app
TEST_DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/ch06_test
ENVIRONMENT=development
LOG_LEVEL=info
SECRET_KEY=replace-with-a-random-value
```

Confirm `.gitignore` contains `.env`:

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
.env.*
!.env.example
.pytest_cache/
.ruff_cache/
.mypy_cache/
```

`extra="ignore"` lets the existing `LOG_LEVEL` and `SECRET_KEY` entries coexist without adding fields you do not use yet. `lru_cache` means `Settings()` is built once per process, not on every request.

### B.3 Database engine and session

`app/db/base.py` is the declarative base from Chapter 05:

```python
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

`app/db/session.py`:

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=1800,
    echo=False,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

Why these settings:

| Setting | Meaning | Why it matters |
|---|---|---|
| `pool_size=10` | Keep 10 connections open | Avoid reconnect cost on every request |
| `max_overflow=20` | Allow 20 extra under burst | Absorb spikes without unbounded growth |
| `pool_pre_ping=True` | Test a connection before use | Detect dead connections after a firewall/database restart |
| `pool_recycle=1800` | Recycle connections after 30 minutes | Stay below idle timeouts |
| `echo=False` | Do not print SQL | Turn on temporarily while learning |

The **session lifecycle** is per request:

1. Create a `Session`.
2. Yield it to the route.
3. The route commits or raises.
4. The dependency closes the session in `finally`.

Do not create a session at import time and share it across requests. Sessions are not thread-safe, and a shared session can leak one request's uncommitted changes into another.

### B.4 Models from Chapter 05

Copy `app/models/` from `sqlalchemy-lab`. The three tables are `users`, `tasks`, and `comments`. The `Task` model is the one you will expose:

```python
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.user import User


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        Index("ix_tasks_owner_status", "owner_id", "status"),
        Index("ix_tasks_deleted_at", "deleted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="todo", index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)

    owner: Mapped["User"] = relationship(back_populates="tasks")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title={self.title!r}, status={self.status})>"
```

`app/models/__init__.py` must import every model so SQLAlchemy registers the tables:

```python
from app.models.comment import Comment
from app.models.task import Task
from app.models.user import User

__all__ = ["Comment", "Task", "User"]
```

The model stores `status` as a string. The API layer validates it with a `Literal`, and Chapter 03 already showed how to enforce it with a database `CHECK` constraint if you want defense in depth.

### B.5 Pydantic schemas

Schemas are the public contract. Keep them separate from ORM models: models describe storage, schemas describe HTTP.

`app/schemas/common.py`:

```python
from pydantic import BaseModel


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
```

The `Page[T]` generic keeps list responses consistent: every collection returns `items`, `total`, `limit`, and `offset`.

`app/schemas/user.py`:

```python
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserBase(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=100)
    full_name: str | None = Field(default=None, max_length=100)

    @field_validator("display_name")
    @classmethod
    def display_name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("display_name cannot be blank")
        return value


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRead(UserBase):
    id: UUID
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

`UserRead` deliberately has no `password` or `hashed_password` field. That is the response-model safety net in action.

`app/schemas/task.py`:

```python
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

TaskStatus = Literal["todo", "in_progress", "done", "cancelled"]


class TaskBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title cannot be blank")
        return value


class TaskCreate(TaskBase):
    owner_id: UUID
    status: TaskStatus = "todo"


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("title cannot be blank")
        return value


class TaskRead(BaseModel):
    id: UUID
    owner_id: UUID
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
```

Why three task schemas:

- `TaskCreate` requires the fields needed to create a task.
- `TaskUpdate` makes every field optional, so PATCH can send only what changed.
- `TaskRead` describes the response and never exposes relationships that were not loaded.

`extra="forbid"` on `TaskUpdate` turns a typo such as `"statuss"` into a `422` instead of silently ignoring it. That is a small contract decision that prevents a class of “the update did nothing” bugs.

`app/schemas/comment.py` is included for the comments exercise:

```python
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CommentCreate(BaseModel):
    author_id: UUID
    content: str = Field(min_length=1, max_length=5000)


class CommentRead(BaseModel):
    id: UUID
    task_id: UUID
    author_id: UUID
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

`app/schemas/__init__.py`:

```python
from app.schemas.comment import CommentCreate, CommentRead
from app.schemas.common import Page
from app.schemas.task import TaskCreate, TaskRead, TaskStatus, TaskUpdate
from app.schemas.user import UserCreate, UserRead

__all__ = [
    "CommentCreate",
    "CommentRead",
    "Page",
    "TaskCreate",
    "TaskRead",
    "TaskStatus",
    "TaskUpdate",
    "UserCreate",
    "UserRead",
]
```

### B.6 Dependency injection with `Depends()`

`app/api/deps.py` holds the shared request resources:

```python
from collections.abc import Generator
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError
from app.db.session import SessionLocal
from app.models import Task


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


class Pagination:
    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=100, description="Page size")] = 20,
        offset: Annotated[int, Query(ge=0, description="Rows to skip")] = 0,
    ) -> None:
        self.limit = limit
        self.offset = offset


PaginationDep = Annotated[Pagination, Depends()]


def get_task_or_404(task_id: UUID, db: DbSession) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.deleted_at is not None:
        raise NotFoundError("Task not found")
    return task


TaskDep = Annotated[Task, Depends(get_task_or_404)]
```

What is happening:

- `get_db` is a **generator dependency**. FastAPI runs everything before `yield`, injects the session, then runs the `finally` block after the response.
- `DbSession` is a reusable type alias. Routes write `db: DbSession` instead of repeating `Depends(get_db)`.
- `Pagination` is a **class dependency**. FastAPI reads its `__init__` signature and treats `limit` and `offset` as query parameters with validation.
- `get_task_or_404` is a **route dependency**. It uses the `task_id` path parameter and the database session, then returns a `Task` or raises `NotFoundError`.
- Dependency results are cached per request by default. If two dependencies ask for `get_db`, they receive the same session.

`app/core/exceptions.py`:

```python
class AppError(Exception):
    status_code = 400
    code = "app_error"

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class BadRequestError(AppError):
    status_code = 400
    code = "bad_request"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
```

> **Chapter 07 upgrade:** this minimal `AppError` is enough for Chapter 06. In Chapter 07 you add `title`, `extensions`, and `headers`, plus the status-specific subclasses (`UnauthorizedError`, `ForbiddenError`, `LockedError`, `TooManyRequestsError`, `IdempotencyConflictError`, `PayloadTooLargeError`). That is why the Chapter 07 handler can read `exc.title` and `exc.extensions`.

`app/core/security.py` is a Chapter 06 preview; Chapter 08 owns the real design:

```python
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)
```

### B.7 Routers and versioning

`app/api/v1/health.py`:

```python
from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import DbSession, SettingsDep

router = APIRouter(tags=["health"])


@router.get("/health", summary="Health check", description="Checks the API and database.")
def health(db: DbSession, settings: SettingsDep) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "environment": settings.environment, "version": "1.0.0"}
```

`app/api/v1/router.py`:

```python
from fastapi import APIRouter

from app.api.v1 import health, tasks, users

router = APIRouter()
router.include_router(health.router)
router.include_router(users.router)
router.include_router(tasks.router)
```

Versioning is a **URL prefix** here:

```text
/api/v1/users
/api/v1/tasks
```

Why URL versioning:

- It is obvious in logs and browser history.
- It lets `/api/v2` coexist with `/api/v1` while clients migrate.
- It is easy to route at a proxy.

Header-based versioning is also valid, but it is less visible and harder for beginners to debug. Choose one policy and document it.

### B.8 The application factory: lifespan, middleware, handlers

`app/main.py`:

```python
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app.api.v1.router import router as v1_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.db.session import engine

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield
    engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "A Task API built while learning FastAPI fundamentals. "
        "Interactive docs are at /docs and the OpenAPI schema is at /openapi.json."
    ),
    lifespan=lifespan,
    openapi_tags=[
        {"name": "meta", "description": "Service metadata."},
        {"name": "health", "description": "Health and readiness checks."},
        {"name": "users", "description": "User registration and lookup."},
        {"name": "tasks", "description": "Create, read, update, and soft-delete tasks."},
    ],
)


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "code": exc.code},
    )


@app.middleware("http")
async def add_process_time_header(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
    return response


app.include_router(v1_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["meta"], summary="Service metadata")
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "api": settings.api_v1_prefix,
    }


@app.get("/version", tags=["meta"], summary="Service version")
def version() -> dict[str, str]:
    return {"version": "1.0.0"}
```

Three cross-cutting pieces:

1. **Lifespan** runs once when the app starts and once when it stops. `engine.dispose()` closes pooled connections cleanly during shutdown.
2. **Middleware** wraps every request. The timing header is a small example; Chapter 07 adds request IDs, structured logging, and correlation IDs.
3. **Exception handlers** translate domain exceptions into HTTP responses. Routes can raise `NotFoundError` without importing `JSONResponse` or knowing the HTTP status code.

### B.9 Run the structured app

`RUN IN: Any shell` from `task-api`:

```bash
uv run uvicorn app.main:app --reload
```

`RUN IN: Any shell` in another terminal:

```bash
curl -s http://127.0.0.1:8000/
curl -s http://127.0.0.1:8000/api/v1/health
```

`EXPECTED:`

```json
{"name":"Task API","version":"1.0.0","docs":"/docs","api":"/api/v1"}
{"status":"ok","environment":"development","version":"1.0.0"}
```

Check the timing header:

```bash
curl -s -D - -o /dev/null http://127.0.0.1:8000/api/v1/health | grep -i "x-process-time"
```

`EXPECTED:` a line like:

```text
x-process-time-ms: 8.83
```

The exact milliseconds vary. The header proves the middleware ran.

### Checkpoint B

- [ ] `app/core/config.py`, `app/db/session.py`, and `app/api/deps.py` exist.
- [ ] `app/api/v1/health.py` returns `{"status":"ok",...}`.
- [ ] `/docs` shows the `meta`, `health`, `users`, and `tasks` tags.
- [ ] `/openapi.json` contains `/api/v1/health`.
- [ ] You can explain why the session is closed in `finally`.

### Active recall — Part B

**Basic (5)**
1. What does `BaseSettings` load?
2. What is a dependency in FastAPI?
3. What does `yield` inside `get_db` allow?
4. What is an `APIRouter`?
5. What does lifespan run?

**Conceptual (5)**
6. Why cache `Settings()` with `lru_cache`?
7. Why create one session per request instead of one global session?
8. Why does dependency caching matter when `get_task_or_404` uses `get_db`?
9. Why use a URL prefix for API versioning?
10. Why translate a domain exception instead of raising `HTTPException` everywhere?

**Coding (3)**
11. Write a `Pagination` dependency with `limit` between 1 and 100.
12. Write a dependency that returns the current settings.
13. Write a middleware that adds `X-Process-Time-Ms`.

**Real-world scenario (2)**
14. A route opens a session but never closes it. What happens under load?
15. You need to rename `display_name` to `name` in responses without breaking old clients. How does versioning help?

**Explain it to a child (1)**
16. How would you explain dependency injection to a 10-year-old?

<details>
<summary>Show answers</summary>

1. Typed settings from environment variables and an optional `.env` file.
2. A reusable function/class that provides a resource or computed value to a route.
3. Code before `yield` runs before the route; code after `yield` runs after the response, even on errors.
4. A group of related routes that can be included in the app with a prefix.
5. Startup and shutdown code for the application.
6. It builds the settings once, so every request does not re-read and re-parse the environment.
7. Sessions are not thread-safe and can leak uncommitted state; one per request isolates work.
8. Both dependencies share the same session, so the route and the 404 check see the same transaction.
9. It makes the version visible in logs and lets old and new contracts coexist.
10. Routes stay focused on business rules; the handler owns the HTTP mapping in one place.
11. `class Pagination: def __init__(self, limit: Annotated[int, Query(ge=1, le=100)] = 20, offset: Annotated[int, Query(ge=0)] = 0): ...`.
12. `def settings_dep() -> Settings: return get_settings()` and inject with `Depends(settings_dep)`.
13. `@app.middleware("http")` with `started = time.perf_counter()`, `response = await call_next(request)`, set the header, return the response.
14. Connections are exhausted, the pool waits, requests time out, and the database sees idle sessions.
15. Add `/api/v2` with the new field, keep `/api/v1` working during a deprecation window, then remove v1 on a published schedule.
16. It is like a waiter bringing you a plate, cutlery, and a menu instead of making you walk into the kitchen to fetch each one.

</details>

### Production considerations — Part B

- Size the pool for **all app instances**: `(pool_size + max_overflow) × instances` must fit PostgreSQL's `max_connections`.
- The sync threadpool has a finite size. A slow query can still exhaust workers; add statement timeouts and indexes.
- Run migrations as a separate deploy step, not inside every app startup. Two replicas starting at once should not race.
- Dispose the engine on shutdown so connections close cleanly during rolling deploys.
- Keep `/health` cheap. A separate readiness check can verify the database; Chapter 14 expands this.

### Security notes — Part B

- `.env` is a secret file. Commit `.env.example`, never `.env`.
- Use a least-privilege database role; the app should not be a PostgreSQL superuser.
- Do not expose internal exception messages, SQL, or stack traces to clients.
- Keep interactive docs private if the API is internal; authentication for docs arrives with the auth chapter.
- Hash passwords before storage; the `pwdlib` preview is intentionally minimal and Chapter 08 covers rotation, login, and reset flows.

---
