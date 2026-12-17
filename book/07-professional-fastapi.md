# 07 — Professional FastAPI

> **You are here:** Stage 3 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals.md) → **07 Professional FastAPI** → [08 Auth, Authorization & Security](08-auth-authorization-security.md)
>
> **Roadmap reference:** [Part 7 — Professional FastAPI](../archive/Python-Backend-Engineering-90-Days.md#part-7-professional-fastapi)
>
> **Tier:** 🟢 Core · **Time:** 4–6 hours · **Prerequisite chapters:** `05`, `06`

## What you will build

You will keep the Task API from Chapter 06 and add the layer that makes it safe to operate, debug, retry, and evolve:

```text
task-api/
├── .env.example
├── alembic.ini
├── migrations/
│   └── versions/
│       └── 8c40747324ff_add_idempotency_records_and_jobs.py
├── app/
│   ├── main.py                  # create_app(), lifespan, CORS, docs switches
│   ├── api/
│   │   ├── deps.py              # request-scoped DB + settings
│   │   ├── errors.py            # RFC 9457 exception handlers
│   │   └── v1/
│   │       ├── router.py
│   │       ├── health.py
│   │       ├── users.py
│   │       ├── tasks.py         # cursor, idempotency, bulk, import, export
│   │       └── jobs.py          # 202 + polling
│   ├── core/
│   │   ├── config.py            # validated Settings
│   │   ├── exceptions.py        # domain errors
│   │   ├── logging.py           # JSON logs + request_id ContextVar
│   │   ├── middleware.py        # request ID + timing + access log
│   │   └── problems.py          # problem+json builder
│   ├── db/
│   │   ├── base.py
│   │   └── session.py           # engine/session factories
│   ├── models/
│   │   ├── idempotency.py
│   │   └── job.py
│   ├── schemas/
│   │   ├── common.py            # Page, CursorPage
│   │   ├── job.py
│   │   └── problem.py
│   └── services/
│       └── jobs.py              # background import worker
└── tests/
    ├── conftest.py
    ├── test_api.py              # Chapter 06 tests
    └── test_professional.py     # 11 new tests
```

The finished API exposes these new or upgraded endpoints:

| Method | Path | Purpose | Success |
|---|---|---|---|
| `GET` | `/` | Metadata, including whether docs are enabled | `200` |
| `GET` | `/version` | Service version | `200` |
| `GET` | `/api/v1/health` | API + database health | `200` |
| `POST` | `/api/v1/users` | Register a user | `201` |
| `GET` | `/api/v1/users` | List users | `200` |
| `POST` | `/api/v1/tasks` | Create a task; accepts `Idempotency-Key` | `201` |
| `GET` | `/api/v1/tasks` | Offset-paginated task list | `200` |
| `GET` | `/api/v1/tasks/cursor` | Cursor-paginated task list | `200` |
| `GET` | `/api/v1/tasks/export.csv` | Stream tasks as CSV | `200` |
| `POST` | `/api/v1/tasks/bulk` | Create up to 100 tasks | `201` |
| `POST` | `/api/v1/tasks/import` | Start an asynchronous import | `202` |
| `GET` | `/api/v1/jobs/{job_id}` | Poll an import job | `200` |
| `GET` | `/api/v1/tasks/legacy` | Deprecated offset list with sunset headers | `200` |
| `GET` | `/api/v1/tasks/{task_id}` | Fetch one task | `200` |
| `PATCH` | `/api/v1/tasks/{task_id}` | Partially update a task | `200` |
| `DELETE` | `/api/v1/tasks/{task_id}` | Soft-delete a task | `204` |

By the end you will:

- Build the app inside a `create_app(settings)` factory so tests and deployments can use different configuration.
- Validate configuration at startup with `pydantic-settings`, `SecretStr`, and cross-field rules.
- Give every request an ID and emit structured JSON logs that include it.
- Return RFC 9457 `application/problem+json` errors for domain, validation, HTTP, and unexpected failures.
- Choose between offset and cursor pagination instead of defaulting to `OFFSET`.
- Make `POST /tasks` safe to retry with an `Idempotency-Key`.
- Implement bounded bulk creates and a `202 Accepted` long-running import with polling.
- Deprecate an endpoint without breaking clients immediately.
- Stream a CSV export without loading every row into memory.
- Test the professional layer with dependency overrides, app-state seams, and contract tests.

## Why it matters

A food truck can serve excellent meals with one cook, one menu, and a handwritten order pad. A restaurant chain cannot. It needs a binder of rules (settings), an opening and closing routine (lifespan), a standard complaint form (problem details), receipt numbers that stop duplicate charges (idempotency), a ticket queue for large orders (long-running jobs), and a way to retire a menu item without throwing away every printed menu at once (deprecation).

Chapter 06 gave you a working restaurant. Chapter 07 gives you the operating system around it.

The difference is not “more code.” It is **repeatability under failure**:

- A missing `DATABASE_URL` should stop startup, not fail the first customer.
- A retried payment-like request should not create a duplicate task.
- A 500 should give the client a request ID, not a stack trace.
- A deep page should not scan half the table.
- A ten-minute import should not hold an HTTP connection open.
- A deprecated endpoint should tell clients when it will disappear.

> **Professional FastAPI is mostly about boundaries.** Configuration is a boundary. Logging is a boundary. Errors are a boundary. Pagination, idempotency, and jobs are contracts at the HTTP boundary.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **App factory** | A function that builds and returns a configured `FastAPI` app | `create_app(settings)` |
| **Validated settings** | Configuration parsed once, checked at startup, and injected | `Settings(database_url=...)` |
| **`SecretStr`** | A string wrapper that hides its value in logs and reprs | `secret_key.get_secret_value()` |
| **Cross-field validator** | A rule that checks two or more settings together | production + default secret |
| **Structured log** | A log line encoded as JSON with named fields | `{"level":"INFO","request_id":"..."}` |
| **Request ID** | A unique value attached to one request and its logs | `X-Request-ID` |
| **Correlation ID** | An ID that follows a request across services | client → API → worker |
| **ContextVar** | A per-task value that async code can read without passing it explicitly | `request_id_ctx.get()` |
| **Middleware** | Code that wraps every request/response | request ID, timing, CORS |
| **RFC 9457** | The standard “Problem Details for HTTP APIs” error shape | `application/problem+json` |
| **Problem Details** | A machine-readable error body with `type`, `title`, `status`, `detail`, `instance` | `{"status":422,...}` |
| **Idempotency key** | A client-supplied key that makes retries return the original result | `Idempotency-Key: create-task-1` |
| **Replay** | Returning the stored response for a repeated idempotent request | `Idempotent-Replayed: true` |
| **Cursor pagination** | Pagination by a stable position, not a numeric offset | `?cursor=eyJ...` |
| **Keyset pagination** | Cursor pagination implemented with indexed sort columns | `(created_at, id) < (?, ?)` |
| **Bulk operation** | One request that creates or updates many records | `POST /tasks/bulk` |
| **Long-running operation** | Work that returns `202` and a status URL instead of waiting | import + poll |
| **Deprecation** | Announcing that an endpoint will be removed | `Deprecation: true` |
| **Sunset header** | The date an endpoint is planned to stop working | `Sunset: Wed, 31 Dec 2026...` |
| **Streaming response** | Sending a body in chunks instead of building it all in memory | CSV export |
| **Dependency override** | Replacing a dependency in tests | `app.dependency_overrides[get_db]` |

## Analogies

| Technical idea | Real-world analogy |
|---|---|
| App factory | A restaurant opening checklist that produces a ready-to-run branch |
| Settings validation | Checking the gas, water, and permits before opening the doors |
| `SecretStr` | A locked key cabinet: you can use the key, but you cannot read it from the label |
| Request ID | A receipt number printed on every order and every complaint |
| Structured logging | A standardized incident report instead of a handwritten note |
| RFC 9457 | One complaint form used by every branch |
| Idempotency key | A receipt number that stops the kitchen cooking the same order twice |
| Cursor pagination | “Continue after this table number” instead of “skip 10,000 customers” |
| Long-running job | A coat-check ticket: drop the coat, get a ticket, come back later |
| Bulk operation | One delivery form for a pallet instead of one form per box |
| Deprecation policy | “This menu item leaves on December 31” printed on the menu |
| Streaming export | Sending a receipt roll row by row instead of printing the entire roll first |

## Before you start

You need:

- The `task-api` project from Chapter 06.
- PostgreSQL 19 running on `localhost:5433`.
- Python 3.12+, uv, Git Bash or a POSIX shell.
- The Chapter 06 tests passing.

Start PostgreSQL if it is not already running:

```bash
docker compose up -d db
docker compose ps
```

Expected:

```text
NAME                IMAGE                COMMAND                  SERVICE   CREATED       STATUS                 PORTS
backend-journey-db  postgres:19          "docker-entrypoint.s…"   db        2 hours ago   Up 2 hours (healthy)   0.0.0.0:5433->5432/tcp
```

Move into the project and confirm the baseline:

```bash
cd projects/backend-journey/task-api
uv sync
uv run pytest -q
```

Expected starting point:

```text
..........                                                               [100%]
10 passed, 1 warning in 3.31s
```

The warning is Starlette telling you that its test client is moving from `httpx` to `httpx2`. It does not affect the API.

Create your local environment file from the safe template:

```bash
cp .env.example .env
```

The important values are:

```dotenv
DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/app
TEST_DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/ch06_test
SECRET_KEY=replace-with-a-32-character-random-value
LOG_LEVEL=INFO
```

`SECRET_KEY` in the example is a placeholder. The development default in code is intentionally rejected in production.

> **Keep the `app` database.** That is the database Docker Compose created in Chapter 00 and the one where Chapter 05 ran its migrations. If your `.env.example` still says `ch06_dev`, change `DATABASE_URL` to end in `/app`; otherwise `alembic upgrade head` fails with `database "ch06_dev" does not exist`. Never point this at `ch06_test`.

### Shell audit

| Action | Git Bash / WSL | PowerShell |
|---|---|---|
| Copy env file | `cp .env.example .env` | `Copy-Item .env.example .env` |
| Set a temporary env var | `DATABASE_URL=... uv run alembic upgrade head` | `$env:DATABASE_URL="..."; uv run alembic upgrade head` |
| Show a file | `cat .env.example` | `Get-Content .env.example` |
| Run tests | `uv run pytest -q` | `uv run pytest -q` |

`RUN IN: Git Bash` is the verified path in this chapter. PowerShell equivalents are provided, but external `.exe` execution was blocked in the authoring environment, so the PowerShell column is **NOT YET RUN** here.

**Command convention:** every command block in this chapter is `RUN IN: Git Bash` unless it is labeled otherwise or shown in the shell-audit table. The project stays inside the same `app` database you used in Chapters 05 and 06, so your tables and data are still there; the `.env.example` template may name a different database, which is why the next step sets it explicitly.

> **Version baseline:** the same as Chapter 06 — Python 3.12+, FastAPI 0.165.0, Starlette 1.10.0, Pydantic 2.14.4, SQLAlchemy 2.1.9, Alembic 1.20.1, PostgreSQL 19. The new Chapter 07 packages are already in `pyproject.toml`; run `uv sync` if you started from Chapter 06 before the project was updated.

## Part A — App factory and validated settings

### A.1 Why a module-level app is not enough

Chapter 06 used this shape:

```python
settings = get_settings()
app = FastAPI(...)
```

That is fine for a first app, but it couples three things at import time:

1. The settings are read when Python imports the module.
2. The app is created once and cannot be rebuilt with test configuration.
3. The database engine is created from one global settings object.

A professional service separates **building** from **running**:

```python
def create_app(settings: Settings | None = None) -> FastAPI:
    ...
    return app

app = create_app()
```

Uvicorn still imports `app`. Tests can call `create_app(test_settings)`. A future CLI can call `create_app` too.

### A.2 A settings schema that fails fast

Replace `app/core/config.py` with:

```python
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "staging", "production"]

DEFAULT_DEV_SECRET = "dev-only-change-me-0123456789abcdef"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Task API"
    environment: Environment = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://app:app@localhost:5433/app"
    test_database_url: str = "postgresql+psycopg://app:app@localhost:5433/ch06_test"
    secret_key: SecretStr = Field(default=SecretStr(DEFAULT_DEV_SECRET), min_length=32)
    log_level: str = "INFO"
    cors_origins: list[str] = []
    docs_enabled: bool = True
    idempotency_ttl_seconds: int = 86_400
    job_step_delay_seconds: float = 0.05
    max_bulk_tasks: int = 100

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        value = value.upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if value not in allowed:
            raise ValueError(f"log_level must be one of: {', '.join(sorted(allowed))}")
        return value

    @model_validator(mode="after")
    def guard_production(self) -> "Settings":
        if self.environment == "production":
            if self.secret_key.get_secret_value() == DEFAULT_DEV_SECRET:
                raise ValueError("SECRET_KEY must be set to a non-default value in production")
            if self.debug:
                raise ValueError("DEBUG must be false in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

Three details matter:

- `environment` is a `Literal`, so `ENVIRONMENT=prod` fails instead of silently becoming an unknown string.
- `secret_key` is a `SecretStr`; printing `settings` shows `**********`, not the secret.
- `guard_production` is a cross-field rule. It cannot be expressed as a per-field type, because it depends on two values.

### A.3 Prove that invalid settings fail at startup

Run:

```bash
uv run python - <<'PY'
from pydantic import ValidationError
from app.core.config import Settings

for kwargs in ({"environment": "production"}, {"log_level": "verbose"}):
    try:
        Settings(**kwargs)
    except ValidationError as exc:
        print(type(exc).__name__, exc.error_count())
        for error in exc.errors():
            print(" ", ".".join(str(part) for part in error["loc"]), "-", error["msg"])

print("valid production:", Settings(environment="production", secret_key="a" * 32).environment)
PY
```

Real output:

```text
ValidationError 1
   - Value error, SECRET_KEY must be set to a non-default value in production
ValidationError 1
  log_level - Value error, log_level must be one of: CRITICAL, DEBUG, ERROR, INFO, WARNING
valid production: production
```

The empty location on the first error is expected: it is a model-level error, not a field-level error.

### A.4 The app factory and lifespan

Replace `app/main.py` with:

```python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import install_error_handlers
from app.api.v1.router import router as v1_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.db.session import build_engine, build_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = build_engine(settings)
        app.state.settings = settings
        app.state.engine = engine
        app.state.session_factory = build_session_factory(engine)
        yield
        engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version="1.1.0",
        description=(
            "A professional Task API: validated settings, structured logs, "
            "RFC 9457 problem details, cursor pagination, idempotency keys, "
            "and long-running jobs."
        ),
        lifespan=lifespan,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
        openapi_tags=[
            {"name": "meta", "description": "Service metadata."},
            {"name": "health", "description": "Health and readiness checks."},
            {"name": "users", "description": "User registration and lookup."},
            {"name": "tasks", "description": "Task CRUD, cursor pagination, export, and import."},
            {"name": "jobs", "description": "Long-running job status."},
        ],
    )

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)
    app.include_router(v1_router, prefix=settings.api_v1_prefix)

    @app.get("/", tags=["meta"], summary="Service metadata")
    def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "version": "1.1.0",
            "docs": "/docs" if settings.docs_enabled else "disabled",
            "api": settings.api_v1_prefix,
        }

    @app.get("/version", tags=["meta"], summary="Service version")
    def version() -> dict[str, str]:
        return {"version": "1.1.0"}

    return app


