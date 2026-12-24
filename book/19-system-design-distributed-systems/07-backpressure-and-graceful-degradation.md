# 19.7 — Backpressure and Graceful Degradation

Bound queues, concurrency, and resource use; degrade deliberately under overload.

## Part G — 🟡 Backpressure and graceful degradation

### G.1 Bound everything

An **unbounded queue is a memory leak with extra steps**. When consumers fall behind, a bounded queue plus an explicit policy beats buffering until the process dies.

Policies when full:

- **Reject** new work (`429`/`503` + `Retry-After`).
- **Drop** low-priority work first (load shedding).
- **Shed** at the edge with admission control.
- **Slow** producers (backpressure), if they can wait.

### G.2 Resilience patterns

| Pattern | Purpose |
|---|---|
| **Timeout** | Bound every external call; no infinite waits |
| **Retry + backoff + jitter** | Handle transient failures without herds |
| **Circuit breaker** | Stop hammering a failing dependency |
| **Bulkhead** | Isolate pools so one tenant/endpoint cannot exhaust all |
| **Graceful degradation** | Serve reduced functionality instead of failing |
| **Idempotency** | Make retries safe |
| **Rate limiting** | Protect capacity |

### G.3 Graceful degradation examples

- Recommendations down → show popular items.
- Search down → fall back to a database query or cached results.
- Payment provider down → queue the attempt and show "pending" (never claim success).
- Cache down → go to the DB behind a circuit breaker and tighter limits.
- Replica down → fall back to the primary or trim read-heavy features.

The rule: **degrade a feature, not the whole request**, and make the degraded state visible in metrics.

### G.4 Checkpoint

- [ ] Every queue is bounded with a defined full-behaviour.
- [ ] External calls have timeouts and safe retries.
- [ ] A circuit breaker and bulkhead protect critical paths.
- [ ] Degradation is deliberate and observable.

---
