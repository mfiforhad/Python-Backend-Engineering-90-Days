# M3 — Booking System: Prevent Double-Booking

| Field | Value |
|---|---|
| Project ID | M3 |
| Tier | 🟢 Core (with 🟡 extensions) |
| Chapters | `03`, `04/01`, `04/03`, `05` |
| Status | **Specification published** — reference solution deferred |
| Estimated time | 10–16 hours |

> **Read this first.** This is a project *specification*, not a tutorial. The teaching labs stay in the chapters and are linked in [Chapter lessons](#18-chapter-lessons). Do not duplicate those explanations here; build the project and use the labs when you get stuck.

## 1. Problem statement

Build a booking service that lets users reserve a room for a time range and guarantees that **no two active bookings overlap for the same room**, even when many requests arrive at the same instant.

The hard part is not the CRUD. The hard part is the **invariant under concurrency**:

> For any room, the set of active bookings must never contain two overlapping time ranges.

A check in Python (`SELECT` then `INSERT`) is not enough: two requests can both pass the check before either writes. The database must enforce the rule.

## 2. Real-world scenario

A co-working space rents meeting rooms by the hour. Customers pick a room and a start/end time. If two customers book the same room for overlapping times, one arrives to a locked door. The business needs a hard guarantee, not a best-effort check, because refunds and angry customers are expensive.

## 3. Learning objectives

By the end you can:

- Model time ranges with `tstzrange` and enforce non-overlap with an exclusion constraint.
- Explain why a `CHECK` constraint cannot prevent overlapping rows.
- Use `btree_gist` so equality (`room_id`) and overlap (`&&`) can share one exclusion constraint.
- Use `SELECT ... FOR UPDATE` and `SKIP LOCKED` where a two-step hold/confirm flow is needed.
- Design integration tests that prove the invariant under concurrent writers.
- Handle cancellation without permanently blocking a freed slot.

## 4. Functional requirements

1. Create a room with a name, capacity, and timezone.
2. List rooms and their bookings for a date range.
3. Create a booking for a room with a start and end timestamp.
4. Reject a booking whose time range overlaps an active booking in the same room.
5. Cancel a booking; a cancelled booking must not block future reservations.
6. Return clear, stable error responses for conflicts.
7. Store all timestamps as UTC (`TIMESTAMPTZ`); display in a requested timezone.

## 5. Non-functional requirements

- **Correctness under concurrency:** concurrent overlapping requests must result in exactly one success.
- **Conflict latency:** a rejected overlap should fail quickly, not wait for a lock timeout.
- **Idempotent retries:** a client retry with the same request key must not create two bookings.
- **Observability:** log the room, the attempted range, and the outcome for every conflict.
- **Recoverability:** cancellation frees the slot immediately for new bookings.
- **Portability:** PostgreSQL 19 is the baseline; note PostgreSQL 16 differences if you rely on newer syntax.

## 6. Architecture

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant D as PostgreSQL
    C->>A: POST /rooms/{id}/bookings (start, end)
    A->>D: BEGIN
    A->>D: INSERT booking (room_id, tstzrange)
    D-->>A: OK or 23P01 exclusion violation
    A->>D: COMMIT
    A-->>C: 201 Created or 409 Conflict
```

*Caption: the exclusion constraint is the arbiter; the API translates a `23P01` database error into a `409` response.*

## 7. Database design

Start from the `rooms` and `bookings` tables in the `04` lab, then add the real constraint.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE rooms (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       text NOT NULL,
    capacity   integer NOT NULL CHECK (capacity > 0),
    timezone   text NOT NULL DEFAULT 'UTC'
);

CREATE TABLE bookings (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    room_id     bigint NOT NULL REFERENCES rooms (id),
    during      tstzrange NOT NULL,
    status      text NOT NULL DEFAULT 'confirmed'
                CHECK (status IN ('held', 'confirmed', 'cancelled')),
    request_key text UNIQUE,
    created_at  timestamptz NOT NULL DEFAULT now(),
    CHECK (NOT isempty(during)),
    EXCLUDE USING gist (room_id WITH =, during WITH &&)
        WHERE (status <> 'cancelled')
);
```

> The DDL above is illustrative. Run it, confirm the constraint name, and paste the real error you get on a conflict. A cancelled booking is excluded from the constraint, so it stops blocking the slot.

Design notes:

- `tstzrange` is a half-open range by default: `[start, end)`. Two bookings that touch at an endpoint do **not** overlap.
- `btree_gist` is required because a GiST index cannot otherwise combine `=` on `bigint` with `&&` on a range.
- `request_key` supports idempotent retries.

## 8. API design

| Method | Path | Purpose | Success | Conflict |
|---|---|---|---|---|
| `POST` | `/rooms` | Create a room | `201` | `422` |
| `GET` | `/rooms` | List rooms | `200` | — |
| `GET` | `/rooms/{id}/bookings?from=&to=` | List bookings in a window | `200` | `404` |
| `POST` | `/rooms/{id}/bookings` | Create a booking | `201` | `409` on overlap |
| `POST` | `/bookings/{id}/cancel` | Cancel a booking | `200` | `404` |
| `GET` | `/bookings/{id}` | Fetch one booking | `200` | `404` |

Error contract:

- Use the problem-details shape from chapter `01` (`type`, `title`, `status`, `detail`, `instance`).
- Translate PostgreSQL `23P01` (exclusion violation) to `409` with a `detail` naming the room and range.
- Never leak raw SQL or stack traces.

Concurrency contract:

- The insert relies on the exclusion constraint; do not pre-check with a plain `SELECT` and trust it.
- If you add a hold/confirm flow, use `SELECT ... FOR UPDATE` to lock the candidate room row or a `SKIP LOCKED` queue for pending holds.

## 9. Key invariants

1. No two active bookings for the same room overlap.
2. A cancelled booking does not participate in the overlap check.
3. Every stored timestamp is UTC; display conversion happens at the edge.
4. A retried create with the same `request_key` returns the original booking, not a duplicate.
5. A booking's end is after its start.

## 10. Milestones and acceptance tests

### Milestone A — Schema and constraint

- Create `rooms`, `bookings`, and the `btree_gist` exclusion constraint.
- Paste the real `23P01` error from an overlapping insert.
- **Acceptance test M3-AT1:** two sequential overlapping inserts → second fails with `23P01`.
- **Acceptance test M3-AT2:** two adjacent ranges (`09:00–10:00`, `10:00–11:00`) both succeed.

### Milestone B — API and error mapping

- Implement create, list, cancel.
- Map `23P01` to `409` problem-details.
- **Acceptance test M3-AT3:** a conflict returns `409` with a stable error `type` and no SQL text.
- **Acceptance test M3-AT4:** cancelling a booking lets a new overlapping booking succeed.

### Milestone C — Concurrency proof

- Write an integration test that fires N concurrent overlapping creates at one room.
- **Acceptance test M3-AT5:** exactly one succeeds; the rest receive `409`; the database contains one active booking.
- **Acceptance test M3-AT6:** the test is repeatable (run it five times with a fresh schema each time).

### Milestone D — Idempotency and observability

- Add `request_key` and a retry path.
- **Acceptance test M3-AT7:** the same request key sent twice creates one row and returns the same booking id.
- **Acceptance test M3-AT8:** each conflict produces a structured log line with room, range, and outcome.

### Milestone E — Packaging

- Add `README`, migrations, and a one-command test task (see chapter `02`).
- **Acceptance test M3-AT9:** a fresh clone runs migrations and the test suite with one documented command.

## 11. Coding exercises

1. Add a `GET /rooms/{id}/availability?date=` endpoint that returns free slots for a day.
2. Add a maximum booking duration and reject longer requests.
3. Add a "held" state with an expiry timestamp; expire holds with a `SKIP LOCKED` worker.
4. Add a per-room daily booking limit.
5. Return the conflicting booking id in the `409` body when policy allows.

## 12. Testing requirements

- Unit tests for range math and validation.
- Integration tests against real PostgreSQL (testcontainers or the lab database).
- A concurrency test using threads or `asyncio` with separate connections.
- A repeatable-schema fixture so tests do not leak state.
- Assert on the database after each test, not only on the HTTP status.

## 13. Security requirements

- Authenticate the caller; only staff can create rooms.
- Authorize cancellation: a user may cancel only their own booking.
- Validate inputs; reject inverted or absurd ranges.
- Do not log secrets or full personal data.
- Rate-limit booking creation to reduce abuse.
- Follow least privilege for the database role; the app needs only the grants it uses.

## 14. Deployment instructions

- Provide migrations (Alembic or plain SQL) that create `btree_gist` before the table.
- Document the PostgreSQL version (19 baseline).
- Provide a `docker compose` file with the database and the app.
- Do not deploy with a superuser role.
- Add a health check that verifies the database connection.

## 15. Performance considerations

- The exclusion constraint is backed by a GiST index; check the plan for a large bookings table.
- List endpoints must be paginated; use cursor or keyset pagination for large histories.
- Add an index for the common "bookings for one room in a window" query.
- Measure conflict latency under load; a rejected overlap should not wait on a lock.
- Archive cancelled and past bookings if the table grows large.

## 16. Grading rubric

| Area | Weight | What "strong" looks like |
|---|---:|---|
| Invariant correctness | 35% | Overlap prevention holds under concurrency; cancellation frees the slot |
| Schema and constraints | 20% | Correct `tstzrange`, `btree_gist`, partial exclusion, UTC storage |
| API and errors | 15% | Stable `409` problem-details; no leaked SQL |
| Tests | 15% | Repeatable concurrency test plus edge cases |
| Observability and docs | 10% | Structured conflict logs, runnable README |
| Security | 5% | Auth, authorization, validation, least privilege |

## 17. Extension challenges

- Support recurring bookings with `tstzmultirange` and exclusion over multiranges.
- Build a waitlist that promotes the next user when a booking is cancelled.
- Add a cancellation policy with a fee window.
- Add an audit log of every booking state change.
- Load-test conflicting creates and report throughput and error rates.
- Add calendar export as iCalendar.

## 18. Chapter lessons

Use these for the underlying explanations:

- [Data types, ranges, and exclusion constraints](../04-postgresql-engineering/01-data-types-and-advanced-sql.md) — `04/01`, especially the exclusion-constraint section.
- [Transactions and concurrency](../04-postgresql-engineering/03-transactions-and-concurrency.md) — `04/03`: isolation, `FOR UPDATE`, `SKIP LOCKED`, and the double-booking lab.
- [SQL and database design](../03-sql-and-database-design/README.md) — `03`: schema design and constraints.
- [SQLAlchemy and Alembic](../05-python-sqlalchemy-alembic/README.md) — `05`: models, sessions, migrations, and keyset pagination.
- Database scaling chapter `16` (planned) for partitioning and large-table concerns.

## 19. Reference solution policy

The reference solution is **deferred**:

1. Publish this specification and its acceptance tests (done).
2. Attempt the project independently first.
3. The acceptance tests are frozen after learner review.
4. Only then is a reference solution added under `book/projects/solutions/`.

Do not open or expect a solution before that gate.
