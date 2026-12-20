# 05.4 — Querying and Performance

Query relational data with SQLAlchemy, avoid N+1 loading, choose loader strategies, and implement keyset pagination.

## Part D — Query like it's 2.0

### D.1 Seed deterministic data

`app/seed.py` inserts a fixed dataset (3 users, 5 tasks, 4 comments) with stable UUIDs so every run produces the same output:

```python
from uuid import UUID

from sqlalchemy import text

from app.db.session import SessionLocal
from app.models import Comment, Task, User

USERS = [
    ("11111111-1111-1111-1111-111111111111", "alice@example.com", "Alice Johnson"),
    ("22222222-2222-2222-2222-222222222222", "bob@example.com", "Bob Smith"),
    ("33333333-3333-3333-3333-333333333333", "carol@example.com", "Carol Lee"),
]

TASKS = [
    ("a0000000-0000-0000-0000-000000000001", "11111111-1111-1111-1111-111111111111", "Write release notes", "Draft the v1.0 notes", "todo"),
    ("a0000000-0000-0000-0000-000000000002", "11111111-1111-1111-1111-111111111111", "Fix login bug", "Session expires too early", "in_progress"),
    ("a0000000-0000-0000-0000-000000000003", "22222222-2222-2222-2222-222222222222", "Review pricing page", "Check copy and layout", "todo"),
    ("a0000000-0000-0000-0000-000000000004", "22222222-2222-2222-2222-222222222222", "Deploy staging", "Push build to staging", "done"),
    ("a0000000-0000-0000-0000-000000000005", "33333333-3333-3333-3333-333333333333", "Plan Q3 roadmap", "Collect team input", "todo"),
]

COMMENTS = [
    ("c0000000-0000-0000-0000-000000000001", "a0000000-0000-0000-0000-000000000001", "22222222-2222-2222-2222-222222222222", "Add the migration section."),
    ("c0000000-0000-0000-0000-000000000002", "a0000000-0000-0000-0000-000000000001", "33333333-3333-3333-3333-333333333333", "Mention the rollback plan."),
    ("c0000000-0000-0000-0000-000000000003", "a0000000-0000-0000-0000-000000000002", "11111111-1111-1111-1111-111111111111", "Repro: token TTL is 5m."),
    ("c0000000-0000-0000-0000-000000000004", "a0000000-0000-0000-0000-000000000004", "22222222-2222-2222-2222-222222222222", "Staging looks good."),
]


def seed() -> None:
    with SessionLocal() as session:
        session.execute(text("TRUNCATE comments, tasks, users RESTART IDENTITY CASCADE"))
        for uid, email, name in USERS:
            session.add(User(id=UUID(uid), email=email, hashed_password="x" * 10,
                             full_name=name, is_active=True))
        session.flush()
        for tid, owner, title, desc, status in TASKS:
            session.add(Task(id=UUID(tid), owner_id=UUID(owner), title=title,
                             description=desc, status=status))
        session.flush()
        for cid, tid, author, content in COMMENTS:
            session.add(Comment(id=UUID(cid), task_id=UUID(tid), author_id=UUID(author), content=content))
        session.commit()


if __name__ == "__main__":
    seed()
    print("Seeded 3 users, 5 tasks, 4 comments.")
```

Run it:

```bash
uv run python -m app.seed
```

`EXPECTED:`

```text
Seeded 3 users, 5 tasks, 4 comments.
```

### D.2 Your first 2.0 query

SQLAlchemy 1.x used `session.query(Task)`. The modern style builds a `select()` statement and executes it:

```python
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Task

with SessionLocal() as session:
    stmt = select(Task).where(Task.deleted_at.is_(None)).order_by(Task.created_at.desc())
    tasks = session.scalars(stmt).all()
    for t in tasks:
        print(t.title, t.status)
```

Key ideas:

- `select(Task)` selects whole model rows.
- `.where(...)` filters; `.is_(None)` is the correct `IS NULL` (not `== None`).
- `session.scalars(stmt)` returns **model objects**, not `(row,)` tuples.
- `with SessionLocal() as session:` closes the session automatically.

### D.3 The N+1 problem

The single most common performance bug with ORMs. Suppose you list 5 tasks and print each one's comments:

```python
tasks = session.scalars(select(Task)).all()
for t in tasks:
    print(len(t.comments))   # each access fires a NEW query
```

That is **1 query for the tasks + 1 query per task for comments = 6 queries** for 5 tasks. With 1,000 tasks it is 1,001 queries. This is the N+1 problem.

Measure it yourself with an event listener:

```python
from sqlalchemy import event, select
from app.db.session import engine, SessionLocal
from app.models import Task

count = {"n": 0}
def before(conn, cursor, statement, params, context, executemany):
    count["n"] += 1
event.listen(engine, "before_cursor_execute", before)

with SessionLocal() as session:
    tasks = session.scalars(select(Task).where(Task.deleted_at.is_(None))).all()
    for t in tasks:
        _ = len(t.comments)
print("queries:", count["n"])
```

`EXPECTED` (with the 5 seeded tasks):

```text
queries: 6
```

### D.4 Fix it with eager loading

`selectinload` loads the whole collection in **one extra query** (an `IN (...)`), regardless of how many parents there are.

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload

