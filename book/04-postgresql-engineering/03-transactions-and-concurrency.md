# 04/03 — Transactions and Concurrency

> **You are here:** [04 overview](README.md) → [02 Indexes and query plans](02-indexes-and-query-plans.md) → **03 Transactions and concurrency** → [04 Operations and security](04-operations-and-security.md)

Indexes make a query fast. Transactions make the answer correct when two requests touch the same row at the same time. This file is about the second problem.

## What you will build

- Transactions, savepoints, and isolation-level experiments.
- A reproducible lost update and its fix.
- A write-skew anomaly and the fixes that actually prevent it.
- A deadlock and its fix.
- A `SKIP LOCKED` job queue.
- Optimistic locking with a version column.
- Timeouts that stop runaway work.

## Why it matters

Concurrency bugs are invisible in a single-user demo and common in production. Two requests read the same counter, both write `1`, and one increment vanishes. Two transactions lock rows in opposite orders and one dies with `deadlock detected`.

These are not exotic. They happen in checkout, inventory, bookings, wallets, and background workers. PostgreSQL gives you the tools; you have to choose the right one.

Two analogies:

- **A transaction is a bank transfer.** Either both sides move or neither does.
- **`SKIP LOCKED` is a turnstile that skips occupied lanes.** A worker takes the next free job instead of waiting behind a busy one.

## New terms

| Term | Meaning |
|---|---|
| **Transaction** | A group of statements that commit or roll back together. |
| **Savepoint** | A named point inside a transaction that you can roll back to. |
| **Isolation level** | How much concurrent transactions can see of each other. |
| **Dirty read** | Reading uncommitted data. PostgreSQL does not allow this. |
| **Non-repeatable read** | Re-reading the same row inside one transaction gives a different value. |
| **Phantom read** | Re-running a query returns new rows inserted by another transaction. |
| **Serialization failure** | PostgreSQL aborts a transaction because it cannot prove the result is serializable. Retry it. |
| **Lost update** | Two transactions read the same value and both write based on it; one update disappears. |
| **Row lock** | A lock on one row, usually taken by `UPDATE`, `DELETE`, or `SELECT ... FOR UPDATE`. |
| **Table lock** | A lock on a whole table, often taken by DDL such as `ALTER TABLE`. |
| **Deadlock** | Two transactions each wait for a lock the other holds. PostgreSQL aborts one. |
| **Advisory lock** | A lock with an application-chosen number, used for coordination outside row data. |
| **`SKIP LOCKED`** | Skip rows that are already locked instead of waiting. |
| **`NOWAIT`** | Fail immediately if a lock cannot be taken. |
| **`statement_timeout`** | Maximum time a single statement may run before PostgreSQL cancels it. |

## Before you start

The lab from [00 Mental model and lab](00-mental-model-and-lab.md) must exist. The concurrency experiments need **two terminals**.

Open two `psql` sessions. Each block below is typed at the `psql` prompt (**RUN IN: psql**).

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi
```

Run the command in a second terminal as well.

> **Warning:** These examples change rows. Use the lab database, never production. Where a change must not persist, the example rolls back.

---

## Part G — Transactions and isolation

A transaction groups statements. Isolation controls what concurrent transactions see.

### G1. BEGIN, COMMIT, ROLLBACK, and savepoints

**RUN IN: psql**

```sql
BEGIN;
UPDATE tasks SET title = 'Savepoint base'
WHERE id = 'c0000001-0000-4000-8000-000000000001';
SAVEPOINT sp1;
UPDATE tasks SET title = 'Savepoint changed'
WHERE id = 'c0000001-0000-4000-8000-000000000001';
ROLLBACK TO sp1;
COMMIT;
```

Expected output:

```text
BEGIN
UPDATE 1
SAVEPOINT
UPDATE 1
ROLLBACK
COMMIT
```

After the commit, the title is `Savepoint base`. The second update was rolled back to the savepoint.

Savepoints are useful for partial recovery inside a larger transaction. They are not a substitute for a clean transaction boundary.

> **Analogy:** A savepoint is a checkpoint in a video game. You can retry from there without replaying the whole level, but it is still one level, not a separate game.

### G2. Isolation levels

| Level | Sees | Allows | Use when |
|---|---|---|---|
| **Read Uncommitted** | Treated as Read Committed in PostgreSQL. | No dirty reads. | Never needed in PostgreSQL. |
| **Read Committed** | A new snapshot for each statement. | Non-repeatable reads, phantom reads. | Default; most web requests. |
| **Repeatable Read** | One snapshot for the whole transaction. | Serialization failures on concurrent updates. | Reports that must be consistent. |
| **Serializable** | One snapshot plus serialization checks. | Serialization failures; retry required. | Critical invariants, money, inventory. |

> **Analogy:** Isolation levels are different blinds on the same window. Read Committed adjusts the view for every statement; Repeatable Read freezes it for the whole conversation.

Set the level:

**RUN IN: psql**

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
-- statements
COMMIT;
```

Or:

**RUN IN: psql**

```sql
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
```

### G3. Read Committed demo

Open two terminals. In both, connect:

**RUN IN: Any shell**

```bash
docker compose exec db psql -U app -d taskapi
```

The exact counts below assume you ran the trigger example in [01 Data types and advanced SQL](01-data-types-and-advanced-sql.md), which changed one task to `done`. If your counts differ by a few, that is expected. Focus on whether the two counts change.

Terminal 1:

**RUN IN: psql**

```sql
BEGIN;
SELECT count(*) AS before_count FROM tasks WHERE status = 'todo';
SELECT pg_sleep(3);
SELECT count(*) AS after_count FROM tasks WHERE status = 'todo';
COMMIT;
```

Terminal 2, while terminal 1 sleeps:

**RUN IN: psql**

