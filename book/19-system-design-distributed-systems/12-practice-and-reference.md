# 19.12 — Practice and Reference

Consolidate system-design methods, failure analysis, exercises, recall, flashcards, and resources.

## When to use / when not to

**Add a cache when:**
- reads repeat and tolerate a bounded staleness;
- the database is the measured bottleneck, not a query shape.

**Add a queue when:**
- work can be asynchronous and decoupled;
- you need retries, buffering, and backpressure.

**Choose fan-out on write when:**
- reads must be fast and follower counts are moderate.

**Choose fan-out on read when:**
- writes are frequent or follower counts are extreme (celebrities).

**Use a saga when:**
- a business operation spans services and needs compensation.

**Keep a modular monolith when:**
- one team owns the system and no scaling/ownership trigger exists.

**Do not:**
- shard before exhausting indexes, pooling, caching, replicas, and partitioning;
- put an unbounded queue in front of a slow consumer;
- claim exactly-once delivery across a network;
- use the cache as the source of truth for money or inventory;
- pick a building block before estimating;
- design internals before requirements;
- split into services because a diagram looks impressive.

## Production considerations

- **Estimate, then measure.** Numbers choose the architecture; dashboards confirm it.
- **Bound every queue and external call.** Timeouts, retries with jitter, circuit breakers, bulkheads.
- **Make retries safe** with idempotency keys and dedupe.
- **Track SLOs** (Chapter 14) and alert on burn rate, not raw errors.
- **Capacity-plan** from Little's law and measured per-instance throughput (Chapter 15).
- **Design the degraded mode** and test it; failure is normal.
- **Write the design doc** so decisions survive the meeting.
- **Keep a scaling ladder** and a written trigger for the next step (Chapter 16).
- **Correlation IDs everywhere** so a request is traceable across services (Chapter 14).

## Security notes

- **Rate limiting is a security control** as well as a capacity control: brute-force, scraping, and abuse all show up as traffic.
- **Idempotency keys must be scoped to the caller** so one tenant cannot replay or guess another's key.
- **Sagas handle money**: every compensation is an auditable transaction, never a silent `DELETE`.
- **Caches can leak cross-tenant data** if keys are not tenant-scoped; include the tenant in the key and verify authorization before returning cached data.
- **CDN and edge caching** can serve private data if `Cache-Control`/`Vary` are wrong; default to private for authenticated responses.
- **Service-to-service calls** need authentication and authorization, not just network trust (zero trust).
- **Design docs contain sensitive architecture**: avoid credentials, internal hostnames, and customer data.
- **Backpressure can be weaponized** by an attacker; combine limits with per-tenant quotas and anomaly detection.

## Common errors and fixes

### 1. "It scales" with no number attached

**Symptom:** a design claims scalability but no estimate backs it.

**Cause:** components were chosen before requirements and math.

**Fix:** estimate RPS/storage/bandwidth first, then choose the simplest design that meets them; state the bottleneck and the next step.

### 2. The cache makes money values wrong

**Symptom:** users see an old balance or stale stock.

**Cause:** critical data cached with a TTL and treated as truth.

**Fix:** do not cache money/inventory as truth; read the primary or use a version check; cache only data whose staleness budget is acceptable.

### 3. A cache stampede melts the database

**Symptom:** a popular key expires and the DB load spikes.

**Cause:** many requests rebuild the same value simultaneously.

**Fix:** request coalescing or a short lock, jittered TTLs, stale-while-revalidate, and pre-warming.

### 4. Duplicate charges after a retry

**Symptom:** a customer is charged twice for one order.

**Cause:** the payment call was retried without an idempotency key.

**Fix:** an idempotency key per attempt with a unique constraint; forward the provider's own idempotency key; dedupe webhooks by event ID.

### 5. The queue grows without bound

**Symptom:** memory climbs; latency explodes; the process is OOM-killed.

**Cause:** an unbounded queue in front of a slower consumer.

