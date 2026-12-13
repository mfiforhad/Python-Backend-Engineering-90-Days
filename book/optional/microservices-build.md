# Optional — Microservices Build

> **You are here:** Optional → [Book index](../README.md) → **Optional · Microservices Build**
>
> **Companion chapters:** [18 — Advanced Architecture](../18-advanced-architecture.md), [19 — System Design & Distributed Systems](../19-system-design-distributed-systems.md)
>
> **Tier:** 🔵 Optional · **Time:** 15–25 hours · **Prerequisite chapters:** `10`, `14`, `18`, `19`

## What you will build

You will take the modular monolith from Chapter 18 and extract **one** capability into its own service, run it behind a gateway, and keep the system correct with contracts, outbox events, idempotent consumers, and traces. Then you will decide whether to extract a second service — with evidence, not fashion.

By the end you will be able to:

- Decide when microservices are justified.
- Draw service boundaries by capability, not by layer.
- Define and test service contracts.
- Add a gateway and resilience patterns.
- Keep data ownership strict.
- Operate and observe multiple services.
- Avoid the distributed monolith.

## Why it matters

Microservices solve an **organizational and scaling** problem: independent teams deploy independently, and hot parts scale separately. They introduce network failure, eventual consistency, and operational overhead. The skill is not "split everything"; it is "extract the right seam and pay only for the complexity you need".

> 🌍 **Real-world analogy:** a modular monolith is a company with clear departments in one building. Microservices are separate towns connected by highways — great when each town needs its own governance, terrible when every decision requires a road trip.

## New terms

| Term | Meaning |
|---|---|
| **Service boundary** | The capability a service owns |
| **Contract** | The agreed request/response or event shape |
| **API gateway** | Edge router with auth, limits, and observability |
| **Service discovery** | How services find each other |
| **Circuit breaker** | Stop calling a failing dependency |
| **Bulkhead** | Isolate resources so one failure does not sink all |
| **Data ownership** | One service writes one database |
| **Saga** | Distributed workflow with compensation |
| **Distributed monolith** | Deployed separately but tightly coupled |
| **Strangler extraction** | Move one capability out behind a contract |
| **Contract test** | Pins the shape two components agree on |
| **Trace** | One request followed across services |

## Before you start

- The modular monolith from Chapter 18 with enforced boundaries.
- Docker for running multiple services and a broker.
- The patterns from Chapters 10, 14, 18, 19.

> ⚠️ Without Docker and a broker, the multi-service run is `NOT YET RUN`. Do not claim a working system you have not started together.

## Part A — 🔵 Should you split at all?

### A.1 The decision

```mermaid
flowchart TD
    A[Need independent deploys?] -->|No| M[Modular monolith]
    A -->|Yes| B[Need independent scaling?]
    B -->|No| M
    B -->|Yes| C[Can you own the ops cost?]
    C -->|No| M
    C -->|Yes| D[Extract one service]
```

*Figure A.1 — most teams should stay a modular monolith; split only for a concrete force.*

Forces that justify splitting: independent release cadence, independent scaling, team ownership, different runtime needs, regulatory isolation. Forces against: small team, unclear boundaries, no observability, no on-call.

### A.2 Checkpoint

- [ ] You can name the concrete force that justifies your extraction.

## Part B — 🔵 Boundaries and contracts

### B.1 Split by capability

Orders, payments, and inventory are capabilities. "Database access service" and "validation service" are layers — splitting by layer creates chatty, coupled services.

### B.2 Contract

```python
from pydantic import BaseModel

class OrderCreated(BaseModel):
    order_id: str
    customer_id: str
    total_cents: int
    version: int = 1
```

- Version events (`version`) so consumers can evolve.
- Add fields; never silently repurpose or remove.
- Write a contract test that fails if the shape changes unexpectedly.

### B.3 Checkpoint

- [ ] Changing an event field without updating the contract test fails CI.

## Part C — 🔵 Gateway and resilience

### C.1 Gateway responsibilities

