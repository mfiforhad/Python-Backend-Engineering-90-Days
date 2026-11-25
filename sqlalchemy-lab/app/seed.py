"""Deterministic seed data for the Chapter 05 demo and exercises.

Run with: uv run python -m app.seed
Idempotent: truncates and re-inserts a fixed dataset so output is reproducible.
"""

from uuid import UUID

from sqlalchemy import text

from app.db.session import SessionLocal
from app.models import Comment, Task, User

# Fixed UUIDs so foreign keys and output are stable across runs.
USERS = [
    ("11111111-1111-1111-1111-111111111111", "alice@example.com", "Alice Johnson"),
    ("22222222-2222-2222-2222-222222222222", "bob@example.com", "Bob Smith"),
    ("33333333-3333-3333-3333-333333333333", "carol@example.com", "Carol Lee"),
]

TASKS = [
    # (id, owner, title, description, status)
    (
        "a0000000-0000-0000-0000-000000000001",
        "11111111-1111-1111-1111-111111111111",
        "Write release notes",
        "Draft the v1.0 notes",
        "todo",
    ),
    (
        "a0000000-0000-0000-0000-000000000002",
        "11111111-1111-1111-1111-111111111111",
        "Fix login bug",
        "Session expires too early",
        "in_progress",
    ),
    (
        "a0000000-0000-0000-0000-000000000003",
        "22222222-2222-2222-2222-222222222222",
        "Review pricing page",
        "Check copy and layout",
        "todo",
    ),
    (
        "a0000000-0000-0000-0000-000000000004",
        "22222222-2222-2222-2222-222222222222",
        "Deploy staging",
        "Push build to staging",
        "done",
    ),
    (
        "a0000000-0000-0000-0000-000000000005",
        "33333333-3333-3333-3333-333333333333",
        "Plan Q3 roadmap",
        "Collect team input",
        "todo",
    ),
]

COMMENTS = [
    # (id, task, author, content)
    (
        "c0000000-0000-0000-0000-000000000001",
        "a0000000-0000-0000-0000-000000000001",
        "22222222-2222-2222-2222-222222222222",
        "Add the migration section.",
    ),
    (
        "c0000000-0000-0000-0000-000000000002",
        "a0000000-0000-0000-0000-000000000001",
        "33333333-3333-3333-3333-333333333333",
        "Mention the rollback plan.",
    ),
    (
        "c0000000-0000-0000-0000-000000000003",
        "a0000000-0000-0000-0000-000000000002",
        "11111111-1111-1111-1111-111111111111",
        "Repro: token TTL is 5m.",
    ),
    (
        "c0000000-0000-0000-0000-000000000004",
        "a0000000-0000-0000-0000-000000000004",
        "22222222-2222-2222-2222-222222222222",
        "Staging looks good.",
    ),
]


def seed() -> None:
    with SessionLocal() as session:
        session.execute(text("TRUNCATE comments, tasks, users RESTART IDENTITY CASCADE"))
        for uid, email, name in USERS:
            session.add(
                User(
                    id=UUID(uid),
                    email=email,
                    hashed_password="x" * 10,
                    full_name=name,
                    is_active=True,
                    display_name=name.split()[0],
                )
            )
        session.flush()
        for tid, owner, title, desc, status in TASKS:
            session.add(
                Task(
                    id=UUID(tid),
                    owner_id=UUID(owner),
                    title=title,
                    description=desc,
                    status=status,
                )
            )
        session.flush()
        for cid, tid, author, content in COMMENTS:
            session.add(
                Comment(
                    id=UUID(cid),
                    task_id=UUID(tid),
                    author_id=UUID(author),
                    content=content,
                )
            )
        session.commit()


if __name__ == "__main__":
    seed()
    print("Seeded 3 users, 5 tasks, 4 comments.")
