# 07.1 — App Factory, Settings, and Lifespan

> **You are here:** Stage 3 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → **07 Professional FastAPI** → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md)
>
> **Roadmap reference:** [Part 7 — Professional FastAPI](../../archive/Python-Backend-Engineering-90-Days.md#part-7-professional-fastapi)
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