- Authentication and tenant resolution.
- Routing to services.
- Per-client rate limits and quotas.
- Request ids and distributed tracing.
- Response aggregation (carefully).

### C.2 Resilience patterns

| Pattern | Purpose |
|---|---|
| Timeout | Bound waiting |
| Retry + backoff + jitter | Recover from transient failures |
| Circuit breaker | Stop hammering a failing dependency |
| Bulkhead | Isolate pools/threads per dependency |
| Graceful degradation | Serve reduced function |

```python
async def call_with_breaker(client, url):
    if breaker.is_open():
        return fallback()
    try:
        return await client.get(url, timeout=2.0)
    except (TimeoutError, TransportError):
        breaker.record_failure()
        raise
```

### C.3 Checkpoint

- [ ] A dependency outage degrades one feature, not the whole system.

## Part D — 🔵 Data and consistency

- One service owns one database; no cross-service SQL.
- Share data through events or APIs, not shared tables.
- Use the outbox for reliable publishing and idempotent consumers for duplicates.
- A saga coordinates multi-service workflows with compensation.

```mermaid
sequenceDiagram
    participant O as Orders
    participant P as Payments
    participant I as Inventory
    O->>P: Charge(order_id)
    P-->>O: PaymentSucceeded
    O->>I: Reserve(order_id)
    I-->>O: StockReserved
```

*Figure D.1 — the order saga charges then reserves, compensating on failure.*

### D.1 Checkpoint

- [ ] No service reads another service's database.
- [ ] A duplicate event produces one effect.

## Part E — 🔵 Observability and testing

- **Traces:** one trace per request across services; propagate the trace id.
- **Metrics:** per-service RED metrics and consumer lag.
- **Logs:** structured with `request_id`, `trace_id`, `service`.
- **Contract tests** between services.
- **Failure injection:** kill a consumer, delay a dependency, drop a message.

### E.1 Checkpoint

- [ ] One trace shows the request across all services.
- [ ] Killing a consumer recovers without double effects.

## When to use / when not to

**Use microservices when:** independent teams, independent scaling, clear capabilities, mature ops.

**Avoid when:** small team, unclear domain, no observability/on-call, or a monolith still meets the need.

## Production considerations

- One deploy pipeline per service; independent rollbacks.
- Service-level SLOs and alerts.
- Versioned APIs and events; deprecation policy.
- Centralized logging and tracing.
- Cost and network latency are now yours to manage.

## Security notes

- Authenticate service-to-service (mTLS or signed tokens).
- Least-privilege per service; no shared superuser database role.
- Validate all inbound events and requests.
- Network policies between services.
- Do not log secrets or full PII across hops.

## Common errors

**1. Distributed monolith** — services share a database or require lockstep deploys. Give each service its own data; deploy independently.
**2. Chatty services** — many synchronous calls per request. Aggregate or use events.
**3. Cascading failure** — no timeouts/breaker. Add resilience patterns.
**4. Lost events** — dual writes. Use the outbox.
**5. Double effects** — non-idempotent consumers. Dedupe by event id.
**6. Untraceable incidents** — no trace propagation. Instrument every hop.

## Practice

### Exercise 1 — Pick the seam (20 min)
**Problem:** Choose one capability to extract and justify it in one paragraph. Acceptance: a concrete force and a rejected alternative.
<details><summary>Hint 1</summary> Pick a capability with a different scaling or release need.</details>
<details><summary>Hint 2</summary> Name what you give up.</details>
<details><summary>Full solution</summary> Example: extract payments for PCI isolation and independent scaling; rejected splitting validation because it is chatty. Expected: a clear trade-off. Common wrong turn: extracting by layer.
</details>

### Exercise 2 — Contract test (30 min)
**Problem:** Pin an event shape so a breaking change fails CI. Acceptance: removing a field fails the test.
<details><summary>Hint 1</summary> Validate a sample event against the schema.</details>
<details><summary>Hint 2</summary> Assert required fields and types.</details>
<details><summary>Full solution</summary> Use a Pydantic model in the test; parse a sample; removing a field raises. Expected: CI failure on breaking change. Common wrong turn: testing only the happy serialization.
</details>