```sql
UPDATE tasks
SET status = 'done'
WHERE id = (
    SELECT id FROM tasks
    WHERE status = 'todo'
    LIMIT 1
);
```

Expected terminal 1 output on the test database:

```text
 before_count
--------------
        40001
(1 row)

 after_count
-------------
        40000
(1 row)
```

The two statements saw different snapshots. That is Read Committed: each statement gets a fresh view.

### G4. Repeatable Read demo

Run the same experiment, but start terminal 1 with:

**RUN IN: psql**

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
```

Expected output:

```text
 before_count
--------------
        40000
(1 row)

 after_count
-------------
        40000
(1 row)
```

The transaction sees one snapshot for its whole life. The update in terminal 2 is invisible until the transaction ends.

### G5. Lost update

A lost update happens when two transactions read the same value and both write based on it.

> **Analogy:** A lost update is two editors opening the same document, both changing the title, and the second save silently overwriting the first.

Set a counter.

**RUN IN: psql**

```sql
UPDATE tasks SET priority_score = 0
WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Terminal 1:

**RUN IN: psql**

```sql
BEGIN;
SELECT priority_score AS read_value
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(3);
UPDATE tasks
SET priority_score = 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2, at the same time:

**RUN IN: psql**

```sql
BEGIN;
SELECT priority_score AS read_value
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(3);
UPDATE tasks
SET priority_score = 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Both read `0`. Both write `1`. Final value:

**RUN IN: psql**

```sql
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Expected output:

```text
 priority_score
----------------
              1
(1 row)
```

One increment disappeared. This is the classic lost update.

The fix: lock the row before reading it.

Terminal 1:

**RUN IN: psql**

```sql
BEGIN;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002'
FOR UPDATE;
SELECT pg_sleep(3);
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2:

**RUN IN: psql**

```sql
BEGIN;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002'
FOR UPDATE;
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2 waits at `FOR UPDATE` until terminal 1 commits. Then it reads the updated value (`1`) and increments to `2`.

Expected final value:

```text
 priority_score
----------------
              2
(1 row)
```

`FOR UPDATE` is **pessimistic locking**: you assume a conflict and block early. Keep the locked section short. Do not hold a row lock while waiting for a user or calling a slow API.

### G5a. Write skew

Write skew is a lost update across rows. Two transactions read overlapping data, each writes a different row, and both commit even though the combined result breaks an invariant.

Example: a clinic requires at least two doctors on call. Two doctors are on call. Two transactions each see “two on call,” each sets a different doctor off call, and both commit. The invariant is now broken.

**RUN IN: psql**

```sql
CREATE TABLE IF NOT EXISTS on_call (
  doctor_id integer PRIMARY KEY,
  is_on_call boolean NOT NULL
);

TRUNCATE on_call;
INSERT INTO on_call VALUES (1, true), (2, true);

-- Session A
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT count(*) FROM on_call WHERE is_on_call;
UPDATE on_call SET is_on_call = false WHERE doctor_id = 1;

-- Session B, before A commits
BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT count(*) FROM on_call WHERE is_on_call;
UPDATE on_call SET is_on_call = false WHERE doctor_id = 2;

-- Commit both.
COMMIT;  -- A
COMMIT;  -- B
SELECT * FROM on_call;
```

`EXPECTED:` both rows are `false`. Each transaction updated a different row, so Repeatable Read did not detect a conflict.

Run Session A and Session B in two separate `psql` windows. The block above shows both sessions together for reading; running it as one script produces “transaction already in progress” warnings and does not test concurrency.

Fixes:

1. Use `SERIALIZABLE`. PostgreSQL tracks read/write dependencies and aborts one transaction with SQLSTATE `40001`.
2. Lock the rows you read with `SELECT ... FOR UPDATE` before checking the invariant.
3. Materialize the conflict: maintain a single counter row or a constraint that both transactions must update.

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT count(*) FROM on_call WHERE is_on_call;
UPDATE on_call SET is_on_call = false WHERE doctor_id = 1;
COMMIT;
```

Retry the aborted transaction. Do not catch `40001` and continue with stale reads.

Write skew is why “Repeatable Read is enough” is incomplete. It prevents non-repeatable reads, not every invariant violation.

### G6. Optimistic locking

An alternative is a version column:

**RUN IN: psql**

```sql
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 0;
```

Update with the expected version:

**RUN IN: psql**

```sql
UPDATE tasks
SET title = 'Optimistic A', version = version + 1
WHERE id = 'c0000003-0000-4000-8000-000000000003'
  AND version = 0;
```

Expected:

```text
UPDATE 1
```

A second client that still has version `0` tries:

**RUN IN: psql**

```sql
UPDATE tasks
SET title = 'Optimistic B', version = version + 1
WHERE id = 'c0000003-0000-4000-8000-000000000003'
  AND version = 0;
```

Expected:

```text
UPDATE 0
```

Zero rows updated means someone else changed the row. The application reloads, merges, and retries.

Optimistic locking is good for low-contention edits. Pessimistic locking is better when conflicts are frequent and retries are expensive.

### G7. Serialization failure and retry

Under `SERIALIZABLE`, PostgreSQL may abort a transaction to preserve correctness.

Terminal 1:

**RUN IN: psql**

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(2);
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Terminal 2:

**RUN IN: psql**

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT priority_score
FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
UPDATE tasks
SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

One transaction can fail with:

```text
ERROR:  could not serialize access due to concurrent update
```

That is not a bug. It is PostgreSQL refusing to produce a result that could not have happened serially.

The application must:

1. Catch SQLSTATE `40001`.
2. Roll back.
3. Retry the whole transaction with a small random delay.
4. Give up after a limit.

Do not retry forever. Do not retry only the failed statement; retry the whole transaction.

### G8. Which isolation level should you use?

Start with **Read Committed**. It is the default and is enough for most CRUD endpoints.

Use **Repeatable Read** for reports that need a consistent snapshot across several queries.

