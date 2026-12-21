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

The first implementation slice does not yet include a continuously running RabbitMQ consumer topology, a durable DLQ/replay operator, cross-service OpenTelemetry traces, M6 consumer-kill incident drill, or measured consumer throughput. Those are not claimed complete. The current test relay uses a deterministic publisher callback for the outbox recovery invariant; RabbitMQ publisher confirms are implemented but require a live broker drill.

## Run locally

    docker compose up -d
    uv sync
    uv run pytest -q
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8005

The database init script creates three independent databases and least-privilege application roles. Keep all local credentials confined to the disposable compose environment.