with SessionLocal() as session:
    stmt = (
        select(Task)
        .options(selectinload(Task.comments))
        .where(Task.deleted_at.is_(None))
    )
    tasks = session.scalars(stmt).all()
    for t in tasks:
        _ = len(t.comments)   # already loaded — no new query
```

`EXPECTED` (same counter):

```text
queries: 2
```

Two loader strategies you will use constantly:

| Strategy | Use for | Queries (for N parents) |
|---|---|---|
| `selectinload(Task.comments)` | one-to-many / collections | 2 (parents + one `IN`) |
| `joinedload(Task.owner)` | many-to-one / a single related row | 1 (a JOIN) |

> **Rule of thumb:** never access a relationship inside a loop unless it was eagerly loaded before the loop.

### D.5 The repository pattern (preview)

A **repository** wraps query logic behind methods, so callers do not touch sessions directly. This is a *preview* — the formal layer is Chapter 07.

`app/repositories/task.py`:

```python
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.session import SessionLocal
from app.models.comment import Comment
from app.models.task import Task


class TaskRepository:
    def __init__(self, session: Session | None = None):
        self._session = session or SessionLocal()
        self._owns_session = session is None

    def get_with_relations(self, task_id: UUID) -> Task | None:
        stmt = (
            select(Task)
            .options(selectinload(Task.comments), joinedload(Task.owner))
            .where(Task.id == task_id)
        )
        return self._session.scalars(stmt).first()

    def list_for_owner(self, owner_id: UUID, limit: int = 20, offset: int = 0) -> list[Task]:
        stmt = (
            select(Task)
            .where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
            .order_by(Task.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._session.scalars(stmt).all())

    def create(self, owner_id: UUID, title: str, description: str | None = None) -> Task:
        task = Task(owner_id=owner_id, title=title, description=description)
        self._session.add(task)
        self._session.flush()
        return task

    def soft_delete(self, task_id: UUID) -> Task | None:
        task = self._session.get(Task, task_id)
        if task:
            task.deleted_at = datetime.now(UTC)
            self._session.flush()
        return task

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._owns_session:
            if exc_type:
                self._session.rollback()
            else:
                self._session.commit()
            self._session.close()
```

The `__enter__`/`__exit__` pair makes it a **context manager**: exiting commits on success and rolls back on an exception, then closes the session. You never leak a connection.

### D.6 Cursor (keyset) pagination

`OFFSET` gets slower as pages grow deep and can skip/duplicate rows when data changes. **Keyset** pagination pages by the last row you saw:

```python
def list_for_owner_cursor(
    self,
    owner_id: UUID,
    limit: int = 20,
    cursor_created_at: datetime | None = None,
    cursor_id: UUID | None = None,
) -> list[Task]:
    stmt = select(Task).where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
    if cursor_created_at and cursor_id:
        stmt = stmt.where(
            (Task.created_at < cursor_created_at)
            | ((Task.created_at == cursor_created_at) & (Task.id < cursor_id))
        )
    stmt = stmt.order_by(Task.created_at.desc(), Task.id.desc()).limit(limit)
    return list(self._session.scalars(stmt).all())
```

The `(created_at, id)` tuple is the cursor. `id` breaks ties when timestamps collide, guaranteeing a stable total order.

### Checkpoint D

- [ ] `uv run python -m app.seed` prints "Seeded 3 users, 5 tasks, 4 comments."
- [ ] Your N+1 counter shows **6** with lazy loading and **2** with `selectinload`.
- [ ] `TaskRepository` works as a context manager.
- [ ] You can explain why keyset pagination beats `OFFSET` for deep pages.

### Active recall — Part D

**Basic (5)**
1. What does `select(Task)` return?
2. What does `session.scalars(...)` return?
3. How do you filter `NULL` in SQLAlchemy?
4. What does `selectinload` do?
5. What does `joinedload` do?

**Conceptual (5)**
6. What is the N+1 problem?
7. Why is `selectinload` usually better than `joinedload` for collections?
8. Why does keyset pagination avoid the deep-`OFFSET` slowdown?
9. Why does the `(created_at, id)` cursor need the `id` tiebreaker?
10. What does the repository pattern protect callers from?

**Coding (3)**
11. Write a query that returns tasks for one owner ordered newest first, limited to 10.
12. Write a query that eagerly loads `Task.comments`.
13. Write a query with `joinedload(Task.owner)` and `selectinload(Task.comments)`.

**Real-world scenario (2)**
14. A list endpoint is slow and the logs show 1,001 queries for 1,000 rows. What is happening and how do you fix it?
15. An infinite-scroll feed sometimes shows duplicate items across pages. Which pagination approach fixes it, and why?

**Explain it to a child (1)**
16. How would you explain the N+1 problem to a 10-year-old?

### Production considerations — Part D

- Treat N+1 as a bug: eager-load relationships that will be displayed.
- Prefer keyset pagination for user-facing feeds.
- Return `.limit()` on every list query — never load an unbounded table.
- Use `session.scalars()` for model queries and `session.execute()` when you need raw columns/aggregates.
- Enable `echo` only while debugging; it logs every statement.

### Security notes — Part D

- Build queries with the ORM or bound parameters; **never** format user input into SQL strings (SQL injection).
- Scope every query by owner/tenant (`Task.owner_id == current_user.id`) to prevent horizontal privilege escalation.
- Do not log full row data; it may contain secrets or PII.

---