Use **Serializable** for invariants that must be true across multiple rows, such as:

- Inventory cannot go below zero.
- A seat cannot be double-booked.
- A ledger must balance.
- A username must be unique across a complex workflow.

Serializable is not free. It can abort transactions under contention. Design for retries.

### Checkpoint G

You can:

- Explain Read Committed vs Repeatable Read.
- Reproduce a lost update.
- Fix it with `FOR UPDATE`.
- Explain optimistic locking.
- Recognize a serialization failure and retry the transaction.

---

## Part H — Locks and concurrency

PostgreSQL locks are mostly automatic. You need to know when it takes locks and how to avoid waiting forever.

### H1. Row lock modes

| Mode | Taken by | Conflicts with |
|---|---|---|
| `FOR UPDATE` | `SELECT ... FOR UPDATE` | Other `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE`, `FOR KEY SHARE`, and writes. |
| `FOR NO KEY UPDATE` | `UPDATE` that does not change a key. | `FOR UPDATE`, `FOR NO KEY UPDATE`, `FOR SHARE`. |
| `FOR SHARE` | `SELECT ... FOR SHARE` | `FOR UPDATE`, `FOR NO KEY UPDATE`, and writes. |
| `FOR KEY SHARE` | `SELECT ... FOR KEY SHARE`; foreign key checks. | `FOR UPDATE` and key-changing updates. |

For application code, `FOR UPDATE` is the common choice.

> **Analogy:** A row lock is the key to a shared bathroom. Others can wait in line, or with `NOWAIT` they leave immediately; `SKIP LOCKED` lets them try the next free stall.

`NOWAIT` fails immediately instead of waiting.

**RUN IN: psql**

```sql
SELECT id FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE NOWAIT;
```

`SKIP LOCKED` skips rows that are already locked.

**RUN IN: psql**

```sql
SELECT id FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

### H2. SKIP LOCKED as a job queue

`SKIP LOCKED` is the standard PostgreSQL pattern for a simple job queue.

> **Analogy:** `SKIP LOCKED` is the deli counter calling “next available.” A worker does not wait for the customer already being served; it takes the next free ticket.

Terminal 1 locks job 1:

**RUN IN: psql**

```sql
BEGIN;
SELECT id, status
FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE;
SELECT pg_sleep(4);
COMMIT;
```

Terminal 2 asks for the next job:

**RUN IN: psql**

```sql
SELECT id, status
FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

Expected terminal 2 output:

```text
 id | status
----+---------
  2 | pending
(1 row)
```

Terminal 2 did not wait for job 1. It skipped the locked row and took job 2.

A worker can use:

**RUN IN: psql**

```sql
BEGIN;

WITH next_job AS (
    SELECT id
    FROM jobs
    WHERE status = 'pending'
    ORDER BY id
    LIMIT 1
    FOR UPDATE SKIP LOCKED
)
UPDATE jobs
SET status = 'running'
WHERE id IN (SELECT id FROM next_job)
RETURNING id;

COMMIT;
```

Rules for this pattern:

- Keep the transaction short.
- Mark the job `running` in the same transaction that locks it.
- On success, mark `done`.
- On failure, mark `failed` or return it to `pending` with a retry count.
- Add a visibility timeout so a crashed worker does not leave a job `running` forever.
- Do not use `SKIP LOCKED` when every row must be processed in strict order.

### H3. Deadlocks

A deadlock happens when two transactions each hold a lock the other needs.

> **Analogy:** A deadlock is two kids each holding a toy the other wants. Neither lets go, so the teacher (PostgreSQL) sends one back to their seat and lets the other finish.

Both sessions target the same first two task IDs. The subqueries make the example reproducible without hardcoding UUIDs.

Terminal 1:

**RUN IN: psql**

```sql
BEGIN;
UPDATE tasks SET title = 'Deadlock A1'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'Deadlock A2'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
COMMIT;
```

Terminal 2, at the same time:

**RUN IN: psql**

```sql
BEGIN;
UPDATE tasks SET title = 'Deadlock B1'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'Deadlock B2'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
COMMIT;
```

One transaction fails with:

```text
ERROR:  deadlock detected
DETAIL:  Process 29424 waits for ShareLock on transaction 964;
         blocked by process 28084.
         Process 28084 waits for ShareLock on transaction 963;
         blocked by process 29424.
HINT:  See server log for query details.
CONTEXT:  while locking tuple (714,21) in relation "tasks"
ROLLBACK
```

The other transaction commits.

How to prevent deadlocks:

- Lock rows in a consistent order.
- Keep transactions short.
- Avoid user interaction while holding locks.
- Use one transaction per logical unit of work.
- Retry deadlock victims (SQLSTATE `40P01`).

Consistent order example: if you must update two tasks, always update the one with the smaller UUID first. Both transactions then wait in the same direction instead of forming a cycle.

### H4. Table locks and DDL

DDL takes stronger locks than DML:

- `ALTER TABLE` usually takes `ACCESS EXCLUSIVE`.
- `CREATE INDEX` (without `CONCURRENTLY`) blocks writes.
- `DROP TABLE` takes `ACCESS EXCLUSIVE`.
- `TRUNCATE` takes `ACCESS EXCLUSIVE`.

An `ACCESS EXCLUSIVE` lock waits for all readers and writers to finish. A long-running query can block your migration. Your migration can then block every new query behind it.

Use:

**RUN IN: psql**

```sql
SET lock_timeout = '2s';
```

Then run the DDL. If it cannot get the lock, it fails quickly instead of blocking the whole application.

For indexes, use `CREATE INDEX CONCURRENTLY`. For table rewrites, use a migration tool and a maintenance window, or an online tool such as `pg_repack`.

### H5. Advisory locks

Advisory locks are application-level locks identified by a number.