**Fix:** bound the queue, reject or shed when full, add backpressure, and scale consumers; alert on depth.

### 6. A saga never finishes

**Symptom:** orders stuck in `pending` forever.

**Cause:** a step fails without a compensation path or a terminal state.

**Fix:** compensate completed steps, add timeouts and a "needs attention" state, and make consumers idempotent so retries converge.

### 7. Split-brain after a failover

**Symptom:** two writers accept data and diverge.

**Cause:** promotion without fencing (Chapter 16).

**Fix:** consensus leadership and fencing; idempotent operations so retries after a false failover are safe.

### 8. Cross-region calls blow the latency budget

**Symptom:** p95 far above the target after adding a region.

**Cause:** synchronous cross-continent calls per request.

**Fix:** keep the hot path local, replicate read data, make cross-region work async, or relax consistency for that feature; check PACELC.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — Capacity estimate (time-box: 30 minutes)

For 2M DAU with 15 requests/day, a 5× peak, and an 80:20 read:write ratio, compute average and peak RPS, peak reads/writes, and one-year storage for 10 KB per write row with 3 replicas.

<details><summary>Hint 1 — direction</summary>
`avg RPS = DAU × requests/day / 86,400`; peak = avg × 5. Split by read:write ratio. Storage = writes/s × seconds/year × bytes × replicas.
</details>

<details><summary>Hint 2 — specific approach</summary>
Compute writes per second at peak, multiply by 31,536,000 seconds/year, multiply by bytes and replicas. Sanity-check the magnitude.
</details>

<details><summary>Full solution</summary>

```text
avg RPS = 2,000,000 × 15 / 86,400 ≈ 347 RPS
peak RPS ≈ 1,736 RPS
peak writes = 1,736 × 0.2 ≈ 347/s
peak reads  = 1,736 × 0.8 ≈ 1,389/s
storage/year = 347 × 31,536,000 × 10,000 × 3 ≈ 3.28 × 10^14 bytes ≈ 328 TB (≈ 0.33 PB, upper bound)
```

**Expected output:** the printed numbers and a note that the storage figure is an upper bound (real rows are smaller and writes may not persist at peak). **Runs pure Python.**

**Common wrong turns:** forgetting the peak factor, mixing daily and per-second units, and omitting replicas from storage.
</details>

### Exercise 2 — Design a distributed rate limiter (time-box: 50 minutes)

Design a limiter for 10K RPS across 20 instances, keyed by tenant and endpoint, returning `429` with `Retry-After`. Choose an algorithm and explain atomicity and failure behaviour.

<details><summary>Hint 1 — direction</summary>
Use Redis + Lua for atomic token-bucket or sliding-window-counter updates. Decide fail-open vs fail-closed per endpoint.
</details>

<details><summary>Hint 2 — specific approach</summary>
Key = `rl:{tenant}:{endpoint}:{window}`. Lua reads tokens, refills by elapsed time, decrements if available, sets TTL. Return `Retry-After` from the deficit/refill rate.
</details>

<details><summary>Full solution</summary>

```text
Algorithm: token bucket (bursts allowed) or sliding-window counter (smoother).
Store: Redis, one hash key per tenant+endpoint; Lua for atomic check-and-decrement.
Per-instance: 10K/20 = 500 RPS share, but the limiter is global so it does not matter which instance serves.
Failure: fail-open for read endpoints (risk overload), fail-closed for writes/payments (risk denial) — document.
Response: 429 + Retry-After + RFC 9457 problem detail.
```

**Expected output:** a key scheme, an algorithm, an atomic update, a failure policy, and a response contract. **Design-level; the Lua from Chapter 10 can back it.**

**Common wrong turns:** per-instance counters (limit × instances), non-atomic read-modify-write, and one dimension only.
</details>

### Exercise 3 — News feed fan-out (time-box: 45 minutes)

A user follows 5,000 people, including 50 celebrities with millions of followers. Choose fan-out on write, read, or hybrid, and justify it with read/write cost.

