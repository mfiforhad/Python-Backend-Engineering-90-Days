# 08.7 — Test the Security Features

Build authentication test fixtures and verify security-sensitive behavior with automated tests.

## Part E — Test the security features

Authentication bugs are security bugs. The suite grows from 21 to 39 tests: 17 integration tests in `tests/test_auth.py`, one bcrypt-compatibility test in `tests/test_security.py`, plus the Chapter 06/07 tests that now run as an authenticated administrator.

If the suite fails with `database "ch06_test" does not exist`, create it once, exactly as in Chapter 06:

```bash
docker compose exec db psql -U app -d postgres -c "CREATE DATABASE ch06_test;"
```

The shared fixture changes shape. `client` is an **admin** so old task tests keep working; the new auth tests replace the header with a member token when they need one:

```python
# tests/conftest.py (authentication additions; keep the Chapter 06/07 imports)
TEST_PASSWORD = "correct-horse-battery-1"
ADMIN_EMAIL = "admin@example.com"


@pytest.fixture(scope="session", autouse=True)
def create_schema() -> Generator[None, None, None]:
    Base.metadata.drop_all(test_engine)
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
                "TRUNCATE audit_logs, refresh_tokens, action_tokens, jobs, "
                "idempotency_records, comments, tasks, users RESTART IDENTITY CASCADE"
            )
        )
    login_limiter.reset()


def _install_db_override(session: Session) -> None:
    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    admin = User(
        email=ADMIN_EMAIL,
        hashed_password=hash_password(TEST_PASSWORD),
        display_name="Admin",
        full_name="Test Administrator",
        role="admin",
        is_verified=True,
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()

    _install_db_override(db_session)
    with TestClient(app) as test_client:
        app.state.session_factory = TestingSessionLocal
        login = test_client.post(
            "/api/v1/auth/login",
            json={"email": ADMIN_EMAIL, "password": TEST_PASSWORD},
        )
        assert login.status_code == 200, login.text
        test_client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
        yield test_client
    app.dependency_overrides.clear()
```

The tests read the verification link from a monkeypatched outbox, so no mail server is required:

```python
# tests/test_auth.py
import re
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

PASSWORD = "correct-horse-battery-1"
TOKEN_PATTERN = re.compile(r"token=([A-Za-z0-9_\-]+)")


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    sent: list[dict[str, str]] = []

    def fake_send(settings, to: str, subject: str, body: str) -> None:
        sent.append({"to": to, "subject": subject, "body": body})

    monkeypatch.setattr("app.api.v1.auth.send_email", fake_send)
    return sent


def extract_token(body: str) -> str:
    match = TOKEN_PATTERN.search(body)
    assert match is not None, body
    return match.group(1)


def register(client: TestClient, outbox: list[dict[str, str]], email: str) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": email.split("@")[0].title(), "password": PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, email: str, password: str = PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def register_verified(client: TestClient, outbox: list[dict[str, str]], email: str) -> None:
    register(client, outbox, email)
    verification = extract_token(outbox[-1]["body"])
    assert client.post("/api/v1/auth/verify-email", json={"token": verification}).status_code == 200


@contextmanager
def bearer(client: TestClient, token: str) -> Iterator[None]:
    previous = client.headers.get("Authorization")
    client.headers["Authorization"] = f"Bearer {token}"
    try:
        yield
    finally:
        if previous is None:
            client.headers.pop("Authorization", None)
        else:
            client.headers["Authorization"] = previous


def test_register_returns_unverified_user_and_sends_email(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    body = register(client, outbox, "ada@example.com")

    assert body["email"] == "ada@example.com"
    assert body["role"] == "member"
    assert body["is_verified"] is False
    assert "password" not in body
    assert "hashed_password" not in body
    assert outbox[-1]["to"] == "ada@example.com"
    assert "token=" in outbox[-1]["body"]


def test_login_requires_verified_email(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register(client, outbox, "ada@example.com")

    response = login(client, "ada@example.com")

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


def test_verification_token_is_single_use(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register(client, outbox, "ada@example.com")
    token = extract_token(outbox[-1]["body"])

    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 400
    assert login(client, "ada@example.com").status_code == 200
```

The refresh test proves rotation and reuse detection:

```python
def test_refresh_rotation_detects_reuse(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register_verified(client, outbox, "ada@example.com")
    assert login(client, "ada@example.com").status_code == 200
    old_refresh = client.cookies.get("refresh_token")
    assert old_refresh

    rotated = client.post("/api/v1/auth/refresh")

    assert rotated.status_code == 200
    assert rotated.json()["access_token"]
    assert client.cookies.get("refresh_token") != old_refresh

    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401
    assert "reuse" in reuse.json()["detail"].lower()
    assert client.post("/api/v1/auth/refresh").status_code == 401
```

The authorization test proves the IDOR fix without trusting the helper:

```python
def test_object_level_authorization_hides_other_tasks(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register_verified(client, outbox, "ada@example.com")
    member = login(client, "ada@example.com").json()["access_token"]
    admin_id = client.get("/api/v1/auth/me").json()["id"]

    created = client.post(
        "/api/v1/tasks",
        json={"owner_id": admin_id, "title": "Admin only"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    with bearer(client, member):
        hidden = client.get(f"/api/v1/tasks/{task_id}")
        forbidden_owner = client.post(
            "/api/v1/tasks",
            json={"owner_id": admin_id, "title": "Not mine"},
        )

    assert hidden.status_code == 404
    assert forbidden_owner.status_code == 403
```

Run the full suite and the type/lint checks:

```bash
uv run pytest -q
uv run ruff check app tests
uv run mypy app
```

Expected:

```text
.......................................                                   [100%]
39 passed, 1 warning in 48.14s
All checks passed!
Success: no issues found in 44 source files
```

The warning repeats the Starlette `httpx2` deprecation from Chapters 06 and 07. It does not affect the API.