### Exercise 3 — Gateway + trace (40 min)
**Problem:** Route through a gateway and propagate a trace id. Acceptance: one trace spans gateway and service.
<details><summary>Hint 1</summary> Generate the id at the edge if absent.</details>
<details><summary>Hint 2</summary> Forward `traceparent`.</details>
<details><summary>Full solution</summary> Add `traceparent` propagation; verify in the tracing UI. Expected: a single trace. Common wrong turn: generating a new id per hop.
</details>

### Exercise 4 — Idempotent consumer (35 min)
**Problem:** Deliver an event twice; prove one effect. Acceptance: one dedupe row.
<details><summary>Hint 1</summary> Unique `(consumer, event_id)`.</details>
<details><summary>Hint 2</summary> Skip on conflict.</details>
<details><summary>Full solution</summary> See Chapter 19/Part D. Expected: one effect. Common wrong turn: check-then-act race.
</details>

### Exercise 5 — Failure injection (40 min)
**Problem:** Kill a service and prove graceful degradation and recovery. Acceptance: a written incident note.
<details><summary>Hint 1</summary> Timeouts and breaker on the caller.</details>
<details><summary>Hint 2</summary> Retry after restart.</details>
<details><summary>Full solution</summary> Stop the payments service; observe timeout + fallback; restart; confirm recovery. Expected: bounded impact and recovery. Common wrong turn: unbounded retries amplifying load.
</details>

## Active recall

1. What problem do microservices actually solve?
2. What forces justify splitting?
3. Why split by capability, not layer?
4. What is a contract?
5. Why version events?
6. What does a gateway do?
7. What is a circuit breaker?
8. What is a bulkhead?
9. Why one database per service?
10. How is consistency achieved?
11. What is a distributed monolith?
12. What is a saga?
13. How do you trace across services?
14. What tests are specific to microservices?
15. When should you stay a monolith?
16. What is the biggest operational cost?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Service boundary | Capability a service owns |
| 2 | Contract | Agreed message shape |
| 3 | Gateway | Edge router with auth and limits |
| 4 | Service discovery | How services find each other |
| 5 | Circuit breaker | Stop calling a failing dependency |
| 6 | Bulkhead | Isolate resources |
| 7 | Data ownership | One writer per database |
| 8 | Saga | Workflow with compensation |
| 9 | Distributed monolith | Deployed separately, coupled |
| 10 | Strangler extraction | Move a capability out gradually |
| 11 | Contract test | Pins cross-service shape |
| 12 | Trace propagation | Carry trace id across hops |
| 13 | Idempotent consumer | Dedupe by event id |
| 14 | Outbox | Reliable event publish |
| 15 | Retry with jitter | Avoid synchronized retries |
| 16 | Timeout | Bound waiting |
| 17 | Graceful degradation | Reduced function, not failure |
| 18 | Capability vs layer | Split by what, not by how |
| 19 | Independent deploy | The core benefit |
| 20 | Stay monolith | Default unless a force exists |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Write the seam decision. |
| 3 | Add a contract test. |
| 7 | Add gateway tracing. |
| 14 | Prove consumer idempotency. |
| 30 | Run a failure injection. |
| 60 | Review whether the split paid off. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [microservices.io](https://microservices.io/patterns/) | Pattern catalog | Medium |
| [Martin Fowler — Microservices](https://martinfowler.com/articles/microservices.html) | Trade-offs | Medium |
| [Google SRE Book](https://sre.google/sre-book/table-of-contents/) | Operations | Medium |

## Quick reference

| Need | Pattern |
|---|---|
| Split | Strangler, capability boundary |
| Communicate | Contract + version |
| Reliability | Timeout, retry, breaker, bulkhead |
| Consistency | Outbox, idempotency, saga |
| Observe | Trace propagation, RED metrics |
| Secure | mTLS, least privilege, validation |
| Default | Modular monolith |

## Next

Return to the [book index](../README.md), or continue to [LLM APIs and pgvector](llm-apis-and-pgvector.md).