<details><summary>Hint 1 — direction</summary>
Pure write fan-out is expensive for celebrities; pure read fan-out is slow for heavy followers. Hybrid pushes normal users and pulls celebrities at read.
</details>

<details><summary>Hint 2 — specific approach</summary>
Push posts from normal users into follower timelines; for celebrities, store posts once and merge at read time. Cursor-paginate the merge.
</details>

<details><summary>Full solution</summary>

```text
Hybrid:
- Write: normal user post → push IDs to follower timelines (bounded cost).
- Write: celebrity post → store once; do not fan out to millions.
- Read: merge precomputed timeline with recent celebrity posts, ordered by (created_at, post_id).
- Pagination: cursor, not OFFSET.
Trade-off: read does a small merge; write cost stays bounded.
```

**Expected output:** a written decision with the cost of each option and a cursor-pagination plan. **Design-level.**

**Common wrong turns:** fan-out on write for everyone (celebrity write storm), and deep `OFFSET` pagination.
</details>

### Exercise 4 — Checkout saga and idempotency (time-box: 60 minutes)

Design checkout across Orders and Payments: reserve inventory, charge, confirm. Define the state machine, idempotency, and compensations for each failure point.

<details><summary>Hint 1 — direction</summary>
Local transactions per step; idempotency key on the charge; compensations: release stock, refund payment. Add a "needs attention" state.
</details>

<details><summary>Hint 2 — specific approach</summary>
States: pending → reserved → paid → confirmed, or → released/refunded. Dedupe provider webhooks by event ID. Outbox the `OrderConfirmed` event.
</details>

<details><summary>Full solution</summary>

```text
1. Create order(pending) + idempotency key (unique constraint).
2. Reserve stock (atomic) → reserved; failure → cancel.
3. Charge with provider idempotency key → paid; failure → release stock, cancel.
4. Confirm order + write OrderPlaced to outbox (same transaction).
5. Webhook duplicate → dedupe by provider event ID; replay is safe.
Compensations: release stock, refund payment (new auditable entry), mark needs_attention on unknowns.
```

**Expected output:** an explicit state machine, idempotency on every side effect, and a compensation per failure point. **Design-level; idempotency SQL from Part I.3 runs on PostgreSQL.**

**Common wrong turns:** charging before reserving (oversell), no idempotency key, and treating a refund as a delete.
</details>

### Exercise 5 — Backpressure and graceful degradation (time-box: 40 minutes)

Your search service is overloaded and the recommendation service is down. Define bounded behavior for each and what the API returns for a product page.

<details><summary>Hint 1 — direction</summary>
Search: rate-limit and fall back to a database query or cached results. Recommendations: serve popular items. Never fail the whole page for one missing widget.
</details>

<details><summary>Hint 2 — specific approach</summary>
Bound the search queue, shed low-priority queries, and add a circuit breaker. Degrade recommendations to a static/popular list and mark the degraded state in metrics.
</details>

<details><summary>Full solution</summary>

```text
Search:
- Bounded queue; overflow → 429/503 with Retry-After or shed low priority.
- Circuit breaker; fallback to DB LIKE/trigram or cached results.
Recommendations:
- Circuit open; serve popular items from cache.
Product page:
- Always return product + availability; recommendations section degrades.
- Emit a metric/flag for the degraded section; alert on it.
```

**Expected output:** a bounded, observable degraded mode for each dependency and a page that still serves core data. **Design-level.**

**Common wrong turns:** unbounded retries, failing the whole page because one widget is down, and degrading silently with no metric.
</details>

### Exercise 6 — CAP/PACELC for a feature (time-box: 35 minutes)

For your feed and for your checkout confirmation, choose a consistency stance during a partition and when there is no partition (PACELC). Justify each.

<details><summary>Hint 1 — direction</summary>
Feed: AP + latency-favoring (EL). Checkout confirmation: CP/strong + consistency-favoring (EC) for the money/order state.
</details>

