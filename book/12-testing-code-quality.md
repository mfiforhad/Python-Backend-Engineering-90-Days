# 12 — Testing & Code Quality

> **You are here:** Stage 4 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search.md) → **12 Testing & Code Quality** → 13 Deployment & DevOps
>
> **Roadmap reference:** [Part 12 — Testing and Code Quality](../archive/Python-Backend-Engineering-90-Days.md#part-12-testing-and-code-quality)
>
> **Tier:** 🟢 Core · **Time:** 12–16 hours · **Core prerequisites:** `05`–`09`. **Professional extension prerequisites:** `10`, `10a`, `11` for the corresponding queue, real-time, upload, webhook, import, email, and search test labs. You can complete the Core testing path without Chapters 10–11.

## What you will build

The Core path begins with tests for the Task API built in Chapters 05–09. The Professional extension applies the same testing methods to the additional surface from Chapters 10, 10a, and 11: queues, real-time delivery, uploads, signed webhooks, imports, email jobs, and search. You make the API **safe to change** at both levels:

1. **A layered test suite** — fast unit tests for pure logic, integration tests for database and API behaviour, a thin end-to-end layer, and contract tests for the HTTP surface.
2. **A real test-database strategy** — schema reset, per-test isolation, factories, and a clear reason for the approach the lab uses.
3. **Async and API testing** — `TestClient` with the application lifespan, authenticated fixtures, dependency overrides, fakes for Redis and storage, and async tests that do not leak an event loop.
4. **Property-based testing and fuzzing** — Hypothesis for invariants, Schemathesis for the OpenAPI contract.
5. **One browser test** — Playwright, used only where a real browser earns its keep.
6. **Quality gates** — coverage that means something, Ruff, mypy, pre-commit, and a GitHub Actions pipeline that runs the same commands you run locally.
7. **Code-review practice** — review a deliberately flawed FastAPI pull request across correctness, readability, security, and test coverage, then write the review report.
8. **Project M7** — an inherited-codebase lab: add characterization tests to code you did not write, then refactor without changing behaviour.

```text
task-api/
├── .github/
│   └── workflows/
│       └── quality.yml                # NEW: lint, types, tests, coverage
├── .pre-commit-config.yaml            # NEW: fast local gates
├── pyproject.toml                     # NEW: pytest/coverage/ruff/mypy config
├── tests/
│   ├── conftest.py                    # extend: factories, fakes, auth helpers
│   ├── unit/
│   │   └── test_pricing.py            # NEW: pure, fast, no database
│   ├── contract/
│   │   └── test_contract.py           # NEW: OpenAPI + error-shape checks
│   ├── e2e/
│   │   └── test_task_flow.py          # NEW: one Playwright smoke test
│   └── test_*.py                      # integration suite (94 baseline + 2 regressions)
└── labs/
    └── inherited-service/             # NEW: M7 starting point (you create it)
```

By the end you will:

- Pick the **cheapest** test that can still fail for the bug you are preventing.
- Explain why the lab truncates tables instead of wrapping every test in a rollback.
- Write a fixture that is composed, scoped deliberately, and safe under parallel tests.
- Test an async endpoint without a plugin, and know when adding `pytest-asyncio` is worth it.
- Replace a real dependency with a fake at the **seam** FastAPI gives you.
- State a property that must hold for every input, and let Hypothesis search for a counterexample.
- Read a coverage report without pretending the number is the goal.
- Review a PR and separate **blocking** findings from nits, with evidence.
- Add characterization tests to unfamiliar code before touching it.

## Why it matters

Imagine a trapeze artist. The performance is the feature; the **safety net** is the test suite. Nobody watches the net, and a good net is boring. But its design matters: it is positioned where a fall is possible, checked before every show, and never replaced by "the artist feels confident today".

A test suite has the same shape:

- **Unit tests** are the net directly under a single trick: fast, close to the logic, and they fail with a precise location.
- **Integration tests** are the net under the whole rig: they prove the database, the session, the HTTP layer, and the dependency wiring agree with each other.
- **End-to-end tests** are a rehearsal of the entire show: expensive, slow, and worth it only for the few journeys that must never break.
- **Code review** is the second artist watching your grip: a fresh pair of eyes catches the assumption you stopped noticing.

There is a second analogy for **test databases**. A test database is a hotel room between guests. You can either (a) clean the whole room after each guest, or (b) give each guest a disposable copy of the room. Both work; they cost different amounts. Most teams choose one and apply it consistently, then discover the failure mode the hard way when a new table is added and one cleaning list forgets it.

And **coverage** is a smoke detector, not a fire sprinkler. It tells you where a fire *could* have been detected; it says nothing about whether the detector was wired to anything. A test that executes 100 lines and asserts nothing gives you 100% coverage and zero safety.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Test pyramid** | Many fast unit tests, fewer integration tests, very few end-to-end tests | 200 unit : 40 integration : 5 E2E |
| **Fixture** | Setup/teardown code pytest runs for a test | `def db(): ... yield ...` |
| **Fixture scope** | How often a fixture is created: function, class, module, session | `@pytest.fixture(scope="session")` |
| **Parametrize** | Run one test body over a table of inputs | `@pytest.mark.parametrize` |
| **Arrange–Act–Assert** | The three phases of a clear test | build input, call, check output |
| **Test double** | A stand-in for a real dependency | fake Redis, stub mailer |
| **Mock / patch** | Replace an attribute or callable for the test | `monkeypatch.setattr` |
| **Dependency override** | FastAPI's supported way to replace a dependency | `app.dependency_overrides[get_db]` |
| **Fake** | A small working implementation, not a recorder | `fakeredis` |
| **Factory** | A helper that builds valid objects with overrides | `make_task(owner=alice)` |
| **Characterization test** | A test that records current behaviour before a refactor | golden output of a legacy parser |
| **Golden master** | A saved real output compared byte-for-byte | legacy report text |
| **Property-based test** | Assert a rule for all generated inputs | discount never increases price |
| **Shrinking** | Hypothesis reducing a failing input to a minimal one | 3.17 instead of 91827.44 |
| **Flaky test** | A test that passes and fails without a code change | depends on wall-clock time |
| **Quarantine** | Isolating a flaky test so it cannot block everyone | `@pytest.mark.flaky` + ticket |
| **Coverage** | Which lines/branches were executed | `--cov=app` |
| **Diff coverage** | Coverage of the lines changed in a PR | new code must be covered |
| **Contract test** | Checks the interface agreed with consumers | OpenAPI response shape |
| **Schemathesis** | Generates requests from an OpenAPI schema | fuzzing `/tasks` |
| **Playwright** | Browser automation for real UI flows | click, type, assert |
| **Pre-commit hook** | A fast check that runs before a commit is created | Ruff + mypy |
| **Branch protection** | Server-side rule that blocks merges until CI passes | required checks |
| **Blocking comment** | A review finding that must be fixed before merge | SQL injection |
| **Nit** | A small, optional suggestion | rename `data` to `tasks` |
| **SQL injection** | Untrusted input changing the shape of a query | f-string in `text()` |
| **IDOR** | Insecure direct object reference: reading another user's row | `/tasks/{id}` without owner check |
| **N+1 query** | One query per row instead of one for the set | loading owners in a loop |

## Before you start

Use the same `task-api` project from Chapters 05–11. The lab starts from the **94 passing tests** built in earlier chapters; this chapter does not replace them, it explains them and adds layers (the reference lab ends at **96** after the two Exercise 5 regression tests).

Commands are written for **Any shell** unless marked otherwise. The authoring environment runs Python 3.12.14 (lab `.python-version`), uv 0.12.7, pytest 9.2.0, Hypothesis 6.177.1, Schemathesis 4.36.3, pytest-playwright 0.10.0, Playwright 1.66.0, pre-commit 4.7.0, Ruff 0.17.6, and mypy 2.4.1, with Docker Desktop 29.8.2 running PostgreSQL 19.0 and Redis 7-alpine.

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv --version
uv run python --version
uv run pytest --version
```

Add the test tools used in this chapter. `hypothesis` and `schemathesis` are new; `pytest-cov` and `pytest-mock` already exist.

```bash
# RUN IN: Any shell
uv add --dev hypothesis schemathesis pytest-playwright
uv run playwright install chromium
```

`schemathesis` and `pytest-playwright` pull a lot of dependencies. Pin them in `uv.lock` (the lockfile is committed) so CI and your machine agree. If you do not want the browser download yet, skip `playwright install` until Part F; the rest of the chapter works without it.

Start the lab database for the integration suite:

```bash
# RUN IN: Any shell
docker compose up -d db redis
docker compose ps
```

**EXPECTED:** the `db` service is `healthy` on host port `5433`, and `redis` is `healthy`.

If Docker is unavailable in your environment, the integration tests cannot run; do the pure-Python parts and label the rest `NOT YET RUN` in your tracker. (The authoring environment had Docker Desktop 29.8.2 with PostgreSQL 19.0 and Redis 7-alpine running, so the database, Alembic, full-suite, coverage, Schemathesis, and Playwright probe outputs below were captured locally. Only the GitHub Actions runner and cloud services were unavailable, so CI execution remains `NOT YET RUN`.)

Run the existing suite once so you know the baseline before changing anything:

```bash
# RUN IN: Any shell
uv run pytest -q
```

**EXPECTED (captured in the authoring lab):** `94 passed, 1 warning` before Exercise 5's two regression tests; **96 passed** after (`96 passed, 1 warning in 206.48s` on the final full run). The full suite takes roughly 3–8 minutes locally because of Argon2 hashing and realtime tests. An earlier run saw `tests/test_realtime.py::test_websocket_presence_and_message` fail because presence cleanup waited on a canceled WebSocket sender task; the fix bounds that wait with `asyncio.wait(..., timeout=1.0)` before removing presence. Treat a repeating realtime-test failure as a bug to fix, not background noise.

## Part A — The test pyramid, and a test inventory

### A.1 What each layer proves

```mermaid
flowchart TD
    E2E["End-to-end (few, slow)\nproves a user journey"] --> INT["Integration (some)\nproves API + DB + wiring"]
    INT --> UNIT["Unit (many, fast)\nproves one rule"]
```

*Caption: as you go up the pyramid the tests become slower and more realistic, so you keep few at the top.*

| Layer | Runs | Proves | Fails with | Typical count here |
|---|---|---|---|---|
| Unit | milliseconds | one function's rule | a line number | dozens |
| Integration | tens–hundreds of ms | HTTP route + session + DB constraint | a response or row count | ~90 |
| Contract | tens of ms | schema and error shape promised to clients | a field/status difference | a handful |
| E2E | seconds | a user can complete a journey in a browser | a selector/flow | 1–5 |
| Smoke | at deploy | the deployed app answers and reaches its DB | a 5xx or timeout | 2–3 |

The pyramid is a **budget**, not a law. A payment ledger may deserve more integration tests than a CSS helper. The rule that matters: **choose the cheapest layer that can still fail** for the mistake you are afraid of. A test that mocks the database cannot catch a missing `NOT NULL` constraint; an E2E test to check a 422 error is a waste of a browser.

### A.2 Inventory the suite you already have

```bash
# RUN IN: Any shell
uv run pytest --collect-only -q
```

**EXPECTED shape:** a list ending with `96 tests collected` (94 in the baseline before Exercise 5's two regression tests). The suite is organised by feature, not by layer:

| File | What it already proves |
|---|---|
| `test_api.py` | CRUD, validation, pagination, errors |
| `test_auth.py` | register/login/refresh, RBAC, object-level authorization |
| `test_security.py` | password hashing, lockout, headers, token handling |
| `test_async.py` | async session and concurrency behaviour |
| `test_caching_jobs.py` | cache-aside, queue, retries, outbox |
| `test_realtime.py` | WebSocket/SSE history and replay |
| `test_uploads.py`, `test_webhooks.py`, `test_imports.py` | Chapter 11 features |
| `test_search.py` | ranking, trigram fallback |
| `test_email_worker.py`, `test_reconciliation.py` | worker and storage reconciliation |

Notice the gap: almost everything is an **integration** test. They are excellent, and they are not the only layer you need. Before you add tests, find out what is *not* tested at all:

1. A pure rule with no database (money rounding, cursor encoding, slug generation).
2. A dependency failure (Redis down, SMTP slow) in isolation.
3. The OpenAPI contract a mobile client depends on.
4. One real browser journey.

### A.3 The rule for adding a test

When you fix a bug or add a feature, ask three questions in order:

1. **What is the smallest input that reproduces the bug?** Write it as a test first.
2. **Which layer can observe the bug?** If the bug is in a pure function, do not open a browser.
3. **What would make this test flaky?** Time, randomness, shared state, network. Remove it now, not after it fails CI at 2 a.m.

### A.4 Checkpoint

- [ ] You can name the five layers and what each proves.
- [ ] You have run the existing suite and recorded the baseline.
- [ ] You can name one behaviour not covered by the current suite.

---

## Part B — pytest depth with a pure example

### B.1 Arrange, act, assert

A good test tells a story in three beats. Here is a pure, production-shaped rule: discount an amount of money without using floats.

```python
# FILE: app/services/pricing.py
from decimal import ROUND_HALF_UP, Decimal


def apply_discount(amount: Decimal, percent: int) -> Decimal:
    """Return `amount` reduced by `percent`, rounded to cents."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    factor = (Decimal(100) - Decimal(percent)) / Decimal(100)
    return (amount * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

Why `Decimal` and not `float`? Money is exact; `0.1 + 0.2` is not `0.3` in binary floating point. The course has used `NUMERIC` for money since Chapter 03; this function mirrors that rule in Python.

The test:

```python
# FILE: tests/unit/test_pricing.py
from decimal import Decimal

import pytest

from app.services.pricing import apply_discount


def test_discount_reduces_the_amount():
    # Arrange
    amount = Decimal("100.00")
    # Act
    result = apply_discount(amount, 25)
    # Assert
    assert result == Decimal("75.00")
```

### B.2 Parametrize instead of copying tests

One test body, many rows. Each row gets its own failure and its own readable id.

```python
# FILE: tests/unit/test_pricing.py (continued)
@pytest.mark.parametrize(
    ("amount", "percent", "expected"),
    [
        ("100.00", 0, "100.00"),
        ("100.00", 25, "75.00"),
        ("19.99", 10, "17.99"),
        ("0.01", 50, "0.01"),
        ("100.00", 100, "0.00"),
    ],
)
def test_discount_table(amount: str, percent: int, expected: str) -> None:
    assert apply_discount(Decimal(amount), percent) == Decimal(expected)
```

Two rows deserve explanation. `19.99` at 10% is `17.991`, which rounds to `17.99` — a rounding rule, not an accident. `0.01` at 50% is `0.005`; with `ROUND_HALF_UP` it becomes `0.01`. If your business rule says "free at 50%?", this is exactly the boundary where the rule must be decided **before** a customer decides it for you.

Boundaries belong in the table too:

```python
@pytest.mark.parametrize("percent", [-1, 101])
def test_rejects_out_of_range(percent: int) -> None:
    with pytest.raises(ValueError):
        apply_discount(Decimal("10.00"), percent)
```

`pytest.raises` asserts the **type**, not the message. Assert the message only when the message is part of a contract (for example, a user-visible error code), and then keep it short enough that refactoring does not break the test for no reason.

### B.3 Fixtures: scope and composition

A fixture is setup that pytest injects by name. Prefer composition over a giant fixture:

```python
# FILE: tests/conftest.py (illustrative)
import pytest
from decimal import Decimal

@pytest.fixture
def cart() -> list[dict]:
    return [{"sku": "A-1", "price": Decimal("19.99"), "qty": 2}]

@pytest.fixture
def total(cart: list[dict]) -> Decimal:
    return sum((item["price"] * item["qty"] for item in cart), Decimal("0"))
```

`total` depends on `cart`; pytest resolves the graph. Scope rules:

| Scope | Created | Use for |
|---|---|---|
| `function` (default) | once per test | almost everything; isolation is cheap |
| `class` | once per class | related tests sharing read-only data |
| `module` | once per file | expensive read-only setup |
| `session` | once per run | database schema, containers, app instance |

The dangerous scope is `session` **with mutable state**. A session-scoped dictionary that tests mutate is a global variable with extra steps, and it will couple tests in ways that only fail when someone runs the file in a different order.

### B.4 Run the pure layer

```bash
# RUN IN: Any shell
uv run pytest tests/unit -q
```

**EXPECTED (captured in an isolated probe environment with pytest 9.2.0):**

```text
........                                                                 [100%]
8 passed in 11.14s
```

The time is dominated by Hypothesis's first-run health check and strategy generation in this small probe; on the full project the pure tests are millisecond-scale. If `tests/unit` does not exist yet, create it with an empty `__init__.py` only if your import layout needs one; pytest does not require it with rootdir-based imports.

### B.5 Checkpoint

- [ ] A pure function has a parametrized table and a boundary test.
- [ ] You can explain why money is `Decimal`, not `float`.
- [ ] You know the four fixture scopes and the risk of a mutable session fixture.

---

## Part C — Testing a database application

### C.1 Three isolation strategies

Every database test suite must decide how one test's rows disappear before the next test looks. There are three standard answers.

| Strategy | How | Strength | Cost / trap |
|---|---|---|---|
| **Schema reset** | Drop/create all tables once, then truncate between tests | simple, works with code that commits | truncate list must know every table |
| **Transaction rollback** | Bind the session to an outer transaction and never commit it | fastest, perfect isolation | code that commits still commits the savepoint; needs `join_transaction_mode` |
| **Fresh database / testcontainers** | Start a throwaway PostgreSQL per run or per test | closest to production | slower, needs Docker |

The lab uses **schema reset + truncate**. Read `tests/conftest.py` again with this table in mind:

```python
# FILE: tests/conftest.py (excerpt)
@pytest.fixture(scope="session", autouse=True)
def create_schema() -> Generator[None, None, None]:
    Base.metadata.drop_all(test_engine)
    with test_engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
    Base.metadata.create_all(test_engine)
    yield
    Base.metadata.drop_all(test_engine)


@pytest.fixture(autouse=True)
def clean_tables() -> Generator[None, None, None]:
    login_limiter.reset()
    yield
    with test_engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE inbound_webhook_events, webhook_deliveries, ... "
                "RESTART IDENTITY CASCADE"
            )
        )
    login_limiter.reset()
```

Why truncate rather than rollback here? Because the code under test legitimately calls `commit()` (the job runner, the outbox, the webhook leaser), and the suite also drives a **sync** `TestClient` while the app uses an **async** engine. Wrapping that combination in one outer transaction is more moving parts than a lab needs. Truncation is blunt but predictable.

The trap is real: **the truncate list is a manual inventory**. Add a table and forget it, and its rows leak between tests; the failure appears later as a mysterious "duplicate key" or "unexpected count". Two mitigations:

1. Derive the table list from metadata:

```python
tables = ", ".join(
    f'"{table.name}"' for table in reversed(Base.metadata.sorted_tables)
)
connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
```

2. Add a test that asserts the two lists agree (tables in metadata minus Alembic's version table equals tables truncated). Either way, make the invariant visible.

`Base.metadata.create_all` also means the suite does **not** verify migrations. Add a separate test that runs Alembic on a scratch database:

```bash
# RUN IN: Any shell (Docker must be running)
uv run alembic upgrade head
uv run alembic check
```

**Captured in the authoring lab:** `alembic upgrade head` followed by `alembic check` on a scratch PostgreSQL 19.0 database printed `No new upgrade operations detected.` Run this against a scratch database; never point `alembic upgrade` at production data.

### C.2 Factories instead of copy-pasted rows

A fixture makes one known object. A **factory** makes a valid object with only the fields the test cares about. You do not need Factory Boy to start; a function is enough:

```python
# FILE: tests/factories.py
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Task, User

TEST_PASSWORD = "correct-horse-battery-1"


def make_user(db: Session, **overrides) -> User:
    data = {
        "email": f"user-{uuid4().hex}@example.com",
        "display_name": "Test User",
        "full_name": "Test User",
        "hashed_password": hash_password(TEST_PASSWORD),
        "is_verified": True,
        "is_active": True,
        "role": "member",
    }
    data.update(overrides)
    user = User(**data)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def make_task(db: Session, owner: User, **overrides) -> Task:
    data = {
        "title": f"Task {uuid4().hex[:8]}",
        "description": "Created by a test factory",
        "status": "todo",
        "owner_id": owner.id,
    }
    data.update(overrides)
    task = Task(**data)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
```

Factory rules:

- Every default must be **valid**, so a test fails for the reason it names, not because a required field was omitted.
- Randomise only what must be unique (`email`, keys), never what a test asserts.
- Accept `**overrides`; do not add a parameter per field.
- Commit inside the factory only if the test needs a durable row; otherwise flush and let the test control the transaction.

If you later adopt **Factory Boy**, the same rules apply; its value is declarative sequences and related-object helpers, not magic. **Faker** is useful for realistic names/addresses, but a test that asserts `"Alice"` must not receive a random name. Seed Faker for reproducibility if you use it at all.

### C.3 Fakes at the seam

The app already exposes its dependencies through `app.state` and FastAPI overrides. Use them:

```python
# FILE: tests/conftest.py (excerpt)
fake_redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
app.state.redis = fake_redis
app.state.cache = Cache(fake_redis)
app.state.rate_limiter = RedisRateLimiter(fake_redis, fallback=login_limiter)
app.state.realtime = Realtime(fake_redis, settings)
```

A **fake** is preferable to a mock when the dependency is small and stateful. `fakeredis` behaves like Redis for the commands the app uses, so the cache test exercises real cache logic. A `MagicMock` would return a new mock for every call and prove almost nothing.

For external HTTP, use `httpx.MockTransport` or a tiny local server, not a mock of your own service layer. Mock the **boundary**, not the code you are trying to test.

### C.4 Isolation traps

| Trap | Symptom | Fix |
|---|---|---|
| Shared row from a previous test | duplicate key, wrong count | truncate or rollback per test |
| Time | test passes at noon, fails at midnight | inject a clock or freeze time |
| Randomness | flaky ids/order | seed, or assert sets not order |
| UUID ordering | pagination test flakes | order by a stable key plus tiebreaker |
| Network | slow/failing CI | fake at the HTTP boundary |
| Global rate limiter | a later test is locked out | reset in an autouse fixture (the lab does) |
| Event loop reuse | "attached to a different loop" | one loop per test/run; dispose engines |

### C.5 Checkpoint

- [ ] You can compare truncate, rollback, and testcontainers.
- [ ] Your truncate list is derived or verified, not forgotten.
- [ ] A factory produces valid rows with explicit overrides.
- [ ] Mutable global state is reset in an autouse fixture.

---

## Part D — API, async, and contract tests

### D.1 `TestClient` and the lifespan

`TestClient` runs the app's `lifespan`, so `app.state` is populated exactly as in production. That is why the suite can override `app.state.storage` after startup and still use the same routes:

```python
# FILE: tests/conftest.py (excerpt)
with TestClient(app) as test_client:
    test_settings = settings.model_copy(
        update={
            "storage_dir": str(tmp_path / "uploads"),
            "job_step_delay_seconds": 0.0,
            "email_via_worker": False,
        }
    )
    app.state.settings = test_settings
    app.state.storage = build_storage(test_settings)
    ...
    yield test_client
app.dependency_overrides.clear()
```

If you forget the `with`, the lifespan does not run and `app.state` attributes are missing — a common first error.

### D.2 An authenticated client

Authentication is a **fixture**, not a copy-paste in every test. The lab's `client` fixture is an admin; the `member_token` fixture creates a member and returns their header. That single design lets one test file cover both the happy path and authorization failures:

```bash
# RUN IN: Any shell
uv run pytest tests/test_auth.py -q
```

**Captured:** `19 passed, 1 warning in 38.68s` after adding the two Exercise 5 regression tests (17 tests in the 94-test baseline).

Write authorization tests as a **matrix**, not as one offhand check:

| Actor | Own task | Another user's task | Admin-only route |
|---|---|---|---|
| Owner | 200 | 404 | 403 |
| Other member | 404 | 200 | 403 |
| Admin | 200 (policy-dependent) | 200 (admin) | 200 |
| Anonymous | 401 | 401 | 401 |

Why `404` for another user's task instead of `403`? Returning `403` confirms the row exists; `404` does not leak existence. Pick a policy and test it consistently.

### D.3 Async tests without a plugin

The lab tests async code with `asyncio.run(...)` and async fixtures built on `async_sessionmaker`, rather than adding `pytest-asyncio`. That keeps the dependency list small and makes the loop boundary explicit:

```python
# FILE: tests/test_async.py (shape, not the whole file)
import asyncio

from app.worker import drain

def test_worker_drains_one_job(run_worker):
    assert run_worker() == 1
```

The trade-off:

- **`asyncio.run`**: one loop per call, zero plugin config, easy to reason about. Extra ceremony for many async tests.
- **`pytest-asyncio`** (`asyncio_mode = "auto"`): cleaner `async def` tests and async fixtures, at the cost of a plugin whose loop-scope rules you must learn.

Rule of thumb: if most of your new tests are async, add the plugin. If a handful wrap async work, keep `asyncio.run` and avoid a second event-loop policy. Whichever you choose, **dispose engines** at teardown; a leaked asyncpg pool keeps the loop alive and turns a fast suite into a hang.

### D.4 Contract tests

A contract test protects what clients rely on, not your internal implementation. Three cheap ones:

1. **OpenAPI snapshot** — the set of paths/methods and required response fields does not change silently.
2. **Error shape** — every error is RFC 9457 `application/problem+json` with `type`, `title`, `status`, `detail`, `instance`.
3. **Idempotency** — sending the same `Idempotency-Key` twice returns the same result and creates one row.

```python
# FILE: tests/contract/test_contract.py
from fastapi.testclient import TestClient

from app.main import app


def test_openapi_has_the_public_paths() -> None:
    schema = app.openapi()
    paths = schema["paths"]
    assert "/api/v1/tasks" in paths
    assert "get" in paths["/api/v1/tasks"]
    assert "post" in paths["/api/v1/tasks"]


def test_not_found_uses_problem_details(client: TestClient) -> None:
    response = client.get("/api/v1/tasks/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert {"type", "title", "status", "detail"} <= body.keys()
```

A stricter snapshot stores a normalised subset of the schema in a file and compares it. Do not snapshot the **entire** generated schema: descriptions and ordering churn, and you will update a 4,000-line file weekly. Snapshot the contract a client can observe.

### D.5 Fuzz the contract with Schemathesis

Schemathesis reads your OpenAPI schema and generates requests, including malformed ones. It finds the 500s you did not imagine.

```bash
# RUN IN: Any shell (server running on port 8012)
uv run uvicorn app.main:app --port 8012
```

In a second terminal:

```bash
# RUN IN: Any shell
uv run schemathesis run http://127.0.0.1:8012/openapi.json --checks all
```

**Captured against the lab (Schemathesis 4.36.3, `--max-time 60`, no auth configured):** `50/50` operations selected and tested, `1065` cases generated, and `64` unique failures: `ST101 Server error: 1`, `ST202 Schema-valid request rejected: 5`, `ST105 Undocumented Content-Type: 8`, `ST103 Undocumented status code: 46`, `ST204 Wrong response to undeclared method: 4`, plus the warning `Authentication failed: 41 operations returned only 401/403 responses`.

The single `ST101` was a real bug, exactly the kind the chapter says fuzzing finds: `POST /api/v1/auth/register` accepted a NUL byte (`\x00`) in `display_name`, PostgreSQL rejected the INSERT with `CharacterNotInRepertoireError: invalid byte sequence for encoding "UTF8": 0x00`, and the generic handler returned a `500`. The fix rejects NUL bytes in `display_name` and `full_name` at the Pydantic boundary with a `422`, guarded by `test_register_rejects_nul_bytes_in_profile_text` in `tests/test_auth.py`. The other failures are expected without auth or tighter schema: protected operations returned `401` while the schema documents only success/`422` (`ST202`/`ST103`), error responses use `application/problem+json` while operations document `application/json` (`ST105`), and undeclared methods return `405` (`ST204`). For a cleaner signal on protected routes, configure auth in `schemathesis.toml` or pass an `Authorization` header; do not chase every `401` as a bug.

The command name and flags move between major versions: Chapter 12 was written against the 4.x CLI, where `st run` is the short alias; if your installed version rejects a flag, run `uv run schemathesis --help` and use that version's spelling instead of copying a blog post.

What to expect: a list of generated cases per operation, then a summary of failures. A `500` is a bug in **your** error handling (unexpected input reached an unhandled path). A `4xx` is usually correct. Add `--auth` or an auth header for protected routes, and exclude destructive operations if you run it against a real environment; run it against a disposable lab app.

### D.6 Checkpoint

- [ ] Tests use the lifespan and `app.state`, not hand-built globals.
- [ ] Authorization is tested as a matrix, not one happy path.
- [ ] You can argue for or against `pytest-asyncio` in this project.
- [ ] One contract test guards the error shape.
- [ ] Schemathesis has been run at least once against a disposable instance.

---

## Part E — Property-based testing with Hypothesis

### E.1 Example-based vs property-based

An example-based test says: "for this input, expect this output." A property-based test says: "for **every** input matching this description, this rule must hold." You state the rule; Hypothesis generates inputs and **shrinks** a failing case to the smallest one that still fails.

For the pricing rule, the properties are:

1. The result is never negative.
2. The result is never greater than the original amount.
3. A 0% discount returns the same amount.
4. A 100% discount returns zero.
5. Out-of-range percentages raise `ValueError`.

```python
# FILE: tests/unit/test_pricing.py (continued)
from hypothesis import given, strategies as st


@given(
    amount=st.decimals(min_value=Decimal("0"), max_value=Decimal("1000000"), places=2),
    percent=st.integers(min_value=0, max_value=100),
)
def test_invariants(amount: Decimal, percent: int) -> None:
    result = apply_discount(amount, percent)
    assert Decimal("0") <= result <= amount
```

```bash
# RUN IN: Any shell
uv run --with hypothesis pytest tests/unit/test_pricing.py -q
```

**EXPECTED (captured):** the parametrized cases plus the property pass:

```text
........                                                                 [100%]
8 passed in 11.14s
```

### E.2 Read a shrink

Suppose the implementation mistakenly did `amount - percent` instead of a percentage calculation. Hypothesis might first fail on `amount=91827.44, percent=3`, then shrink to something like `amount=Decimal('0.01'), percent=1` — a tiny case you can debug in seconds. **That is the value**: not more tests, but smaller counterexamples.

### E.3 Rules for properties that stay useful

- **State a rule, not an implementation.** "Discount never increases the price" survives a refactor from multiplication to a table lookup.
- **Generate valid domains.** `percent` is bounded; generating `-10**9` only tests the validator over and over.
- **Pin expensive settings.** Hypothesis defaults to a deadline; a slow CI machine can trip it. Set `deadline=None` or a realistic value in `pyproject.toml`, and keep property tests out of the hot unit loop if they take seconds.
- **Keep `derandomize` off in CI** (you want new cases), but **on** when you need a reproducible run. `HYPOTHESIS_PROFILE` or `@settings(derandomize=True)`.
- **Do not use Hypothesis for I/O.** It is for pure logic: money, pagination cursors, parsers, state machines. A property test that hits a real database is slow and hard to shrink.

Good candidates in this project: cursor encode/decode round-trips, CSV escaping, `apply_discount`, rate-limiter token arithmetic, and webhook signature verification (property: any tampered byte fails).

### E.4 Checkpoint

- [ ] One rule is tested for all valid inputs, not three hand-picked rows.
- [ ] You can explain shrinking.
- [ ] Property tests target pure logic, not network or disk.

---

## Part F — Browser end-to-end with Playwright

### F.1 When E2E earns its cost

Use a browser test when the risk lives in the **browser**: rendering, navigation, cookies, redirects, JavaScript, file inputs. Do **not** use it to re-test a 422 response that an integration test already proves.

A reasonable E2E set for this project:

1. Register → verify → log in.
2. Create a task → see it in the list.
3. Upload a small CSV and see the import summary.
4. Log out → protected page redirects.

Four flows. Not forty.

### F.2 Setup

```bash
# RUN IN: Any shell
uv add --dev pytest-playwright
uv run playwright install chromium
```

`pytest-playwright` provides a `page` fixture and a `base_url` option. Put the setting in `pyproject.toml`:

```toml
# FILE: pyproject.toml
[tool.pytest.ini_options]
base_url = "http://127.0.0.1:8012"
```

A smoke test:

```python
# FILE: tests/e2e/test_task_flow.py
from playwright.sync_api import Page, expect


def test_login_page_renders(page: Page) -> None:
    page.goto("/login")
    expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
    page.get_by_label("Email").fill("admin@example.com")
    page.get_by_label("Password").fill("correct-horse-battery-1")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("heading", name="Tasks")).to_be_visible()
```

Rules that prevent a flaky browser suite:

- **Use accessible selectors** (`get_by_role`, `get_by_label`), not CSS chains or XPath tied to layout.
- **Let Playwright auto-wait.** Do not `time.sleep()`. `expect(...)` retries until a timeout.
- **Assert the user-visible outcome**, not an internal request. For API calls, use a route interceptor only when you must control a third party.
- **Reset state per test.** A browser test that depends on test 3's cookies is a future outage.
- **Capture artifacts on failure**: `--tracing retain-on-failure --screenshot only-on-failure`. A trace is worth a thousand log lines.

```bash
# RUN IN: Any shell (server running)
uv run pytest tests/e2e -q --tracing retain-on-failure --screenshot only-on-failure
```

**Captured in the authoring lab:** this project is JSON-only (its only HTML is the email action template), so there is no `/login` page to drive. The probe under `labs/ch12/test_browser.py` uses Playwright's `page` fixture against a static `data:` page and `APIRequestContext` to hit the running API's health endpoint: `1 passed, 1 skipped in 18.27s` (the API test skips unless `TASK_API_BASE_URL` is set). Chromium's headless shell v1259 was installed with `uv run playwright install chromium`. The `tests/e2e/test_task_flow.py` example above assumes a UI this project does not have; it remains **NOT YET RUN** here. Run browser tests separately — a leftover `chrome.exe`/headless-shell process can hang the whole suite. CI should run E2E as a **separate job**; do not block the fast unit/integration feedback on a Chromium download.

### F.3 Checkpoint

- [ ] E2E covers a journey, not an API detail.
- [ ] Selectors are accessible and resilient.
- [ ] A failure leaves a trace and a screenshot.

---

## Part G — Quality gates: coverage, lint, types, hooks, CI

### G.1 Coverage that means something

```bash
# RUN IN: Any shell
uv run pytest -q --cov=app --cov-report=term-missing --cov-branch
```

**Captured in the authoring lab:** a table per module with `Stmts`, `Miss`, `Cover`, `Missing`, and a `TOTAL` line; the captured `TOTAL` is **77%** with branch coverage across the 94-test baseline (96 tests after Exercise 5). Do not chase `100%`. A sane policy:

1. **A floor, not a target**: fail under a floor so a regression is visible. The 85% in the config snippet below is an example policy — the lab currently sits at 77%, so set the floor at or just under the current total and ratchet it up as tests are added.
2. **Diff coverage**: new/changed lines must be covered (a PR gate), because total coverage always lags new code.
3. **Exclusions are explicit**: `# pragma: no cover` for truly unreachable platform branches, with a reason in the PR.
4. **Assertions over execution**: a covered line that no test asserts is decoration.

Add the config:

```toml
# FILE: pyproject.toml
[tool.pytest.ini_options]
addopts = "-ra --strict-markers"
testpaths = ["tests"]
markers = [
    "e2e: browser tests; excluded from the fast run",
    "slow: takes more than two seconds",
]

[tool.coverage.run]
branch = true
source = ["app"]
omit = ["app/worker_entry.py"]

[tool.coverage.report]
# Example policy floor; the captured lab total is 77% — set just below it and ratchet up.
fail_under = 85
skip_covered = true
```

`--strict-markers` turns a typo (`@pytest.mark.e2ee`) into an error instead of a silent no-op. Mark the browser tests and exclude them from the default loop:

```bash
# RUN IN: Any shell
uv run pytest -q -m "not e2e"
```

### G.2 Ruff and mypy

```toml
# FILE: pyproject.toml
[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
python_version = "3.12"
strict = true
plugins = ["pydantic.mypy"]

[[tool.mypy.overrides]]
module = ["tests.*"]
disallow_untyped_defs = false
```

```bash
# RUN IN: Any shell
uv run ruff check app tests
uv run ruff format --check app tests
uv run mypy app
```

**Captured in the authoring lab:** `All checks passed!` and `88 files already formatted` from Ruff, and `Success: no issues found in 73 source files` from mypy. The first format check before the chapter's clean-up was not clean: 26 files needed formatting, fixed once with `uv run ruff format app tests`. Keep the gate; run the formatter once instead of loosening the check. Exact counts change as the app grows; do not hard-code them in CI output checks.

Ruff and mypy see different worlds: Ruff finds style and likely bugs, mypy finds type contradictions. A green Ruff run says nothing about the type of `owner: User | None` when you dereference it.

### G.3 Pre-commit hooks

```yaml
# FILE: .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.6
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: check-yaml
      - id: check-added-large-files

  - repo: local
    hooks:
      - id: mypy
        name: mypy
        entry: uv run mypy app
        language: system
        pass_filenames: false
        types: [python]
```

```bash
# RUN IN: Any shell
uv add --dev pre-commit
uv run pre-commit install
uv run pre-commit run --all-files
```

Keep hooks **fast**. A 90-second commit hook gets bypassed with `--no-verify` within a week. Put the full suite in CI; keep formatting, lint, and a type check on the changed package locally.

### G.4 CI that runs the same commands

```yaml
# FILE: .github/workflows/quality.yml
name: quality

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      db:
        image: postgres:19
        env:
          POSTGRES_DB: ch12_test
          POSTGRES_USER: app
          POSTGRES_PASSWORD: app
        ports: ["5433:5432"]
        options: >-
          --health-cmd "pg_isready -U app -d ch12_test"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 20
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 20

    env:
      DATABASE_URL: postgresql+psycopg://app:app@localhost:5433/ch12_test
      TEST_DATABASE_URL: postgresql+psycopg://app:app@localhost:5433/ch12_test
      REDIS_URL: redis://localhost:6379/0
      SECRET_KEY: ci-only-not-a-real-secret-change-me-0123456789
      ENVIRONMENT: test

    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: uv sync --frozen
      - run: uv run ruff check app tests
      - run: uv run ruff format --check app tests
      - run: uv run mypy app
      - run: uv run alembic upgrade head
      - run: uv run pytest -q -m "not e2e" --cov=app --cov-branch --cov-report=term-missing
```

**NOT YET RUN** in the authoring environment: Docker was available and every command in the job was run locally against PostgreSQL 19.0 and Redis, but there was no GitHub Actions runner, so the workflow itself is unexecuted. Validate the YAML locally before pushing. Points that bite:

- The service publishes `5433:5432`; `DATABASE_URL` must use **5433** on the runner. Inside a job container the name resolves differently; the URL above is for steps running directly on the runner.
- The project's setting is `SECRET_KEY` (`app/core/config.py`), not `JWT_SECRET`. It must satisfy the 32-character minimum and be a throwaway value in CI. Never reuse production secrets; prefer repository/environment secrets for anything real.
- `uv sync --frozen` fails unless `uv.lock` is committed and matches `pyproject.toml`; the lab commits its lockfile.
- `alembic upgrade head` must target the CI database (`ch12_test`), not the default `app` database; the `DATABASE_URL` env var above overrides the default.
- `uv sync --frozen` fails if `pyproject.toml` and `uv.lock` disagree. That is the point: commit both.
- Migrations run **before** tests because the suite drops/creates metadata; the separate migration test proves the chain on a scratch DB.
- Add branch protection so a red `quality` check cannot be merged.

### G.5 Flaky tests

A flaky test is worse than a missing one: it teaches the team to ignore red. Find the cause before quarantining:

| Cause | Evidence | Fix |
|---|---|---|
| Wall-clock/timezone | fails near midnight/UTC edges | inject a clock; freeze time |
| Shared state | passes alone, fails in suite | isolate; reset globals |
| Async race | intermittent timeout | await the condition; avoid sleeps |
| Ordering | set/dict order assumed | sort or compare sets |
| External network | slow CI only | fake the boundary |
| Random data | different data each run | seed when asserting |
| Resource leak | grows over a run | dispose engines, close clients |

Policy: quarantine with an owner and a ticket, run it in a separate non-blocking job, and fix within a week. A quarantine with no owner is a silent deletion.

### G.6 Checkpoint

- [ ] Coverage has a floor and a diff-coverage rule.
- [ ] Ruff, format check, and mypy run in CI, not just locally.
- [ ] Pre-commit is fast enough that nobody bypasses it.
- [ ] CI uses throwaway secrets and a disposable database.
- [ ] Flaky tests have owners, not excuses.

---

## Part H — Code review practice

### H.1 Review is a test of the specification

Tests ask "does the code do what it says?" Review asks **"is this the right thing, safely, and can the next person change it?"** A green suite cannot catch a feature that implements the wrong requirement, leaks another tenant's data, or is unreadable.

### H.2 Four axes

Review in this order; stop at the first blocking problem.

| Axis | Questions | Blocking examples |
|---|---|---|
| **Correctness & requirements** | Does it do what the issue asked, including edge cases? Off-by-one? Empty list? Timezone? | wrong total, missing pagination, breaking status code |
| **Readability & maintainability** | Are names honest? Is structure clear? Is duplication meaningful? Do comments explain *why*? | 200-line function, copy-pasted rules that will drift |
| **Error handling & security** | Input validated? Authorization checked? Secrets logged? Injection? Unsafe deserialization? | SQL injection, IDOR, token in logs, CSV injection |
| **Test coverage** | Do tests assert behaviour, failure paths, and the regression? | only `assert response.status_code == 200` |

### H.3 Blocking comments vs nits

Label the severity. A review that mixes "this leaks data" with "I prefer `tasks` to `data`" trains the author to skim.

```text
BLOCKING: /tasks/export does not filter by owner_id. A member can export
another member's tasks. Add the owner predicate and a test that logs in as
two users.

NIT: Rename `data` to `tasks` for readability. Non-blocking.

QUESTION: Should `limit` default to 50 or 100? The API doc says 50, the code
uses 100. Which is the contract?
```

A good comment is **specific**, **kind**, and **actionable**: point at the line, explain the consequence, and suggest the fix. "This is wrong" is not a review; it is a mood.

### H.4 Responding to feedback

- **Ask** when the comment is unclear: "Do you mean the route or the service?"
- **Clarify** your reasoning with evidence: a spec link, a failing test, a benchmark.
- **Push back with data**, not preference. "The docs require 404 for foreign rows; here is the test" beats "I think 403 is nicer".
- **Resolve** a thread only after the change or an explicit agreement. Do not resolve to make the red dot go away.
- **Thank the reviewer** for the catch that would have shipped; review is unpaid risk reduction.

### H.5 Reviewing AI-generated code

AI-generated patches fail in predictable ways. Checklist:

- [ ] **Claims are verified**: does the code actually call the API it says it calls? Run it.
- [ ] **Secrets**: no keys, tokens, or real credentials in the diff or tests.
- [ ] **Licence/provenance**: copied code is compatible; generated dependencies are appropriate.
- [ ] **Hallucinated APIs**: the function exists in the pinned version, not only in a blog post.
- [ ] **Tests assert behaviour**: generated tests often assert the implementation they just wrote, including its bugs.
- [ ] **Security**: injection, authorization, unsafe deserialization, permissive CORS, debug flags.
- [ ] **Scope**: the patch does what was asked and nothing surprising.
- [ ] **Error paths**: the happy path is polished; failures are often unhandled.

Never merge unreviewed AI output because it "looks right". Looking right is exactly what it is optimised for.

### H.6 The flawed PR (guided exercise)

Review this pull request titled **"Add task export endpoint"**. There are at least eight blocking defects. Write the review before reading the key at the end of this section.

```diff
diff --git a/app/api/v1/tasks.py b/app/api/v1/tasks.py
@@
+import csv
+import io
+import logging
+
+from fastapi import APIRouter, Depends
+from sqlalchemy import text
+from sqlalchemy.orm import Session
+
+from app.api.deps import get_db
+
+router = APIRouter(prefix="/tasks", tags=["tasks"])
+logger = logging.getLogger(__name__)
+
+
+@router.get("/export")
+async def export_tasks(
+    status: str = "all",
+    db: Session = Depends(get_db),
+):
+    logger.info("export requested headers=%s", dict(request.headers))  # noqa
+    query = f"SELECT * FROM tasks WHERE status = '{status}'"
+    try:
+        rows = db.execute(text(query)).fetchall()
+        output = io.StringIO()
+        writer = csv.writer(output)
+        writer.writerow(["id", "title", "owner_email", "status"])
+        for row in rows:
+            writer.writerow([row.id, row.title, row.owner.email, row.status])
+        return {"filename": "tasks.csv", "data": output.getvalue()}
+    except Exception:
+        return {"filename": "tasks.csv", "data": ""}
diff --git a/tests/test_export.py b/tests/test_export.py
@@
+def test_export(client):
+    response = client.get("/api/v1/tasks/export")
+    assert response.status_code == 200
```

Review report format:

```text
Summary: <one paragraph: what the PR does and whether it is safe to merge>
Blocking:
1. <file:line> — <problem> — <consequence> — <fix>
...
Nits:
- ...
Questions:
- ...
Tests I would require before merge:
- ...
Verdict: Request changes / Approve with nits / Approve
```

<details><summary>Review key — do not read before writing your own</summary>

1. **Authorization missing.** Any authenticated member can export **all** tasks, including other tenants' data. Add `owner_id == current_user.id` (or an admin branch) in SQL and a two-user test.
2. **SQL injection.** `status` is interpolated with an f-string into `text()`. Use a bound parameter: `WHERE status = :status` with `{"status": status}`.
3. **No validation of `status`.** `"all"` is not a status; the query will silently return nothing or inject. Validate against the enum and treat `all` explicitly.
4. **Unbounded query.** No limit, no streaming; a large tenant exhausts memory. Stream with a server-side cursor or cap/export asynchronously.
5. **`row.owner.email` triggers N+1** (and may fail if `owner` is unloaded/lazy). Join and select only needed columns.
6. **Broad `except Exception` returns success with empty data.** A database error becomes a silent empty file. Let it raise; handle only expected errors, and return problem details.
7. **Logs request headers**, which include `Authorization` / cookies. Never log credentials. Also `request` is not defined in the signature — this would be a `NameError` (and the `# noqa` hides the linter's objection).
8. **PII in export without a policy.** `owner_email` may be unnecessary; exporting personal data needs a documented purpose and authorization. At minimum, scope and justify it.
9. **CSV injection risk** if titles begin with `=`, `+`, `-`, `@` (covered in Chapter 11). Neutralise on export.
10. **Wrong content type/shape.** A JSON envelope containing CSV is not a file download; use a streaming response with `text/csv` and `Content-Disposition`.
11. **The test asserts only `200`.** It cannot fail for injection, authorization, empty data, or the broad except. Add: a member cannot see another's tasks, a quote in `status` is rejected, a DB error returns 5xx, and a title `=1+1` is neutralised.
12. **Sync `Session` in an `async def` route** blocks the event loop. Use the async session dependency (Chapter 09) or make the route `def`.

Verdict: **Request changes.** The feature may be reasonable; this implementation is not safe.
</details>

### H.7 Checkpoint

- [ ] You reviewed the PR before reading the key.
- [ ] Every blocking comment names the consequence and the fix.
- [ ] Your review separates blocking findings from nits.
- [ ] You can explain why a green test suite does not make this PR safe.

---

## Part I — Project M7: the inherited-codebase lab

You inherit code. Nobody hands you a clean test suite; that is usually why you were hired. The skill is to **make it safe before you make it pretty.**

### I.1 The starting point

Create `labs/inherited-service/legacy.py` with this deliberately awkward module (it is small enough to reason about and bad enough to need tests):

```python
# FILE: labs/inherited-service/legacy.py
import json
from datetime import datetime

TASKS = {}


def add_task(raw):
    data = json.loads(raw)
    task_id = str(len(TASKS) + 1)
    TASKS[task_id] = {
        "id": task_id,
        "title": data["title"],
        "done": data.get("done", False),
        "created": datetime.utcnow().isoformat(),
    }
    return task_id


def complete_task(task_id):
    TASKS[task_id]["done"] = True
    return TASKS[task_id]


def report(prefix=""):
    lines = []
    for task in TASKS.values():
        mark = "x" if task["done"] else " "
        lines.append(f"{prefix}[{mark}] {task['id']} {task['title']}")
    return "\n".join(lines)
```

### I.2 Characterisation tests, not aspiration tests

A characterization test records **what the code does now**, including bugs. You are building a harness, not approving the behaviour.

```python
# FILE: labs/inherited-service/test_legacy.py
import pytest

from legacy import TASKS, add_task, complete_task, report


@pytest.fixture(autouse=True)
def reset_store() -> None:
    TASKS.clear()


def test_add_task_returns_sequential_ids() -> None:
    assert add_task('{"title": "one"}') == "1"
    assert add_task('{"title": "two"}') == "2"


def test_report_format_is_pinned() -> None:
    add_task('{"title": "one"}')
    task_id = add_task('{"title": "two"}')
    complete_task(task_id)
    assert report(prefix="> ") == "> [ ] 1 one\n> [x] 2 two"


def test_missing_title_raises_keyerror() -> None:
    with pytest.raises(KeyError):
        add_task('{"done": true}')
```

**NOT YET RUN** in the authoring environment for this lab path (the directory does not exist yet in the repository); run it after creating the files:

```bash
# RUN IN: Any shell
cd labs/inherited-service
uv run --with pytest pytest -q
```

### I.3 Then refactor behind the tests

Only now change the code. Safe moves, in order:

1. **Extract** the store into a class so the global `TASKS` disappears.
2. **Inject** a clock so timestamps are testable.
3. **Validate** input with a schema, and keep a test that documents the old `KeyError` becoming a `ValidationError` (a deliberate behaviour change, called out in the PR).
4. **Fix** `datetime.utcnow()` (deprecated) to timezone-aware `datetime.now(timezone.utc)`; update the pinned format test.
5. **Keep** the report format byte-for-byte unless a stakeholder approves a change; it is a golden master.

### I.4 Acceptance criteria for M7

- [ ] Characterization tests cover: add, complete, report format, invalid JSON, missing title, unknown id.
- [ ] The suite passes **before** any production-file change.
- [ ] Refactors are small, and each step keeps the suite green.
- [ ] Any intentional behaviour change has its own test and a note in the PR.
- [ ] The final module has no global mutable state; the store is injected.
- [ ] A short `REVIEW.md` explains what you changed, why, and what you deliberately left alone.

### I.5 Checkpoint

- [ ] You wrote tests against unchanged behaviour.
- [ ] You distinguished a refactor from a behaviour change.
- [ ] The legacy report format is pinned or its change is approved.

---

## When to use / when not to

**Use unit tests when:**
- the rule is pure (money, cursors, parsers), or
- you want a precise failure location and a millisecond loop.

**Use integration tests when:**
- a constraint, transaction, session, or dependency override is part of the risk.

**Use contract tests when:**
- a client (mobile, partner, another service) depends on shape and status codes.

**Use property-based tests when:**
- you can state an invariant and the input space is large.

**Use Schemathesis when:**
- you have an OpenAPI schema and want to find unhandled inputs cheaply.

**Use Playwright when:**
- the risk is in the browser: navigation, cookies, JS, file inputs.

**Review code when:**
- correctness, security, and maintainability matter — which is every change that reaches `main`.

**Do not:**
- mock the thing you are trying to test;
- use E2E for a validation message;
- chase 100% coverage as a goal;
- treat a green suite as proof of correctness;
- merge AI output because it looks plausible;
- leave a flaky test unowned.

## Production considerations

- **CI is the contract.** If a check is not in CI, it is a suggestion. Branch protection makes it real.
- **Fast feedback loops.** Separate the unit loop (seconds) from integration (tens of seconds) and E2E (minutes). Give each its own command and, if needed, its own job.
- **Test data hygiene.** Factories and fixtures must never touch production. Namespace test databases; guard destructive setup with an environment check.
- **Secrets in tests.** Use throwaway values and CI secrets; never commit real keys. A test that needs a real provider should be opt-in and skipped by default.
- **Migration testing.** `create_all` is not a migration test. Run Alembic on a scratch database in CI.
- **Coverage trends.** Track the direction per module; a flat total can hide a collapsing critical module.
- **Review latency.** A PR that waits two days for review is a PR that grows. Small PRs and a rotation keep review honest.
- **Test runtime budget.** If the suite takes longer than a coffee break, people stop running it locally. Move slow layers behind markers and jobs.
- **Artifacts.** Keep traces, screenshots, and coverage reports from failures; delete them on a schedule.

## Security notes

- **Test what an attacker would try**: another tenant's id, a forged token, an expired refresh, an oversized body, a crafted CSV.
- **Authorization matrix tests** belong in the suite; a single happy path is not a security test.
- **Never log secrets** in tests or application code; request headers include credentials.
- **Coverage does not equal security.** Explicit negative tests do.
- **Fuzzing is a security tool.** Schemathesis and Hypothesis find parsing and boundary bugs; run them against disposable data.
- **Pin dependencies and scan them** (`pip-audit` / Dependabot). A green test suite on a vulnerable library is still vulnerable.
- **Do not let AI-generated code bypass review**; it is unreviewed code with confident prose.
- **Quarantine, do not silence.** A skipped security test is a control that has been removed.

## Common errors and fixes

### 1. `RuntimeError: Task ... attached to a different loop`

**Symptom:** async tests pass alone, then fail with "attached to a different loop" in the full run.

**Cause:** an async engine or client was created against one event loop and reused under another (for example, a module-level `AsyncClient` and `asyncio.run` per test).

**Fix:** create engines/clients inside the fixture's loop, dispose them at teardown, and avoid module-level async singletons. If you adopt `pytest-asyncio`, choose one loop scope and keep it consistent.

### 2. Tests pass alone and fail together

**Symptom:** `pytest tests/test_x.py` passes; `pytest` fails with duplicate keys or wrong counts.

**Cause:** shared state: a row not truncated, a rate limiter not reset, a fake cache reused, or a mutable session-scoped fixture.

**Fix:** derive the truncate list from `Base.metadata.sorted_tables`, reset global limiters in an autouse fixture, and never store mutable test data at session scope.

### 3. The suite is green but a migration fails

**Symptom:** tests pass; `alembic upgrade head` fails on a fresh database.

**Cause:** tests build tables with `Base.metadata.create_all`, which bypasses the migration chain.

**Fix:** add a CI step that runs `alembic upgrade head` on a scratch database, and a test that downgrades one revision and upgrades again.

### 4. Coverage is 90% but the bug shipped

**Symptom:** high coverage, missing behaviour.

**Cause:** tests execute code without asserting the relevant outcome, or the bug is in an untested branch that happens to be covered by another path.

**Fix:** assert outcomes and failure paths; use branch coverage; add a regression test that fails before the fix. Coverage is a flashlight, not a certificate.

### 5. `fixture 'client' not found`

**Symptom:** pytest cannot resolve a fixture that exists in another file.

**Cause:** fixtures are discovered from `conftest.py` upward, not from sibling test modules.

**Fix:** move the fixture to a `conftest.py` at or above both tests, import via a plugin only when justified, and keep the name identical.

### 6. Playwright times out on a visible element

**Symptom:** `TimeoutError` even though the element is on screen.

**Cause:** the selector matches a hidden duplicate, the app never finished hydrating, or a test used `time.sleep` instead of letting Playwright wait.

**Fix:** use role/label selectors, assert the specific visible element with `expect(...).to_be_visible()`, and check the trace (`playwright show-trace`) before changing the timeout.

### 7. Schemathesis reports a 500

**Symptom:** the fuzzer finds a request that returns `500`.

**Cause:** unexpected input reached an unhandled path (for example, a missing `None` branch or a float into a `Decimal` field).

**Fix:** reproduce the generated request, add a regression test, and return a validated `422` or a handled `4xx` instead of a stack trace. Ignore, do not silence, cases that are genuinely out of contract.

### 8. `uv sync --frozen` fails in CI

**Symptom:** CI cannot install because the lockfile is out of date.

**Cause:** someone changed `pyproject.toml` and did not regenerate `uv.lock`.

**Fix:** run `uv lock`, commit `uv.lock` with the change, and keep `--frozen` in CI. The failure is the guard working.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — A parametrized pricing table (time-box: 30 minutes)

Write `apply_discount` and a parametrized test table covering 0%, 25%, 10% on `19.99`, a 1-cent amount at 50%, 100%, and both invalid boundaries. Add one test that shows why `float` is the wrong type for money.

<details><summary>Hint 1 — direction</summary>
Keep the function pure and use `Decimal`. Put the rounding rule in the function, not in the test. Add the invalid cases in a second parametrized test with `pytest.raises`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. For the float demonstration, compute `0.1 + 0.2 == 0.3` and show it is `False`; then show the `Decimal` equivalent is `True`.
</details>

<details><summary>Full solution</summary>

```python
# FILE: app/services/pricing.py
from decimal import ROUND_HALF_UP, Decimal


def apply_discount(amount: Decimal, percent: int) -> Decimal:
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    factor = (Decimal(100) - Decimal(percent)) / Decimal(100)
    return (amount * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

```python
# FILE: tests/unit/test_pricing.py
from decimal import Decimal

import pytest

from app.services.pricing import apply_discount


@pytest.mark.parametrize(
    ("amount", "percent", "expected"),
    [
        ("100.00", 0, "100.00"),
        ("100.00", 25, "75.00"),
        ("19.99", 10, "17.99"),
        ("0.01", 50, "0.01"),
        ("100.00", 100, "0.00"),
    ],
)
def test_discount_table(amount: str, percent: int, expected: str) -> None:
    assert apply_discount(Decimal(amount), percent) == Decimal(expected)


@pytest.mark.parametrize("percent", [-1, 101])
def test_rejects_out_of_range(percent: int) -> None:
    with pytest.raises(ValueError):
        apply_discount(Decimal("10.00"), percent)


def test_float_is_the_wrong_type_for_money() -> None:
    assert 0.1 + 0.2 != 0.3
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
```

**Expected output:** `6 passed` for this file.

**Common wrong turns:** rounding inside the test instead of the function (then production and tests disagree), asserting `0.005` rounds to `0.00` under `ROUND_HALF_UP` (it does not), and testing the message string so a copy edit breaks the suite.
</details>

### Exercise 2 — A property for the pagination cursor (time-box: 40 minutes)

Write `encode_cursor(created_at, id) -> str` and `decode_cursor(cursor) -> (datetime, UUID)`. Use Hypothesis to prove decode(encode(x)) reconstructs the same pair for valid inputs, and that a truncated cursor raises a `ValueError`.

<details><summary>Hint 1 — direction</summary>
Encode as URL-safe base64 of a compact JSON or a `timestamp:id` string. Generate timezone-aware datetimes with `st.datetimes(timezones=st.just(timezone.utc))` and UUIDs with `st.uuids()`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Round-trip properties are the easiest high-value Hypothesis tests. Also assert the cursor is printable/URL-safe (`set(cursor) <= set(string.ascii_letters + string.digits + "-_=")`), and that decoding random garbage never crashes with something other than `ValueError`.
</details>

<details><summary>Full solution</summary>

```python
# FILE: app/services/cursor.py
import base64
import json
from datetime import datetime, timezone
from uuid import UUID


def encode_cursor(created_at: datetime, id: UUID) -> str:
    raw = json.dumps([created_at.isoformat(), str(id)]).encode()
    return base64.urlsafe_b64encode(raw).decode()


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode())
        created, id_text = json.loads(raw)
        created_at = datetime.fromisoformat(created)
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("invalid cursor") from exc
    if created_at.tzinfo is None:
        raise ValueError("cursor must be timezone-aware")
    return created_at, UUID(id_text)
```

```python
# FILE: tests/unit/test_cursor.py
import string
from datetime import timezone

import pytest
from hypothesis import given, strategies as st

from app.services.cursor import decode_cursor, encode_cursor


@given(
    created_at=st.datetimes(timezones=st.just(timezone.utc)),
    id=st.uuids(),
)
def test_round_trip(created_at, id) -> None:
    decoded_at, decoded_id = decode_cursor(encode_cursor(created_at, id))
    assert decoded_at == created_at
    assert decoded_id == id


@given(text=st.text(min_size=1))
def test_garbage_raises_value_error(text: str) -> None:
    try:
        decode_cursor(text)
    except ValueError:
        return
    raise AssertionError("garbage decoded without a ValueError")


@given(
    created_at=st.datetimes(timezones=st.just(timezone.utc)),
    id=st.uuids(),
)
def test_cursor_is_url_safe(created_at, id) -> None:
    cursor = encode_cursor(created_at, id)
    assert set(cursor) <= set(string.ascii_letters + string.digits + "-_=")
```

**Expected output:** all round-trip and garbage cases pass; Hypothesis will find no counterexample.

**Common wrong turns:** using naive datetimes (ISO strings lose the timezone), raising `binascii.Error` instead of `ValueError` (the API layer expects one error type), and asserting a specific cursor string (it encodes time, so it is not stable).
</details>

### Exercise 3 — Isolate a test against the database without leaking rows (time-box: 50 minutes)

Add a `tests/test_isolation.py` proving that two tests cannot see each other's tasks, using the existing `client` fixture and a factory. Then break it on purpose by adding a table to the metadata and confirm the derived truncate list still cleans it.

<details><summary>Hint 1 — direction</summary>
The existing `clean_tables` fixture truncates a hard-coded list. First write the two leaking tests, then replace the list with one derived from `Base.metadata.sorted_tables`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `reversed(Base.metadata.sorted_tables)` to satisfy foreign keys, quote identifiers with `"` to be safe, and append `RESTART IDENTITY CASCADE`. Skip Alembic's `alembic_version` table if it is in metadata (it usually is not).
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/conftest.py (replacement for the truncate block)
@pytest.fixture(autouse=True)
def clean_tables() -> Generator[None, None, None]:
    login_limiter.reset()
    yield
    tables = ", ".join(
        f'"{table.name}"' for table in reversed(Base.metadata.sorted_tables)
    )
    with test_engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    login_limiter.reset()
```

```python
# FILE: tests/test_isolation.py
from decimal import Decimal

from sqlalchemy import text

from tests.conftest import sync_session_factory
from tests.factories import make_task, make_user


def test_first_test_creates_a_task() -> None:
    with sync_session_factory() as db:
        user = make_user(db)
        make_task(db, owner=user)
        count = db.execute(text("SELECT count(*) FROM tasks")).scalar_one()
        assert count == 1


def test_second_test_starts_empty() -> None:
    with sync_session_factory() as db:
        count = db.execute(text("SELECT count(*) FROM tasks")).scalar_one()
        assert count == 0
```

**Expected output:** both pass in either order; the count is `1` then `0`. Add a temporary model to `app/models` and confirm the derived list truncates it too (then remove it).

**Common wrong turns:** truncating in `Base.metadata.sorted_tables` order and hitting a foreign key (use reversed + `CASCADE`), forgetting `RESTART IDENTITY` so id-based assertions drift, and relying on the fixture **ordering** instead of isolation.
</details>

### Exercise 4 — Fake the boundary for an upload test (time-box: 40 minutes)

Write a test that uploads a valid 1×1 PNG and asserts: `201`, the response has no bytes, the object exists in storage, and a second upload with a renamed executable gets `400`. Use the storage fake already wired into `app.state`.

<details><summary>Hint 1 — direction</summary>
Use the existing `client` fixture and `tmp_path`. The file must be `multipart/form-data`, and the content type must match the magic bytes. Read the stored object through the storage abstraction (`path_for` for the local test storage), not by guessing a filesystem path.
</details>

<details><summary>Hint 2 — specific approach</summary>
Send `files={"file": ("tiny.png", png_bytes, "image/png")}`. For the spoof, send the same headers with `b"MZ"` bytes (an executable) and assert `400`. Assert that the JSON response contains metadata only, and then `storage.open(key)` returns the same bytes.
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/test_uploads_fake.py
import base64

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def test_small_png_is_stored_without_bytes_in_the_response(client) -> None:
    response = client.post(
        "/api/v1/attachments",
        files={"file": ("tiny.png", PNG, "image/png")},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert "content" not in body
    stored = client.app.state.storage.path_for(body["key"]).read_bytes()
    assert stored == PNG


def test_renamed_executable_is_rejected(client) -> None:
    response = client.post(
        "/api/v1/attachments",
        files={"file": ("photo.png", b"MZ\x90\x00fake", "image/png")},
    )
    assert response.status_code == 400
```

**Expected output:** two passing tests; the stored bytes equal the uploaded PNG. **NOT YET RUN** here (needs the database and test app). If your storage API names the method `open`/`get`, use that name; the assertion is about bytes, not the method.

**Common wrong turns:** asserting the file exists on disk when the test fakes object storage, trusting the declared content type (the second test exists to catch that), and using a real 5 MB fixture where 70 bytes prove the same rule.
</details>

### Exercise 5 — Add a contract test and fuzz the app (time-box: 50 minutes)

Add a contract test for the problem-details error shape. Then run Schemathesis against a disposable instance and add one regression test for the first `500` you find.

<details><summary>Hint 1 — direction</summary>
The problem-details handler is installed in `app/api/errors.py`. Assert the content type and the required keys for a `404`. For Schemathesis, start Uvicorn on a spare port and run it against `/openapi.json`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Run `uv run schemathesis run http://127.0.0.1:8012/openapi.json --checks all` (or `st run` on newer CLIs). Exclude destructive endpoints or use a disposable database. Turn the first `500` into a minimal `client` test with the generated method/path/body.
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/contract/test_contract.py
from fastapi.testclient import TestClient


def test_missing_task_returns_problem_details(client: TestClient) -> None:
    response = client.get(
        "/api/v1/tasks/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404
    assert response.headers["content-type"].startswith(
        "application/problem+json"
    )
    body = response.json()
    assert {"type", "title", "status", "detail"} <= body.keys()
```

```bash
# RUN IN: Any shell (disposable database)
uv run uvicorn app.main:app --port 8012
# second terminal
uv run schemathesis run http://127.0.0.1:8012/openapi.json --checks all
```

**Expected output:** Schemathesis prints generated cases and a summary; zero failures means no unhandled input was found in that run. Any `500` becomes a new test:

```python
def test_generated_bad_body_returns_422(client: TestClient) -> None:
    response = client.post("/api/v1/tasks", json={"title": None})
    assert response.status_code == 422
```

**Common wrong turns:** fuzzing production (never), treating a `4xx` as a failure (it is the app correctly rejecting input), and pasting flags from an old Schemathesis version without checking `--help`.
</details>

### Exercise 6 — One Playwright journey (time-box: 60 minutes)

Add a browser test for register → login → create task → see it in the list. Use role/label selectors and capture a trace on failure.

<details><summary>Hint 1 — direction</summary>
Start the app, set `base_url`, and use the `page` fixture. Use a unique email per run so the test is repeatable. Do not `sleep`; use `expect` to wait for the task row.
</details>

<details><summary>Hint 2 — specific approach</summary>
`page.get_by_label("Email")`, `page.get_by_role("button", name="Create task")`, and `expect(page.get_by_text(title)).to_be_visible()`. Run with `--tracing retain-on-failure`.
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/e2e/test_task_flow.py
from uuid import uuid4

from playwright.sync_api import Page, expect


def test_register_login_and_create_task(page: Page) -> None:
    email = f"e2e-{uuid4().hex}@example.com"
    page.goto("/register")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Display name").fill("E2E User")
    page.get_by_label("Password").fill("correct-horse-battery-1")
    page.get_by_role("button", name="Register").click()

    page.goto("/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill("correct-horse-battery-1")
    page.get_by_role("button", name="Sign in").click()

    page.get_by_role("link", name="Tasks").click()
    title = f"E2E task {uuid4().hex[:8]}"
    page.get_by_label("Title").fill(title)
    page.get_by_role("button", name="Create task").click()
    expect(page.get_by_text(title)).to_be_visible()
```

```bash
# RUN IN: Any shell (server running)
uv run pytest tests/e2e -q --tracing retain-on-failure --screenshot only-on-failure
```

**Expected output:** `1 passed`. On failure, open `playwright show-trace <trace.zip>` and read the DOM snapshot at the failing step. **NOT YET RUN** in the authoring environment.

**Common wrong turns:** reusing a fixed email (fails on the second run), asserting a CSS class instead of visible text, and increasing the timeout instead of fixing the wait.
</details>

### Exercise 7 — Review a deliberately flawed PR (time-box: 45 minutes)

Write the full review report for the flawed export PR in Part H.6. Use the four axes and label blocking findings versus nits.

<details><summary>Hint 1 — direction</summary>
Start with the security boundary: who is allowed to export what? Then read the query construction and the error handling. Finally read the test and ask what it would fail for.
</details>

<details><summary>Hint 2 — specific approach</summary>
Look for: missing owner filter, f-string SQL, undefined `request`, broad `except`, header logging, N+1, unbounded result, CSV injection, wrong response type, and a test that asserts only `200`.
</details>

<details><summary>Full solution</summary>
Use the review key in Part H.6 as the model. A passing report:

- States a one-paragraph summary and a **Request changes** verdict.
- Lists at least eight blocking findings with file/line, consequence, and a concrete fix.
- Separates nits (naming, formatting) from blockers.
- Includes required tests: two-user authorization, injection rejection, failure-path status, CSV neutralisation.
- Avoids personal language; critiques the code, not the author.

**Expected output:** a review document a maintainer could act on without asking a follow-up question.

**Common wrong turns:** only listing style nits, saying "use parameterized queries" without naming the line, and approving because the test is green.
</details>

## Active recall

Answer before opening the details.

<details><summary>1. What does each layer of the test pyramid prove?</summary>
Unit proves one rule cheaply; integration proves components agree (API, DB, wiring); contract proves the promised interface; E2E proves a user journey; smoke proves a deployment answers. Use the cheapest layer that can fail for the risk.
</details>

<details><summary>2. Why is `Decimal` used for money instead of `float`?</summary>
Binary floating point cannot represent most decimal fractions exactly, so sums and rounding drift. `Decimal` matches the exact `NUMERIC` semantics used in the database.
</details>

<details><summary>3. What is the difference between a fixture and a factory?</summary>
A fixture is dependency-injected setup for a test. A factory is a helper called inside a test to build a valid object with targeted overrides. Factories scale better when many tests need slightly different rows.
</details>

<details><summary>4. Why does the lab truncate instead of wrapping tests in a rollback?</summary>
The code under test commits, and the suite mixes a sync `TestClient` with async sessions. Truncation is predictable and simple. Rollback is faster but needs careful transaction/savepoint handling.
</details>

<details><summary>5. What is the maintenance trap in a hard-coded truncate list?</summary>
A new table can be forgotten, so rows leak between tests and produce order-dependent failures. Derive the list from metadata or add a test that verifies it.
</details>

<details><summary>6. Why is `Base.metadata.create_all` not a migration test?</summary>
It builds the schema from the current models, bypassing the Alembic revision chain. A broken migration can still leave a green suite. Run `alembic upgrade head` separately.
</details>

<details><summary>7. When should you use a fake instead of a mock?</summary>
When the dependency is small and stateful (Redis, storage). A fake exercises real logic; a mock only records calls and can make a broken interaction look fine.
</details>

<details><summary>8. What does a contract test protect?</summary>
The observable interface clients depend on: paths, methods, status codes, required fields, and error shape. It does not protect internal implementation details.
</details>

<details><summary>9. What is a property-based test?</summary>
A test that asserts an invariant over a generated input space. Hypothesis searches for counterexamples and shrinks a failure to a minimal case.
</details>

<details><summary>10. What does shrinking give you?</summary>
A smaller, easier-to-debug failing input. It shortens the distance between "something is wrong" and "here is the smallest input that proves it".
</details>

<details><summary>11. Why not chase 100% coverage?</summary>
Coverage measures execution, not assertions or correctness. The last few percent are often unreachable branches; effort is better spent on failure-path and negative tests.
</details>

<details><summary>12. What is diff coverage and why use it?</summary>
Coverage of the lines changed in a PR. It stops new, untested code from hiding behind a high historical total.
</details>

<details><summary>13. Name three causes of flaky tests and a fix for each.</summary>
Time (inject/freeze a clock), shared state (isolate and reset), async races (await conditions, no sleeps), random ordering (sort or compare sets), external network (fake the boundary).
</details>

<details><summary>14. What makes a review comment actionable?</summary>
It names the location, the problem and its consequence, and a concrete fix; it separates blocking findings from nits and critiques the code, not the author.
</details>

<details><summary>15. What extra checks apply to AI-generated code?</summary>
Verify the APIs exist, check secrets and licences, confirm tests assert behaviour rather than the implementation's bugs, review security and scope, and never merge unreviewed.
</details>

<details><summary>16. Explain testing to a child <span aria-hidden="true">🧸</span></summary>
Before you ride a bike down a new hill, you practice on the flat part and have someone watch. The small checks are like training wheels: they catch you quickly. A grown-up watching is the code review: another pair of eyes for the thing you did not notice. The goal is to have fun without breaking anything.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Run the pure pricing suite; explain parametrize and the rounding boundary aloud. |
| **Day 3** | Write one integration test with a factory; break the truncate list and observe the failure. |
| **Day 7** | Add a contract test for problem details; run Schemathesis once on a disposable app. |
| **Day 14** | Write a Hypothesis property for a parser or cursor; read a shrink example. |
| **Day 30** | Review a real PR in your repository using the four axes; label every comment blocking or nit. |
| **Day 60** | Do M7 end to end: characterize, refactor, and write `REVIEW.md` explaining the changes. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 12-001 | Test pyramid | Many fast unit tests, fewer integration, very few E2E |
| 12-002 | Fixture | pytest-injected setup/teardown for a test |
| 12-003 | Fixture scope | How often a fixture is created: function/class/module/session |
| 12-004 | Parametrize | Run one test body over a table of inputs |
| 12-005 | Arrange–Act–Assert | The three phases of a clear test |
| 12-006 | Test double | A stand-in for a real dependency; a fake is a small working one |
| 12-007 | Four review axes | Correctness/requirements, readability/maintainability, error handling/security, test coverage |
| 12-008 | Factory | Helper that builds valid objects with overrides |
| 12-009 | Characterization test / golden master | Records current behaviour; a golden master compares saved real output byte-for-byte |
| 12-010 | Blocking comment vs nit | Blocking must be fixed before merge (e.g. injection); a nit is optional |
| 12-011 | Property-based test | Asserts an invariant over generated inputs |
| 12-012 | Shrinking | Reducing a failing input to a minimal case |
| 12-013 | Flaky test | Passes and fails without a code change |
| 12-014 | Coverage | Which lines/branches tests executed |
| 12-015 | Diff coverage | Coverage of lines changed in a PR |
| 12-016 | Contract test | Guards the interface clients rely on |
| 12-017 | Schemathesis | Generates requests from an OpenAPI schema |
| 12-018 | Playwright | Browser automation for real user flows |
| 12-019 | SQL injection | Untrusted input changing the shape of a query |
| 12-020 | IDOR | Reading another user's object by guessing its id |

Deck export: [`book/revision/12-testing-code-quality.tsv`](revision/12-testing-code-quality.tsv).

## Quick reference

### Commands

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
docker compose up -d db redis
uv run pytest -q -m "not e2e"
uv run pytest tests/unit -q
uv run pytest -q --cov=app --cov-report=term-missing --cov-branch
uv run pytest tests/e2e -q --tracing retain-on-failure
uv run ruff check app tests
uv run ruff format --check app tests
uv run mypy app
uv run alembic upgrade head
uv run alembic check
uv run pre-commit run --all-files
```

### Choosing a layer

| Risk | Cheapest layer |
|---|---|
| rounding or cursor math | unit |
| missing `NOT NULL`, row ownership | integration |
| status code/error shape for clients | contract |
| dependency failure (Redis, SMTP) | integration with a fake at the seam |
| browser flow, cookies, file input | E2E |
| deployment answers and reaches the DB | smoke |

### Review checklist

- [ ] Implements the issue, including edge cases.
- [ ] Names and structure are clear; duplication is justified.
- [ ] Inputs validated; authorization checked; no injection or secret logging.
- [ ] Tests assert behaviour, failure paths, and the regression.
- [ ] Blocking vs nit is labelled.
- [ ] For AI output: verified APIs, secrets, licences, scope, error paths.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [pytest — Fixtures](https://docs.pytest.org/en/stable/explanation/fixtures.html) | Fixture scope and composition | The core of the suite | 🟢 |
| [pytest — Parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html) | Table-driven tests | One body, many cases | 🟢 |
| [FastAPI — Testing](https://fastapi.tiangolo.com/tutorial/testing/) | `TestClient` basics | The API layer | 🟢 |
| [Starlette — TestClient](https://starlette.dev/testclient/) | Lifespan and client behaviour | Why `with` matters | 🟢 |
| [SQLAlchemy — Transactions](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html) | Session/transaction control | Test-database strategies | 🟡 |
| [Hypothesis](https://hypothesis.readthedocs.io/) | Property-based testing | Invariants and shrinking | 🟡 |
| [Schemathesis](https://schemathesis.readthedocs.io/) | OpenAPI fuzzing | Finds unhandled input | 🟡 |
| [Playwright for Python](https://playwright.dev/python/) | Browser automation | The E2E layer | 🟢 |
| [pytest-playwright](https://pytest-playwright.readthedocs.io/) | The pytest integration | `page` and artifacts | 🟢 |
| [Coverage.py](https://coverage.readthedocs.io/) | Branch coverage and reports | Reading a report honestly | 🟢 |
| [Ruff](https://docs.astral.sh/ruff/) | Lint and format | Fast quality gate | 🟢 |
| [mypy](https://mypy.readthedocs.io/) | Static typing | Contract checking in code | 🟡 |
| [pre-commit](https://pre-commit.com/) | Local hooks | Fast feedback | 🟢 |
| [GitHub Actions — Services](https://docs.github.com/en/actions/using-containerized-services) | Postgres/Redis service containers | CI integration tests | 🟡 |
| [OWASP — SQL Injection](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) | Injection and parameterisation | The review key | 🟢 |
| [OWASP — Code Review Guide](https://owasp.org/www-project-code-review-guide/) | Security-focused review | The four axes | 🟡 |
| [Google — Code Review](https://google.github.io/eng-practices/review/) | Review culture and comments | Constructive feedback | 🟢 |
| [testcontainers-python](https://testcontainers-python.readthedocs.io/) | Disposable databases in tests | The strongest isolation | 🟡 |
| [pytest-asyncio](https://pytest-asyncio.readthedocs.io/) | Async fixtures and tests | When `asyncio.run` is not enough | 🟡 |
| [testdriven.io — Testing FastAPI](https://testdriven.io/blog/fastapi-crud/) | A worked example | Another perspective | 🟢 |

## Next

Chapter 13 takes the tested code to production: multi-stage Docker builds, Nginx and HTTPS, GitHub Actions from test to deploy, expand/contract migrations with zero downtime, graceful shutdown, feature flags, and blue-green/rolling releases. Every gate you built here becomes the thing that decides whether a deploy is allowed.
