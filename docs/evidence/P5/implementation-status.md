# P5 implementation and acceptance status

**Workspace:** capstones/p5-orders  
**Acceptance contract:** book/projects/P5-order-processing.md

## Implemented slice

- Three isolated PostgreSQL databases (orders, payments, inventory), with separate application roles.
- Strict Pydantic event contracts reject unknown fields and invalid quantities.
- Order creation and OrderCreated outbox insert share one database transaction.
- Relay claims rows with FOR UPDATE SKIP LOCKED, publishes through a callback, and marks published only after publisher acknowledgement; crash before commit leaves the row available for retry.
- RabbitMQ publisher uses a durable topic exchange, persistent messages, and publisher confirms.
- Payment records are unique by order_id; inventory reservations are unique by order_id and reserve stock atomically.
- Processed-event inbox tables use (consumer,event_id) uniqueness.
- OutOfStock generates a unique RefundRequested outbox command per order; refund row is unique per order; saga reaches cancelled after compensation.

## Acceptance tests authored

- M1: event contract rejects schema drift and invalid quantity.
- M2: simulated broker failure after order/outbox commit rolls back relay marking; next tick delivers the pending event; idempotent order retry returns the original order.
- M3: duplicate payment and inventory delivery results in one payment and one stock decrement/reservation.
- M4: OutOfStock produces one refund and terminal cancelled order state.

## Not yet implemented / not claimed

- M5: live RabbitMQ consumer topology, poison-message DLQ, schema-validated replay command, and W3C trace-context propagation across outbox/broker/consumer spans are implemented. Jaeger trace capture and consumer metrics/DLQ alert verification remain open; live RabbitMQ publisher, poison-message isolation and corrected replay integration tests are authored, CI execution pending.
- M6: incident runbook is authored. Consumer-kill mid-saga drill and measured throughput/failure-injection report remain open.
- The current acceptance tests exercise service logic and outbox callback behavior; they do not yet prove the full live RabbitMQ consumer chain or cross-service delivery.

CI workflow: .github/workflows/p5-acceptance.yml. Runtime evidence must be attached after the workflow runs; test source is not a PASS. The worker and replay commands are in capstones/p5-orders/README.md and the incident runbook is capstones/p5-orders/docs/runbook.md.