> **Analogy:** An advisory lock is a meeting-room reservation on the shared calendar. PostgreSQL records the reservation, but it does not stop you from using the room for something else.

**RUN IN: psql**

```sql
SELECT pg_advisory_lock(42);
SELECT pg_advisory_unlock(42);
```

Expected output:

```text
 pg_advisory_lock
------------------

(1 row)

 pg_advisory_unlock
--------------------
 t
(1 row)
```

Use them for:

- Only one worker should run a cleanup job.
- Only one process should rebuild a cache.
- A coarse lock around an external resource.

Do not use them as a replacement for row locks. They do not protect rows automatically. You must use the same key everywhere.

There is also a transaction-level form:

**RUN IN: psql**

```sql
SELECT pg_advisory_xact_lock(42);
```

It releases automatically at commit or rollback.

### H6. Lock monitoring

See blocked sessions.

**RUN IN: psql**

```sql
SELECT pid,
       pg_blocking_pids(pid) AS blocked_by,
       left(query, 60) AS query
FROM pg_stat_activity
WHERE cardinality(pg_blocking_pids(pid)) > 0;
```

See locks on a table.

**RUN IN: psql**

```sql
SELECT locktype,
       relation::regclass AS relation,
       mode,
       granted,
       pid
FROM pg_locks
WHERE relation = 'tasks'::regclass
ORDER BY pid, mode;
```

If a session is idle in transaction, it may be holding locks while doing nothing. Find it.

**RUN IN: psql**

```sql
SELECT pid, state, now() - xact_start AS transaction_age, left(query, 60)
FROM pg_stat_activity
WHERE state = 'idle in transaction'
ORDER BY transaction_age DESC;
```

### H7. Timeouts

Set timeouts so one bad query cannot hold resources forever.

**RUN IN: psql**

```sql
SET statement_timeout = '5s';
SET lock_timeout = '2s';
SET idle_in_transaction_session_timeout = '30s';
```

Test `statement_timeout`.

**RUN IN: psql**

```sql
SET statement_timeout = '100ms';
SELECT pg_sleep(1);
```

Expected error:

```text
ERROR:  canceling statement due to statement timeout
```

Reset the timeout for your session.

**RUN IN: psql**

```sql
RESET statement_timeout;
```

In production, after creating the application role in 04 J1, set defaults per role:

**RUN IN: psql**

```sql
ALTER ROLE app_rw SET statement_timeout = '5s';
ALTER ROLE app_rw SET idle_in_transaction_session_timeout = '30s';
```

Be careful with long-running analytics. Give the analytics role a larger timeout, or run reports on a replica.

### H8. Double-booking lab

An exclusion constraint is enforced with a predicate lock, so two concurrent inserts cannot both commit an overlap.

Use the `bookings` table from 01 C8. Open two psql sessions.

Session A starts a booking and holds the transaction open.

**RUN IN: psql (session A)**

```sql
BEGIN;
INSERT INTO bookings (room_id, during) VALUES
('aaaaaaaa-0000-4000-8000-000000000001',
 tstzrange('2026-02-01 09:00+00', '2026-02-01 10:00+00'));
```

Session B tries to book an overlapping slot.

**RUN IN: psql (session B)**

```sql
INSERT INTO bookings (room_id, during) VALUES
('aaaaaaaa-0000-4000-8000-000000000001',
 tstzrange('2026-02-01 09:30+00', '2026-02-01 10:30+00'));
```

Session B blocks. Commit session A.

**RUN IN: psql (session A)**

```sql
COMMIT;
```

Session B now fails with SQLSTATE `23P01` (`exclusion_violation`). The second booking never commits. The database enforces the rule even when the application checks first and two requests race.

### H9. Ledger lab

Some invariants span rows. A ledger transaction is balanced only when the sum of its entries is zero. A row-level `CHECK` cannot enforce that.

Create the tables.

**RUN IN: psql**

```sql
CREATE TABLE IF NOT EXISTS accounts (
    id BIGINT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ledger_entries (
    id BIGSERIAL PRIMARY KEY,
    entry_group UUID NOT NULL,
    account_id BIGINT NOT NULL REFERENCES accounts(id),
    amount NUMERIC(14,2) NOT NULL CHECK (amount <> 0)
);
```

Add a deferred constraint trigger. It runs at commit, after all rows in the transaction are visible.

**RUN IN: psql**

```sql
CREATE OR REPLACE FUNCTION check_ledger_balance() RETURNS trigger AS $$
DECLARE
    grp UUID;
BEGIN
    grp := COALESCE(NEW.entry_group, OLD.entry_group);
    IF (SELECT COALESCE(sum(amount), 0) FROM ledger_entries WHERE entry_group = grp) <> 0 THEN
        RAISE EXCEPTION 'ledger group % is unbalanced', grp;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS ledger_balance_check ON ledger_entries;
CREATE CONSTRAINT TRIGGER ledger_balance_check
AFTER INSERT OR UPDATE OR DELETE ON ledger_entries
DEFERRABLE INITIALLY DEFERRED
FOR EACH ROW EXECUTE FUNCTION check_ledger_balance();
```

Seed two accounts.

**RUN IN: psql**

```sql
INSERT INTO accounts (id, name) VALUES (1, 'Cash'), (2, 'Revenue')
ON CONFLICT (id) DO NOTHING;
```

A balanced transfer commits.

**RUN IN: psql**

```sql
BEGIN;
INSERT INTO ledger_entries (entry_group, account_id, amount) VALUES
('bbbbbbbb-0000-4000-8000-000000000001', 1, -100.00),
('bbbbbbbb-0000-4000-8000-000000000001', 2,  100.00);
COMMIT;
```

An unbalanced transfer fails at commit, not at the first insert.

**RUN IN: psql**

```sql
BEGIN;
INSERT INTO ledger_entries (entry_group, account_id, amount) VALUES
('bbbbbbbb-0000-4000-8000-000000000002', 1, -100.00);
COMMIT;
```