app = create_app()
```

The lifespan creates the engine when the app starts and disposes it when the app stops. The app state is the seam that dependencies and background jobs use.

### A.5 One engine and one session factory per app

Replace `app/db/session.py` with:

```python
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings


def build_engine(settings: Settings) -> Engine:
    return create_engine(
        settings.database_url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=1800,
        echo=False,
    )


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
```

Update the database dependency in `app/api/deps.py`:

```python
from fastapi import Depends, Query, Request
from sqlalchemy.orm import Session, sessionmaker


def get_db(request: Request) -> Generator[Session, None, None]:
    factory: sessionmaker[Session] = request.app.state.session_factory
    db = factory()
    try:
        yield db
    finally:
        db.close()


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


DbSession = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
```

`get_db` now reads the factory from the app that is handling the request. Tests can override `get_db` exactly as before.

### A.6 Docs and CORS are switches, not afterthoughts

`docs_enabled` controls `/docs`, `/redoc`, and `/openapi.json`. In a public API, docs are often useful. In a private internal API, they can expose your entire surface. The switch is configuration, not a code change.

CORS is also configuration:

```python
if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
```

Start with an empty list. Add only the exact frontend origins you trust. `allow_origins=["*"]` plus `allow_credentials=True` is not a safe default.

Prove the docs switch:

```bash
uv run python - <<'PY'
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.main import create_app

