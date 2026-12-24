# 12.4 — API, Async, and Contract Tests

Test FastAPI lifespan and authenticated clients, async endpoints, API contracts, and generated test cases.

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