Expected error:

```text
ERROR:  ledger group bbbbbbbb-0000-4000-8000-000000000002 is unbalanced
```

The deferred trigger is the point: during the transaction the ledger may be temporarily unbalanced, but it cannot commit that way. Use `NUMERIC`, not `float`, for money.

### Checkpoint H

You can:

- Explain the difference between `FOR UPDATE` and `SKIP LOCKED`.
- Reproduce a deadlock.
- Explain how lock ordering prevents deadlocks.
- Set `statement_timeout` and `lock_timeout`.
- Find blocked sessions with `pg_blocking_pids`.
- Prevent double bookings with an exclusion constraint.
- Enforce a multi-row invariant with a deferred constraint trigger.

---

## What just happened

You made concurrent updates correct:

- You used transactions and savepoints.
- You saw Read Committed get a new snapshot per statement and Repeatable Read use one snapshot.
- You reproduced a lost update and fixed it with `FOR UPDATE`.
- You used optimistic locking with a version column.
- You recognized a serialization failure and learned to retry the whole transaction.
- You used `SKIP LOCKED` for a worker queue.
- You reproduced and prevented a deadlock.
- You prevented a double booking with an exclusion constraint.
- You enforced a balanced ledger with a deferred constraint trigger.
- You set timeouts and learned to inspect locks.

## Production considerations

- Keep transactions short. Never wait on a user, an HTTP call, or a file upload inside a transaction.
- Set `statement_timeout`, `lock_timeout`, and `idle_in_transaction_session_timeout` for every application role.
- Use `FOR UPDATE` or `SKIP LOCKED` for queues, and keep lock ordering consistent to avoid deadlocks.
- Retry serialization failures and deadlocks with bounded backoff. Do not retry indefinitely.
- Use `READ COMMITTED` by default. Reach for `REPEATABLE READ` or `SERIALIZABLE` when the invariant requires it.
- Deferred constraints and triggers move errors to commit. Handle those errors and retry the whole transaction.
- Monitor `pg_locks`, `pg_stat_activity`, and lock waits. Long transactions also delay vacuum and DDL.

## Security notes

- Transactions do not replace authorization. Check permissions for every operation, not once per connection.
- `SECURITY DEFINER` functions run with the owner's privileges. Pin `search_path` and grant execute narrowly.
- Do not log sensitive values in trigger errors or application retry messages.
- Use `SET LOCAL` for tenant context inside a transaction so a pooled connection cannot leak it.
- Treat long-running transactions as an operational risk: they can block security patches and schema changes.
- Test row-level security and constraints as a non-superuser role.

## Common errors

### 1. `deadlock detected`

```text
ERROR:  deadlock detected
```

**Cause:** Two transactions hold locks the other needs.

**Fix:** Use a consistent lock order, keep transactions short, and retry the transaction that PostgreSQL aborts (SQLSTATE `40P01`).

### 2. `could not serialize access due to concurrent update`

```text
ERROR:  could not serialize access due to concurrent update
```

**Cause:** A `REPEATABLE READ` or `SERIALIZABLE` transaction tried to update a row changed after its snapshot.

**Fix:** Roll back and retry the whole transaction (SQLSTATE `40001`). Add jitter to the retry delay.

### 3. `canceling statement due to lock timeout`

```text
ERROR:  canceling statement due to lock timeout
```

**Cause:** The statement waited longer than `lock_timeout` for a lock.

**Fix:** Find the blocking session with `pg_blocking_pids`, shorten the transaction, or retry later. Do not simply remove the timeout.

### 4. `canceling statement due to statement timeout`

```text
ERROR:  canceling statement due to statement timeout
```

**Cause:** A statement exceeded `statement_timeout`.

**Fix:** Optimize the query, add an index, or raise the timeout for the specific role. Do not raise it globally without investigating.

### More errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `canceling statement due to idle_in_transaction_session_timeout` | Session idle in transaction too long | Fix application to not leave transactions open; set timeout |
| `ERROR:  deadlock detected` on DDL | Migration blocked by long query | Use `CREATE INDEX CONCURRENTLY`; set `lock_timeout`; use `pg_repack` |
| `could not obtain lock` on DDL | `ACCESS EXCLUSIVE` blocked by readers/writers | Use `SET lock_timeout = '2s'`; schedule maintenance window |
| `SELECT ... FOR UPDATE` hangs | Another transaction holds conflicting lock | Find blocker; keep lock section short; do not call APIs while holding locks |
| `UPDATE 0` with optimistic locking | Stale version; another client updated first | Reload row, merge changes, retry with new version |
| `ERROR:  savepoint "sp1" does not exist` | Savepoint name typo or already released | Check spelling; savepoints disappear at commit/rollback |

## Practice

Do the exercises before opening any hint. Use two terminals and the lab database.

### Exercise 1 — Compare Read Committed and Repeatable Read

Use two terminals. In terminal 1, count open tasks, sleep, count again. In terminal 2, mark one open task done. Run the experiment under both isolation levels.

<details>
<summary>Hint 1 — direction</summary>

Run the same terminal 1 script twice: once with the default level, once with `BEGIN ISOLATION LEVEL REPEATABLE READ`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Compare whether `before_count` and `after_count` are the same. Repeatable Read should keep one snapshot.

</details>

<details>
<summary>Solution</summary>

Read Committed:

**RUN IN: psql**

```sql
BEGIN;
SELECT count(*) FROM tasks WHERE status = 'todo';
SELECT pg_sleep(3);
SELECT count(*) FROM tasks WHERE status = 'todo';
COMMIT;
```

Terminal 2:

**RUN IN: psql**

```sql
UPDATE tasks SET status = 'done'
WHERE id = (SELECT id FROM tasks WHERE status = 'todo' LIMIT 1);
```

The two counts differ under Read Committed.

