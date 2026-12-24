# 18.4 — Service Layer and Unit of Work

Centralize business policy and make transaction boundaries explicit.

## Part D — 🟡 Service layer and unit of work

### D.1 Put policy in one place

```python
# FILE: app/services/tasks.py
from uuid import UUID

from app.domain.task import Task
from app.repositories.tasks import TaskRepository
from app.repositories.uow import UnitOfWork
from app.core.errors import DomainError


class TaskService:
    def __init__(self, repo: TaskRepository, uow: UnitOfWork) -> None:
        self._repo = repo
        self._uow = uow

    async def create_task(
        self, owner_id: UUID, title: str, *, priority: str = "normal"
    ) -> Task:
        title = title.strip()
        if not title:
            raise DomainError("title_required", "Title must not be empty.")
        task = Task.create(owner_id=owner_id, title=title, priority=priority)
        async with self._uow:
            await self._repo.add(task)
        return task

    async def complete_task(self, task_id: UUID, owner_id: UUID) -> Task:
        task = await self._repo.get(task_id)
        if task is None or task.owner_id != owner_id:
            raise DomainError("task_not_found", "Task not found.")
        task.complete()          # invariant lives on the entity
        async with self._uow:
            await self._repo.add(task)
        return task
```

The service:

- enforces business invariants,
- coordinates repositories,
- defines the transaction boundary (`async with self._uow`),
- raises domain errors that the API maps to RFC 9457 problems (Chapter 07).

It does **not** know about HTTP, JSON, status codes, or SQL strings.

### D.2 The unit of work

The unit of work groups repository work into one transaction and commits or rolls back as a whole:

```python
# FILE: app/repositories/uow.py
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession


class UnitOfWork(Protocol):
    async def __aenter__(self) -> "UnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...


class SqlAlchemyUnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            await self._session.commit()
        else:
            await self._session.rollback()
```

**Why a unit of work instead of committing in the service?**

- One transaction boundary instead of scattered `commit()` calls.
- Rollback on any exception, automatically.
- Easy to make atomic across several repositories (future modules).
- Tests can use an in-memory or nested-transaction unit of work.

> **Rule:** only one layer commits. In this course that is the **unit of work used by the service**, never the router and never the repository.

### D.3 Checkpoint

- [ ] One layer owns the transaction boundary.
- [ ] A service failure rolls back cleanly.
- [ ] Business errors are domain errors, not HTTP exceptions.
- [ ] Repositories never commit on their own.

---