app = create_app(Settings(docs_enabled=False))
with TestClient(app) as client:
    print("docs", client.get("/docs").status_code)
    print("openapi", client.get("/openapi.json").status_code)
    print("root", client.get("/").json())
PY
```

Real output (log lines omitted):

```text
docs 404
openapi 404
root {'name': 'Task API', 'version': '1.1.0', 'docs': 'disabled', 'api': '/api/v1'}
```

### Checkpoint A

- [ ] `Settings(environment="production")` raises a validation error.
- [ ] `Settings(environment="production", secret_key="a" * 32)` succeeds.
- [ ] `create_app(Settings(docs_enabled=False))` returns `404` for `/docs`.
- [ ] `/` reports `docs: "disabled"` when docs are off.
- [ ] `get_db` uses `request.app.state.session_factory`, not a module global.
- [ ] The existing 10 tests still pass.

### Active recall — Part A

**Basic (5)**
1. What is an app factory?
2. Why is `environment` a `Literal` instead of a plain `str`?
3. What does `SecretStr` hide?
4. What does the lifespan do when the app stops?
5. What does `docs_enabled=False` disable?

**Conceptual (5)**
6. Why is failing at startup better than failing on the first request?
7. Why can’t the production secret rule be a per-field validator?
8. Why does the engine belong in `app.state` instead of a module global?
9. Why is `allow_origins=["*"]` with credentials unsafe?
10. What is the difference between `get_settings()` and `get_app_settings(request)`?

**Coding (3)**
11. Add a `max_page_size: int = 100` setting with a minimum of 1.
12. Add a production rule that rejects `docs_enabled=True`.
13. Build an app with `Settings(docs_enabled=False)` and assert `/openapi.json` is `404`.

**Real-world scenario (2)**
14. A deployment starts with `ENVIRONMENT=production` but forgets `SECRET_KEY`. What happens, and why is that better than signing tokens with a known default?
15. A frontend on `https://app.example.com` calls the API from `https://evil.example.com`. What CORS configuration prevents the second origin from reading responses?

