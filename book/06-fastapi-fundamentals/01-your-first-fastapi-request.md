# 06.1 — Your First FastAPI Request

> **You are here:** Stage 2 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → **06 FastAPI Fundamentals** → 07 Professional FastAPI
>
> **Roadmap reference:** [Part 6 — FastAPI Fundamentals](../../archive/Python-Backend-Engineering-90-Days.md#part-6-fastapi-fundamentals)
>
> **Tier:** 🟢 Core · **Time:** 5–7 hours · **Prerequisite chapters:** `00`, `03`, `05`

## What you will build

You will turn the Task API designed and modeled in Chapter 03 into a real HTTP service, using the SQLAlchemy models and Alembic migrations built in Chapter 05:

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

- Completed [00 Setup](../00-setup.md), [03 SQL & Database Design](../03-sql-and-database-design/README.md), and [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md).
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
