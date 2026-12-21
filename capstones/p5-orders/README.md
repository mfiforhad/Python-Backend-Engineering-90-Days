# P5 — Distributed order processing

Implementation workspace for the P5 contract in book/projects/P5-order-processing.md.

## Architecture

- Orders, payments, and inventory use separate PostgreSQL databases and separate application roles.
- Orders writes its order and OrderCreated outbox event in one transaction.
- A publisher-confirmed RabbitMQ topic exchange carries persistent events.
- Stable event IDs and per-consumer processed_events rows make at-least-once delivery safe.
- Payment charge and refund rows are unique per order. Inventory reservations are unique per order.
- OutOfStock creates a RefundRequested outbox event; successful compensation moves the order to cancelled.

## Implemented slice

M1 typed event contracts; M2 atomic order/outbox plus relay; M3 idempotent charge/reservation functions; M4 OutOfStock compensation/refund-once path. The tests exercise PostgreSQL state transitions and duplicate deliveries.

## Not yet implemented / verified

Cross-service OpenTelemetry traces, a measured consumer-kill incident drill, and measured consumer throughput are not yet supplied. The M1–M4 tests use deterministic database-level event processing; the live RabbitMQ worker topology and DLQ/replay tool are implemented but still require broker integration and failure-drill verification.

## Run locally

    docker compose up -d
    uv sync
    uv run pytest -q
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8005
    uv run python -m app.workers relay
    uv run python -m app.workers payments
    uv run python -m app.workers inventory
    uv run python -m app.workers orders

The database init script creates three independent databases and least-privilege application roles. Keep all local credentials confined to the disposable compose environment.