Repeat with:

**RUN IN: psql**

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ;
```

The two counts are the same because the transaction uses one snapshot.

</details>

### Exercise 2 — Reproduce and fix a lost update

Use two transactions to read `priority_score`, then both set it to `1`. Show the final value is `1`. Then fix it with `FOR UPDATE` and show the final value is `2`.

<details>
<summary>Hint 1 — direction</summary>

Both sessions must read the old value before either writes. A sleep between read and write makes the race reproducible.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

In the fix, take the lock in the `SELECT ... FOR UPDATE` before the sleep. The second session should wait at that line.

</details>

<details>
<summary>Solution</summary>

Set the counter:

**RUN IN: psql**

```sql
UPDATE tasks SET priority_score = 0
WHERE id = 'c0000002-0000-4000-8000-000000000002';
```

Run in both terminals:

**RUN IN: psql**

```sql
BEGIN;
SELECT priority_score FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002';
SELECT pg_sleep(3);
UPDATE tasks SET priority_score = 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Final value is `1`. One update was lost.

Fix:

**RUN IN: psql**

```sql
BEGIN;
SELECT priority_score FROM tasks
WHERE id = 'c0000002-0000-4000-8000-000000000002'
FOR UPDATE;
SELECT pg_sleep(3);
UPDATE tasks SET priority_score = priority_score + 1
WHERE id = 'c0000002-0000-4000-8000-000000000002';
COMMIT;
```

Run it in both terminals. The second waits, then increments to `2`.

</details>

### Exercise 3 — Reproduce a deadlock

Pick two task IDs. In terminal 1, update A then B. In terminal 2, update B then A. Add `pg_sleep(1)` between updates.

<details>
<summary>Hint 1 — direction</summary>

Each transaction must already hold one lock when it asks for the second.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use subqueries with `ORDER BY id LIMIT 1` and `OFFSET 1 LIMIT 1` so the two sessions target the same pair in opposite orders.

</details>

<details>
<summary>Solution</summary>

Terminal 1:

**RUN IN: psql**

```sql
BEGIN;
UPDATE tasks SET title = 'A1'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'A2'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
COMMIT;
```

Terminal 2:

**RUN IN: psql**

```sql
BEGIN;
UPDATE tasks SET title = 'B1'
WHERE id = (SELECT id FROM tasks ORDER BY id OFFSET 1 LIMIT 1);
SELECT pg_sleep(1);
UPDATE tasks SET title = 'B2'
WHERE id = (SELECT id FROM tasks ORDER BY id LIMIT 1);
COMMIT;
```

One transaction fails with `deadlock detected`.

Fix: always update the first task before the second task in both transactions, or retry the deadlock victim. Consistent lock order prevents the cycle.

</details>

### Exercise 4 — Build a `SKIP LOCKED` worker

Lock the first pending job in terminal 1. In terminal 2, claim the next pending job without waiting.

<details>
<summary>Hint 1 — direction</summary>

The waiting session needs `FOR UPDATE SKIP LOCKED`, not plain `FOR UPDATE`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Hold the lock in terminal 1 with `pg_sleep(4)`, then run the claim query in terminal 2 while it sleeps.

</details>

<details>
<summary>Solution</summary>

Terminal 1:

**RUN IN: psql**

```sql
BEGIN;
SELECT id, status FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE;
SELECT pg_sleep(4);
COMMIT;
```

Terminal 2:

**RUN IN: psql**

```sql
SELECT id, status FROM jobs
WHERE status = 'pending'
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
```

Terminal 2 returns job `2`, not job `1`. That is `SKIP LOCKED`.

</details>

### Exercise 5 — Optimistic locking

Use a `version` column to reject a stale update. Show that the first update returns `UPDATE 1` and a stale retry returns `UPDATE 0`.

<details>
<summary>Hint 1 — direction</summary>

Add `AND version = <expected>` to the `WHERE` clause and increment `version` in the `SET` clause.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Reset the row to `version = 0`, run one update with `version = 0`, then run the same update again with `version = 0`.

</details>

<details>
<summary>Solution</summary>

**RUN IN: psql**

```sql
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS version INTEGER NOT NULL DEFAULT 0;

UPDATE tasks SET version = 0
WHERE id = 'c0000003-0000-4000-8000-000000000003';

UPDATE tasks
SET title = 'Optimistic A', version = version + 1
WHERE id = 'c0000003-0000-4000-8000-000000000003'
  AND version = 0;
```

The first update returns `UPDATE 1`.

**RUN IN: psql**

```sql
UPDATE tasks
SET title = 'Optimistic B', version = version + 1
WHERE id = 'c0000003-0000-4000-8000-000000000003'
  AND version = 0;
```

The stale retry returns `UPDATE 0`. The application should reload the row, merge, and retry.

</details>

## Active recall

Answer with the book closed. Then check.

<details>
<summary>1. What is the default isolation level, and what can happen under it?</summary>

Read Committed. Each statement gets a new snapshot, so non-repeatable reads and phantom reads are possible. Dirty reads are not possible.

</details>

<details>
<summary>2. What is a lost update, and how do you prevent it?</summary>

Two transactions read the same value and both write based on it, so one update disappears. Prevent it with `SELECT ... FOR UPDATE`, an atomic `UPDATE ... SET x = x + 1`, or optimistic locking with a version column.

</details>

<details>
<summary>3. What is a deadlock, and how does PostgreSQL handle it?</summary>

Two transactions each wait for a lock the other holds. PostgreSQL detects the cycle and aborts one transaction with `deadlock detected` (SQLSTATE `40P01`). The application should retry it. Consistent lock ordering prevents most deadlocks.

</details>

<details>
<summary>4. When should you use Serializable instead of Read Committed?</summary>

When an invariant must hold across multiple rows, such as inventory not going below zero, no double-booking, or a balanced ledger. Expect serialization failures and build retries.

