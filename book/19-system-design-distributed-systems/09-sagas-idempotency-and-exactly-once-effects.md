# 19.9 — Sagas, Idempotency, and Exactly-Once Effects

Design retry-safe workflows with explicit compensation and idempotent effects.

## Part I — 🟡 Sagas, idempotency, and exactly-once effects

### I.1 A saga for checkout

```mermaid
sequenceDiagram
    participant O as Orders
    participant P as Payments
    participant I as Inventory
    participant N as Notifications
    O->>O: create order (pending)
    O->>P: charge (idempotency key)
    P-->>O: captured
    O->>I: reserve stock
    I-->>O: reserved
    O->>N: OrderConfirmed event
    Note over O,I: Failure → compensate: refund, release stock
```

*Caption: each step commits locally; earlier steps are undone by compensations if a later step fails.*

### I.2 Rules that make sagas safe

- **Idempotency keys** on every external side effect (payments especially).
- **Forward recovery** preferred where possible (retry until success) over rollback, which can itself fail.
- **Idempotent consumers** that dedupe by event ID (outbox, Chapter 10).
- **Timeouts and a terminal state**: a saga must not run forever; have a "needs attention" state.
- **Visible state machine**: pending → paid → reserved → confirmed, or → refunded/cancelled. Users and support can see where it is.
- **Compensation is business logic**: a refund is not a `DELETE`; it is a new, auditable transaction (Chapter 03).

### I.3 Idempotency in practice

```sql
-- RUN IN: psql
CREATE TABLE payment_attempts (
  idempotency_key text PRIMARY KEY,
  order_id        uuid NOT NULL,
  amount_cents    bigint NOT NULL,
  status          text NOT NULL,
  provider_ref    text,
  created_at      timestamptz NOT NULL DEFAULT now()
);

INSERT INTO payment_attempts (idempotency_key, order_id, amount_cents, status)
VALUES ('order-201-charge-1', '00000000-0000-0000-0000-000000000201', 4999, 'pending')
ON CONFLICT (idempotency_key) DO NOTHING;
```

A retried request with the same key returns the existing attempt instead of charging twice. Combine with the provider's own idempotency key so a network retry at the boundary is also safe.

### I.4 Exactly-once **effects**

True exactly-once delivery is a myth across networks. What you can build is **at-least-once delivery with idempotent effects**, which yields effectively-once outcomes. Say it that way in a design review; it shows you understand the boundary.

### I.5 Checkpoint

- [ ] Each saga step is a local transaction.
- [ ] Compensations exist for completed steps.
- [ ] Idempotency keys guard every external side effect.
- [ ] Consumers dedupe by event ID.
- [ ] The saga has a visible state machine and a terminal/attention state.

---