<details><summary>Hint 2 — specific approach</summary>
State the user-visible consequence of each choice and the mechanism (primary read, version check, lag bound, conflict reconciliation).
</details>

<details><summary>Full solution</summary>

```text
Feed:
- During partition: AP — serve a slightly stale feed.
- Else: favour latency (EL) — read replicas, bound lag, eventual reconciliation.
Checkout confirmation:
- During partition: CP — refuse to confirm rather than risk a double/invalid charge.
- Else: favour consistency (EC) — read the primary, version-check; accept extra latency.
```

**Expected output:** a per-feature choice with the consequence and mechanism. **Design-level.**

**Common wrong turns:** applying one stance to the whole system, and claiming "CA" as if partitions never happen.
</details>

### Exercise 7 — Write a full design doc (time-box: 90 minutes)

Pick one case study and write a complete design doc using the template in Part K.1, including estimates, failures, observability, and trade-offs. Present it in ten minutes.

<details><summary>Hint 1 — direction</summary>
Follow the template section by section. Recompute the estimates so a reviewer can check them. Name the bottleneck and what you gave up.
</details>

<details><summary>Hint 2 — specific approach</summary>
Keep deep dives to the two hardest parts. Add a failure-mode table and an observability section with metrics, SLOs, and alerts.
</details>

<details><summary>Full solution</summary>
A complete doc contains requirements (with out-of-scope), estimates (inputs + method), API, data model, high-level diagram, two deep dives, bottlenecks/trade-offs, failure modes with mitigations, observability, rollout/rollback, and open questions. Present in ten minutes following K.3.

**Expected output:** a reviewable document and a ten-minute presentation. **Runs as a document; no infrastructure needed.**

**Common wrong turns:** skipping estimates, hiding trade-offs, and omitting failure modes and monitoring.
</details>

## Active recall

Answer before opening the details.

**Basic (1–5)**

<details><summary>1. What are the seven design steps in order?</summary>
Requirements, estimates, API, data model, high-level design, deep dives, bottlenecks and trade-offs.
</details>

<details><summary>2. How do you estimate peak RPS from DAU?</summary>
`avg = DAU × requests/day / 86,400`; peak = avg × a peak factor (often 3–5×). Split by read:write ratio.
</details>

<details><summary>3. What does Little's law relate?</summary>
Concurrency `L = throughput λ × latency W`; it sizes the in-flight requests a system must sustain.
</details>

<details><summary>4. What is a CDN for?</summary>
Caching content close to users to cut latency and origin load; good for static and cacheable dynamic responses.
</details>

<details><summary>5. What is the difference between L4 and L7 load balancing?</summary>
L4 balances TCP/UDP without HTTP awareness (fast). L7 understands HTTP and can route by path/header and terminate TLS.
</details>

**Conceptual (6–10)**

<details><summary>6. What are the four cache hazards?</summary>
Stampede (many rebuilds at once), penetration (absent keys hit the DB), avalanche (many keys expire together), and hot keys (one key saturates a node).
</details>

<details><summary>7. Why must a distributed rate limiter be global?</summary>
Per-instance counters multiply the effective limit by the number of instances. A shared atomic counter enforces the intended global limit.
</details>

<details><summary>8. What does CAP actually say?</summary>
During a network partition, a system must choose consistency (reject stale reads) or availability (serve possibly stale). It is not a general "pick two." PACELC adds the latency/consistency choice when there is no partition.
</details>

<details><summary>9. Why is "exactly-once delivery" a myth, and what do you build instead?</summary>
Networks can drop or duplicate acknowledgements. Build at-least-once delivery with idempotent effects to get effectively-once outcomes.
</details>

<details><summary>10. What makes a saga safe?</summary>
Local transactions per step, compensating actions for completed steps, idempotency keys, idempotent consumers, timeouts, and a visible state machine with a terminal/attention state.
</details>

**Coding (11–13)**

<details><summary>11. How do you prevent a double charge?</summary>
An idempotency key per attempt with a unique constraint, plus the provider's idempotency key, and webhook dedupe by event ID.
</details>

