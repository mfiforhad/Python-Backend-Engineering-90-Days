# 05.6 — Pydantic Schemas and Database Tests

Introduce validation schemas and test the database layer with pytest.

## Part F — Pydantic schemas and just-in-time tests

### F.1 Schemas (preview for Chapter 06)

Pydantic models validate and shape data at the API edge. Chapter 05 only needs a preview; Chapter 06 uses them heavily.

`app/schemas/task.py`:

```python
"""Pydantic schemas for Task. Used in Chapter 06 (FastAPI Fundamentals)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TaskBase(BaseModel):
    title: str | None = None
    description: str | None = None


class TaskCreate(TaskBase):
    title: str


class TaskUpdate(TaskBase):
    status: str | None = None


class TaskRead(TaskBase):
    id: UUID
    owner_id: UUID
    title: str
    status: str
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
```

`model_config = ConfigDict(from_attributes=True)` lets Pydantic read a SQLAlchemy object's attributes directly. Try it:

```bash
uv run python -c "from app.schemas.task import TaskCreate; print(TaskCreate(title='test').model_dump())"
```

`EXPECTED:`

```text
{'title': 'test', 'description': None}
```

### F.2 pytest basics — verify the database layer

A just-in-time introduction: enough `pytest` to prove models and migrations behave. The key trick is **one transaction per test, rolled back at the end**, so tests never pollute each other.

`tests/conftest.py`:

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(settings.database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def db_session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
```

`tests/test_models.py`:

```python
from uuid import uuid4

from sqlalchemy import func, select

from app.models import User


def test_create_user_rolls_back(db_session):
    user = User(id=uuid4(), email="rollback@example.com", hashed_password="x",
                display_name="Rollback", is_active=True)
    db_session.add(user)
    db_session.flush()
    assert db_session.get(User, user.id) is not None


def test_user_from_previous_test_is_gone(db_session):
    count = db_session.execute(
        select(func.count()).select_from(User).where(User.email == "rollback@example.com")
    ).scalar_one()
    assert count == 0
```

Run them:

```bash
uv run pytest tests/ -v
```

`EXPECTED` — the second test passes because the first was rolled back:

```text
tests/test_models.py::test_create_user_rolls_back PASSED                 [ 50%]
tests/test_models.py::test_user_from_previous_test_is_gone PASSED        [100%]
```

That second test passing is the proof that the rollback fixture works.

### Checkpoint F

- [ ] `TaskCreate(title='test')` round-trips through `model_dump()`.
- [ ] `uv run pytest tests/ -v` shows 2 passed.
- [ ] You can explain why the second test sees zero rows.
- [ ] `uv run ruff check app tests` and `uv run mypy app` both pass.

### Active recall — Part F

**Basic (5)**
1. What does Pydantic do?
2. What does `from_attributes=True` enable?
3. What is a pytest fixture?
4. What does `yield` inside a fixture let you do?
5. Why roll back after each test?

**Conceptual (5)**
6. Why use separate `Create`/`Update`/`Read` schemas instead of one?
7. Why is a per-test transaction rollback better than recreating the DB each test?
8. Why preview schemas in this chapter instead of teaching them fully?
9. What is the difference between a schema and a model?
10. Why is a passing "previous test is gone" test meaningful?

**Coding (3)**
11. Write a `UserRead` schema with `id`, `email`, `created_at`.
12. Write a fixture that yields a session and rolls back on teardown.
13. Write a test asserting a freshly created task has a `status` of `"todo"`.

**Real-world scenario (2)**
14. Tests pass locally but fail on CI because they share a database. What fixture design fixes it?
15. An API returns `500` when a field is missing. How do Pydantic schemas move that to a clean `422`?

**Explain it to a child (1)**
16. How would you explain what a test fixture does to a 10-year-old?

### Production considerations — Part F

- Validate all input at the boundary with Pydantic; trust nothing from the network.
- Keep test databases isolated; never run tests against production.
- Prefer transactional tests (fast, isolated) over truncate-and-recreate for unit/integration scope.

### Security notes — Part F

- Never return `hashed_password` in a `Read` schema — expose only safe fields.
- Validate and constrain lengths/types to reject malformed input early.
- Tests should use fake data; never commit real user data.

---
