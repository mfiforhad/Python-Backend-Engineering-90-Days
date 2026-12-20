# 12.1 — Test Strategy and Inventory

> **You are here:** Stage 4 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](../10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) → **12 Testing & Code Quality** → 13 Deployment & DevOps
>
> **Roadmap reference:** [Part 12 — Testing and Code Quality](../../archive/Python-Backend-Engineering-90-Days.md#part-12-testing-and-code-quality)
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
