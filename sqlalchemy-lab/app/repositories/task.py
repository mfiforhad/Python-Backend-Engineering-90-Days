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

    def get(self, task_id: UUID) -> Task | None:
        return self._session.get(Task, task_id)

    def get_with_relations(self, task_id: UUID) -> Task | None:
        stmt = (
            select(Task)
            .options(selectinload(Task.comments), joinedload(Task.owner))
            .where(Task.id == task_id)
        )
        return self._session.scalars(stmt).first()

    def list_for_owner(
        self, owner_id: UUID, limit: int = 20, offset: int = 0, status: str | None = None
    ) -> list[Task]:
        stmt = select(Task).where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
        if status:
            stmt = stmt.where(Task.status == status)
        stmt = stmt.order_by(Task.created_at.desc()).limit(limit).offset(offset)
        return list(self._session.scalars(stmt).all())

    def list_for_owner_cursor(
        self,
        owner_id: UUID,
        limit: int = 20,
        cursor_created_at: datetime | None = None,
        cursor_id: UUID | None = None,
    ) -> list[Task]:
        """Keyset pagination using created_at + id."""
        stmt = select(Task).where(Task.owner_id == owner_id, Task.deleted_at.is_(None))
        if cursor_created_at and cursor_id:
            stmt = stmt.where(
                (Task.created_at < cursor_created_at)
                | ((Task.created_at == cursor_created_at) & (Task.id < cursor_id))
            )
        stmt = stmt.order_by(Task.created_at.desc(), Task.id.desc()).limit(limit)
        return list(self._session.scalars(stmt).all())

    def create(self, owner_id: UUID, title: str, description: str | None = None) -> Task:
        task = Task(owner_id=owner_id, title=title, description=description)
        self._session.add(task)
        self._session.flush()
        return task

    def update_status(self, task_id: UUID, status: str) -> Task | None:
        task = self.get(task_id)
        if task:
            task.status = status
            self._session.flush()
        return task

    def soft_delete(self, task_id: UUID) -> Task | None:
        task = self.get(task_id)
        if task:
            task.deleted_at = datetime.now(UTC)
            self._session.flush()
        return task

    def add_comment(self, task_id: UUID, author_id: UUID, content: str) -> Comment:
        comment = Comment(task_id=task_id, author_id=author_id, content=content)
        self._session.add(comment)
        self._session.flush()
        return comment

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._owns_session:
            if exc_type:
                self._session.rollback()
            else:
                self._session.commit()
            self._session.close()
