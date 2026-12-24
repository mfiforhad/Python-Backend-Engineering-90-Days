# P5 runtime evidence — 2026-12-23

**Workspace:** `capstones/p5-orders`  
**Runtime:** Docker Compose PostgreSQL 19, RabbitMQ 4-management, Jaeger and OTel collector; P5 API/relay/payments/inventory/orders workers running as local host processes with `P5_METRICS_ADDR=0.0.0.0`; Prometheus 3.2.1 container on loopback `9098`.  
**Git state:** baseline repository head plus uncommitted P5 implementation fixes.

## Code/tests

- Acceptance suite after fixes: `9 passed, 11 warnings in 6.67s` (`pytest-2026-12-23.txt`); `ruff check .` -> `All checks passed!`.
- Contract fix: `PaymentSucceeded` now includes `sku` and `quantity` in the strict Pydantic event model, matching the payment publisher and inventory consumer. Without this, inventory rejected valid events into the DLQ (observed producer/consumer contract mismatch).
- Relay fix: `app/core.py` reuses one RabbitMQ publisher connection/channel per outbox batch (`_publisher_channel`, `_publish`, `relay_to_rabbit`), publishes persistent messages with confirms, and only then marks outbox rows published. Local defaults/tests now use `127.0.0.1` to avoid Windows IPv6 `localhost` fallback latency (measured RabbitMQ connect ~2080ms via `localhost` vs 13–22ms via `127.0.0.1`; PostgreSQL first connect 2148ms vs 28.4ms).
- Trace attributes: `p5.order_id` on the API server span; `p5.order_id`, `p5.event_id`, `p5.event_type` on worker callback spans.

## Live worker-driven features

| Scenario | Observed result |
|---|---|
| Happy path order `e45ef94e-de71-46da-a7cf-2e5d6af85504` | confirmed; payment charged 1200; one inventory reservation; stock `5 -> 4`; consumer outcomes acked for payments.OrderCreated, inventory.PaymentSucceeded, orders.PaymentSucceeded, orders.StockReserved |
| Out-of-stock order `83c2f05d-ba2b-48a2-a907-7063e4e36770` | terminal `cancelled`; payment refunded (one refund row); reservation `out_of_stock`; stock unchanged at 4; orders outbox `OrderCreated=1`, `RefundRequested=1`; metrics acked: payments.RefundRequested=1, orders.OutOfStock=1, orders.Refunded=1, inventory/orders PaymentSucceeded=2 |
| Poison/DLQ isolation | malformed event `07772022-...` for synthetic order `8a4dd0d9-...` with `quantity=0`: `p5.dlq` depth `2`; inventory and orders `dead_lettered=1`; valid control order `b5728a99-...` still reached `confirmed` in 9 polls (~4.5s) |
| Corrected replay | quarantined two poison copies, corrected `quantity=1`, inserted matching synthetic payment (`charged=777`), re-enqueued corrected copy to `p5.dlq`; `python -m app.workers replay-dlq` -> `replayed=1`; order `8a4dd0d9-...` became `confirmed`, reservation `reserved`, stock `3 -> 2`, processed_events inbox row present, DLQ drained. Replaying same event_id left one reservation and stock at 2 (no duplicate effect) |
| Worker kill/restart | payments worker stopped; metrics port 9465 unavailable, `p5.payments` depth `1`, consumers `0`; order `c29de927-9399-4b08-987e-d1eb49a3df51` remained `pending` while down; restart at `2026-12-23T18:40:15Z`; recovered `confirmed` at `18:40:27Z` (12s); queue depth `0`, consumers `1`; one payment and one reservation; payments acked counter `1` |
| Cross-service trace | Jaeger trace `79124c57fab154165f3b82e52509713e` had 17 spans across `orders-api`, `payments-worker`, `inventory-worker`, `orders-worker`. Annotated trace `875c3f1dccfe3cdae3acb8f7fb7d614d` for order `a514ac44-5ca3-4e69-8812-f13f6c20c8da` has 17 spans and carries `p5.order_id` across all four services plus `p5.event_id`/`p5.event_type` on worker spans (`trace-spans-875c3f1dccfe3cdae3acb8f7fb7d614d.txt`). The trace was captured before the later `127.0.0.1` connection-default change, so its 2.1s DB connect child spans also document the Windows IPv6 fallback being fixed |
| Consumer metrics and Prometheus alert | metrics ports `9465` payments, `9466` inventory, `9467` orders scrape successfully; Prometheus targets `host.docker.internal:9465/9466/9467` up. Alert `P5DeadLetteredMessages` = `max_over_time(p5_consumer_messages_total{outcome="dead_lettered"}[5m]) > 0`, severity `critical`; injected poison event `4bf85f38-...` for order `299250d5-...` produced `dead_lettered=1` on inventory/orders, DLQ depth 2, and two firing alerts (both severity critical) in `/api/v1/alerts` and rules API; DLQ was then purged |

## Load measurements and relay root cause

| Run | Workload | Result |
|---|---|---|
| Pre-fix `p5-load-1798051468` | 50 orders, concurrency 20 | create 6.061s (8.25 orders/s, p95 5600.9ms); end-to-end 126.456s with only `confirmed=5`, `paid=1`, `pending=44`; localhost per-event RabbitMQ connection was the bottleneck |
| Post-fix `p5-load-fixed-1798051774` | 100 orders, concurrency 20 | create 8.569s (11.67 orders/s, p95 2086.4ms); end-to-end 70.254s (1.42 orders/s); final `confirmed=100`; outbox published `100/100`; consumer counters `100` acked for each of payments.OrderCreated, inventory.PaymentSucceeded, orders.PaymentSucceeded, orders.StockReserved |
| Post-load queue check | same environment before stop | payment/inventory/orders queues `ready=0`, `consumers=1`; `p5.dlq ready=0`, `consumers=0` (fixed load batch completed; no DLQ residue) |

The post-fix run proves all 100 orders converge and no poison residue remains, but 1.42 orders/s end-to-end on this 3.68 GiB Docker VM is a disclosed throughput limitation (per-message publisher confirms / single local environment); P5 has no explicit numeric throughput threshold, so this is recorded as measured performance rather than declared a pass against an invented SLO.

## Runbook execution

The six-step poison triage/replay procedure and the consumer-outage recovery procedure in `capstones/p5-orders/docs/runbook.md` were executed in the drills above: preserve DLQ payloads, correct and validate payload, replay through `python -m app.workers replay-dlq`, confirm DLQ drain and exact-once effects, and restart only the failed worker while verifying queue drain and state convergence.
