# 05.7 — Practice and Reference

Consolidate SQLAlchemy and Alembic knowledge with exercises, recall, flashcards, troubleshooting, and reference material.

## When to use / when not to

| Decision | Use it when… | Avoid it when… |
|---|---|---|
| **ORM (SQLAlchemy)** | CRUD, relationships, portability across DBs matter | you need extreme bulk performance or exotic SQL — drop to Core/raw |
| **Sync engine/session** | most web apps, this whole course's Stage 2 | you need high concurrency per process → Chapter 09 async |
| **Repository pattern** | multiple callers reuse the same queries; you want testability | a tiny script with one query — overkill |
| **Alembic** | any schema you will evolve | a throwaway in-memory-only prototype |
| **Eager loading** | related data will be displayed | you truly only need the parent row |
| **Keyset pagination** | user-facing feeds, large tables | tiny tables where `OFFSET` is fine |
| **`--autogenerate`** | a first draft of a simple change | renames/enums/checks — write by hand |
| **Expand–contract** | changing a live, populated table | brand-new tables in dev with no rows |

---

## Common errors and fixes

### 1. `ModuleNotFoundError: No module named 'app'`

You ran `python app/main.py` instead of `python -m app.main`. Running a file sets `sys.path` to the file's folder, so `from app...` fails.

**Fix:** run modules from the project root:

```bash
uv run python -m app.main
```

### 2. `Target database is not up to date` (autogenerate)

Autogenerate compares your models with the live database, and the database is not at `head` — or its `alembic_version` row points at a revision file you deleted.

**Fix:** apply the pending migrations first:

```bash
uv run alembic upgrade head
```

If you deleted a revision file that the database still records, repair it deliberately: inspect `SELECT * FROM alembic_version;`, then restore the file or `alembic stamp <known-good-revision>`. Do not edit `alembic_version` by hand without a backup.

### 3. Empty autogenerate migration (only `pass`)

Alembic could not see your models because `env.py` imported `Base` but not the model modules, so `Base.metadata` was empty.

**Fix:** import the models package in `env.py`:

```python
import app.models  # registers all tables on Base.metadata
```

### 4. `null value in column "display_name" ... violates not-null constraint`

You created a row (or ran the demo) without setting a now-required column.

**Fix:** set the field, or finish the expand–contract sequence before enforcing `NOT NULL`:

```python
User(..., display_name="Demo User")
```

### 5. `StaleDataError: UPDATE statement ... expected to update 1 row(s); 0 were matched`

Optimistic locking detected a concurrent update (see Exercise 9). Two sessions edited the same row; the second commit is rejected.

**Fix:** re-read the row and retry the change against fresh data.

### 6. `duplicate key value violates unique constraint`

You inserted a value that must be unique (e.g., the same `email`). With a **partial** unique index, this only triggers for non-deleted rows.

**Fix:** use a different value, or soft-delete the old row first (see Exercise 1).

---

## Practice

Attempt each exercise for the time-box before opening any hint. Solutions assume you completed Parts A–F and ran `uv run python -m app.seed`.

### Exercise 1 — Soft-delete-aware unique email (time-box: 12 minutes)

**Problem:** Currently `users.email` is globally unique, so a deleted user's email can never be reused. Add `deleted_at` to `users` and replace the global unique index with a **partial** unique index that only enforces uniqueness for active rows. Prove a soft-deleted email can be re-registered while two active duplicates are still blocked.

<details>
<summary>Hint 1 — direction</summary>
A partial index has a `WHERE` clause. Drop the existing `ix_users_email` unique index, create a new unique index `... WHERE deleted_at IS NULL`, and set `deleted_at` to mark a row deleted.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
In a migration: `op.add_column("users", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))`, `op.drop_index("ix_users_email", table_name="users")`, then `op.create_index("uq_users_email_active", "users", ["email"], unique=True, postgresql_where=sa.text("deleted_at IS NULL"))`.
</details>

<details>
<summary>Full solution</summary>

Verify directly in SQL first (rollback so the real schema is untouched):