**Explain it to a child (1)**
16. How would you explain a settings binder to a 10-year-old?

<details>
<summary>Show answers</summary>

1. A function that builds and returns a configured `FastAPI` app.
2. It rejects unknown values such as `prod` instead of silently accepting them.
3. The secret value in logs, reprs, and error messages.
4. It disposes the database engine and closes pooled connections.
5. `/docs`, `/redoc`, and `/openapi.json`.
6. A broken deployment stops before serving traffic; a runtime failure may affect only some requests and is harder to notice.
7. It depends on two fields (`environment` and `secret_key`), so it needs a model-level validator.
8. The engine must match the app’s settings and be disposed with the app; a global hides that lifecycle.
9. Browsers can send credentials to any origin, so the API would trust hostile sites.
10. `get_settings()` reads the process environment once; `get_app_settings` reads the settings attached to the current app.
11. `max_page_size: int = Field(default=100, ge=1)`.
12. Add to `guard_production`: `if self.docs_enabled: raise ValueError("docs must be disabled in production")`.
13. `app = create_app(Settings(docs_enabled=False))`; use `TestClient(app)` and assert `client.get("/openapi.json").status_code == 404`.
14. Startup fails with a validation error; a known default secret would let attackers forge tokens in production.
15. Set `CORS_ORIGINS=["https://app.example.com"]`; the evil origin receives no `Access-Control-Allow-Origin` for itself.
16. It is the restaurant’s rule binder: opening hours, suppliers, and safety rules are checked before the doors open.

