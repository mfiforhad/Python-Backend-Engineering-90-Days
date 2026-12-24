# P5 incident runbook

## Queue backlog or consumer outage

1. Check RabbitMQ health, queue depth, unacked count, consumer count, and broker disk alarms.
2. Check the affected service database and connection pool. Do not acknowledge a message before the consumer transaction commits.
3. Restart only the failed worker. It must reuse the stable event ID and processed_events inbox.
4. Confirm backlog drains and order states converge. Verify payment and reservation counts remain one per order.
5. If the consumer repeatedly fails on one message, confirm it is in p5.dlq and preserve its body/headers before replay.

## Poison-message triage and replay

1. Read the DLQ event type, event_id, order_id, and schema validation error.
2. Correct the producer/contract or quarantine the event. Never edit a payment amount or order ID silently.
3. Validate the corrected payload against the Pydantic contract.
4. Run uv run python -m app.workers replay-dlq.
5. Confirm the event leaves the DLQ, consumer processes it, and duplicate-effect assertions remain true.

## Stuck or cancelled order

1. Query order status and correlate its event_id/order_id through the orders, payments, and inventory databases.
2. Check each service's outbox published_at and attempts.
3. If payment charged but inventory is OutOfStock, confirm exactly one RefundRequested and one refund row, then confirm terminal cancelled state.
4. If any state is inconsistent, stop manual retries and preserve the rows for incident review.

## Safety rules

- Never manually mark an outbox row published without broker confirmation.
- Never delete processed_events to force a replay.
- Never replay a payment/refund with a new idempotency key.
- Keep the service databases isolated; no cross-service database writes.