```python
import psycopg
conn = psycopg.connect("postgresql://app:app@localhost:5433/app")
cur = conn.cursor()
cur.execute("ALTER TABLE users ADD COLUMN deleted_at TIMESTAMP NULL")
cur.execute("DROP INDEX ix_users_email")
cur.execute("CREATE UNIQUE INDEX uq_users_email_active ON users (email) WHERE deleted_at IS NULL")
cur.execute("UPDATE users SET deleted_at = now() WHERE email='alice@example.com'")
cur.execute("INSERT INTO users (id,email,hashed_password,display_name,is_active) VALUES (gen_random_uuid(),'alice@example.com','x','AliceNew',true)")
print("re-registration ok")
conn.rollback()
```

**Expected output:**

```text
re-registration ok
```

A second active `alice@example.com` then fails with:

```text
duplicate key value violates unique constraint "uq_users_email_active"
```

**Common wrong turns:** keeping the global unique index (re-registration still fails); forgetting `unique=True`; putting the `WHERE` in application code instead of the index.
</details>

### Exercise 2 — Tasks with comment counts in one round trip (time-box: 8 minutes)

**Problem:** Return every active task with its number of comments — including tasks with **zero** comments — in a single query.

<details>
<summary>Hint 1 — direction</summary>
You need an aggregate over a join, but a plain `JOIN` drops tasks with no comments. Use an **outer** join and `GROUP BY`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`select(Task.title, func.count(Comment.id)).outerjoin(Comment, Comment.task_id == Task.id).group_by(Task.id, Task.title)` and order by the count descending.
</details>

<details>
<summary>Full solution</summary>

```python
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models import Comment, Task

with SessionLocal() as s:
    stmt = (
        select(Task.title, func.count(Comment.id).label("n"))
        .outerjoin(Comment, Comment.task_id == Task.id)
        .where(Task.deleted_at.is_(None))
        .group_by(Task.id, Task.title)
        .order_by(func.count(Comment.id).desc(), Task.title)
    )
    for title, n in s.execute(stmt).all():
        print(f"{title:22} {n}")
```

**Expected output:**

```text
Write release notes    2
Deploy staging         1
Fix login bug          1
Plan Q3 roadmap        0
Review pricing page    0
```

**Common wrong turns:** using `join` (drops zero-comment tasks); `count(*)` (counts the task row even with no comments — use `count(Comment.id)`); grouping by `title` only (merges distinct tasks that share a title).
</details>

### Exercise 3 — Prove and fix N+1 (time-box: 8 minutes)

**Problem:** Count the queries for "list 5 tasks and read each one's comments" with lazy loading, then reduce it with `selectinload`.

<details>
<summary>Hint 1 — direction</summary>
Attach a `before_cursor_execute` event listener to the engine and increment a counter. Run the lazy version, reset, run the eager version.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Lazy: `select(Task)` then loop `len(t.comments)`. Eager: add `.options(selectinload(Task.comments))` before the loop.
</details>

<details>
<summary>Full solution</summary>

```python
from sqlalchemy import event, select
from sqlalchemy.orm import selectinload

from app.db.session import engine, SessionLocal
from app.models import Task

count = {"n": 0}
def before(conn, cursor, statement, params, context, executemany):
    count["n"] += 1
event.listen(engine, "before_cursor_execute", before)

def run(label, eager):
    count["n"] = 0
    with SessionLocal() as s:
        stmt = select(Task).where(Task.deleted_at.is_(None))
        if eager:
            stmt = stmt.options(selectinload(Task.comments))
        tasks = s.scalars(stmt).all()
        for t in tasks:
            _ = len(t.comments)
    print(f"{label}: {count['n']} queries for {len(tasks)} tasks")

run("lazy (N+1)", False)
run("selectinload", True)
```

**Expected output:**

```text
lazy (N+1): 6 queries for 5 tasks
selectinload: 2 queries for 5 tasks
```

**Common wrong turns:** counting inside the loop after the session closed; using `joinedload` for a collection (works but can explode row counts); forgetting to reset the counter between runs.
</details>

### Exercise 4 — Harden the pool with `pool_pre_ping` (time-box: 6 minutes)

