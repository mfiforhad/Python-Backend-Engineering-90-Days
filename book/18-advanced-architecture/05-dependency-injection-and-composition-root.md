# 18.5 — Dependency Injection and Composition Root

Pass dependencies explicitly and assemble the application at its edge.

## Part E — 🟡 Dependency injection and the composition root

### E.1 Pass dependencies in

Dependency injection means a class receives its collaborators rather than constructing them:

```python
# BAD: hard-wired dependency
class TaskService:
    def __init__(self):
        self._repo = SqlTaskRepository(SessionLocal())
```

```python
# GOOD: injected dependency
class TaskService:
    def __init__(self, repo: TaskRepository, uow: UnitOfWork) -> None:
        self._repo = repo
        self._uow = uow
```

The good version can be tested with a fake repository and is independent of how the session is created.

### E.2 Compose at the edge

Wire concrete implementations in one place, using FastAPI dependencies:

```python
# FILE: app/composition.py
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.tasks import SqlTaskRepository
from app.repositories.uow import SqlAlchemyUnitOfWork
from app.services.tasks import TaskService


def get_task_service(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TaskService:
    return TaskService(
        repo=SqlTaskRepository(session),
        uow=SqlAlchemyUnitOfWork(session),
    )


TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
```

`Depends` is a lightweight inversion-of-control container: it constructs the session, the repository, the unit of work, and the service per request, and tears them down cleanly. For larger apps a container library is optional; the **composition root** matters more than the tool.

### E.3 The composition root

Every application has exactly one place that knows the concrete implementations. That place is the composition root:

- FastAPI dependency functions (`composition.py`).
- Worker startup that builds a service.
- CLI entry points.

Business code never imports concrete infrastructure. It imports the ports. The composition root is the only file allowed to import both sides.

### E.4 Checkpoint

- [ ] Business classes receive dependencies through constructors.
- [ ] Concrete wiring lives in one composition root.
- [ ] The service can be constructed with a fake in a test.
- [ ] `Depends` is used at the boundary, not inside the domain.

---
