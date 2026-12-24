# P5 implementation and acceptance status

**Workspace:** capstones/p5-orders  
**Acceptance contract:** book/projects/P5-order-processing.md

**Latest verification:** 2026-12-23 local live runtime PASS for M1–M6; measured throughput limitation disclosed

## Implemented slice

- Three isolated PostgreSQL databases (orders, payments, inventory) with separate application roles.
- Strict Pydantic event contracts reject unknown fields and invalid quantities; `PaymentSucceeded` carries `sku` and `quantity` matching producer/consumer payloads.
- Atomic order/outbox insert; `FOR UPDATE SKIP LOCKED` relay with persistent publisher-confirmed RabbitMQ messages and a reused publisher channel per batch (`relay_to_rabbit`).
- Idempotent payments (unique order_id), inventory reservations (unique order_id), processed-event inbox tables, and refund-once outbox compensation on `OutOfStock`.
- Consumer Prometheus counters/histograms on metrics ports 9465–9467; optional local Prometheus 3.2.1 service on loopback 9098 with `P5DeadLetteredMessages` alert.
- OpenTelemetry propagation across outbox and RabbitMQ headers, with API and worker spans tagged by order/event identifiers.
- DLQ poison isolation and schema-validated replay command, worker-outage recovery, and incident runbook.

## Acceptance status

| Milestone | Evidence | Result |
|---|---|---|
| M1 contracts | Strict contract regression for `PaymentSucceeded` + schema-drift tests; suite passes | **PASS** — local 9-test suite |
| M2 outbox/relay | Atomic order/outbox, concurrent claim, broker-confirmed publish/crash redelivery, live outbox drain | **PASS** |
| M3 idempotent consumers | Duplicate delivery/redelivery tests and live one-charge/one-reservation state; replay retained one reservation/stock | **PASS** |
| M4 saga/compensation | Live happy order `e45ef94e...` confirmed and out-of-stock `83c2f05d...` cancelled with one refund and unchanged stock | **PASS** |
| M5 DLQ/replay/tracing | Poison `07772022...` isolated while control order confirmed; corrected replay `replayed=1`; Jaeger trace 17 spans across all four services with `p5.order_id` | **PASS** — `docs/evidence/P5/runtime-evidence-2026-12-23.md` |
| M6 failure/runbook | Payments-worker kill mid-saga -> pending; restart recovery in 12s; queues drained; one payment/reservation; metrics and Prometheus DLQ alert firing verified; runbook triage/replay executed | **PASS** |

## Performance evidence and limits

- Pre-fix 50-order load stalled (5 confirmed / 44 pending at 126s) due to Windows `localhost` IPv6 fallback and per-event RabbitMQ connections.
- After relay/127.0.0.1 fixes, 100 orders at concurrency 20 all reached `confirmed`; outbox 100/100 published; consumer counters all 100 acked; queues drained; no DLQ residue.
- End-to-end latency was 70.254s (1.42 orders/s), create RPS 11.67, create p95 2086.4ms. No numeric P5 throughput threshold was specified; this is disclosed as a remaining local performance limitation (single local environment, publisher confirms).
- All 16 reported workflow runs passed at exact PR head `a6a0ad8e880e57fbfc69c08944c0d57b1f1ebacd`; an independent check confirmed all eight `pull_request` workflows passed. This verifies the committed CI scope, not production throughput or topology.

**Verdict:** **M1–M6 PASS within documented local runtime scope; exact-head CI passed; performance limitation documented; no production topology claim.** No unsupported throughput SLO is asserted.