**Problem:** Explain what `pool_pre_ping=True` solves, then show the engine reports it. Then reason about what happens if a firewall drops an idle connection after 30 minutes.

<details>
<summary>Hint 1 — direction</summary>
`pool_pre_ping` issues a tiny `SELECT 1` on checkout. If it fails, SQLAlchemy discards that connection and opens a new one instead of handing a dead socket to your code.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Inspect `engine.pool._pre_ping`. Pair it with `pool_recycle` shorter than the firewall timeout.
</details>

<details>
<summary>Full solution</summary>

```python
from app.db.session import engine
print("pool size:", engine.pool.size())
print("max overflow:", engine.pool._max_overflow)
print("pre-ping:", engine.pool._pre_ping)
print("recycle:", engine.pool._recycle)
```

**Expected output:**

```text
pool size: 10
max overflow: 20
pre-ping: True
recycle: 1800
```

**Explanation:** without `pool_pre_ping`, the first query after a firewall/NAT drops an idle connection raises `server closed the connection unexpectedly`. Pre-ping validates each connection on checkout; `pool_recycle=1800` proactively retires connections older than 30 minutes, before the firewall's 30-minute idle cutoff bites.

**Common wrong turns:** thinking pre-ping adds a query to every business query (it adds only a cheap ping on *checkout*); relying on pre-ping alone without `pool_recycle`.
</details>

### Exercise 5 — Backfill a `slug` from `title` (time-box: 10 minutes)

**Problem:** Add a `slug` column to `tasks` and backfill it from `title` (lowercase, non-alphanumerics → hyphens, trimmed).

<details>
<summary>Hint 1 — direction</summary>
Add the column nullable, then `UPDATE ... SET slug = lower(regexp_replace(...))` where `slug IS NULL`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`regexp_replace(title, '[^a-zA-Z0-9]+', '-', 'g')` then trim leading/trailing hyphens with a second `regexp_replace(..., '(^-|-$)', '', 'g')`.
</details>

<details>
<summary>Full solution</summary>

```python
import psycopg
conn = psycopg.connect("postgresql://app:app@localhost:5433/app")
cur = conn.cursor()
cur.execute("ALTER TABLE tasks ADD COLUMN slug VARCHAR(255)")
cur.execute(
    "UPDATE tasks SET slug = lower(regexp_replace(regexp_replace(title, '[^a-zA-Z0-9]+', '-', 'g'), '(^-|-$)', '', 'g')) WHERE slug IS NULL"
)
cur.execute("SELECT title, slug FROM tasks ORDER BY title")
for t, s in cur.fetchall():
    print(f"{t} | {s}")
conn.rollback(); cur.close(); conn.close()
```

**Expected output:**

```text
Deploy staging | deploy-staging
Fix login bug | fix-login-bug
Plan Q3 roadmap | plan-q3-roadmap
Review pricing page | review-pricing-page
Write release notes | write-release-notes
```

**Common wrong turns:** forgetting to lowercase; leaving trailing hyphens; running the `UPDATE` in one shot on a huge table (batch it — see Part E).
</details>

### Exercise 6 — Enforce status values with a CHECK constraint (time-box: 8 minutes)

**Problem:** Add a `CHECK` so `tasks.status` can only be `todo`, `in_progress`, `done`, or `cancelled`. Prove an invalid value is rejected.

<details>
<summary>Hint 1 — direction</summary>
Use `op.create_check_constraint` in a migration, or test the raw SQL first with `ALTER TABLE ... ADD CONSTRAINT`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`CHECK (status IN ('todo','in_progress','done','cancelled'))`.
</details>

<details>
<summary>Full solution</summary>

```python
import psycopg
conn = psycopg.connect("postgresql://app:app@localhost:5433/app")
cur = conn.cursor()
cur.execute("ALTER TABLE tasks ADD CONSTRAINT ck_tasks_status CHECK (status IN ('todo','in_progress','done','cancelled'))")
try:
    cur.execute("INSERT INTO tasks (id,owner_id,title,status) VALUES (gen_random_uuid(),'11111111-1111-1111-1111-111111111111','Bad','urgent')")
except psycopg.errors.CheckViolation as e:
    print("blocked:", str(e).splitlines()[0])
conn.rollback(); cur.close(); conn.close()
```

