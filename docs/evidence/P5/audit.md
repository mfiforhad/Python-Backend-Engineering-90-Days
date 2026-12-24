# P5 — Distributed order processing: acceptance audit

**Audit date:** 2026-12-23

**Spec:** `book/projects/P5-order-processing.md`

**Verdict:** **PASS for M1–M6 on local runtime evidence; performance/latency limitation disclosed**

## Implementation added/verified

- Three isolated PostgreSQL databases with separate application roles; transactional outbox and idempotent consumers.
- Strict event contracts; fixed `PaymentSucceeded` contract to carry `sku` and `quantity` produced by the payment service and required by inventory.
- RabbitMQ publisher confirms with one reused connection/channel per outbox batch; `127.0.0.1` local defaults to avoid Windows IPv6 fallback; trace context propagated through broker headers.
- Per-consumer Prometheus metrics and local Prometheus 3.2.1 DLQ alert (`P5DeadLetteredMessages`).
- Worker kill/restart, DLQ isolation/replay and runbook procedures exercised against the live Compose services.

## Acceptance criteria vs evidence

| Milestone | Criterion | Evidence | Result |
|---|---|---|---|
| M1 | Contract drift caught | Strict Pydantic contracts; new `PaymentSucceeded` regression assertion; `9 passed` | **PASS** |
| M2 | Crash after commit before publish still delivers; relay does not bottleneck | Outbox crash/claim tests; publisher-confirm test; live relay published 100/100 in post-fix load; disclosed 70.254s latency | **PASS for correctness**; performance limit disclosed |
| M3 | Duplicate message produces one charge and reservation | Integration tests + live post-replay and kill/restart checks | **PASS** |
| M4 | `OutOfStock` produces refund, terminal cancelled, refund-once | Live order `83c2f05d...` cancelled; one refund row; stock unchanged; metrics acked | **PASS** |
| M5 | Poison isolated in DLQ without blocking; replay clears; one trace across services | Poison event `07772022...` -> DLQ depth 2 while control order confirmed; corrected replay `replayed=1`; trace `875c3f1dccfe3cdae3acb8f7fb7d614d` 17 spans with order/event tags; Prometheus alert fired critical | **PASS** |
| M6 | Kill consumer mid-saga, recover with no double effects; runbook resolves incident; traces/metrics confirm | Payments worker outage: order pending, queue depth 1, consumer 0; restart recovery in 12s; one payment/reservation; queues zero; acked counter; runbook replay/triage executed | **PASS** |

## Disclosed limits

- End-to-end measured load was 100 confirmed orders in 70.254s (1.42 orders/s; create 11.67 orders/s, p95 2086.4ms) on the local 3.68 GiB Docker VM after fixing per-event RabbitMQ connects and localhost IPv6 fallback. No numeric throughput threshold exists in the P5 brief, but this is not a production throughput pass.
- Local Prometheus uses `host.docker.internal` and loopback-only port `9098`; production topology/secrets management are out of scope.
- Local runtime fixes were made after the previously passing CI commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`; rerun CI on the code-bearing commit before final merge.

Runtime details and raw-valued outputs: `docs/evidence/P5/runtime-evidence-2026-12-23.md` and `docs/evidence/P5/load-2026-12-23.txt`.
