# P5 — Distributed order processing

Implementation workspace for the P5 contract in book/projects/P5-order-processing.md.

## Architecture

- Orders, payments, and inventory use separate PostgreSQL databases and separate application roles.
- Orders writes its order and OrderCreated outbox event in one transaction.
- A publisher-confirmed RabbitMQ topic exchange carries persistent events.
- Each payment, inventory and orders consumer exposes Prometheus message outcome counters and processing-duration histograms on its own configurable metrics port (defaults 9465, 9466 and 9467).
- Stable event IDs and per-consumer processed_events rows make at-least-once delivery safe.
- Payment charge and refund rows are unique per order. Inventory reservations are unique per order.
- OutOfStock creates a RefundRequested outbox event; successful compensation moves the order to cancelled.

## Implemented slice

M1 typed event contracts; M2 atomic order/outbox plus relay; M3 idempotent charge/reservation functions; M4 OutOfStock compensation/refund-once path. The tests exercise PostgreSQL state transitions, concurrent idempotency-key retries, broker-confirmed publish/crash/redelivery, duplicate deliveries, and consumer restart after a DB commit but before ACK.

## Verification status

Cross-service tracing, live saga execution, poison DLQ/replay, consumer metrics, the Prometheus DLQ alert and a worker kill/restart drill were executed on 2026-12-23. Evidence is in `docs/evidence/P5/runtime-evidence-2026-12-23.md`.

- Final acceptance suite: `9 passed`; `ruff check .` passed. The P5 GitHub Actions workflow also passed on earlier code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`; the later local fixes await a fresh CI run.
- Happy and out-of-stock worker-driven sagas reached terminal states with one charge/reservation/refund.
- A malformed `quantity=0` event was isolated in `p5.dlq` while a control order confirmed; corrected replay drained the DLQ and replaying the same event_id did not duplicate effects.
- Payments-worker kill left the order pending; restart recovered it with one payment/reservation and zero queue backlog.
- Jaeger trace `875c3f1dccfe3cdae3acb8f7fb7d614d` links all four services with `p5.order_id` (and worker event attributes).
- Prometheus scrapes all three consumer metrics endpoints; `P5DeadLetteredMessages` fired `critical` for a poison event.
- Measured throughput: 100 orders at concurrency 20 all reached `confirmed` in 70.254s end-to-end (`1.42` orders/s) after fixing the per-event RabbitMQ connection and IPv6 localhost fallback; the limit is disclosed, not claimed as a throughput pass.

## Run locally

    cp .env.example .env
    docker compose up -d
    set -a; source .env; set +a
    uv sync
    uv run pytest -q
    OTEL_SERVICE_NAME=orders-api uv run uvicorn app.main:app --host 127.0.0.1 --port 8005
    OTEL_SERVICE_NAME=outbox-relay uv run python -m app.workers relay
    OTEL_SERVICE_NAME=payments-worker uv run python -m app.workers payments
    OTEL_SERVICE_NAME=inventory-worker uv run python -m app.workers inventory
    OTEL_SERVICE_NAME=orders-worker uv run python -m app.workers orders

The consumer metrics endpoints are available at `http://127.0.0.1:9465/metrics` (payments), `:9466/metrics` (inventory), and `:9467/metrics` (orders). Set `P5_METRICS_PORT` to override a port or `P5_METRICS_ADDR=0.0.0.0` only inside a private container network for scraping. Do not expose these endpoints publicly.

The database init script creates three independent databases and least-privilege application roles. Jaeger is available at http://127.0.0.1:16687. Each service's outbox carries traceparent into broker headers, and consumers create spans with that parent context. Keep all local credentials confined to the disposable compose environment.

The optional local `prometheus` Compose service listens only on `127.0.0.1:9098` and scrapes the worker metrics endpoints via `host.docker.internal`. On Linux hosts this host-gateway name may need an explicit host alias. The compose config is a local demonstration only; production credentials/topology are out of scope.
