# 20.4 — Project P5 — Distributed Order Processing

Design and build a modular-monolith order system with an outbox, saga, and extracted services.

## Part D — 🟡 Project P5: distributed order processing

Full spec: [P5 — Distributed order processing](../projects/P5-order-processing.md). This part explains the architecture you must implement.

### D.1 The problem

Orders, payments, and inventory live in different services with separate databases. A single HTTP request cannot wrap them in one transaction. You need correctness across failure: no lost orders, no double charges, and a way to undo partial work.

### D.2 Topology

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

*Figure D.1 — the gateway fronts independent services that communicate through a broker.*

### D.3 The outbox

Never write the database and publish to the broker in two independent steps: a crash between them loses or duplicates the event. Write the event to an `outbox` table **in the same transaction** as the business change, then a relay publishes it and marks it sent.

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

The relay claims rows with `FOR UPDATE SKIP LOCKED` so multiple instances do not concurrently claim the same row. Delivery is still at-least-once: a crash after broker acknowledgement but before `published_at` commits can publish the event again, so consumers must deduplicate by the stable `event_id`.

### D.4 The saga

```mermaid
sequenceDiagram
    participant O as Orders
    participant P as Payments
    participant I as Inventory
    O->>P: Charge (idempotency_key=order_id)
    P-->>O: PaymentSucceeded
    O->>I: Reserve (idempotency_key=order_id)
    I-->>O: StockReserved
    Note over O,I: happy path
    I-->>O: OutOfStock
    O->>P: Refund(order_id)
    P-->>O: Refunded
    Note over O,I: compensation
```

*Figure D.2 — the saga charges, then reserves; if reservation fails, it compensates by refunding.*

### D.5 Rules that make it safe

- **Idempotency keys** on every command (`order_id`). A retried "charge" must not charge twice.
- **At-least-once delivery** means consumers must be idempotent.
- **Ordering** is per aggregate key; do not assume global order.
- **Timeouts and DLQs** for every consumer; inspect and replay from the DLQ.
- **Status is derived from events**, and the order state machine rejects illegal transitions.

### D.6 Extracting one service from a monolith

Do not start with five services. Start with a modular monolith (Chapter 18), then extract **one** capability behind its existing contract:

1. Define the contract and contract tests.
2. Run the new service in parallel (shadow traffic or dual-write behind a flag).
3. Switch reads, then writes, behind a flag.
4. Remove the old code path only after the new one is measured stable.

> ⚠️ If the extracted service reaches back into the monolith's database, you built a **distributed monolith** — the worst of both worlds. A service owns its data.

### D.7 Milestones

- [ ] M1: service skeletons, shared contracts, gateway.
- [ ] M2: order creation + outbox + relay.
- [ ] M3: idempotent payment and inventory consumers.
- [ ] M4: saga + compensation + order state machine.
- [ ] M5: DLQ, replay, tracing across services.
- [ ] M6: failure injection, runbook, load test.

### D.8 Checkpoint

- [ ] Killing the payment consumer mid-saga does not double-charge on replay.
- [ ] An `OutOfStock` event triggers a refund and a terminal order state.
- [ ] A trace shows one `order_id` across all three services.