</details>

### Production considerations — Part A

- Keep `.env` out of Git; commit only `.env.example`.
- Inject real secrets from the platform’s secret store, not from a file baked into an image.
- Validate every value that changes between environments: URLs, timeouts, pool sizes, feature flags.
- Do not log `Settings` objects unless you have confirmed secrets are wrapped.
- Use `docs_enabled=False` for private APIs and keep an internal schema artifact if frontend teams need it.
- Treat CORS as a security boundary, not a convenience.

### Security notes — Part A

- `SecretStr` prevents accidental display, but it does not encrypt the value in memory or on disk.
- A production guard is a safety net, not a substitute for a secret manager.
- Never commit `.env`; a leaked database URL is a leaked database.
- CORS does not protect against server-to-server requests; authentication and authorization still matter.
- Do not expose internal error details just because the environment is “development” on a public host.

---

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

Deck export: [`book/revision/07-professional-fastapi.tsv`](revision/07-professional-fastapi.tsv), cards `07-001` to `07-014`.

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

Next chapter: [08 Auth, Authorization & Security](08-auth-authorization-security.md). You will add password hashing, JWT access and refresh rotation, email verification, password reset, RBAC and object-level authorization, OWASP controls, threat modeling, audit logging, and privacy basics to the same Task API.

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
