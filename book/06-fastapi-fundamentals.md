# 06 — FastAPI Fundamentals

> **You are here:** Stage 2 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic.md) → **06 FastAPI Fundamentals** → 07 Professional FastAPI
>
> **Roadmap reference:** [Part 6 — FastAPI Fundamentals](../archive/Python-Backend-Engineering-90-Days.md#part-6-fastapi-fundamentals)
>
> **Tier:** 🟢 Core · **Time:** 5–7 hours · **Prerequisite chapters:** `00`, `03`, `05`

## What you will build

You will turn the Task API from Chapter 02 into a real HTTP service backed by the SQLAlchemy models and Alembic migrations from Chapter 05:

```text
task-api/
├── .env                      # local database URLs (never commit)
├── .env.example              # safe template
├── alembic.ini
├── migrations/               # schema history from Chapter 05
├── pyproject.toml
├── app/
│   ├── main.py               # FastAPI app, lifespan, middleware, handlers
│   ├── api/
│   │   ├── deps.py           # get_db, Pagination, TaskDep
│   │   └── v1/
│   │       ├── router.py     # /api/v1
│   │       ├── health.py
│   │       ├── users.py
│   │       └── tasks.py
│   ├── core/
│   │   ├── config.py         # Pydantic Settings
│   │   ├── exceptions.py     # domain errors
│   │   └── security.py       # password hashing (preview of Chapter 08)
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   ├── models/               # User, Task, Comment (from Chapter 05)
│   └── schemas/              # Pydantic request/response models
└── tests/
    ├── conftest.py           # test database + dependency override
    └── test_api.py           # 10 API tests
```

The finished API exposes:

| Method | Path | Purpose | Success |
|---|---|---|---|
| `GET` | `/` | Service metadata | `200` |
| `GET` | `/version` | Service version | `200` |
| `GET` | `/api/v1/health` | API + database health | `200` |
| `POST` | `/api/v1/users` | Register a user | `201` |
| `GET` | `/api/v1/users` | List users with pagination | `200` |
| `POST` | `/api/v1/tasks` | Create a task | `201` |
| `GET` | `/api/v1/tasks` | List/filter/sort tasks | `200` |
| `GET` | `/api/v1/tasks/{task_id}` | Fetch one task | `200` |
| `PATCH` | `/api/v1/tasks/{task_id}` | Partially update a task | `200` |
| `DELETE` | `/api/v1/tasks/{task_id}` | Soft-delete a task | `204` |

By the end you will:

- Explain the ASGI → Uvicorn → Starlette → FastAPI request path.
- Use path parameters, query parameters, request bodies, and Pydantic validation.
- Return response models that hide secrets and shape JSON.
- Inject a database session with `Depends()` and close it reliably.
- Split routes with `APIRouter` and version the API with `/api/v1`.
- Add lifespan startup/shutdown, middleware, custom exceptions, and OpenAPI metadata.
- Implement pagination, filtering, sorting, soft delete, and clean error responses.
- Test the API with `pytest`, `TestClient`, a test database, and dependency overrides.

## Why it matters

FastAPI is the **front-of-house** of your backend. A customer (HTTP client) walks in with an order (request). The waiter (Uvicorn/Starlette) takes the order to the kitchen (your Python function). The kitchen checks the order against the menu (Pydantic), fetches ingredients from the pantry (SQLAlchemy/PostgreSQL), and sends back a plate (JSON response). If the order is malformed, the customer gets a clear rejection instead of a random crash.

You could write this with raw `http.server`, but you would rebuild routing, parsing, validation, documentation, and error handling for every project. FastAPI gives you those pieces, plus generated OpenAPI docs, without hiding the HTTP model you learned in Chapter 01.

> **An API is a contract, not just code.** The route, method, status code, request schema, and response schema are promises. FastAPI makes those promises executable: Pydantic validates them, OpenAPI documents them, and tests prove them.

The sync-first choice is deliberate. In this chapter every route is a normal `def` function and every database call is a normal SQLAlchemy `Session`. FastAPI runs sync routes in a threadpool, so one slow query does not freeze the event loop. Chapter 09 upgrades the same API to `async def` and `AsyncSession` after you understand the sync version.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **ASGI** | Asynchronous Server Gateway Interface: the contract between an async Python web app and a server | Uvicorn speaks ASGI |
| **WSGI** | The older synchronous gateway interface | Flask/Django historically |
| **Uvicorn** | The ASGI server that accepts TCP connections and runs your app | `uvicorn app.main:app` |
| **Starlette** | The async web toolkit FastAPI is built on | routing, middleware, requests |
| **FastAPI** | The framework that adds validation, dependency injection, and OpenAPI on top of Starlette | `FastAPI()` |
| **Path parameter** | A variable inside the URL path | `/tasks/{task_id}` |
| **Query parameter** | A key/value after `?` | `/tasks?status=todo` |
| **Request body** | JSON (or form/file) data sent with the request | `{"title": "Write docs"}` |
| **Pydantic model** | A Python class that validates and serializes data | `TaskCreate` |
| **Schema** | The shape of data crossing the API boundary | request and response schemas |
| **Validator** | A function that rejects or normalizes a field | title must not be blank |
| **Response model** | The schema FastAPI uses to filter and document output | `response_model=TaskRead` |
| **Status code** | The three-digit result of an HTTP request | `201`, `404`, `422` |
| **`HTTPException`** | FastAPI's built-in way to return an HTTP error | `raise HTTPException(404, ...)` |
| **Domain exception** | A business error independent of HTTP | `TaskNotFound` |
| **Exception handler** | A function that turns an exception into a response | `@app.exception_handler(...)` |
| **Dependency injection** | Giving a function the resources it needs instead of creating them inside | `db: DbSession` |
| **`Depends()`** | FastAPI's dependency marker | `Depends(get_db)` |
| **`APIRouter`** | A group of related routes | users router, tasks router |
| **Middleware** | Code that wraps every request/response | timing header |
| **Lifespan** | Startup/shutdown code for the whole app | dispose the engine |
| **Pydantic Settings** | Typed configuration loaded from env vars and `.env` | `Settings()` |
| **Session** | A unit-of-work / transaction scope for the database | `SessionLocal()` |
| **Session lifecycle** | When a session is created, committed, rolled back, and closed | one per request |
| **API versioning** | Keeping old clients working while the contract evolves | `/api/v1` |
| **Pagination** | Returning a bounded page instead of every row | `limit` + `offset` |
| **Offset pagination** | Skip N rows, then take M | `OFFSET 40 LIMIT 20` |
| **Cursor pagination** | Page from the last row you saw | `(created_at, id)` cursor |
| **Idempotency key** | A client-generated key that makes retries safe | `Idempotency-Key` |
| **OpenAPI** | A machine-readable description of the API | `/openapi.json` |
| **Swagger UI** | The interactive docs page generated from OpenAPI | `/docs` |
| **TestClient** | A test harness that calls the app without a real network | `TestClient(app)` |
| **Fixture** | Reusable setup/teardown for tests | `client`, `db_session` |
| **Dependency override** | Replacing a dependency in tests | `app.dependency_overrides[get_db]` |

## Analogies

| Concept | Analogy |
|---|---|
| **ASGI server** | The restaurant door and host: it accepts guests and seats them. |
| **FastAPI routing** | The menu: each path tells the kitchen which dish to make. |
| **Pydantic schema** | The order pad: it rejects “two pizzas” when the kitchen only accepts “one pizza, size small.” |
| **Dependency injection** | A waiter bringing the chef the tools and ingredients already prepared. |
| **Database session** | A single conversation with the pantry: start it, use it, end it cleanly. |
| **Response model** | The plate cover: it hides the kitchen mess and shows only what the customer ordered. |
| **Middleware** | A security camera at the door that sees every guest enter and leave. |
| **OpenAPI** | The printed menu plus ingredient list that anyone can read without asking the chef. |

## Before you start

You need:

- Completed [00 Setup](00-setup.md), [03 SQL & Database Design](03-sql-and-database-design.md), and [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic.md).
- Docker Desktop running with the PostgreSQL container from Chapter 00.
- The `task-api` folder from Chapter 02 and the `sqlalchemy-lab` folder from Chapter 05.
- A terminal. Commands are labeled **PowerShell**, **CMD**, **Git Bash**, **WSL2**, or **Any shell**.
- About 5–7 hours.

### Start PostgreSQL

`RUN IN: Any shell` from `backend-journey` (where `docker-compose.yml` lives):

```bash
docker compose up -d
docker compose ps
```

`EXPECTED:` the `db` service is `running` and `healthy`.

### Confirm the database is reachable

`RUN IN: Any shell`:

```bash
docker compose exec db psql -U app -d app -c "SELECT version();"
```

`EXPECTED:` a `PostgreSQL 19.x` version string. The host port is **5433**.

### Shell audit

| Task | PowerShell | CMD | Git Bash / WSL2 |
|---|---|---|---|
| Activate venv | `.venv\Scripts\Activate.ps1` | `.venv\Scripts\activate.bat` | `source .venv/bin/activate` |
| Run a module | `uv run python -m app.main` | same | same |
| Set env var (temporary) | `$env:FOO="bar"` | `set FOO=bar` | `export FOO=bar` |
| Copy a folder | `Copy-Item -Recurse` | `xcopy /E /I` | `cp -r` |
| Line continuation | `` ` `` (backtick) | `^` | `\` |

Most commands in this chapter are **Any shell** because `uv`, `docker`, and `curl` behave the same once the real executable is used. On Windows PowerShell, remember that `curl` is an alias for `Invoke-WebRequest`; use `curl.exe` when you want the real curl.

> **Version baseline (authoring machine):** Python `3.12.14`, FastAPI `0.165.0`, Uvicorn `0.54.0`, Starlette `1.10.0`, Pydantic `2.14.4`, SQLAlchemy `2.1.9`, Alembic `1.20.1`, PostgreSQL `19.0`. Pin ranges in `pyproject.toml`; do not assume the exact patch versions.

---

## Part A — Your first FastAPI request

### A.1 The request path

```mermaid
flowchart LR
    C[HTTP client] --> U[Uvicorn<br/>ASGI server]
    U --> S[Starlette<br/>routing + middleware]
    S --> F[FastAPI<br/>validation + DI + OpenAPI]
    F --> R[Your def/async def route]
    R --> P[Pydantic<br/>request/response]
    R --> D[SQLAlchemy Session]
    D --> DB[(PostgreSQL)]
```

*Caption: Uvicorn accepts the connection; Starlette and FastAPI turn it into a Python call; Pydantic and SQLAlchemy handle data at the edges.*

**ASGI vs WSGI**:

| | WSGI | ASGI |
|---|---|---|
| Style | Synchronous callable | Asynchronous callable |
| Concurrency | One request per worker thread/process | Event loop plus async I/O |
| Streaming/WebSockets | Not native | Native |
| FastAPI | Not used | Used |

FastAPI routes can be `def` or `async def`. A `def` route is run in a threadpool so it does not block the event loop. That is why the sync database code from Chapter 05 works here: the route is synchronous, the threadpool absorbs the blocking call, and the event loop stays responsive. Chapter 09 explains the trade-offs and converts the hot paths to async.

### A.2 Install the API dependencies

`RUN IN: Any shell` from `task-api`:

```bash
uv add sqlalchemy alembic "psycopg[binary]" pydantic-settings "pydantic[email]" python-dotenv "pwdlib[argon2]"
uv add --dev pytest httpx pytest-cov ruff mypy
```

`EXPECTED:` `uv` resolves packages, updates `uv.lock`, and installs them into `.venv`.

> `pwdlib[argon2]` is used only to avoid storing plaintext passwords. Chapter 08 replaces this preview with the full authentication, login, token, and password-reset design.

### A.3 Reuse the Chapter 05 data layer

The models, engine, and migrations are the same ones you built in Chapter 05. Copy the data layer into `task-api` and keep the old lab as a reference.

`RUN IN: PowerShell` from `task-api` (adjust the path if your `sqlalchemy-lab` lives elsewhere):

```powershell
$lab = "..\..\..\sqlalchemy-lab"
Copy-Item -Recurse "$lab\app\core" .\app\
Copy-Item -Recurse "$lab\app\db" .\app\
Copy-Item -Recurse "$lab\app\models" .\app\
Copy-Item "$lab\alembic.ini" .
Copy-Item -Recurse "$lab\migrations" .
```

`RUN IN: Git Bash / WSL2`:

```bash
lab=../../../sqlalchemy-lab
cp -r "$lab/app/core" "$lab/app/db" "$lab/app/models" app/
cp "$lab/alembic.ini" .
cp -r "$lab/migrations" .
```

You will replace `app/core/config.py`, add `app/core/exceptions.py` and `app/core/security.py`, and write fresh schemas in Part B.

### A.4 The smallest possible app

Temporarily replace `app/main.py` with this:

```python
from fastapi import FastAPI

app = FastAPI(title="Task API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

`RUN IN: Any shell` from `task-api`:

```bash
uv run uvicorn app.main:app --reload
```

`EXPECTED:` Uvicorn starts on `http://127.0.0.1:8000` and prints:

```text
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using WatchFiles
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

Open `http://127.0.0.1:8000/docs` in a browser. You now have interactive documentation without writing any HTML.

`RUN IN: Any shell` in a second terminal:

```bash
curl -s http://127.0.0.1:8000/health
```

`EXPECTED:`

```json
{"status":"ok"}
```

### A.5 Path and query parameters

Add a route with a path parameter and a query parameter:

```python
from fastapi import FastAPI

app = FastAPI(title="Task API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/hello/{name}")
def hello(name: str, excited: bool = False) -> dict[str, str]:
    greeting = f"Hello, {name}!"
    return {"message": greeting + ("!!!" if excited else "")}
```

`RUN IN: Any shell`:

```bash
curl -s "http://127.0.0.1:8000/hello/Ada"
curl -s "http://127.0.0.1:8000/hello/Ada?excited=true"
```

`EXPECTED:`

```json
{"message":"Hello, Ada!"}
{"message":"Hello, Ada!!!"}
```

FastAPI reads the function signature and does the parsing for you:

- `name` is in the path because `{name}` appears in the route.
- `excited` is a query parameter because it is not in the path and has a default.
- `bool` parsing accepts `true`, `false`, `1`, `0`, `yes`, and `no`.
- A wrong type returns `422 Unprocessable Entity` with a machine-readable error list.

### A.6 Request bodies and Pydantic

A request body is JSON sent by the client. Define its shape with a Pydantic model:

```python
from pydantic import BaseModel, Field, field_validator


class TaskPreview(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title cannot be blank")
        return value
```

Use it in a route:

```python
from fastapi import FastAPI

app = FastAPI(title="Task API", version="0.1.0")


@app.post("/tasks/preview", status_code=201)
def preview_task(payload: TaskPreview) -> dict[str, str | None]:
    return {"title": payload.title, "description": payload.description}
```

`RUN IN: Any shell`:

```bash
curl -s -X POST http://127.0.0.1:8000/tasks/preview \
  -H "Content-Type: application/json" \
  -d '{"title":"  Write docs  ","description":"FastAPI"}'
```

`EXPECTED:`

```json
{"title":"Write docs","description":"FastAPI"}
```

Now send a blank title:

```bash
curl -s -o /tmp/422.json -w "%{http_code}\n" -X POST http://127.0.0.1:8000/tasks/preview \
  -H "Content-Type: application/json" \
  -d '{"title":"   "}'
cat /tmp/422.json
```

`EXPECTED:` `422` and a body shaped like:

```json
{"detail":[{"type":"value_error","loc":["body","title"],"msg":"Value error, title cannot be blank","input":"   ","ctx":{"error":{}}}]}
```

The exact `ctx` shape can vary slightly by Pydantic version. The important parts are `loc`, `msg`, and the `422` status.

### A.7 Response models and status codes

A response model is a promise about output. It also **filters** fields. If a model contains `hashed_password`, a response model without that field cannot leak it.

```python
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TaskRead(BaseModel):
    id: UUID
    title: str
    status: str

    model_config = ConfigDict(from_attributes=True)
```

`from_attributes=True` lets Pydantic read a SQLAlchemy object's attributes directly. Use `response_model=TaskRead` on the route and return the ORM object.

Common status codes:

| Code | Meaning | When to use |
|---|---|---|
| `200` | OK | Successful read/update |
| `201` | Created | A new resource was created |
| `204` | No Content | Successful delete with no body |
| `400` | Bad Request | Malformed business request |
| `401` | Unauthorized | Missing/invalid authentication (Chapter 08) |
| `403` | Forbidden | Authenticated but not allowed (Chapter 08) |
| `404` | Not Found | Resource does not exist |
| `409` | Conflict | Duplicate email, version conflict |
| `422` | Unprocessable Entity | Schema/validation failure |
| `500` | Internal Server Error | Unexpected server bug |

### Checkpoint A

- [ ] `uv run uvicorn app.main:app --reload` starts without errors.
- [ ] `/docs` loads and shows your routes.
- [ ] `/hello/Ada?excited=true` returns `Hello, Ada!!!`.
- [ ] A blank `title` returns `422`, not `500`.
- [ ] You can explain path vs query vs body.

### Active recall — Part A

**Basic (5)**
1. What does ASGI stand for?
2. What does Uvicorn do?
3. What is the difference between a path parameter and a query parameter?
4. What does `response_model` do?
5. What status code means “created”?

**Conceptual (5)**
6. Why does FastAPI run a `def` route in a threadpool?
7. Why is `from_attributes=True` needed for ORM objects?
8. Why is `422` better than a `500` for a blank title?
9. What is the difference between `HTTPException` and a domain exception?
10. Why should a response model exclude `hashed_password`?

**Coding (3)**
11. Write a route `/hello/{name}` that returns a greeting.
12. Write a Pydantic model with a `title` field of 1–200 characters.
13. Write a route that returns `201` and a JSON body.

**Real-world scenario (2)**
14. A mobile client sends `"excited": "maybe"`. What does the client receive, and why is that useful?
15. A user registration response accidentally includes a password hash. Which FastAPI feature prevents that class of bug?

**Explain it to a child (1)**
16. How would you explain a request body to a 10-year-old?

<details>
<summary>Show answers</summary>

1. Asynchronous Server Gateway Interface.
2. It is the ASGI server that accepts connections and runs the FastAPI app.
3. A path parameter is part of the URL path (`/tasks/42`); a query parameter comes after `?` (`/tasks?status=todo`).
4. It validates, documents, and filters the response to the declared schema.
5. `201 Created`.
6. The route uses blocking code (for example sync SQLAlchemy), so a worker thread keeps the event loop free.
7. Pydantic otherwise expects a dict; `from_attributes` lets it read attributes from an ORM instance.
8. The request is syntactically valid but fails a field rule; `422` tells the client exactly which field and why.
9. `HTTPException` is already an HTTP response; a domain exception describes a business failure and is translated by a handler.
10. Password hashes are secrets; exposing them enables offline cracking and violates least exposure.
11. `@app.get("/hello/{name}")` with `def hello(name: str): return {"message": f"Hello, {name}!"}`.
12. `title: str = Field(min_length=1, max_length=200)`.
13. `@app.post("/things", status_code=201)` and return the created object.
14. A `422` with a field-level error; the client can show a precise validation message instead of retrying a broken request.
15. A response model (`response_model=UserRead`) that does not include the hash.
16. It is the order slip the customer fills in: the kitchen reads exactly the fields on the slip, and rejects a slip with missing or impossible values.

</details>

### Production considerations — Part A

- **Pin dependency ranges** in `pyproject.toml`; `uv.lock` makes installs reproducible.
- **Do not use `--reload` in production.** It watches files and restarts workers.
- **Run behind a process manager or container**; Uvicorn is the server, not your deployment platform.
- **Keep the OpenAPI schema stable.** Clients generate code from it; a breaking change needs a version bump.
- **Set a request timeout at the proxy** as well as in the app; a stuck database query should not hold a connection forever.

### Security notes — Part A

- Never trust the client: validate length, type, and allowed values at the boundary.
- Do not return stack traces or SQL errors to clients; log them server-side and return a safe message.
- Keep `/docs` and `/openapi.json` private in environments where the API surface is sensitive.
- Never put secrets in query strings; URLs are logged by proxies and browsers.
- Use HTTPS in production; Chapter 13 configures TLS.

---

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

## Part D — Test the API with pytest

### D.1 Create a separate test database

Never run tests against your development database. Create a dedicated database once:

`RUN IN: Any shell` from `backend-journey`:

```bash
docker compose exec db psql -U app -d postgres -c "CREATE DATABASE ch06_test;"
```

`EXPECTED:` `CREATE DATABASE`. If it already exists, PostgreSQL prints an error; that is safe to ignore on a repeat run.

The test database URL is already in `.env`:

```dotenv
TEST_DATABASE_URL=postgresql+psycopg://app:app@localhost:5433/ch06_test
```

### D.2 Test fixtures

`tests/conftest.py`:

```python
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import get_settings
from app.db.base import Base
from app.main import app

settings = get_settings()
test_engine = create_engine(settings.test_database_url)
TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture(scope="session", autouse=True)
def create_schema() -> Generator[None, None, None]:
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    yield
    Base.metadata.drop_all(test_engine)


@pytest.fixture(autouse=True)
def clean_tables() -> Generator[None, None, None]:
    yield
    with test_engine.begin() as connection:
        connection.execute(text("TRUNCATE comments, tasks, users RESTART IDENTITY CASCADE"))


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    with TestingSessionLocal() as session:
        yield session


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def user(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/users",
        json={
            "email": "alice@example.com",
            "display_name": "Alice",
            "full_name": "Alice Johnson",
            "password": "correct-horse-battery",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()
```

What each fixture does:

| Fixture | Purpose |
|---|---|
| `create_schema` | Drops and recreates the test schema once per session |
| `clean_tables` | Truncates data after every test, even if the test fails |
| `db_session` | Provides a session bound to the test database |
| `client` | Overrides `get_db` and wraps the app in `TestClient` |
| `user` | Registers a reusable user for task tests |

`app.dependency_overrides[get_db] = override_get_db` is the key. The production app still calls `Depends(get_db)`, but during tests FastAPI uses the test session. You do not need to modify production code to test it.

> This chapter uses `Base.metadata.create_all()` for speed. It proves the API works, but it does not prove the migrations work. Chapter 12 adds migration-aware tests and testcontainers.

### D.3 The test suite

`tests/test_api.py`:

```python
from uuid import uuid4

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "X-Process-Time-Ms" in response.headers


def test_root_and_docs_are_public(client: TestClient) -> None:
    root = client.get("/")
    schema = client.get("/openapi.json")

    assert root.status_code == 200
    assert root.json()["api"] == "/api/v1"
    assert schema.status_code == 200
    assert "/api/v1/tasks" in schema.json()["paths"]


def test_create_user_hides_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/users",
        json={
            "email": "new@example.com",
            "display_name": "  New User  ",
            "password": "a-long-password",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert body["display_name"] == "New User"
    assert "password" not in body
    assert "hashed_password" not in body


def test_duplicate_email_returns_409(client: TestClient, user: dict) -> None:
    response = client.post(
        "/api/v1/users",
        json={
            "email": user["email"],
            "display_name": "Another Alice",
            "password": "a-long-password",
        },
    )

    assert response.status_code == 409
    assert response.json()["code"] == "conflict"


def test_create_task(client: TestClient, user: dict) -> None:
    response = client.post(
        "/api/v1/tasks",
        json={
            "owner_id": user["id"],
            "title": "Write the first test",
            "description": "Use TestClient",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Write the first test"
    assert body["status"] == "todo"
    assert body["owner_id"] == user["id"]


def test_unknown_owner_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/v1/tasks",
        json={"owner_id": str(uuid4()), "title": "Orphan task"},
    )

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_list_tasks_filters_and_paginates(client: TestClient, user: dict) -> None:
    for title, status in [
        ("Write docs", "todo"),
        ("Review docs", "done"),
        ("Fix login", "todo"),
    ]:
        response = client.post(
            "/api/v1/tasks",
            json={"owner_id": user["id"], "title": title, "status": status},
        )
        assert response.status_code == 201

    response = client.get(
        "/api/v1/tasks",
        params={"owner_id": user["id"], "status": "todo", "q": "docs", "limit": 1},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["limit"] == 1
    assert body["items"][0]["title"] == "Write docs"


def test_patch_task_rejects_extra_fields(client: TestClient, user: dict) -> None:
    created = client.post(
        "/api/v1/tasks",
        json={"owner_id": user["id"], "title": "Draft"},
    ).json()

    bad = client.patch(f"/api/v1/tasks/{created['id']}", json={"owner_id": str(uuid4())})
    good = client.patch(
        f"/api/v1/tasks/{created['id']}",
        json={"status": "done", "description": "Finished"},
    )

    assert bad.status_code == 422
    assert good.status_code == 200
    assert good.json()["status"] == "done"


def test_soft_delete_hides_task(client: TestClient, user: dict) -> None:
    created = client.post(
        "/api/v1/tasks",
        json={"owner_id": user["id"], "title": "Temporary"},
    ).json()

    deleted = client.delete(f"/api/v1/tasks/{created['id']}")
    fetched = client.get(f"/api/v1/tasks/{created['id']}")
    listed = client.get("/api/v1/tasks", params={"owner_id": user["id"]})

    assert deleted.status_code == 204
    assert fetched.status_code == 404
    assert listed.json()["total"] == 0


def test_blank_title_returns_422(client: TestClient, user: dict) -> None:
    response = client.post(
        "/api/v1/tasks",
        json={"owner_id": user["id"], "title": "   "},
    )

    assert response.status_code == 422
```

The tests cover:

- Health and middleware.
- Root metadata and OpenAPI generation.
- Password-field filtering.
- Duplicate email conflict.
- Task creation and owner validation.
- Filtering, search, and pagination.
- PATCH extra-field rejection.
- Soft delete visibility.
- Blank-title validation.

### D.4 Run the tests

`RUN IN: Any shell` from `task-api`:

```bash
uv run pytest -q
```

`EXPECTED:`

```text
..........                                                               [100%]
10 passed
```

Run the quality checks:

```bash
uv run ruff check app tests
uv run mypy app
```

`EXPECTED:`

```text
All checks passed!
Success: no issues found in 25 source files
```

### Checkpoint D

- [ ] `uv run pytest -q` reports `10 passed`.
- [ ] The test database is separate from the development database.
- [ ] `app.dependency_overrides` is cleared after each client fixture.
- [ ] You can explain why `clean_tables` runs even when a test fails.
- [ ] `ruff` and `mypy` pass.

### Active recall — Part D

**Basic (5)**
1. What is `TestClient`?
2. What is a pytest fixture?
3. What does `yield` inside a fixture do?
4. What does `app.dependency_overrides` do?
5. Why use a separate test database?

**Conceptual (5)**
6. Why truncate tables after each test instead of recreating the database?
7. Why is `Base.metadata.create_all()` not a migration test?
8. Why does the client fixture clear overrides after `yield`?
9. Why assert the status code before reading JSON?
10. Why test the 409 path instead of only the happy path?

**Coding (3)**
11. Write a fixture that yields a `TestClient`.
12. Write a test for a missing task returning `404`.
13. Write a test that asserts a blank title returns `422`.

**Real-world scenario (2)**
14. Tests pass locally but fail in CI because another job uses the same database. What is the fix?
15. A test leaves a user row behind and the next test gets a duplicate-email error. Which fixture is missing?

**Explain it to a child (1)**
16. How would you explain a test fixture to a 10-year-old?

<details>
<summary>Show answers</summary>

1. A test harness that sends requests to the FastAPI app without a real network.
2. Reusable setup/teardown code that pytest injects into tests.
3. Code before `yield` runs before the test; code after `yield` runs after the test.
4. It replaces a dependency for tests, so the app uses a test session.
5. Tests must not mutate development or production data, and they need a known clean state.
6. Truncation is much faster than dropping and recreating the schema for every test.
7. `create_all` builds from models; migrations are the actual production path and can drift.
8. A leaked override would make later tests use the wrong session or app.
9. A failed status often means the JSON shape is an error body, so the assertion message is clearer.
10. Conflicts are a real concurrency path; testing only success hides broken error handling.
11. `@pytest.fixture` with `with TestClient(app) as client: yield client`.
12. `response = client.get("/api/v1/tasks/<missing>")`; assert `404` and `code == "not_found"`.
13. POST with `"title": "   "`; assert `422` and inspect `detail[0]["loc"]`.
14. Give each CI job its own database (or schema) and connection string; never share mutable test state.
15. The `clean_tables` autouse fixture (or an equivalent per-test rollback).

</details>

### Production considerations — Part D

- Run tests in CI on every pull request; a test that only runs locally is a suggestion, not a gate.
- Keep unit/integration tests fast; reserve slow end-to-end tests for the critical paths.
- Test the database you deploy (PostgreSQL), not only SQLite; types and constraints differ.
- Test migrations against a fresh database and an upgraded database (Chapter 12).
- Use coverage as a map, not a target; a covered line can still be wrong.

### Security notes — Part D

- Use fake data in tests; never copy production PII into a test database.
- Do not commit `.env` or test credentials.
- Assert that secrets never appear in responses (`hashed_password`, tokens, internal IDs).
- Test authorization boundaries once authentication exists; a `200` for the wrong user is a security bug.
- Keep the test database role least-privileged too; a test that needs superuser is hiding a production problem.

---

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

Deck export: [`book/revision/06-fastapi-fundamentals.tsv`](revision/06-fastapi-fundamentals.tsv), cards `06-001` to `06-014`.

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

Next chapter: [07 Professional FastAPI](07-professional-fastapi.md). You will keep the same Task API and add the production layer: an app factory, validated settings, RFC 9457 problem details, structured logging, request/correlation IDs, cursor pagination, idempotency keys, long-running operations with `202 Accepted`, bounded bulk operations, and a deprecation policy.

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
