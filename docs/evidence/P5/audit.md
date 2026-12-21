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

## What does not exist

- No orders/payment/inventory services, no outbox relay, no idempotent
  consumers, no saga/compensation logic, no DLQ/replay, no distributed tracing.
- No event-contract CI, no crash-after-commit delivery test, no duplicate-charge
  test, no injected-`OutOfStock` refund test, no incident runbook.

## Acceptance criteria vs evidence

| Milestone | Acceptance criterion | Evidence in repo | Result |
|---|---|---|---|
| M1 | Changing an event field without updating the contract test fails CI | None | **NOT SUPPLIED** |
| M2 | Crashing after commit but before publish still delivers the event on the next relay tick | None | **NOT SUPPLIED** |
| M3 | Delivering the same message twice produces one charge and one reservation | None | **NOT SUPPLIED** |
| M4 | Injected `OutOfStock` yields a refund and a terminal state; replay does not refund twice | None | **NOT SUPPLIED** |
| M5 | Malformed event isolated in DLQ without blocking the queue; replay clears it | None | **NOT SUPPLIED** |
| M6 | Runbook resolves an injected incident; traces and metrics confirm | None | **NOT SUPPLIED** |

## Why it is blocked (not failed)

The milestones require multiple running services and failure-injection runs.
The repository supplies the spec and teaching material, not the services. The
checkout/MFA tests are valuable but do not demonstrate the P5 outbox/saga
criteria. No P5 sign-off is claimed.

## To close it

Supply the P5 services (or a linked repository/commit) and run M1–M6 in CI with
PostgreSQL 19, attaching contract-test, delivery, duplicate-charge, saga,
DLQ/replay, and runbook artifacts here.
