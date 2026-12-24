# 12.3 — Testing Database Applications

Choose database isolation strategies, build factories and fakes, and avoid common state-leakage traps.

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
