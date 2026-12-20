# 05.5 — Safe Schema Evolution

Use expand-migrate-contract changes, batch backfills, and lock-aware production migration practices.

## Part E — Expand → migrate → contract

This is how professionals change a schema on a **live** table without downtime. We add `users.display_name` alongside `full_name` in three safe steps; the old column is retired in a later release, after no code reads it.

```mermaid
flowchart LR
    E[1. EXPAND<br/>add nullable column<br/>app writes to old + new] --> M[2. MIGRATE<br/>backfill in batches<br/>old data copied to new]
    M --> C[3. CONTRACT<br/>enforce NOT NULL<br/>app reads new; drop old later]
```

### E.1 Expand — add a nullable column

A new `NOT NULL` column on a populated table fails (existing rows have no value). So add it **nullable** first:

`migrations/versions/…_add_display_name_nullable.py`:

```python
def upgrade() -> None:
    op.add_column("users", sa.Column("display_name", sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "display_name")
```

```bash
uv run alembic upgrade head
```

`EXPECTED:`

```text
INFO  [alembic.runtime.migration] Running upgrade 0b293180dcaf -> 1586ffbcff99, add display_name nullable
```

Between deploy and backfill, the app should write **both** `full_name` and `display_name` (dual-write), so new rows are never missed.

### E.2 Migrate — backfill in batches

Do not backfill millions of rows in one statement (long locks, huge transactions). Update in **batches** until none remain. A migration runs inside one transaction by default, which would hold every row lock until the end, so wrap the loop in `autocommit_block()`. Each batch then commits on its own. If the migration stops halfway, run it again: it only touches rows that are still `NULL`.

`migrations/versions/…_backfill_display_name.py`:

```python
def upgrade() -> None:
    """Backfill display_name from email in batches to avoid long locks."""
    # autocommit_block() commits each batch, so row locks are released between batches.
    with op.get_context().autocommit_block():
        conn = op.get_bind()
        batch_size = 10000
        while True:
            result = conn.execute(
                sa.text(
                    """
                    UPDATE users
                    SET display_name = COALESCE(full_name, split_part(email, '@', 1))
                    WHERE id IN (
                        SELECT id FROM users
                        WHERE display_name IS NULL
                        ORDER BY id
                        LIMIT :batch_size
                    )
                    """
                ).bindparams(batch_size=batch_size)
            )
            if result.rowcount == 0:
                break


def downgrade() -> None:
    """Nothing to undo: clearing display_name would also erase values the app wrote."""
```

```bash
uv run alembic upgrade head
```

`EXPECTED:`

```text
INFO  [alembic.runtime.migration] Running upgrade 1586ffbcff99 -> 40fbcc91d2de, backfill display_name
```

Verify the data was copied correctly:

```bash
docker compose exec db psql -U app -d app -c "SELECT email, display_name FROM users ORDER BY email;"
```

`EXPECTED` (the seed has `full_name`, so it is copied; only a row with a `NULL` `full_name` falls back to the email prefix):

```text
        email         |  display_name
----------------------+----------------
 alice@example.com    | Alice Johnson
 bob@example.com      | Bob Smith
 carol@example.com    | Carol Lee
```

### E.3 Contract — enforce `NOT NULL`

Only when every row has a value can you make the column `NOT NULL`. Dropping `full_name` is deliberately a later deploy, after every code path reads `display_name`:

`migrations/versions/…_make_display_name_not_null.py`:

```python
def upgrade() -> None:
    conn = op.get_bind()
    null_count = conn.execute(
        sa.text("SELECT COUNT(*) FROM users WHERE display_name IS NULL")
    ).scalar()
    if null_count > 0:
        raise RuntimeError(f"{null_count} rows still NULL — backfill incomplete")
    op.alter_column("users", "display_name", nullable=False)


def downgrade() -> None:
    op.alter_column("users", "display_name", nullable=True)
```

```bash
uv run alembic upgrade head
```

`EXPECTED:`

```text
INFO  [alembic.runtime.migration] Running upgrade 40fbcc91d2de -> 2f4c78e13aeb, make display_name not null
```

Confirm the constraint and the chain:

```bash
docker compose exec db psql -U app -d app -c "\d users" | grep display_name
uv run alembic history
```

`EXPECTED`:

```text
 display_name     | character varying(100) |           | not null |
```

```text
40fbcc91d2de -> 2f4c78e13aeb (head), make display_name not null
1586ffbcff99 -> 40fbcc91d2de, backfill display_name
0b293180dcaf -> 1586ffbcff99, add display_name nullable
<base> -> 0b293180dcaf, create users tasks comments tables
```

Finally, update the model so it matches the database by adding `display_name: Mapped[str] = mapped_column(String(100), nullable=False)` to `User` next to the existing `full_name`. This sync step matters: **the model must reflect reality** or you get confusing runtime errors. Drop `full_name` from the model and database in a later release, once no code reads it.

### E.4 Why review for locks

| Step | Lock risk | Mitigation |
|---|---|---|
| `ADD COLUMN ... NULL` | brief metadata lock (fast in Postgres ≥ 11) | safe as-is |
| `UPDATE` all rows | long row locks, huge WAL, blocks writes | batch it |
| `ALTER COLUMN SET NOT NULL` | full-table scan and `ACCESS EXCLUSIVE` lock | only on a fully backfilled table; consider a `NOT VALID` CHECK then validate |
| `DROP COLUMN` | brief lock | safe after code no longer reads the column |

### Checkpoint E

- [ ] The three expand–contract migrations are applied (`alembic history` shows the full chain).
- [ ] `display_name` is `NOT NULL` in `psql`.
- [ ] Old rows got backfilled correctly.
- [ ] You can explain why the column was added nullable first, and why dropping `full_name` waits for a later deploy.

### Active recall — Part E

**Basic (5)**
1. What are the three phases of expand–contract?
2. Why add a new column as nullable first?
3. What does "backfill" mean?
4. Why backfill in batches?
5. When is it safe to drop the old column?

**Conceptual (5)**
6. Why does a single giant `UPDATE` hurt a live database?
7. Why dual-write during the expand phase?
8. What lock does `ALTER COLUMN SET NOT NULL` take?
9. Why must the model be updated to match the final schema?
10. Why can a migration not simply drop the old column first?

**Coding (3)**
11. Write an `op.add_column` that adds `nickname VARCHAR(50)` nullable.
12. Write a batched `UPDATE` loop with a 5,000-row batch bound.
13. Write the guard that raises if any rows are still `NULL` before setting `NOT NULL`.

**Real-world scenario (2)**
14. A 50-million-row table needs a new required column. Outline the deploy steps so no request ever sees a broken state.
15. You must rename `full_name` to `display_name` with zero downtime. Why is a plain `ALTER TABLE RENAME` risky for a rolling deploy?

**Explain it to a child (1)**
16. How would you explain changing a column on a live system safely to a 10-year-old?

### Production considerations — Part E

- Spread expand–contract over **multiple deploys** so each step is independently safe and reversible.
- Use `NOT VALID` + `VALIDATE CONSTRAINT` for `CHECK`/`FK` constraints on big tables to avoid long exclusive locks.
- Keep migrations idempotent-ish where possible and observable.
- Test the full sequence against a production-sized copy, not an empty DB.

### Security notes — Part E

- Schema changes can expose data (e.g., a new column that copies PII). Treat backfills as data-handling events.
- Restrict who can run migrations in production; audit every change.
- Never log row contents during a backfill.

---
