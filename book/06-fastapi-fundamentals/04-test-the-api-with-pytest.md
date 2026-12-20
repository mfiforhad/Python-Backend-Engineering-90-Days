# 06.4 — Test the API with pytest

Set up an isolated test database, build fixtures, and test API behavior with pytest.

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