**Expected output:**

```text
blocked: new row for relation "tasks" violates check constraint "ck_tasks_status"
```

**Common wrong turns:** using an `Enum` type instead of a `CHECK` (harder to alter); forgetting the constraint in `downgrade()` (`op.drop_constraint`).
</details>

### Exercise 7 — Keyset pagination method (time-box: 10 minutes)

**Problem:** Implement a repository method that pages a user's tasks by `(created_at, id)` with a stable ordering, and show pages 1–3 don't overlap.

<details>
<summary>Hint 1 — direction</summary>
Order by `created_at DESC, id DESC`. The cursor condition is `created_at < c OR (created_at = c AND id < i)`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Pass the last row's `created_at` and `id` as the cursor for the next page.
</details>

<details>
<summary>Full solution</summary>

```python
from datetime import datetime
from uuid import UUID

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import Task

def page(owner_id: UUID, limit: int, c_at: datetime | None = None, c_id: UUID | None = None):
    with SessionLocal() as s:
        stmt = select(Task).where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
        if c_at and c_id:
            stmt = stmt.where((Task.created_at < c_at) | ((Task.created_at == c_at) & (Task.id < c_id)))
        stmt = stmt.order_by(Task.created_at.desc(), Task.id.desc()).limit(limit)
        return list(s.scalars(stmt).all())
```

**Expected behaviour:** the union of pages has no duplicates and no gaps; the last row of page 1 supplies page 2's cursor.

**Common wrong turns:** ordering only by `created_at` (ties produce unstable pages); forgetting the `id` tiebreaker; using `OFFSET` (skips/duplicates under concurrent inserts).
</details>

### Exercise 8 — Why `expire_on_commit=False` (time-box: 5 minutes)

**Problem:** Explain, and demonstrate, what `expire_on_commit=False` changes for a web app.

<details>
<summary>Hint 1 — direction</summary>
By default, committing expires all attributes. Accessing them afterward triggers a reload (a new query) — or fails if the session is closed (`DetachedInstanceError`).
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Commit, close the session, then read an attribute. With the default it fails; with `expire_on_commit=False` the in-memory value is still there.
</details>

<details>
<summary>Full solution</summary>

**Explanation:** In a request handler you often `commit()`, then serialize the object to a response. With the default (`expire_on_commit=True`), every attribute access after commit needs the session to fetch fresh data — an extra query, and a `DetachedInstanceError` if the session already closed. Setting `expire_on_commit=False` keeps the loaded values usable after commit, which is exactly what web responses want. Fresh reads remain one `session.refresh(obj)` away when you truly need them.

**Common wrong turns:** believing it disables transactions (it does not); assuming it prevents all stale reads (it keeps possibly-stale values; refresh when correctness demands it).
</details>

### Exercise 9 — Optimistic locking with `version_id` (time-box: 10 minutes)

**Problem:** Add a `version` column and `version_id_col` so two concurrent edits cannot silently overwrite each other; show the stale write is rejected.

<details>
<summary>Hint 1 — direction</summary>
Declare `version: Mapped[int]` and set `__mapper_args__ = {"version_id_col": version}`. SQLAlchemy adds `WHERE version = ?` to updates and bumps it.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
Open two sessions, read the same row in both, commit in the first, then commit in the second and catch `StaleDataError` from `sqlalchemy.orm.exc`.
</details>

<details>
<summary>Full solution</summary>

```python
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.orm.exc import StaleDataError

from app.core.config import settings

class B(DeclarativeBase):
    pass

class Doc(B):
    __tablename__ = "ex9_docs"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(50))
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    __mapper_args__ = {"version_id_col": version}

eng = create_engine(settings.database_url)
B.metadata.drop_all(eng); B.metadata.create_all(eng)
s1, s2 = Session(eng), Session(eng)
s1.add(Doc(id=1, title="v1")); s1.commit()
a, b = s1.get(Doc, 1), s2.get(Doc, 1)
a.title = "edit-A"; s1.commit()
try:
    b.title = "edit-B"; s2.commit()
    print("UNEXPECTED: second write succeeded")
except StaleDataError as e:
    print("caught:", str(e).splitlines()[0])
s1.close(); s2.close(); B.metadata.drop_all(eng)
```

