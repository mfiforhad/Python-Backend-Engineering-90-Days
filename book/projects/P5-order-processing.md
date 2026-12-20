# P5 — Distributed Order Processing

**Series:** P (multi-chapter, portfolio-grade)
**Chapters:** `18`, `19`, `20` (with `10`, `10a`, `13`, `14` as prerequisites)
**Estimated time:** 25–40 hours
**Prerequisite:** a modular monolith through Chapter 18, Docker, PostgreSQL 19, a broker (RabbitMQ or Kafka), Redis, OpenTelemetry.

## 1. Problem statement

Orders, payments, and inventory live in different services with separate databases. A single HTTP request cannot wrap them in one transaction. You must keep the system correct across failure: no lost orders, no double charges, and a clear way to undo partial work.

The interesting part is not the checkout button. It is the reliability contract:

- An order is never lost between the database and the broker.
- A retried payment does not charge twice.
- A failed reservation triggers a refund, not a stuck order.
- A poison message goes to a dead-letter queue and can be replayed.
- One trace follows an `order_id` across every service.

Real-world analogue: the event-driven order pipeline behind an online store — the part that survives a payment provider timeout at 2 a.m.

## 2. Requirements

### Functional

- A client places an order; the API returns quickly with an `order_id`.
- The order flow is: charge → reserve stock → confirm, with compensation on failure.
- Payments and inventory are independent services with their own databases.
- Notifications fire on terminal states.
- Orders expose a status derived from events, with a legal-transition state machine.
- Failed messages land in a DLQ and can be replayed.

### Non-functional

- **Consistency:** at-least-once delivery with idempotent consumers; exactly-once **effects**.
- **Durability:** transactional outbox; no dual-write gap.
- **Observability:** traces span services; metrics per consumer; DLQ alerting.
- **Architecture:** start as a modular monolith; extract one service behind a contract with contract tests.
- **Quality:** unit + integration + a failure-injection test in CI.
- **Stack:** FastAPI services, PostgreSQL per service, RabbitMQ or Kafka, Redis, OpenTelemetry.

## 3. Architecture

```mermaid
flowchart LR
    G[API Gateway] --> O[Orders]
    O -->|OrderCreated outbox| B[(Broker)]
    B --> P[Payments]
    B --> I[Inventory]
    P -->|PaymentSucceeded / Failed| B
    I -->|StockReserved / OutOfStock| B
    B --> N[Notifications]
    O --> ODB[(Orders DB)]
    P --> PDB[(Payments DB)]
    I --> IDB[(Inventory DB)]
```

*Figure 1 — the gateway fronts independent services that communicate through a broker; each service owns its database.*

## 4. Database and API design

### Outbox (per service that publishes)

```sql
CREATE TABLE outbox (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  event_id     uuid NOT NULL UNIQUE,
  topic        text NOT NULL,
  payload      jsonb NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now(),
  published_at timestamptz,
  attempts     integer NOT NULL DEFAULT 0
);
CREATE INDEX ix_outbox_unpublished ON outbox (created_at) WHERE published_at IS NULL;
```

### Inbox / processed events (per consumer)

```sql
CREATE TABLE processed_events (
  consumer      text NOT NULL,
  event_id      uuid NOT NULL,
  processed_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (consumer, event_id)
);
```

### Orders service

```sql
CREATE TABLE orders (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id      uuid NOT NULL,
  status           text NOT NULL DEFAULT 'pending',
  total_cents      integer NOT NULL CHECK (total_cents > 0),
  idempotency_key  text NOT NULL UNIQUE,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE saga_steps (
  order_id    uuid NOT NULL REFERENCES orders(id),
  step        text NOT NULL,
  status      text NOT NULL DEFAULT 'pending'
              CHECK (status IN ('pending','succeeded','failed','compensated')),
  updated_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (order_id, step)
);
```

### API sketch

| Method | Path | Notes |
|---|---|---|
| POST | `/api/v1/orders` | `Idempotency-Key` header; returns `order_id` and `202` |
| GET | `/api/v1/orders/{id}` | Status derived from events |
| GET | `/healthz`, `/readyz` | Liveness vs readiness |
| POST | `/api/v1/orders/{id}/cancel` | Allowed only in legal states |

## 5. Milestones and acceptance tests

### M1 — Skeletons and contracts
- Three service skeletons, a gateway, and shared event schemas in `contracts/`.
- Contract tests pin each event's shape.
- **Acceptance:** changing an event field without updating the contract test fails CI.

### M2 — Order creation and outbox
- `POST /orders` writes the order and `OrderCreated` in one transaction.
- A relay claims rows with `FOR UPDATE SKIP LOCKED`; concurrent relays do not claim the same row. Delivery remains at-least-once: a crash after broker acknowledgement but before `published_at` commits can publish again, so consumers deduplicate by stable event ID.
- **Acceptance:** crashing after commit but before publish still delivers the event on the next relay tick.

### M3 — Idempotent consumers
- Payments charges with `idempotency_key = order_id`; inventory reserves once per order.
- `processed_events` guards duplicates.
- **Acceptance:** delivering the same message twice produces one charge and one reservation.

### M4 — Saga and compensation
- Happy path: charge → reserve → confirm.
- On `OutOfStock`: refund (idempotent) → `cancelled`.
- **Acceptance:** an injected `OutOfStock` yields a refund and a terminal state; replay does not refund twice.

### M5 — DLQ, replay, tracing
- A poison message lands in the DLQ; a replay tool re-publishes it.
- One trace shows `order_id` across Orders → Payments → Inventory.
- **Acceptance:** a malformed event is isolated in the DLQ without blocking the queue; replay clears it.

### M6 — Failure injection and runbook
- Kill a consumer mid-saga; verify recovery and no double effects.
- A runbook covers DLQ, refund, and stuck-order triage.
- **Acceptance:** the runbook's steps resolve an injected incident; traces and metrics confirm.

## 6. Testing, security, deployment, performance

- **Testing:** contract tests, idempotency replay, saga compensation, DLQ recovery, chaos/failure injection.
- **Security:** per-service DB roles, signed/validated inbound webhooks, secrets out of code, idempotency keys not guessable, outbound URL allowlist.
- **Deployment:** Compose or Kubernetes; per-service CI; migrations per service; dashboards.
- **Performance:** consumer throughput and lag under load; the outbox relay must not become the bottleneck.

## 7. Rubric

| Criterion | Weight |
|---|---|
| Reliability (outbox, retries, DLQ, no lost events) | 25% |
| Consistency and idempotency (no double charge/reserve) | 25% |
| Observability (traces, metrics, DLQ alerts) | 20% |
| Failure handling (compensation, runbook) | 20% |
| Docs and demo | 10% |

## 8. Practice

1. Kill the relay after commit; prove the event still publishes later.
2. Send the same `OrderCreated` twice; prove one charge.
3. Inject `OutOfStock`; prove refund-once and a terminal state.
4. Send a malformed event; prove it lands in the DLQ and replay clears it.
5. Extract the Payments capability from the monolith behind a contract test.
6. Write a trace assertion that one `order_id` spans all three services.
7. Write the runbook and resolve one simulated incident with it.

## 9. Chapter links

- [10 — Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md)
- [18 — Advanced Architecture](../18-advanced-architecture/README.md)
- [19 — System Design & Distributed Systems](../19-system-design-distributed-systems/README.md)
- [20 — Capstone Projects](../20-capstone-projects/README.md)
