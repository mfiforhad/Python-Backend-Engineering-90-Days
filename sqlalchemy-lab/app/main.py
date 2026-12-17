#!/usr/bin/env python
"""
Chapter 05 Demo: SQLAlchemy 2.0 queries with eager loading, N+1 demonstration,
and cursor pagination.
Run with: uv run python -m app.main
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.db.session import SessionLocal, engine
from app.models import Comment, Task, User
from app.repositories.task import TaskRepository


def demo_basic_crud():
    print("=" * 60)
    print("DEMO: Basic CRUD with TaskRepository")
    print("=" * 60)

    with TaskRepository() as repo:
        # Create a user first
        user = User(
            id=uuid4(),
            email=f"demo_{uuid4().hex[:8]}@example.com",
            hashed_password="hashed_password_here",
            display_name="Demo User",
            full_name="Demo User",
            is_active=True,
        )
        repo._session.add(user)
        repo._session.flush()
        print(f"Created user: {user.email} (id={user.id})")

        # Create tasks
        task1 = repo.create(user.id, "Learn SQLAlchemy", "Study ORM patterns")
        task2 = repo.create(user.id, "Build API", "Create FastAPI endpoints")
        print(f"Created task 1: {task1.title} (id={task1.id})")
        print(f"Created task 2: {task2.title} (id={task2.id})")

        # Add comments
        repo.add_comment(task1.id, user.id, "Great start!")
        repo.add_comment(task1.id, user.id, "Don't forget relationships")
        repo.add_comment(task2.id, user.id, "Use Pydantic for validation")
        print("Added 3 comments")

        # Read with eager loading (1 query for task + comments + owner)
        task_with_relations = repo.get_with_relations(task1.id)
        print(f"\nEager loaded task: {task_with_relations.title}")
        print(f"  Owner: {task_with_relations.owner.email}")
        print(f"  Comments: {len(task_with_relations.comments)}")
        for c in task_with_relations.comments:
            print(f"    - {c.content}")

        # Update status
        repo.update_status(task1.id, "in_progress")
        print("\nUpdated task1 status to 'in_progress'")

        # Soft delete
        repo.soft_delete(task2.id)
        print("Soft deleted task2")


def demo_n_plus_one():
    print("\n" + "=" * 60)
    print("DEMO: N+1 Problem Demonstration")
    print("=" * 60)

    # Enable SQL echo to see queries
    engine.echo = True

    with SessionLocal() as session:
        # Create test data
        user = User(
            id=uuid4(),
            email=f"n1_{uuid4().hex[:8]}@example.com",
            hashed_password="x",
            full_name="N+1 User",
            display_name="N+1 User",
            is_active=True,
        )
        session.add(user)
        session.flush()

        tasks = []
        for i in range(3):
            task = Task(owner_id=user.id, title=f"Task {i}", description=f"Desc {i}")
            session.add(task)
            tasks.append(task)
        session.flush()

        for task in tasks:
            for j in range(2):
                comment = Comment(
                    task_id=task.id, author_id=user.id, content=f"Comment {j} on {task.title}"
                )
                session.add(comment)
        session.commit()

        print("\n--- LAZY LOADING (N+1) ---")
        # This will cause N+1: 1 query for tasks + N queries for comments
        stmt = select(Task).where(Task.owner_id == user.id, Task.deleted_at.is_(None))
        tasks = session.scalars(stmt).all()
        for task in tasks:
            # Accessing task.comments triggers lazy load per task
            _ = len(task.comments)

        print("\n--- EAGER LOADING with selectinload (2 queries) ---")
        session.expire_all()
        stmt = (
            select(Task)
            .options(selectinload(Task.comments))
            .where(Task.owner_id == user.id, Task.deleted_at.is_(None))
        )
        tasks = session.scalars(stmt).all()
        for task in tasks:
            _ = len(task.comments)  # Already loaded

        print("\n--- EAGER LOADING with joinedload for many-to-one (1 query) ---")
        session.expire_all()
        stmt = (
            select(Task)
            .options(joinedload(Task.owner))
            .where(Task.owner_id == user.id, Task.deleted_at.is_(None))
        )
        tasks = session.scalars(stmt).all()
        for task in tasks:
            _ = task.owner.email  # Already loaded

    engine.echo = False


def demo_cursor_pagination():
    print("\n" + "=" * 60)
    print("DEMO: Cursor Pagination (Keyset Pagination)")
    print("=" * 60)

    with TaskRepository() as repo:
        # Create a user with many tasks
        user = User(
            id=uuid4(),
            email=f"page_{uuid4().hex[:8]}@example.com",
            hashed_password="x",
            full_name="Pagination User",
            display_name="Pagination User",
            is_active=True,
        )
        repo._session.add(user)
        repo._session.flush()

        # Create 25 tasks
        # now() is the same for every row in one transaction, so set distinct times here.
        start = datetime.now(UTC)
        for i in range(25):
            repo._session.add(
                Task(
                    owner_id=user.id,
                    title=f"Task {i:02d}",
                    description=f"Description {i}",
                    created_at=start + timedelta(seconds=i),
                )
            )
        repo._session.flush()

        print("Created 25 tasks")

        # Page 1
        page1 = repo.list_for_owner_cursor(user.id, limit=10)
        print("\nPage 1 (10 items):")
        for t in page1:
            print(f"  {t.title} (created={t.created_at})")

        # Page 2 - use last item as cursor
        last = page1[-1]
        page2 = repo.list_for_owner_cursor(
            user.id, limit=10, cursor_created_at=last.created_at, cursor_id=last.id
        )
        print("\nPage 2 (10 items):")
        for t in page2:
            print(f"  {t.title} (created={t.created_at})")

        # Page 3
        last = page2[-1]
        page3 = repo.list_for_owner_cursor(
            user.id, limit=10, cursor_created_at=last.created_at, cursor_id=last.id
        )
        print("\nPage 3 (5 items):")
        for t in page3:
            print(f"  {t.title} (created={t.created_at})")


def demo_pool_settings():
    print("\n" + "=" * 60)
    print("DEMO: Connection Pool Configuration")
    print("=" * 60)

    print(f"Pool size: {engine.pool.size()}")
    print(f"Max overflow: {engine.pool._max_overflow}")
    print(f"Pool timeout: {engine.pool._timeout}")
    print(f"Pre-ping enabled: {engine.pool._pre_ping}")
    print(f"Recycle (seconds): {engine.pool._recycle}")


if __name__ == "__main__":
    print("Starting Chapter 05 SQLAlchemy Demo\n")

    demo_pool_settings()
    demo_basic_crud()
    demo_n_plus_one()
    demo_cursor_pagination()

    print("\n" + "=" * 60)
    print("All demos completed successfully!")
    print("=" * 60)
