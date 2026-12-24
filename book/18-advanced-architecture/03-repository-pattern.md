# 18.3 — Repository Pattern

Design intention-revealing persistence interfaces and know when a repository abstraction helps.

## Part C — 🟡 The repository pattern

### C.1 Define intent, not CRUD

A repository hides persistence behind methods that express **business operations**:

```python
# FILE: app/repositories/tasks.py (interface)
from typing import Protocol
from uuid import UUID

from app.models.task import Task


class TaskRepository(Protocol):
    async def get(self, task_id: UUID) -> Task | None: ...

    async def list_for_owner(
        self, owner_id: UUID, *, status: str | None = None
    ) -> list[Task]: ...

    async def add(self, task: Task) -> Task: ...

    async def delete(self, task: Task) -> None: ...
```

`Protocol` gives structural typing: any object with these methods satisfies the interface, so a fake in a test needs no inheritance. Prefer this over an abstract base class unless you need shared implementation.

### C.2 A SQL implementation

```python
# FILE: app/repositories/tasks.py (implementation)
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, task_id: UUID) -> Task | None:
        return await self._session.get(Task, task_id)

    async def list_for_owner(
        self, owner_id: UUID, *, status: str | None = None
    ) -> list[Task]:
        stmt = select(Task).where(Task.owner_id == owner_id)
        if status is not None:
            stmt = stmt.where(Task.status == status)
        stmt = stmt.order_by(Task.created_at.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def add(self, task: Task) -> Task:
        self._session.add(task)
        await self._session.flush()
        return task

    async def delete(self, task: Task) -> None:
        await self._session.delete(task)
        await self._session.flush()
```

### C.3 What a repository is not

- **Not a generic `BaseRepository` with 20 methods.** That becomes a leaky abstraction every entity fights. Write specific repositories.
- **Not a place for business rules.** "A completed task cannot be reopened" belongs in the domain or service, not in `update()`.
- **Not a transaction owner by itself.** The service (via the unit of work) decides when to commit.
- **Not a wrapper around every ORM call "for purity."** Wrap queries that represent business operations; do not wrap `session.add` for its own sake.

### C.4 Why it helps

- **Testability**: a fake repository lets you test business rules without a database.
- **Replaceability**: you can change how tasks are stored without touching the service.
- **Centralized queries**: one place owns the tricky `WHERE`/`ORDER BY`/pagination logic.

### C.5 Checkpoint

- [ ] Repository methods are named after business intent.
- [ ] The interface is defined separately from the SQL implementation.
- [ ] No business rule lives in a repository.
- [ ] A test can substitute a fake repository.

---
