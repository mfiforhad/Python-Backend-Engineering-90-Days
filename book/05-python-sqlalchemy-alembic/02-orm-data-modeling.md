# 05.2 — ORM Data Modeling

Map the Task API domain to SQLAlchemy models and understand relationships, metadata, and model registration.

## Part B — Model the data

### B.1 The mental model

A model class **is** a table. Each `Mapped[...]` attribute **is** a column. Relationships are Python conveniences layered on foreign keys. SQLAlchemy 2.0 uses type annotations so your editor and `mypy` can catch mistakes.

### B.2 The `User` model

`app/models/user.py`:

```python
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.task import Task


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    tasks: Mapped[list["Task"]] = relationship(back_populates="owner", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"
```

Why these choices:

- **`UUID(as_uuid=True)`** — non-guessable public IDs, generated in Python (`default=uuid.uuid4`).
- **`server_default=func.now()`** — the *database* stamps the timestamp, so clocks across app servers cannot disagree.
- **`unique=True, index=True`** on email — enforces one account per email and makes lookups fast.
- **`TYPE_CHECKING`** import of `Task` — lets type checkers see `Task` without a circular import at runtime.

### B.3 The `Task` model

`app/models/task.py`:

```python
import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.user import User


class TaskStatus(str, PyEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        Index("ix_tasks_owner_status", "owner_id", "status"),
        Index("ix_tasks_deleted_at", "deleted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(
            TaskStatus,
            native_enum=False,
            create_constraint=True,
            name="ck_tasks_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=TaskStatus.TODO,
        index=True,
        nullable=False,
    )
    # Canonical values shared with Chapter 03's task_status enum and Chapter 06's TaskStatus:
    # todo, in_progress, done, cancelled. Never introduce archived in one layer only.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)

    owner: Mapped["User"] = relationship(back_populates="tasks")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title={self.title!r}, status={self.status})>"
```

Why these choices:

- **`ondelete="CASCADE"`** — at the database level, deleting a user removes their tasks. This is a schema guarantee, not just ORM behavior.
- **Composite index `(owner_id, status)`** — matches the real query "this user's tasks with this status."
- **`deleted_at`** — supports **soft delete** (mark, do not erase), so history survives.
- **`onupdate=func.now()`** — the database bumps `updated_at` on every change.

### B.4 The `Comment` model

`app/models/comment.py`:

```python
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.task import Task
    from app.models.user import User


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    task: Mapped["Task"] = relationship(back_populates="comments")
    author: Mapped["User"] = relationship()

    def __repr__(self) -> str:
        return f"<Comment(id={self.id}, task_id={self.task_id})>"
```

### B.5 Register the models

`app/models/__init__.py`:

```python
from app.models.comment import Comment
from app.models.task import Task
from app.models.user import User

__all__ = ["Comment", "Task", "User"]
```

Importing the package now registers all three tables on `Base.metadata`. That metadata is what Alembic compares against the database.

Verify:

```bash
uv run python -c "from app.models import User, Task, Comment; from app.db.base import Base; print('tables:', sorted(Base.metadata.tables))"
```

`EXPECTED:`

```text
tables: ['comments', 'tasks', 'users']
```

### Checkpoint B

- [ ] The three model files exist.
- [ ] `import app.models` prints `['comments', 'tasks', 'users']`.
- [ ] `uv run mypy app` passes.
- [ ] You can explain why `TYPE_CHECKING` is used for relationship imports.

### Active recall — Part B

**Basic (5)**
1. What does `__tablename__` do?
2. What does `Mapped[int]` mean?
3. What is `mapped_column` for?
4. What does `ForeignKey("users.id")` create?
5. What does `back_populates` synchronize?

**Conceptual (5)**
6. Why use `server_default=func.now()` instead of `default=datetime.utcnow`?
7. Why does deleting a user cascade to tasks?
8. Why is `(owner_id, status)` a better index than two separate indexes for "user's tasks by status"?
9. What is the difference between `cascade="all, delete-orphan"` and `ondelete="CASCADE"`?
10. Why generate UUIDs in Python rather than in the database?

**Coding (3)**
11. Add a `priority: Mapped[int]` column with a default of `0` to `Task`.
12. Add a `due_at: Mapped[datetime | None]` column.
13. Write a `Project` model with a foreign key to `users.id`.

**Real-world scenario (2)**
14. A task belongs to a user who is deleted. What happens to the task, and where is that rule enforced?
15. You need "tasks for user X that are still open." Which index supports it, and which columns does it contain?

**Explain it to a child (1)**
16. How would you explain a foreign key to a 10-year-old?

### Production considerations — Part B

- Prefer `server_default` for timestamps so all rows share the database clock.
- Add indexes for your **real** query patterns, not speculatively; each index slows writes and costs disk.
- Keep models and migrations in sync — a column in the DB that is missing from the model (or vice-versa) causes confusing errors.
- Use a `Numeric`/`NUMERIC` type for money, never `Float`.

### Security notes — Part B

- Never store plaintext passwords in `hashed_password`. Hashing arrives in Chapter 08.
- `email` is personally identifiable information (PII): limit who can read it and log it.
- `ondelete="CASCADE"` is powerful — a mistaken `DELETE` can erase related data. Consider soft deletes for anything audit-sensitive.

---