<details><summary>12. How do you stop a cache stampede?</summary>
Request coalescing or a short lock so one request rebuilds, jittered TTLs, stale-while-revalidate, and pre-warming hot keys.
</details>

<details><summary>13. How do you bound a queue?</summary>
Set a maximum depth and a policy when full: reject (`429`/`503` + `Retry-After`), drop low-priority work, or apply backpressure; alert on depth.
</details>

**Real-world scenario (14–15)**

<details><summary>14. Read traffic dominates and p95 is too high. What do you try first?</summary>
Confirm it is reads and a staleness budget is acceptable: add a cache for hot reads and/or a read replica with read-your-writes for the follow-up read. Only then consider CQRS or sharding (Chapter 16).
</details>

<details><summary>15. The payment provider is down during checkout. What should users see?</summary>
Never claim success. Reserve/hold with a pending state, queue the attempt, show "pending" with clear messaging, and retry idempotently. Degrade that step, not the whole storefront.
</details>

**Explain it to a child (16)**

<details><summary>16. Explain system design <span aria-hidden="true">🧸</span></summary>
System design is planning a treehouse for the whole neighborhood before hammering the first nail. You ask how many kids will use it, what they will do, how strong the branches must be, and what happens if one rope breaks. You cannot make it the biggest, the cheapest, and the safest all at once, so you choose what matters and write down why.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Estimate RPS and storage for a product you use; name the bottleneck. |
| **Day 3** | Design the URL shortener API, model, and cache from memory. |
| **Day 7** | Explain cache hazards and rate limiting to a colleague. |
| **Day 14** | Write the checkout saga state machine and compensations. |
| **Day 30** | Write a full design doc and present it in ten minutes. |
| **Day 60** | Revisit CAP/PACELC and apply a per-feature consistency choice to your project. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 19-001 | Functional requirement | What the system must do |
| 19-002 | Non-functional requirement | Quality attributes: latency, availability, consistency |
| 19-003 | Back-of-the-envelope estimate | Rough capacity math to rule out designs |
| 19-004 | Little's law | Concurrency = throughput × latency |
| 19-005 | p95/p99 latency | Latency at the 95th/99th percentile |
| 19-006 | CDN | Edge cache close to users |
| 19-007 | L4 vs L7 balancing | TCP-level vs HTTP-aware balancing |
| 19-008 | API gateway | Edge auth, routing, quotas, observability |
| 19-009 | Cache-aside | App loads on miss, then caches |
| 19-010 | Cache stampede | Many requests rebuild a hot key at once |
| 19-011 | Cache penetration | Absent-key requests bypass the cache |
| 19-012 | Cache avalanche | Many keys expire together |
| 19-013 | Consistent hashing | Minimal key movement when nodes change |
| 19-014 | Token bucket | Refill tokens over time; allows bursts |
| 19-015 | Backpressure | Slow producers when consumers saturate |
| 19-016 | Graceful degradation | Serve reduced functionality instead of failing |
| 19-017 | CAP theorem | Under partition, choose consistency or availability |
| 19-018 | PACELC | Else (no partition), choose latency or consistency |
| 19-019 | Saga | Distributed workflow with compensating actions |
| 19-020 | Idempotency key | Makes retries safe and dedupes effects |

Deck export: [`book/revision/19-system-design-distributed-systems.tsv`](../revision/19-system-design-distributed-systems.tsv).

## Quick reference

### The seven steps

| Step | Output |
|---|---|
| 1 Requirements | functional, non-functional, out of scope |
| 2 Estimates | RPS, storage, bandwidth, latency budget |
| 3 API | endpoints, shapes, pagination, errors, idempotency |
| 4 Data model | entities, access patterns, indexes, retention, consistency |
| 5 High-level design | diagram from clients to stores |
| 6 Deep dives | the 1–2 hardest parts |
| 7 Trade-offs | bottleneck, sacrifices, monitoring |

