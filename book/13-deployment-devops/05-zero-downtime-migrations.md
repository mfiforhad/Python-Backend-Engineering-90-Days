# 13.5 — Zero-downtime Migrations

Apply expand/contract releases, backfills, lock-safe index builds, and safe deploy ordering.

## Part E — 🟡 Zero-downtime migrations

### E.1 The compatibility rule

During a rolling deploy, **old and new code run at the same time**. A schema change is safe only if both versions can run against it. That gives one rule:

> Add first, switch later, remove last. Never break the running version.

### E.2 Expand/contract in three releases

Suppose you add `tasks.priority`.

**Release 1 — expand.** Add a nullable column. Old code ignores it; new code writes it.

```python
# FILE: migrations/versions/xxxx_add_priority.py
from alembic import op
import sqlalchemy as sa

revision = "xxxx_add_priority"
down_revision = "4f2a9c7e1b55"

def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("priority", sa.String(length=20), nullable=True),
    )

def downgrade() -> None:
    op.drop_column("tasks", "priority")
```

Deploy order: **migrate, then deploy code** that can read and write `priority` with a default of `"normal"`.

**Release 2 — backfill, then contract.** Backfill existing rows in batches while the app runs:

```python
# FILE: scripts/backfill_priority.py
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

BATCH = 1000


async def main(database_url: str) -> None:
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        while True:
            result = await conn.execute(
                text(
                    "UPDATE tasks SET priority = 'normal' "
                    "WHERE id IN ("
                    "  SELECT id FROM tasks WHERE priority IS NULL LIMIT :n"
                    ")"
                ),
                {"n": BATCH},
            )
            if result.rowcount == 0:
                break
    await engine.dispose()


if __name__ == "__main__":
    import os

    asyncio.run(main(os.environ["DATABASE_URL"]))
```

Only after every row is backfilled and the new code has been live long enough that no old replica remains do you:

```python
op.alter_column("tasks", "priority", nullable=False, server_default="normal")
op.create_index(
    "ix_tasks_priority",
    "tasks",
    ["priority"],
    postgresql_concurrently=True,
)
```

**Release 3 — contract.** Drop the old unused column or default when you are certain nothing reads it.

Never do in one release: rename a column (old code breaks), change a type in place, add `NOT NULL` without a default/backfill, or build a large index under a write lock.

### E.3 Lock-safe index builds

`CREATE INDEX` takes a `SHARE` lock that blocks writes for the duration. On a large table, use:

```sql
-- RUN IN: psql
CREATE INDEX CONCURRENTLY ix_tasks_priority ON tasks (priority);
```

`CONCURRENTLY` cannot run inside a transaction. In Alembic, use an autocommit block:

```python
with op.get_context().autocommit_block():
    op.create_index(
        "ix_tasks_priority", "tasks", ["priority"],
        postgresql_concurrently=True,
    )
```

If it fails, it leaves an **invalid** index; drop and retry. Check with:

```sql
-- RUN IN: psql
SELECT indexrelid::regclass, indisvalid
FROM pg_index
WHERE indexrelid = 'ix_tasks_priority'::regclass;
```

### E.4 Deploy order

```mermaid
sequenceDiagram
    participant CI
    participant DB
    participant Old as Old replicas
    participant New as New replicas
    CI->>DB: expand migration (compatible)
    CI->>New: start replicas, wait for readiness
    New->>DB: read/write new column
    CI->>Old: drain and stop (graceful)
    Note over CI: later release: backfill + contract
```

*Caption: the expand migration lands before any new code; old replicas keep working because the change is backward compatible.*

### E.5 Checkpoint

- [ ] The expand migration is backward compatible.
- [ ] Backfills are batched and resumable.
- [ ] `NOT NULL` and large indexes come after backfill.
- [ ] Old and new code can run together during the rollout.

---