**Expected output:**

```text
caught: UPDATE statement on table 'ex9_docs' expected to update 1 row(s); 0 were matched.
```

**Common wrong turns:** putting the column in `__mapper_args__` but not as a real column; forgetting `default=1` (first insert fails `NOT NULL`); treating optimistic locking as a substitute for a transaction.
</details>

### Exercise 10 — Tests that roll back after each test (time-box: 10 minutes)

**Problem:** Build a `db_session` fixture where each test runs in its own transaction, rolled back on teardown, so tests cannot see each other's data.

<details>
<summary>Hint 1 — direction</summary>
Bind the session to a **connection** with an active transaction, and roll back that outer transaction in the fixture's `finally`.
</details>

<details>
<summary>Hint 2 — specific approach</summary>
`connection = engine.connect(); transaction = connection.begin(); Session = sessionmaker(bind=connection)`. In teardown: `session.close(); transaction.rollback(); connection.close()`.
</details>

<details>
<summary>Full solution</summary>

See `tests/conftest.py` and `tests/test_models.py` in Part F. Run:

```bash
uv run pytest tests/ -v
```

**Expected output:**

```text
tests/test_models.py::test_create_user_rolls_back PASSED                 [ 50%]
tests/test_models.py::test_user_from_previous_test_is_gone PASSED        [100%]
```

The second test passes because the first test's row was rolled back — proof of isolation.

**Common wrong turns:** calling `commit()` inside the test (escapes the outer transaction); recreating the schema per test (slow); sharing one session across tests (state leaks).
</details>

---

## Active recall

Answer with the book closed.

**Basic (5)**
1. What is an ORM?
2. What is the difference between `flush()` and `commit()`?
3. What does `alembic upgrade head` do?
4. What does `Mapped[uuid.UUID]` declare?
5. What is a foreign key?

**Conceptual (5)**
6. Why is the N+1 problem dangerous, and how do eager loaders fix it?
7. Why is `--autogenerate` only a first draft?
8. Why add a new `NOT NULL` column in three expand–contract steps?
9. Why does keyset pagination beat `OFFSET` for large, changing datasets?
10. Why set `expire_on_commit=False` in a web app?

**Coding (3)**
11. Write a `select()` that loads tasks with their comments eagerly, newest first.
12. Write an Alembic `upgrade()` that adds a nullable `due_at` column.
13. Write a batched backfill loop with a 10,000-row batch.

**Real-world scenario (2)**
14. You must add a required column to a 50-million-row live table with zero downtime. Outline the deploy.
15. Two users edit the same task at once and one change vanishes. What technique prevents this, and what error signals it?

**Explain it to a child (1)**
16. How would you explain what a database migration is to a 10-year-old?

<details>
<summary>Show answers</summary>