</details>

<details>
<summary>5. What is the difference between `FOR UPDATE` and `SKIP LOCKED`?</summary>

`FOR UPDATE` waits for a locked row. `SKIP LOCKED` ignores locked rows and takes the next available one, which is what a job queue wants.

</details>

<details>
<summary>6. When would you use an advisory lock?</summary>

To coordinate application-level work that is not a row: ensure only one worker runs a cleanup, only one process rebuilds a cache, or only one caller touches an external resource.

</details>

## Flashcards

Deck export: [`book/revision/04-postgresql-engineering.tsv`](../revision/04-postgresql-engineering.tsv), cards `04-03-001` to `04-03-014`.

| # | Front | Back |
|---|---|---|
| 1 | What is a transaction? | A unit of work that commits all changes or rolls them back together. |
| 2 | What is a savepoint? | A named point inside a transaction that you can roll back to without losing earlier work. |
| 3 | What is PostgreSQL's default isolation level? | Read Committed. |
| 4 | How does Read Committed behave? | Each statement sees a fresh snapshot of committed data. |
| 5 | How does Repeatable Read behave? | The whole transaction uses one snapshot; writes can still fail with serialization errors. |
| 6 | What does Serializable guarantee? | The result is equivalent to some serial order; conflicts abort with SQLSTATE `40001`. |
| 7 | What is a lost update? | Two transactions read the same value and overwrite each other; fix with locking, an atomic `UPDATE`, or a version column. |
| 8 | What does `SELECT FOR UPDATE` do? | Locks the selected rows until the transaction ends, blocking conflicting writers. |
| 9 | What does `SKIP LOCKED` do? | Skips rows locked by other transactions, which is useful for job queues. |
| 10 | What causes a deadlock? | Two transactions wait for locks the other holds in a cycle; PostgreSQL aborts one. |
| 11 | What is an advisory lock? | An application-defined lock identified by a number, not tied to a table row. |
| 12 | Why keep transactions short? | They hold locks and old snapshots for less time, reducing contention and bloat. |
| 13 | When does a deferred constraint trigger run? | At commit, after all rows in the transaction are visible; use it for multi-row invariants such as a balanced ledger. |
| 14 | How does an exclusion constraint stop double bookings? | It takes a predicate lock on the range, so a concurrent overlapping insert waits and then fails with `23P01` if the first commits. |

## Quick reference

### Isolation levels

| Level | Snapshot | Main risk |
|---|---|---|
| Read Committed | Per statement | Non-repeatable reads, phantoms. |
| Repeatable Read | Per transaction | Serialization failures on concurrent updates. |
| Serializable | Per transaction plus checks | More serialization failures; retry. |

### Lock modes

| Mode | Use |
|---|---|
| `FOR UPDATE` | Lock rows you will update. |
| `FOR NO KEY UPDATE` | Update non-key columns without blocking key shares. |
| `FOR SHARE` | Prevent writes while reading. |
| `FOR KEY SHARE` | Protect foreign key references. |
| `SKIP LOCKED` | Job queues; skip locked rows. |
| `NOWAIT` | Fail immediately instead of waiting. |

### Timeouts

**RUN IN: psql**

```sql
SET statement_timeout = '5s';
SET lock_timeout = '2s';
SET idle_in_transaction_session_timeout = '30s';
```

### SQLSTATEs to handle

