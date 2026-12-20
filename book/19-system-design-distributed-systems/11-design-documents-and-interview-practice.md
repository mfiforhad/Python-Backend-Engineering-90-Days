# 19.11 — Design Documents and Interview Practice

Write a reusable design document and present trade-offs clearly under interview constraints.

## Part K — 🟡 The design document and interview practice

### K.1 The reusable design-doc template

```markdown
# Design: <system>

## 1. Requirements
- Functional: ...
- Non-functional: p95 < ..., availability ..., consistency ...
- Out of scope: ...

## 2. Estimates
- DAU/RPS (avg/peak), read:write, storage/year, bandwidth.
- Method and inputs so a reviewer can recompute.

## 3. API
- Endpoints, request/response, pagination, errors (RFC 9457), idempotency.

## 4. Data model
- Entities, access patterns, indexes, retention, consistency per entity.

## 5. High-level design
- Diagram: clients → edge → services → stores.
- Each component and why it exists.

## 6. Deep dives
- The 1–2 hardest parts: hot keys, fan-out, consistency, payments.

## 7. Bottlenecks and trade-offs
- What breaks first; what we sacrificed; how we monitor it.

## 8. Failure modes
- Dependency outage, partial failure, retries, degradation.
- Idempotency, saga compensation, DLQ.

## 9. Observability
- Key metrics (RED/USE), SLOs, alerts, dashboards.

## 10. Rollout
- Migration, feature flags, backfill, rollback.

## 11. Open questions
- What we would test before committing.
```

### K.2 Interview prompts

Practice out loud, 35–45 minutes each, following the seven steps:

1. Design a URL shortener.
2. Design a distributed rate limiter.
3. Design a news feed.
4. Design a chat application.
5. Design an e-commerce checkout.
6. Design a notification service.
7. Design a file storage service.
8. Design a job scheduler.
9. Design a metrics/monitoring system.
10. Design a multi-tenant SaaS backend.

**Evaluation criteria**

- Did you clarify requirements before designing?
- Did you estimate scale and let it shape the design?
- Does the data model match the access patterns?
- Did you identify bottlenecks and trade-offs?
- Did you discuss failure modes, idempotency, and observability?
- Did you communicate clearly and revise when challenged?

### K.3 Presenting a design in ten minutes

1. **Requirements** (1 min) — functional, non-functional, out of scope.
2. **Estimate** (1 min) — RPS, storage, the one number that matters.
3. **Diagram** (2 min) — request path, components, data stores.
4. **Data model** (2 min) — entities and the fast query.
5. **Deep dive** (2 min) — the hardest part, with a concrete mechanism.
6. **Trade-offs & failures** (2 min) — what breaks, what you gave up, how you know.

### K.4 Checkpoint

- [ ] Your design doc has all eleven sections.
- [ ] A reviewer can recompute your estimates.
- [ ] You name failure modes and their mitigations.
- [ ] You can present in ten minutes and revise when challenged.

---
