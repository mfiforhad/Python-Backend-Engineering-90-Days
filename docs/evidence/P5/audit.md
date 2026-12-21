# P5 — Distributed order processing: acceptance audit

**Audit date:** 2026-12-21
**Commit audited:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
**Spec:** `book/projects/P5-order-processing.md` (and `book/20-capstone-projects/04-project-p5-distributed-order-processing.md`)
**Verdict:** **PARTIAL IMPLEMENTATION — ACCEPTANCE PENDING**

## What exists in the repository

- A full P5 specification and teaching chapters on the transactional outbox and idempotent consumers.
- A P5 implementation workspace with three isolated PostgreSQL service databases, RabbitMQ publisher/consumer/DLQ/replay code, acceptance tests, and OpenTelemetry propagation.

## Implementation added and remaining gaps

- An implementation workspace now exists at capstones/p5-orders with separate orders/payments/inventory PostgreSQL databases and application roles.
- Typed event contracts, atomic order/outbox creation, a SKIP LOCKED relay, RabbitMQ publisher confirms, idempotent payment/reservation/refund operations, and an OutOfStock compensation path have been added.
- M1–M4 acceptance tests and a CI workflow have been authored. CI execution is pending; tests exercise database-level service functions and selected RabbitMQ broker behavior, not a complete live broker-driven end-to-end saga.
- M5 RabbitMQ consumers, DLQ, schema-validated replay, and OpenTelemetry trace-context propagation are implemented; broker persistence, poison-message isolation/replay and trace-header tests are authored. Jaeger capture, end-to-end worker trace and live CI results remain open; per-consumer Prometheus counters/histograms have now been implemented. M6 includes an unacked-message consumer-restart test, but a separately measured worker-kill mid-saga drill, throughput report and runbook incident execution remain open.

## Acceptance criteria vs evidence

| Milestone | Acceptance criterion | Evidence in repo | Result |
|---|---|---|---|
| M1 | Changing an event field without updating the contract test fails CI | Strict Pydantic contract and schema-drift test; CI execution pending | **PENDING EXECUTION** |
| M2 | Crashing after commit but before publish still delivers the event on the next relay tick | Concurrent key-claim test and broker-confirmed publish-then-crash test prove retry/redelivery semantics in the authored suite; CI execution pending | **PENDING EXECUTION** |
| M3 | Delivering the same message twice produces one charge and one reservation | Duplicate delivery integration test against separate PostgreSQL service DBs; CI execution pending | **PENDING EXECUTION** |
| M4 | Injected `OutOfStock` yields a refund and a terminal state; replay does not refund twice | Compensation/refund-once integration test; CI execution pending | **PENDING EXECUTION** |
| M5 | Malformed event isolated in DLQ without blocking the queue; replay clears it | Live RabbitMQ poison-message isolation, corrected replay and publisher trace-header tests authored; CI pending | **PENDING EXECUTION** |
| M6 | Runbook resolves an injected incident; traces and metrics confirm | RabbitMQ unacked redelivery after a committed payment effect is tested in the authored suite; live worker-kill game day, runbook execution, cross-service trace and consumer metrics remain pending | **PENDING EXECUTION** |

## Why acceptance remains pending

The implementation and selected broker integration tests now exist, but the current CI run has not yet been inspected and the complete worker-driven saga, consumer-kill failure drill, Jaeger trace capture, consumer metrics, and measured throughput have not been demonstrated. No P5 sign-off is claimed.

## To close it

Execute the latest M1–M5 workflow and fix failures without weakening criteria. Run the complete worker-driven saga, DLQ/replay and trace drills, execute the M6 consumer-kill incident drill, and attach measured artifacts for all milestones.
