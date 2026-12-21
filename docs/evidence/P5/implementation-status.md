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
- M2: concurrent idempotency-key retries claim one order/outbox event; simulated broker failure after order/outbox commit rolls back relay marking; next tick delivers the pending event. A broker-confirmed publish followed by simulated relay crash proves duplicate delivery retains the same event ID.
- M3: duplicate payment and inventory delivery results in one payment and one stock decrement/reservation. A RabbitMQ unacked-message redelivery test simulates a consumer restart after the payment DB commit and proves one charge.
- M4: OutOfStock produces one refund and terminal cancelled order state.

## Remaining acceptance gaps

- M5: live RabbitMQ publisher, poison-message DLQ isolation, corrected replay integration test, and W3C trace-context propagation across outbox/broker/consumer spans are implemented. P5 acceptance CI passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`; the workflow ran contract, outbox, idempotency, saga, RabbitMQ publisher, DLQ/replay and trace-header acceptance tests. Jaeger trace capture and consumer metrics/DLQ alert verification remain open.
- M6: incident runbook is authored. The test suite now simulates a worker connection dying after a committed payment effect but before ACK, then verifies RabbitMQ redelivery and one charge. A separately measured process-kill mid-saga drill, runbook incident execution, cross-service Jaeger trace, consumer metrics and throughput/failure-injection report remain open.
- The current acceptance tests exercise service logic, outbox callback behavior, RabbitMQ publisher delivery, DLQ isolation/replay, and trace headers. They do not yet prove the full worker-driven end-to-end saga or cross-service trace in Jaeger.

CI workflow: `.github/workflows/p5-acceptance.yml` passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`. Runtime evidence must still be attached for the unexecuted operational drills; test source and CI are not a substitute for those runtime gates. The worker and replay commands are in capstones/p5-orders/README.md and the incident runbook is capstones/p5-orders/docs/runbook.md.
