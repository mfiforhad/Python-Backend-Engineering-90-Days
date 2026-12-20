# 19.10 — System Design Case Studies

Apply the framework to URL shorteners, feeds, chat, checkout, and distributed order processing.

## Part J — 🟡 Case studies

### J.1 URL shortener

**Requirements**: create short links, redirect, per-link analytics; read-heavy; low latency.

**API**

```text
POST /api/v1/links     {long_url, expires_at?} → {code, short_url}
GET  /{code}            → 301/302 redirect
GET  /api/v1/links/{code}/stats
```

**Data model**

```sql
CREATE TABLE links (
    code TEXT PRIMARY KEY,
    long_url TEXT NOT NULL,
    owner_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ
);
CREATE INDEX links_owner_idx ON links (owner_id);
```

**Key decisions**

- **Code generation**: base62 of a sequence (short, ordered, guessable) or random with collision check (harder to enumerate). Prefer random for privacy.
- **Reads dominate** → cache `code → long_url` in Redis; a CDN can cache redirects briefly.
- **Analytics are async**: emit a click event to a queue; do not `UPDATE click_count` on every redirect (write hot spot). Aggregate in a worker/warehouse.
- **Expiry**: check `expires_at` and set cache TTL accordingly.
- **Abuse**: rate-limit creation, block malicious domains.

**Bottleneck**: hot redirects and analytics writes. **Trade-off**: eventual analytics vs synchronous accuracy.

### J.2 News feed

**Requirements**: follow users, publish posts, read a timeline; uneven follower counts.

| Approach | How | Trade-off |
|---|---|---|
| **Fan-out on write** | Push post IDs into followers' feeds at publish | Fast reads; expensive writes for celebrities |
| **Fan-out on read** | Merge followees' posts at read time | Cheap writes; slower reads |
| **Hybrid** | Push for normal users, pull for celebrities | More complexity, best balance |

**Storage**: timeline cache in Redis (sorted sets), posts in PostgreSQL, media in object storage + CDN.

**Pagination**: cursor by `(created_at, post_id)`; never deep `OFFSET` (Chapter 07).

**Bottleneck**: celebrity publish (hot fan-out). **Trade-off**: read latency vs write amplification.

### J.3 Chat

**Requirements**: real-time messages, presence, history, multi-device; ordering per conversation.

**Design** (built in Chapter 10a):

- WebSockets for real-time; Redis Pub/Sub (or Streams) for cross-instance fan-out.
- Messages persisted in PostgreSQL with a monotonic `seq` per room for ordering and replay.
- Presence in Redis with TTL heartbeats.
- Offline delivery via history + sync on reconnect; idempotent client message IDs for retries.

**Bottleneck**: large rooms (fan-out) and hot conversations. **Trade-off**: Pub/Sub is best-effort; durable history is the source of truth.

### J.4 E-commerce checkout

**Requirements**: cart, pricing, inventory, payment, idempotency; money correctness.

**Critical path**

1. Validate cart and prices (snapshotted at add time, Chapter 03).
2. Reserve inventory atomically; prevent overselling.
3. Create the order in a transaction.
4. Charge payment with an idempotency key.
5. Confirm the order and publish `OrderPlaced` via the outbox.
6. Release the reservation on failure.

**Hard parts**

- **Double charge** → idempotency keys plus a unique constraint.
- **Overselling** → atomic decrement with a `CHECK`, or a reservation row with an exclusion constraint.
- **Partial failure** → saga with refund/release compensations.
- **Duplicate webhooks** → dedupe by provider event ID.

**Bottleneck**: inventory contention on hot SKUs. **Trade-off**: strong inventory consistency vs purchase latency.

### J.5 Distributed order processing (Project P5)

**Services** (P5: a modular monolith plus **two** extracted services, not six): Orders, Payments, Inventory, Notifications, Shipping. Start as modules; extract two behind contracts.

**Flow**: create pending order → charge (idempotent) → reserve stock → confirm + `OrderConfirmed` → notify. On failure, compensate.

**Patterns**: outbox for reliable events, saga for compensation, idempotent consumers, DLQ for poison messages, and correlation IDs across services (Chapter 14).

**Bottleneck**: cross-service latency and partial failure. **Trade-off**: independent deploys vs distributed complexity.

### J.6 Checkpoint

- [ ] For each case study you can state the bottleneck and the trade-off.
- [ ] You can choose fan-out for a feed and defend it.
- [ ] You can design checkout idempotency and compensation.
- [ ] You can scope P5 to a monolith plus two services.

---
