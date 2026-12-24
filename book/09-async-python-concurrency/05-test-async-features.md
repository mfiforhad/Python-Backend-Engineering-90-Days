# 09.5 — Test Async Features

Run the async test suite, static checks, a live async server, and concurrency-focused regression tests.

## Part E — Test the async features

### E.1 Run the whole suite

```bash
cd projects/backend-journey/task-api
uv run pytest -q
```

Expected:

```text
.........................................                                [100%]
41 passed, 1 warning in 38.42s
```

The warning is the Starlette `httpx2` deprecation seen since Chapter 06. It does not affect the API.

### E.2 Static checks

```bash
uv run ruff check app tests
uv run mypy app tests
```

Expected:

```text
All checks passed!
Success: no issues found in 54 source files
```

### E.3 Live async server

```bash
uv run uvicorn app.main:app --reload --port 8000
```

In another terminal:

```bash
curl -sS http://127.0.0.1:8000/api/v1/health
curl -sS http://127.0.0.1:8000/version
```

Expected:

```json
{"status":"ok","environment":"development","version":"1.3.0"}
{"version":"1.3.0"}
```

The health route performs `await db.execute(text("SELECT 1"))`, so a successful response proves the async engine, asyncpg, and the event loop are working together.

### E.4 The new concurrency tests

`tests/test_async.py` contains two tests:

- `test_integration_fan_out_runs_concurrently` calls the service directly with a mocked transport and asserts the elapsed time is consistent with concurrent execution.
- `test_integration_timeout_becomes_a_partial_failure` drives the authenticated endpoint, makes payments slow, and asserts a per-service timeout without failing the whole response.

Run just those:

```bash
uv run pytest -q tests/test_async.py
```

Expected:

```text
2 passed, 1 warning
```

### E.5 Migration check

```bash
uv run alembic current
uv run alembic history --verbose | head -20
```

Expected current revision:

```text
5a1c9e7d2b30 (head)
```

### Checkpoint E

- `41 passed`.
- Ruff and mypy are clean.
- The live health route returns `200` through asyncpg.
- The timeout test reports a partial failure, not a 500.
- Alembic is on the timezone-aware migration.
