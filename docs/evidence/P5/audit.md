# P5 — Distributed order processing: acceptance audit

**Audit date:** 2026-12-21
**Commit audited:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
**Spec:** `book/projects/P5-order-processing.md` (and `book/20-capstone-projects/04-project-p5-distributed-order-processing.md`)
**Verdict:** **NOT SUPPLIED — BLOCKED (scope)**

## What exists in the repository

- A full P5 specification: services, outbox/inbox schemas, order/payment/
  inventory sketches, milestones M1–M6, rubric.
- Teaching chapters on the transactional outbox and idempotent consumers.
- `tests/test_ecommerce_checkout.py` and `tests/test_mfa_atomicity.py`, which
  exercise atomic checkout/MFA transaction behaviour against PostgreSQL. These
  are course tests, not a P5 multi-service implementation.

## Implementation added and remaining gaps

- An implementation workspace now exists at capstones/p5-orders with separate orders/payments/inventory PostgreSQL databases and application roles.
- Typed event contracts, atomic order/outbox creation, a SKIP LOCKED relay, RabbitMQ publisher confirms, idempotent payment/reservation/refund operations, and an OutOfStock compensation path have been added.
- M1–M4 acceptance tests and a CI workflow have been authored. CI execution is pending; tests exercise database-level service functions, not a complete live broker-driven end-to-end saga.
- M5 RabbitMQ consumers, DLQ, schema-validated replay, and OpenTelemetry trace-context propagation are implemented; Jaeger capture and live broker drill evidence remain open. M6 runbook is authored; consumer-kill drill and measured throughput remain open.

## Acceptance criteria vs evidence

| Milestone | Acceptance criterion | Evidence in repo | Result |
|---|---|---|---|
| M1 | Changing an event field without updating the contract test fails CI | Strict Pydantic contract and schema-drift test; CI execution pending | **PENDING EXECUTION** |
| M2 | Crashing after commit but before publish still delivers the event on the next relay tick | Simulated publisher outage/transaction rollback and next-tick retry test; CI execution pending | **PENDING EXECUTION** |
| M3 | Delivering the same message twice produces one charge and one reservation | Duplicate delivery integration test against separate PostgreSQL service DBs; CI execution pending | **PENDING EXECUTION** |
| M4 | Injected `OutOfStock` yields a refund and a terminal state; replay does not refund twice | Compensation/refund-once integration test; CI execution pending | **PENDING EXECUTION** |
| M5 | Malformed event isolated in DLQ without blocking the queue; replay clears it | None | **NOT SUPPLIED** |
| M6 | Runbook resolves an injected incident; traces and metrics confirm | Runbook authored; consumer-kill drill and trace/metric proof pending | **PENDING EXECUTION** |

## Why it is blocked (not failed)

The milestones require multiple running services and failure-injection runs.
The repository supplies the spec and teaching material, not the services. The
checkout/MFA tests are valuable but do not demonstrate the P5 outbox/saga
criteria. No P5 sign-off is claimed.

## To close it

Execute the M1–M4 workflow and fix failures without weakening criteria. Implement the live RabbitMQ consumer topology, DLQ/replay/tracing and M6 incident drill, then attach measured artifacts for all milestones.
