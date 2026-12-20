# M4 — Wallet and Ledger System

| Field | Value |
|---|---|
| Project ID | M4 |
| Tier | 🟢 Core (with 🟡 extensions) |
| Chapters | `04/01`, `04/03`, `05`, revisited in `16` |
| Status | **Specification published** — reference solution deferred |
| Estimated time | 12–18 hours |

> **Read this first.** This is a project *specification*, not a tutorial. The ledger teaching lab stays in chapter `04/03` and is linked in [Chapter lessons](#18-chapter-lessons). Build the project and use the lab when you get stuck; do not duplicate the lab's explanations.

## 1. Problem statement

Build a wallet and ledger service that moves money between accounts while preserving these invariants:

1. **Double entry:** every transfer creates balanced debits and credits; the sum is zero per currency.
2. **Derived balance:** an account balance is the sum of its ledger entries, never a separately updated number.
3. **Exactly-once effect:** retrying a transfer with the same idempotency key never moves money twice.
4. **Concurrency safety:** concurrent transfers cannot lose updates or create an unbalanced ledger.
5. **Auditability:** entries are append-only; corrections are new entries, not edits.

## 2. Real-world scenario

A fintech product gives each user a wallet. Users top up, transfer to each other, and view a statement. Money must never appear or disappear because of a retry, a crash, or two requests racing. Auditors must be able to reconstruct every balance from immutable entries.

## 3. Learning objectives

By the end you can:

- Design a double-entry ledger with `NUMERIC` money and a derived balance.
- Choose and justify an isolation level; handle serialization failures with retries.
- Enforce idempotency with a unique key and return the original result on retry.
- Use row locks or `SERIALIZABLE` to protect invariants across multiple rows.
- Write a reconciliation query that proves the ledger balances.
- Explain why storing a mutable `balance` column is dangerous.

## 4. Functional requirements

1. Create an account with a currency (`USD`, `EUR`, …).
2. Read an account balance derived from entries.
3. Transfer an amount from one account to another in the same currency.
4. Require an `Idempotency-Key` on transfers; replay returns the original transfer.
5. Reject overdrafts (configurable; default reject).
6. Produce a paginated statement for an account.
7. Record a timestamp, transfer id, and direction on every entry.
8. Provide a reconciliation report: total debits equal total credits per currency.

## 5. Non-functional requirements

- **Money representation:** `NUMERIC(20, 4)` (or a documented scale); never floating point.
- **Time:** UTC `TIMESTAMPTZ` everywhere.
- **Isolation:** pick `READ COMMITTED` with explicit locks **or** `SERIALIZABLE` with retries; document the trade-off.
- **Idempotency:** a unique constraint, not an application-only check.
- **Immutability:** no `UPDATE` or `DELETE` on ledger entries.
- **Recoverability:** a transfer either commits fully or not at all.
- **Observability:** log transfer id, accounts, amount, and outcome; alert on reconciliation mismatches.

## 6. Architecture

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant D as PostgreSQL
    C->>A: POST /transfers (Idempotency-Key)
    A->>D: BEGIN
    A->>D: INSERT transfer (unique idempotency_key)
    A->>D: INSERT debit entry
    A->>D: INSERT credit entry
    A->>D: COMMIT
    A-->>C: 201 Created (or replay of the original)
```

*Caption: the transfer row, its idempotency key, and both ledger entries commit in one transaction; a duplicate key short-circuits the replay.*

## 7. Database design

Illustrative schema; run it and confirm the constraints and error codes.

```sql
CREATE TABLE accounts (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id   bigint NOT NULL,
    currency   text NOT NULL CHECK (char_length(currency) = 3),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE transfers (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    idempotency_key text NOT NULL UNIQUE,
    currency        text NOT NULL CHECK (char_length(currency) = 3),
    amount          numeric(20, 4) NOT NULL CHECK (amount > 0),
    from_account_id bigint NOT NULL REFERENCES accounts (id),
    to_account_id   bigint NOT NULL REFERENCES accounts (id),
    created_at      timestamptz NOT NULL DEFAULT now(),
    CHECK (from_account_id <> to_account_id)
);

CREATE TABLE ledger_entries (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transfer_id bigint NOT NULL REFERENCES transfers (id),
    account_id  bigint NOT NULL REFERENCES accounts (id),
    direction   text NOT NULL CHECK (direction IN ('debit', 'credit')),
    amount      numeric(20, 4) NOT NULL CHECK (amount > 0),
    currency    text NOT NULL CHECK (char_length(currency) = 3),
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ledger_entries_account_created_idx
    ON ledger_entries (account_id, created_at, id);
```

Design notes:

- A **debit** increases what the customer owes / decreases wallet value depending on your sign convention; pick one convention and document it. Many wallet designs model an account balance as `SUM(credit) - SUM(debit)`.
- `transfers.idempotency_key` is the concurrency guard for retries.
- The ledger entries for a transfer must sum to zero per currency.
- Never store a mutable `balance` as the source of truth. A cached balance is allowed only if it is rebuildable.

## 8. API design

| Method | Path | Purpose | Success | Notes |
|---|---|---|---|---|
| `POST` | `/accounts` | Create an account | `201` | Validates currency |
| `GET` | `/accounts/{id}/balance` | Derived balance | `200` | `SUM` over entries |
| `GET` | `/accounts/{id}/statement?cursor=` | Paginated entries | `200` | Keyset pagination |
| `POST` | `/transfers` | Move money | `201` | Requires `Idempotency-Key` |
| `GET` | `/transfers/{id}` | Fetch a transfer | `200` | Includes entries |
| `GET` | `/reconciliation` | Report imbalances | `200` | Staff-only |

Rules:

- Missing `Idempotency-Key` on a transfer → `400` with problem-details.
- A replayed key returns the original `201` payload (or `200`) and makes no new entries.
- Insufficient funds → `409` (or `422`) with a stable error `type`.
- Cross-currency transfers are out of scope for the core build; reject them explicitly.

## 9. Key invariants

1. For every transfer, `SUM(debit) = SUM(credit)` and the net per currency is zero.
2. `idempotency_key` is unique; a replay never inserts new entries.
3. Ledger entries are append-only.
4. A balance equals the sum of its entries; a cached value can be rebuilt.
5. No transfer commits partially.
6. Money is `NUMERIC`, never `float`/`double`.

## 10. Milestones and acceptance tests

### Milestone A — Schema and invariants

- Create `accounts`, `transfers`, `ledger_entries` with the constraints above.
- **Acceptance test M4-AT1:** a transfer inserts one debit and one credit of equal amount.
- **Acceptance test M4-AT2:** the reconciliation query returns zero imbalance for a seeded ledger.

### Milestone B — Transfer path and idempotency

- Implement `POST /transfers` with a required idempotency key.
- **Acceptance test M4-AT3:** sending the same key twice creates one transfer and returns the same id.
- **Acceptance test M4-AT4:** a failed transfer rolls back all rows; no orphan entry exists.

### Milestone C — Concurrency

- Protect balances with row locks or `SERIALIZABLE` plus retry.
- **Acceptance test M4-AT5:** N concurrent transfers from one account never overdraw and never lose an update.
- **Acceptance test M4-AT6:** under concurrent transfers, the ledger remains balanced.
- **Acceptance test M4-AT7:** a forced serialization failure is retried and eventually succeeds once.

### Milestone D — Statement and reconciliation

- Add keyset-paginated statements and a staff-only reconciliation report.
- **Acceptance test M4-AT8:** statements paginate stably when new entries arrive.
- **Acceptance test M4-AT9:** tampering one entry is detected by reconciliation.

### Milestone E — Packaging

- Migrations, README, one-command test task, structured logs.
- **Acceptance test M4-AT10:** a fresh clone migrates and runs the suite with one documented command.

## 11. Coding exercises

1. Add account holds (authorization) that reserve funds without moving them.
2. Add a transfer fee entry that still keeps the ledger balanced.
3. Add a reversal endpoint that creates compensating entries.
4. Add a rebuildable cached balance and prove it matches the derived balance.
5. Add a daily reconciliation job and report.
6. Add a retry policy that distinguishes transient serialization failures from permanent errors.

## 12. Testing requirements

- Unit tests for amount and currency validation (no floats).
- Integration tests against real PostgreSQL.
- Concurrency tests with independent connections.
- A property-style test: for random valid transfers, the ledger stays balanced.
- A regression test for each idempotency and rollback failure.
- Tests must reset to a known schema so they are repeatable.

## 13. Security requirements

- Authenticate users; authorize access to their own accounts.
- Staff-only access to reconciliation and admin views.
- Never store card data; if payments exist, keep them in the provider's scope.
- Do not log account numbers, tokens, or full personal data.
- Use parameterized SQL; never concatenate user input.
- Audit privileged actions (manual adjustments, reconciliation runs).
- Rate-limit transfers and require strong authentication for large amounts.

## 14. Deployment instructions

- Migrations must run before the app starts; document rollback behavior.
- Run as a least-privilege database role.
- Provide `docker compose` with PostgreSQL and the app.
- Add a health check and a startup reconciliation smoke test.
- Document backup and restore expectations; revisit chapter `17` for recovery.

## 15. Performance considerations

- Index `ledger_entries (account_id, created_at, id)` for statements.
- Balance queries should use an index-only path or a maintained summary where justified.
- Batch reconciliation; do not scan the whole ledger on every request.
- Watch for lock contention on hot accounts; consider queuing or partitioning later (chapter `16`).
- Measure p95 transfer latency under concurrent load.

## 16. Grading rubric

| Area | Weight | What "strong" looks like |
|---|---:|---|
| Ledger correctness | 35% | Double entry, balance invariant, append-only, no partial commits |
| Concurrency | 20% | No lost updates; serialization retries handled; hot-account behavior understood |
| Idempotency | 15% | Unique constraint plus replay returns the original result |
| API and errors | 10% | Problem-details, stable error types, keyset pagination |
| Tests | 10% | Concurrency, rollback, and property-style balance tests |
| Security and docs | 10% | Authorization, no card data, audit, runnable README |

## 17. Extension challenges

- Multi-currency transfers with an FX rate and a conversion entry.
- Holds and captures with expiry.
- Event-sourced ledger with snapshots.
- Read model for fast statements (CQRS preview).
- Reconciliation dashboard with alerts.
- Load test hot accounts and document the locking trade-offs.
- Double-entry accounting exports (CSV) for finance.

## 18. Chapter lessons

Use these for the underlying explanations:

- [Data types and advanced SQL](../04-postgresql-engineering/01-data-types-and-advanced-sql.md) — `04/01`: `NUMERIC` money, `TIMESTAMPTZ`, and constraints.
- [Transactions and concurrency](../04-postgresql-engineering/03-transactions-and-concurrency.md) — `04/03`: isolation, lost updates, row locks, and the ledger-invariant lab.
- [SQL and database design](../03-sql-and-database-design/README.md) — `03`: schema design and referential integrity.
- [SQLAlchemy and Alembic](../05-python-sqlalchemy-alembic/README.md) — `05`: models, sessions, transactions, and migrations.
- Database scaling chapter `16` (planned) for partitioning, replicas, and hot-account strategies.

## 19. Reference solution policy

The reference solution is **deferred**:

1. Publish this specification and its acceptance tests (done).
2. Attempt the project independently first.
3. The acceptance tests are frozen after learner review.
4. Only then is a reference solution added under `book/projects/solutions/`.

Do not open or expect a solution before that gate.