1. An Object-Relational Mapper maps Python classes/objects to database tables/rows.
2. `flush()` sends pending changes to the DB within the current transaction; `commit()` makes the transaction permanent.
3. Applies every pending migration up to the latest revision.
4. It declares a column whose Python type is `uuid.UUID`; the actual SQL type comes from `mapped_column(UUID(as_uuid=True), ...)`.
5. A column whose values reference another table's primary key, enforcing referential integrity.
6. It issues 1 query for parents plus N for children (e.g., 6 for 5 tasks), exploding with scale. Eager loaders (`selectinload`/`joinedload`) load related rows in one or two queries up front.
7. It compares models to the DB but misses renames, enum changes, and some constraints; producing a migration that silently drops data would be catastrophic.
8. A direct `NOT NULL` add fails on existing rows; you add nullable, backfill, then enforce — each step is independently safe and reversible.
9. `OFFSET` scans and discards rows (slower with depth) and can skip/duplicate rows when data changes; keyset seeks directly from the last cursor and is stable.
10. After a commit, default expiry forces reloads and can raise `DetachedInstanceError`; keeping values usable post-commit suits building responses.
11. `select(Task).options(selectinload(Task.comments)).order_by(Task.created_at.desc())`.
12. `op.add_column("tasks", sa.Column("due_at", sa.DateTime(timezone=True), nullable=True))`.
13. Loop `conn.execute(text("UPDATE ... WHERE id IN (SELECT ... LIMIT :b)").bindparams(b=10000))` until `rowcount == 0`.
14. Deploy 1: add nullable column + dual-write. Deploy 2: batched backfill. Deploy 3: enforce `NOT NULL`. Deploy 4 (later): drop the old column once no code reads it. Review each for locks.
15. Optimistic locking via a `version` column (`version_id_col`); the losing write raises `StaleDataError`.
16. It is a numbered list of changes to the database's structure, so anyone can replay them to get the same structure — like instructions to rebuild a LEGO model step by step.

</details>

---

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Recreate `User`, `Task`, `Comment` models from memory and generate their first migration. |
| Day 3 | Write five queries: filter, eager load, aggregate, keyset page, soft delete. |
| Day 7 | Explain the N+1 problem and fix it; show the query counts. |
| Day 14 | Walk through expand–contract for renaming a column on a live table. |
| Day 21 | Build the pytest rollback fixture and explain why the second test sees no data. |
| Day 30 | Revisit when you write FastAPI endpoints in Chapter 06. |
| Day 60 | Review Alembic review checklists before your first production migration. |

---

## Flashcards

Deck export: [`book/revision/05-python-sqlalchemy-alembic.tsv`](../revision/05-python-sqlalchemy-alembic.tsv), cards `05-001` to `05-014`.

| # | Front | Back |
|---|---|---|
| 1 | What is an ORM? | A layer mapping Python objects to database rows. |
| 2 | Engine vs session? | The engine owns the connection pool; a session is a unit-of-work transaction scope. |
| 3 | `Mapped` vs `mapped_column`? | `Mapped[T]` declares the field type; `mapped_column(...)` configures the actual column. |
| 4 | `flush` vs `commit`? | `flush` sends changes within the transaction; `commit` makes them permanent. |
| 5 | What is the N+1 problem? | 1 query for parents plus N for their children. |
| 6 | `selectinload` vs `joinedload`? | `selectinload` = extra `IN` query for collections; `joinedload` = a JOIN for single related rows. |
| 7 | How do you filter NULL? | `column.is_(None)`. |
| 8 | What does Alembic track? | Applied migrations in the `alembic_version` table. |
| 9 | Why review `--autogenerate`? | It is a draft and misses renames/enums/some constraints. |
| 10 | Three phases of expand–contract? | Expand (nullable add), migrate (backfill), contract (enforce `NOT NULL`; drop the old column in a later release). |
| 11 | Why backfill in batches? | To avoid long locks and huge transactions on large tables. |
| 12 | What is keyset pagination? | Paging by the last `(created_at, id)` cursor instead of `OFFSET`. |
| 13 | What does `expire_on_commit=False` do? | Keeps loaded values usable after commit; avoids reloads/`DetachedInstanceError`. |
| 14 | What is optimistic locking? | A `version` column that rejects a write if the row changed since it was read (`StaleDataError`). |

---

## Quick reference

### Alembic commands

| Command | What it does |
|---|---|
| `alembic init -t async migrations` | Create the migrations folder |
| `alembic revision --autogenerate -m "msg"` | Draft a migration from model diffs |
| `alembic revision -m "msg"` | Create an empty migration by hand |
| `alembic upgrade head` | Apply all pending migrations |
| `alembic upgrade +1` | Apply the next one |
| `alembic downgrade -1` | Revert the last one |
| `alembic downgrade base` | Revert everything |
| `alembic current` | Show the applied revision |
| `alembic history` | Show the revision chain |
| `alembic heads` | Show the latest revision(s) |
| `alembic merge -m "msg" a b` | Merge two heads |

