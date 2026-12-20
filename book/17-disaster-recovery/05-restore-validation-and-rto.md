# 17.5 — Restore Validation and RTO

Prove restored data invariants and measure actual recovery time.

## Part E — 🟡 Restore validation and RTO measurement

### E.1 The restore is the deliverable

A backup that restores but is wrong is worse than no backup, because it creates false confidence. Validation has three layers:

1. **Integrity** — the dump/backup is complete and uncorrupted.
2. **Data correctness** — counts, constraints, and business invariants hold.
3. **Application correctness** — the app can read and write against it.

### E.2 A reusable validation checklist

```sql
-- RUN IN: psql (restored database)
-- 1. Migrations applied cleanly
SELECT version_num FROM alembic_version;

-- 2. Core row counts within an expected range
SELECT
  (SELECT count(*) FROM users)  AS users,
  (SELECT count(*) FROM tasks)  AS tasks,
  (SELECT count(*) FROM orders) AS orders;

-- 3. No orphaned foreign keys
SELECT count(*) AS orphan_tasks
FROM tasks t LEFT JOIN users u ON u.id = t.owner_id
WHERE u.id IS NULL;

-- 4. Money invariants: every transfer debits and credits equal amounts
SELECT count(*) AS unbalanced_transfers
FROM (
  SELECT transfer_id, sum(amount) AS net
  FROM ledger_entries
  GROUP BY transfer_id
  HAVING sum(amount) <> 0
) x;

-- 5. Constraints are valid, not just present
SELECT conname
FROM pg_constraint
WHERE NOT convalidated;
```

### E.3 Automated invariants

```python
# FILE: tests/test_restore_invariants.py (shape)
from sqlalchemy import text


async def test_migrations_at_head(restored_session):
    version = (await restored_session.execute(
        text("SELECT version_num FROM alembic_version")
    )).scalar_one()
    assert version  # compare to the expected head revision


async def test_no_orphan_tasks(restored_session):
    count = (await restored_session.execute(text(
        "SELECT count(*) FROM tasks t "
        "LEFT JOIN users u ON u.id = t.owner_id WHERE u.id IS NULL"
    ))).scalar_one()
    assert count == 0


async def test_ledger_balances(restored_session):
    rows = (await restored_session.execute(text(
        "SELECT transfer_id, sum(amount) AS net "
        "FROM ledger_entries GROUP BY transfer_id HAVING sum(amount) <> 0"
    ))).all()
    assert rows == []
```

Run these against the restored copy before redirecting production.

### E.4 Measure the real RTO

Record each phase with timestamps:

| Phase | Started | Ended | Duration |
|---|---|---|---|
| Detected | 10:44 | 10:46 | 2 min |
| Decided | 10:46 | 10:49 | 3 min |
| Provisioned target | 10:49 | 10:55 | 6 min |
| Restored base + WAL | 10:55 | 11:12 | 17 min |
| Verified invariants | 11:12 | 11:16 | 4 min |
| Redirected traffic | 11:16 | 11:18 | 2 min |
| **Total** | 10:44 | 11:18 | **34 min** |

If the total exceeds the RTO, you now know **which phase** to fix. That is the value of measuring instead of assuming.

### E.5 Checkpoint

- [ ] You have a validation checklist that covers integrity, data, and app.
- [ ] Invariants run automatically against a restored copy.
- [ ] You recorded a real restore duration per phase.
- [ ] You know the biggest contributor to RTO and a plan to shrink it.

---