### Estimation formulas

```text
avg RPS   = DAU × requests/day ÷ 86,400
peak RPS  = avg RPS × peak factor
storage   = rows × bytes/row × replicas × retention
concurrency = throughput × latency        (Little's law)
```

### Consistency choices

| Feature | Partition | No partition |
|---|---|---|
| Feed / presence | AP (serve stale) | Latency (EL) |
| Checkout / money | CP (refuse) | Consistency (EC), primary read |

### Reliability checklist

- [ ] Every queue is bounded with a full-behaviour.
- [ ] Every external call has a timeout.
- [ ] Retries use backoff + jitter and are idempotent.
- [ ] Circuit breakers protect failing dependencies.
- [ ] Bulkheads isolate resource pools.
- [ ] Degraded modes are deliberate and observable.
- [ ] Sagas have compensations and a terminal/attention state.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [System Design Primer](https://github.com/donnemartin/system-design-primer) | Design fundamentals | The canonical free reference | 🟢 |
| [System Design 101](https://github.com/ByteByteGoHq/system-design-101) | Visual explanations | Quick mental models | 🟢 |
| [karanpratapsingh — System Design](https://github.com/karanpratapsingh/system-design) | Full course | Structured practice | 🟡 |
| [Martin Fowler — Patterns of Distributed Systems](https://martinfowler.com/articles/patterns-of-distributed-systems/) | Distributed patterns | Deep patterns | 🟡 |
| [Google SRE Book](https://sre.google/sre-book/table-of-contents/) | Reliability engineering | SLOs and failure | 🟡 |
| [AWS Architecture Center](https://aws.amazon.com/architecture/) | Reference architectures | Concrete cloud designs | 🟡 |
| [Azure Architecture Center](https://learn.microsoft.com/en-us/azure/architecture/) | Patterns and guidance | Pattern catalogue | 🟡 |
| [microservices.io — Sagas](https://microservices.io/patterns/data/saga.html) | Saga pattern | Compensation design | 🟡 |
| [Stripe — Idempotent requests](https://docs.stripe.com/api/idempotent_requests) | Idempotency keys | Payments correctness | 🟡 |
| [Redis — Client-side caching](https://redis.io/docs/latest/develop/clients/client-side-caching/) | Cache patterns | Invalidation | 🟡 |
| [Cloudflare — What is a CDN](https://www.cloudflare.com/learning/cdn/what-is-a-cdn/) | CDN basics | Edge caching | 🟢 |
| [NGINX — Load balancing](https://docs.nginx.com/nginx/admin-guide/load-balancer/http-load-balancer/) | Balancing algorithms | Choose and configure | 🟢 |
| [Martin Kleppmann — Designing Data-Intensive Applications](https://dataintensive.net/) | Distributed data | The deep reference | 🟡 |
| [Google — CAP twelve years later](https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/) | CAP nuance | Avoid oversimplification | 🟡 |
| [AWS — Backpressure](https://aws.amazon.com/builders-library/backpressure/) | Backpressure | Building reliable systems | 🟡 |
| [AWS — Timeouts, retries, backoff](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) | Retry safety | Avoid retry storms | 🟡 |
| [Netflix — Chaos engineering](https://netflixtechblog.com/tagged/chaos-engineering) | Failure injection | Practice degradation | 🟡 |
| [The Architecture of Open Source Applications](https://aosabook.org/en/) | Real designs | Learn from real systems | 🟡 |
| [ByteByteGo — System design](https://bytebytego.com/) | Interview practice | Structured drills | 🟢 |
| [High Scalability](https://highscalability.com/) | Real-world architectures | Case studies | 🟡 |

## Next

Chapter 20 turns these skills into **capstone projects**: P4 (a scalable multi-tenant SaaS backend) and P5 (the distributed order-processing capstone as a modular monolith plus two extracted services), with the full acceptance criteria, milestones, and evaluation rubric. You have learned the pieces; the capstone is where you assemble, defend, and ship them.