### Pool settings

| Setting | Meaning | Typical |
|---|---|---|
| `pool_size` | Persistent connections kept open | `10` |
| `max_overflow` | Extra connections allowed under load | `20` |
| `pool_pre_ping` | Validate a connection on checkout | `True` |
| `pool_recycle` | Recycle connections older than N seconds | `1800` |
| `pool_timeout` | Seconds to wait for a connection | `30` |

### Loader strategies

| Need | Strategy | Queries |
|---|---|---|
| Collection (one-to-many) | `selectinload(Task.comments)` | 2 |
| Single related row (many-to-one) | `joinedload(Task.owner)` | 1 |
| Nested | `.options(selectinload(Task.comments), joinedload(Task.owner))` | 2 |
| No loading (default) | lazy | 1 + N |

### Session lifecycle

| Action | Method |
|---|---|
| Begin | open `SessionLocal()` |
| Add | `session.add(obj)` |
| Send pending | `session.flush()` |
| Save | `session.commit()` |
| Discard | `session.rollback()` |
| Get by PK | `session.get(Task, id)` |
| Query | `session.scalars(select(Task))` |
| Close | `session.close()` or `with` |

### Query patterns

```text
Filter:        select(Task).where(Task.status == "todo")
NULL:          .where(Task.deleted_at.is_(None))
Order:         .order_by(Task.created_at.desc())
Limit page:    .limit(n).offset(m)
Eager load:    .options(selectinload(Task.comments))
Aggregate:     select(func.count(Comment.id))...
Join:          .outerjoin(Comment, Comment.task_id == Task.id)
```

### Model pattern

```python
class Thing(Base):
    __tablename__ = "things"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

### Migration pattern

```python
def upgrade() -> None:
    op.add_column("things", sa.Column("note", sa.String(255), nullable=True))

def downgrade() -> None:
    op.drop_column("things", "note")
```

---

## What just happened

You built a complete Python data layer:

- Configured a `uv` project with SQLAlchemy 2.0, Alembic, and a production-ready connection pool.
- Modeled `User`, `Task`, and `Comment` with `Mapped`/`mapped_column`, real foreign keys, indexes, and soft delete.
- Generated, **reviewed**, applied, and rolled back Alembic migrations.
- Can explain how multiple migration heads arise and the `alembic merge` path that joins them.
- Wrote 2.0-style `select()` queries and fixed the N+1 problem with eager loading.
- Wrapped queries in a repository with a context manager and added keyset pagination.
- Executed a three-step **expand → migrate → contract** change on a live-style table.
- Previewed Pydantic schemas and proved transactional test isolation with `pytest`.

The key lesson: **the ORM and migrations are tools for keeping Python and PostgreSQL honest with each other.** Model the data deliberately, review every migration, and never access a relationship in a loop that wasn't eagerly loaded.

## Next

Next chapter: [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md). You will turn this data layer into a real HTTP API: routes, request/response with the Pydantic schemas you previewed here, dependency-injected database sessions, error handling, and your first project — the Task Management API.

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [SQLAlchemy 2.0 ORM — Unified Tutorial](https://docs.sqlalchemy.org/en/20/tutorial/) | The official end-to-end ORM guide | Beginner–Intermediate |
| [SQLAlchemy 2.0 — ORM Querying Guide](https://docs.sqlalchemy.org/en/20/orm/queryguide/) | `select()`, loader strategies, relationships | Intermediate |
| [SQLAlchemy — Connection Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html) | Pool sizing, pre-ping, recycle | Intermediate |
| [Alembic — Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | revision, upgrade, downgrade | Beginner |
| [Alembic — Auto Generating Migrations](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) | What autogenerate can and cannot detect | Intermediate |
| [Pydantic v2 — Models](https://docs.pydantic.dev/latest/concepts/models/) | Schema validation and `from_attributes` | Beginner |
| [pytest — Fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) | Fixtures and setup/teardown | Beginner |
| [Use The Index, Luke!](https://use-the-index-luke.com/) | Why indexes and pagination strategies matter | Intermediate–Advanced |