| SQLSTATE | Meaning | Action |
|---|---|---|
| `40001` | Serialization failure | Retry the whole transaction with jitter. |
| `40P01` | Deadlock detected | Retry the transaction; fix lock order. |

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| `BEGIN` / `COMMIT` / `ROLLBACK` | Every multi-statement write | Single-statement reads or idempotent writes |
| Savepoint | Partial rollback inside a large transaction | Clean transaction boundaries are possible |
| Read Committed (default) | Most web requests, CRUD | Reports needing consistent snapshot |
| Repeatable Read | Reports needing one snapshot | High-contention updates; expect serialization failures |
| Serializable | Invariants across rows (inventory, booking, ledger) | Low-contention CRUD; adds retry complexity |
| `SELECT ... FOR UPDATE` | Pessimistic locking; conflicts are frequent | Low contention; long holds block others |
| Optimistic locking (version column) | Low-contention edits; user-facing forms | High contention; frequent retries hurt UX |
| `SKIP LOCKED` | Job queues, worker coordination | Strict ordering required; every row must be processed |
| `NOWAIT` | Fail fast if lock unavailable | You are willing to wait briefly |
| Advisory lock | Coordination outside rows (cleanup, cache rebuild) | Row-level protection; do not replace row locks |
| `statement_timeout` | Every session; prevent runaway queries | Long-running analytics (use replica or larger timeout) |
| `lock_timeout` | DDL and short transactions | You must wait for a lock |
| `idle_in_transaction_session_timeout` | All app roles; catch leaked transactions | Connection poolers that manage this |

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Reproduce a lost update with two terminals. Fix with `FOR UPDATE`. |
| Day 3 | Reproduce a deadlock. Fix by consistent lock order. |
| Day 7 | Build a `SKIP LOCKED` worker that claims the next pending job. |
| Day 14 | Write an optimistic locking update with a version column. Show `UPDATE 0` on stale retry. |
| Day 30 | Set `statement_timeout`, `lock_timeout`, `idle_in_transaction_session_timeout` per role. |
| Day 60 | Explain how a deferred constraint trigger enforces a balanced ledger, and why the check must run at commit. |

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [PostgreSQL documentation — Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html) | Isolation levels and anomalies | Intermediate |
| [PostgreSQL documentation — Explicit Locking](https://www.postgresql.org/docs/current/explicit-locking.html) | `FOR UPDATE`, `SKIP LOCKED`, advisory locks | Intermediate |
| [PostgreSQL documentation — Deadlocks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-DEADLOCKS) | Deadlock detection and prevention | Intermediate |
| [PostgreSQL documentation — Serializable Snapshot Isolation](https://www.postgresql.org/docs/current/transaction-iso.html#XACT-SERIALIZABLE) | SSI implementation | Advanced |
| [PostgreSQL documentation — Concurrency Control](https://www.postgresql.org/docs/current/mvcc.html) | Locking patterns and pitfalls | Intermediate |
| [PostgreSQL Wiki — Lock Monitoring](https://wiki.postgresql.org/wiki/Lock_Monitoring) | Queries to find blockers | Intermediate |
| [pg_repack](https://github.com/reorg/pg_repack) | Online table reorganization | Advanced |

## Per-File Recall Sets

### Basic (5)

1. **What is PostgreSQL's default transaction isolation level?**
   - Answer: Read Committed.

2. **What does `SELECT ... FOR UPDATE` do?**
   - Answer: Locks the selected rows until the transaction ends, blocking other writers on those rows.

3. **What is the difference between `FOR UPDATE` and `SKIP LOCKED`?**
   - Answer: `FOR UPDATE` waits for locked rows. `SKIP LOCKED` skips locked rows and takes the next available one (used for job queues).

4. **What SQLSTATE is raised on a deadlock, and what should the application do?**
   - Answer: `40P01` — retry the aborted transaction.

5. **What SQLSTATE is raised on a serialization failure (Repeatable Read/Serializable), and what should the application do?**
   - Answer: `40001` — retry the whole transaction with jitter.

### Conceptual (6)

1. **What is a lost update, and why does it happen under Read Committed?**
   - Answer: Two transactions read the same value, both compute a new value, and both write. The second write overwrites the first. Under Read Committed, each statement gets a fresh snapshot, so the second transaction doesn't see the first's uncommitted write until it's too late.

2. **How does Repeatable Read prevent non-repeatable reads but still allow serialization failures?**
   - Answer: Repeatable Read uses one snapshot for the whole transaction. Reads are repeatable. But if the transaction tries to update a row that was modified after its snapshot was taken, PostgreSQL aborts with a serialization failure (`40001`) to maintain consistency.

3. **Why does consistent lock ordering prevent deadlocks?**
   - Answer: Deadlocks require a cycle (A waits for B, B waits for A). If all transactions acquire locks in the same global order (e.g., by primary key), cycles cannot form—one transaction always acquires locks before the other.

4. **What is an advisory lock, and when would you use one instead of a row lock?**
   - Answer: An advisory lock is an application-defined lock identified by a number, not tied to a table row. Use it for coordinating work outside rows: ensuring one worker runs a cleanup job, one process rebuilds a cache, or serializing access to an external API.

5. **Why should you set `statement_timeout`, `lock_timeout`, and `idle_in_transaction_session_timeout`?**
   - Answer: They prevent one bad query or leaked transaction from holding resources forever. `statement_timeout` cancels runaway queries. `lock_timeout` fails fast on DDL contention. `idle_in_transaction_session_timeout` catches application bugs that leave transactions open.

6. **How does a deferred constraint trigger enforce a balanced ledger?**
   - Answer: The trigger is `DEFERRABLE INITIALLY DEFERRED`, so it runs at commit, after all rows in the transaction are visible. It sums the entries for the group and raises an exception if the total is not zero. The ledger can be temporarily unbalanced inside the transaction but cannot commit that way.

### Coding (3)

1. **Write a transaction that uses pessimistic locking to increment `priority_score` for a task by 1, ensuring no lost update.**
   ```sql
   BEGIN;
   SELECT priority_score FROM tasks WHERE id = '...' FOR UPDATE;
   UPDATE tasks SET priority_score = priority_score + 1 WHERE id = '...';
   COMMIT;
   ```

2. **Write an optimistic locking update that increments `priority_score` and `version`, failing if another client updated the row first.**
   ```sql
   UPDATE tasks
   SET priority_score = priority_score + 1, version = version + 1
   WHERE id = '...' AND version = 5;
   -- Returns UPDATE 1 if version was 5, UPDATE 0 if stale
   ```

3. **Write a `SKIP LOCKED` query that claims the next pending job from a `jobs` table.**
   ```sql
   SELECT id, payload FROM jobs
   WHERE status = 'pending'
   ORDER BY id
   LIMIT 1
   FOR UPDATE SKIP LOCKED;
   ```

### Real-World (2)

1. **Your API handles a "transfer money between accounts" request. You read account A balance, read account B balance, subtract from A, add to B. Under high load, you sometimes see negative balances. Why and how do you fix it?**
   - Answer: Lost update / race condition. Fix: use `SELECT ... FOR UPDATE` on both accounts in a consistent order (e.g., lower account ID first), or use `SERIALIZABLE` isolation with retries.

2. **A nightly cleanup job runs `DELETE FROM logs WHERE created_at < now() - interval '90 days'`. It takes 45 minutes and blocks other queries. You add `lock_timeout = '2s'` and it fails. What's the real fix?**
   - Answer: Delete in small batches (e.g., 1000 rows per loop with a short sleep) to hold locks for milliseconds, not minutes. Or use `pg_repack` for table reorganization if bloat is the issue.

### Explain-to-Child (1)

1. **Explain a deadlock like you're talking to a 10-year-old who knows what "waiting in line" means.**
   - Answer: Imagine two kids, Alice and Bob. Alice is holding a red toy and wants the blue one. Bob is holding the blue toy and wants the red one. Neither will let go until they get the other toy. They stand there forever—that's a deadlock. The teacher (PostgreSQL) sees this and sends one kid back to their seat (aborts one transaction). To avoid it, always pick up toys in the same order: red first, then blue. Then you can never get stuck in a circle.

## Next

Next file: [04 Operations and security](04-operations-and-security.md). You will keep the database healthy, back it up, recover it, and limit what a bug can reach.
