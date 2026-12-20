# 19 — System Design & Distributed Systems

> **You are here:** Stage 5 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → [13 Deployment & DevOps](13-deployment-devops/README.md) → [14 Observability](14-observability/README.md) → [15 Performance & Load Testing](15-performance-load-testing.md) → [16 Database Scaling & HA](16-database-scaling-ha.md) → [17 Disaster Recovery](17-disaster-recovery.md) → [18 Advanced Architecture](18-advanced-architecture.md) → **19 System Design & Distributed Systems** → 20 Capstone Projects
>
> **Roadmap reference:** [Part 19 — System Design and Distributed Systems](../archive/Python-Backend-Engineering-90-Days.md#part-19-system-design-and-distributed-systems)
>
> **Tier:** 🟡 Professional · **Time:** 14–18 hours · **Prerequisite chapters:** `10`, `10a`, `11`, `13`, `14`, `15`, `16`, `17`, `18`

## What you will build

You can now build a correct, tested, observable, recoverable, single-service backend. This chapter is about reasoning across **many components and failure modes** before you write code: sizing a system, choosing building blocks, and explaining trade-offs clearly.

You will practice the same seven steps professionals use in a design review or interview:

1. **Clarify requirements** — functional and non-functional, and what is out of scope.
2. **Estimate** — DAU, RPS, storage, bandwidth, and the latency you are allowed.
3. **Design the API** — the contract before the internals.
4. **Model the data** — entities, access patterns, indexes, retention.
5. **Sketch the high-level design** — clients, edge, services, data stores.
6. **Deep-dive the hard parts** — hot keys, fan-out, consistency, payments.
7. **State bottlenecks and trade-offs** — what breaks first and what you gave up.

You will apply it to five case studies and produce a **design document** with explicit trade-offs, failure modes, and monitoring.

```text
design/
├── url-shortener.md            # NEW: capacity estimate + cache + analytics
├── news-feed.md                # NEW: fan-out on write vs read
├── chat.md                     # NEW: WebSocket + Redis fan-out + ordering
├── checkout.md                 # NEW: idempotency + inventory + saga
├── order-processing.md         # NEW: P5, modular monolith + two services
└── templates/
    └── design-doc.md           # NEW: the reusable template
```

By the end you will:

- Turn a vague prompt into clear requirements and explicit scope.
- Estimate RPS, storage, and bandwidth to rule out impossible designs.
- Choose load balancers, caches, queues, and stores for a stated reason.
- Reason about hot keys, cache stampedes, penetration, and backpressure.
- Explain CAP, PACELC, and consistency models without hand-waving.
- Design a saga with compensation and idempotent consumers.
- Write a design document a reviewer can critique.
- Present a design in ten minutes and defend its trade-offs.

## Why it matters

Designing a system is planning a treehouse for the whole neighborhood **before** hammering the first nail.

- **Requirements** tell you how many kids will use it and what they will do.
- **Estimation** sizes the branches and the rope: how many at once, how heavy, how long.
- **The high-level design** is the layout: platforms, ladders, exits.
- **The deep dive** is the load-bearing knot everyone worries about.
- **Bottlenecks** are the single ladder everyone queues at.
- **Trade-offs** are cost vs capacity vs resilience — you cannot maximize all three.

There is no perfect design. There is a design whose costs you accepted on purpose. The engineer who says "I chose eventual consistency here because a 2-second lag is acceptable for this feed, and I added a version check for the one screen that needs freshness" is far more valuable than one who says "it scales."

This chapter also matters for your career. System-design interviews reward exactly this structured reasoning. So does a production review where someone asks, "What happens when Redis dies?" If you can walk the seven steps and name the trade-offs, you can answer both.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Functional requirement** | What the system must do | create a short link |
| **Non-functional requirement** | Quality attributes | p95 < 100 ms, 99.9% |
| **Back-of-the-envelope** | Rough capacity estimate | ~600 peak RPS |
| **DAU / MAU** | Daily/monthly active users | 1M DAU |
| **RPS / QPS** | Requests/queries per second | 1,000 RPS |
| **Read/write ratio** | How many reads per write | 100:1 |
| **Bandwidth** | Bytes transferred per second | 50 MB/s |
| **Percentile (p95/p99)** | Latency at the 95th/99th percentile | p99 = 300 ms |
| **Little's law** | Concurrency = throughput × latency | `L = λW` |
| **CDN** | Edge cache near users | Cloudflare |
| **Load balancer** | Distributes traffic | Nginx, ALB |
| **L4 vs L7** | TCP vs HTTP-aware balancing | TLS termination |
| **API gateway** | Edge auth, routing, quotas | Kong |
| **Service discovery** | Finding service instances | DNS, Consul |
| **Cache-aside** | App loads on miss, then caches | Redis |
| **Read-through / write-through** | Cache mediates reads/writes | write-through |
| **Write-behind** | Async flush to the store | batched writes |
| **Hot key** | One key gets disproportionate traffic | celebrity post |
| **Cache stampede** | Many misses rebuild the same value | thundering herd |
| **Cache penetration** | Requests for nonexistent keys bypass cache | negative caching |
| **Bloom filter** | Probabilistic "definitely absent" | penetration defense |
| **Cache avalanche** | Many keys expire at once | jittered TTLs |
| **Consistent hashing** | Minimal key movement when nodes change | cache/shard ring |
| **Rate limiting** | Bound requests per dimension | 429 + `Retry-After` |
| **Token bucket** | Refill tokens over time; allow bursts | API quotas |
| **Leaky bucket** | Constant drain; smooth traffic | shaping |
| **Fixed/sliding window** | Count per window | simple quotas |
| **Backpressure** | Slow producers when consumers saturate | bounded queue |
| **Load shedding** | Drop low-priority work first | overload mode |
| **Graceful degradation** | Serve reduced functionality | cached results |
| **Circuit breaker** | Stop calling a failing dependency | payment gateway |
| **Bulkhead** | Isolate resource pools | per-tenant pools |
| **CAP** | Under partition, choose C or A | banking vs feed |
| **PACELC** | Else (no partition), choose latency or consistency | cross-region |
| **ACID** | Strong transactional guarantees | ledger |
| **BASE** | Basically available, soft state, eventual | feed |
| **Strong consistency** | Reads see the latest write | primary read |
| **Read-your-writes** | You see your own write | sticky session |
| **Monotonic reads** | Never go backward in time | per-user replica |
| **Eventual consistency** | Replicas converge | lag window |
| **Idempotency key** | Makes retries safe | payment request |
| **Saga** | Distributed workflow with compensation | order → pay → stock |
| **Compensating action** | Undo a completed step | refund, release |
| **Outbox** | Reliable events written with the transaction | Chapter 10 |
| **DLQ** | Dead-letter queue for poison messages | Chapter 10 |
| **Fan-out on write/read** | Push to followers vs merge at read | news feed |
| **Shard key** | Column that picks a shard | `tenant_id` |
| **Distributed transaction** | Atomic commit across services | 2PC, saga |
| **Design doc** | Written design with trade-offs | review artifact |

## Before you start

This chapter is mostly reasoning and documents, so almost everything is runnable on any machine. Use the `task-api` and e-commerce context from earlier chapters as the subject of your design docs.

Environment during authoring: Windows, Python 3.13.7. The **estimation arithmetic** was run as a pure-Python probe and recorded in `PROGRESS.md`. Live multi-service or multi-region exercises are **NOT YET RUN** (no cluster/cloud).

```bash
# RUN IN: Any shell
python --version
```

Keep a scratch file for calculations:

```python
# FILE: design/estimate.py (scratch)
DAU = 1_000_000
REQUESTS_PER_USER_PER_DAY = 10
SECONDS_PER_DAY = 86_400
PEAK_FACTOR = 5

avg_rps = DAU * REQUESTS_PER_USER_PER_DAY / SECONDS_PER_DAY
peak_rps = avg_rps * PEAK_FACTOR
print(f"avg RPS={avg_rps:.0f} peak RPS={peak_rps:.0f}")
```

> **NOT YET RUN** for anything that needs a real cluster, CDN, message broker, or multiple regions. Mark those steps in your design doc as planned and untested.

---

## Part A — 🟡 The seven-step framework

### A.1 The order

```mermaid
flowchart LR
    R["1 Requirements"] --> E["2 Estimates"]
    E --> A["3 API"]
    A --> D["4 Data model"]
    D --> H["5 High-level design"]
    H --> X["6 Deep dives"]
    X --> B["7 Bottlenecks & trade-offs"]
```

*Caption: follow the order every time; designing internals before requirements is the most common failure.*

### A.2 Step 1 — Clarify requirements

Ask and write down:

- **Functional**: what must the system do? Who uses it? What are the core flows?
- **Non-functional**: scale, latency (p95/p99), availability, consistency, security, cost, retention.
- **Out of scope**: say it explicitly so the review does not drift.

A good clarifying question changes the design. "Is it read-heavy or write-heavy?" leads to different architectures. "Do users need to see their own writes immediately?" decides primary-vs-replica.

### A.3 Step 2 — Estimate

Rough numbers rule out impossible designs and choose between "one Postgres" and "shard." You do not need precision; you need orders of magnitude.

### A.4 Step 3 — API

Design the contract before the internals:

- Core endpoints and methods.
- Request/response shapes.
- Pagination (cursor, not deep offset).
- Error format (RFC 9457, Chapter 07).
- Idempotency for unsafe retries.

### A.5 Step 4 — Data model

- Entities and relationships.
- **Access patterns**: the queries that must be fast.
- Indexes that serve those queries.
- Retention and deletions.
- Consistency requirements per entity.

### A.6 Step 5 — High-level design

```mermaid
flowchart LR
    C["📱 Clients"] --> CDN["🌍 CDN"]
    CDN --> LB["⚖️ LB / API Gateway"]
    LB --> APP["🐍 Services"]
    APP --> CACHE[("⚡ Redis")]
    APP --> DB[("🐘 Postgres")]
    APP --> Q[("📬 Queue")]
    APP --> SEARCH[("🔎 Search")]
    APP --> OBJ[("🪣 Object storage")]
```

*Caption: draw the request path end to end; every arrow is a place latency and failure can enter.*

### A.7 Step 6 — Deep dives

Pick the one or two genuinely hard parts: hot keys, fan-out to millions, money correctness, search relevance, real-time ordering. Go deep there and stay shallow elsewhere.

### A.8 Step 7 — Bottlenecks and trade-offs

For every design, answer:

- What breaks first as load grows?
- What did you sacrifice (consistency, latency, cost, simplicity)?
- How will you know it broke (metrics, alerts)?
- What is the next scaling step and its trigger?

### A.9 Checkpoint

- [ ] You can name and order all seven steps.
- [ ] Requirements include explicit out-of-scope items.
- [ ] You estimate before choosing components.
- [ ] Every design names a bottleneck and a trade-off.

---

## Part B — 🟡 Estimation and the numbers

### B.1 Latency numbers to carry in your head

| Operation | Order of magnitude |
|---|---|
| L1 cache | ~0.5 ns |
| Main memory | ~100 ns |
| SSD random read | ~100 µs |
| Disk seek | ~10 ms |
| Same-datacenter round trip | ~0.5 ms |
| Cross-continent round trip | ~150 ms |
| Redis `GET` | ~0.1–1 ms |
| Postgres indexed read | ~1–5 ms |
| Postgres complex join | 10–500 ms |

These are **orders of magnitude**, not benchmarks. Use them to reject a design ("a cross-region call per request cannot meet a 50 ms budget") and then measure the real thing.

### B.2 Little's law

Concurrency, throughput, and latency are linked:

```text
L = λ × W
L = average number in system (concurrency)
λ = arrival rate (requests per second)
W = average time in system (seconds)
```

If 1,000 requests/s each take 0.1 s, you need about 100 in flight. That is the concurrency your pool and workers must sustain. Divide by per-instance concurrency to size the fleet.

### B.3 A worked estimate

```text
1,000,000 DAU × 10 requests/day = 10,000,000 requests/day
10,000,000 / 86,400 s ≈ 116 RPS average
Peak at 5× ≈ 580 RPS
Read:write 100:1 → ~575 reads/s, ~6 writes/s at peak
Payload 5 KB average → 580 × 5 KB ≈ 2.9 MB/s egress (before CDN)
Storage: 6 writes/s × 86,400 × 5 KB × 3 replicas × 365 days
       ≈ 6 × 86,400 × 5,000 × 3 × 365 ≈ 2.8 TB/year (at the high end;
       most systems have far fewer writes or smaller rows — always recompute)
```

The exact storage number matters less than the **method**: rows × bytes × replicas × retention. Recompute with your own inputs; the probe in `PROGRESS.md` ran this arithmetic.

### B.4 Rule out, then measure

- If peak RPS is a few hundred, one well-indexed PostgreSQL plus a cache is usually plenty.
- If write throughput is tens of thousands per second, you are in partitioning/replication territory (Chapter 16).
- If reads dominate and tolerate staleness, a replica plus cache is cheaper than sharding.

### B.5 Checkpoint

- [ ] You can estimate RPS from DAU and peak factor.
- [ ] You can size storage from rows, bytes, replicas, and retention.
- [ ] You can apply Little's law to size concurrency.
- [ ] You use numbers to reject designs, then measure.

---

## Part C — 🟡 Building blocks

### C.1 The catalog

| Block | Purpose | Examples |
|---|---|---|
| **DNS** | Resolve names, route traffic | Route 53, Cloudflare |
| **CDN** | Cache content near users | CloudFront, Cloudflare |
| **Load balancer** | Distribute traffic, health checks | Nginx, ALB, HAProxy |
| **API gateway** | Auth, routing, quotas, observability | Kong, AWS API Gateway |
| **Service discovery** | Find instances | Consul, Kubernetes DNS |
| **Cache** | Reduce latency and DB load | Redis, Memcached |
| **Queue / broker** | Async work, decoupling | RabbitMQ, Kafka, SQS |
| **Relational DB** | Transactional source of truth | PostgreSQL |
| **Search** | Full-text and facets | OpenSearch, Elasticsearch |
| **Object storage** | Files and blobs | S3, GCS |
| **Observability** | Know what is happening | Prometheus, Grafana, OTel |

### C.2 Choose the simplest that meets the requirement

- A relational database is the default source of truth. Add caches, queues, and search when a measured need appears (D6).
- PostgreSQL full-text search (Chapter 11) before Elasticsearch.
- A PostgreSQL `SKIP LOCKED` queue (Chapter 10) before Kafka.
- A modular monolith (Chapter 18) before microservices.

Every added block is a new failure mode, a new deployment, and a new thing to monitor. Justify each.

### C.3 Checkpoint

- [ ] You can map a requirement to a building block.
- [ ] You justify each block with a measured or stated need.
- [ ] You prefer the simplest tool that meets the requirement.

---

## Part D — 🟡 Load balancing and the edge

### D.1 Algorithms

| Algorithm | Best for |
|---|---|
| Round robin | Uniform requests |
| Least connections | Long-lived or variable requests |
| Least response time | Latency-sensitive |
| Consistent hashing | Cache locality, sticky sessions |
| Random | Simple and surprisingly effective |

### D.2 Layer 4 vs layer 7

- **L4** balances TCP/UDP: fast, no HTTP awareness. Good for raw throughput.
- **L7** understands HTTP: routes by path/header, terminates TLS, does sticky sessions and retries.

**Health checks are mandatory.** Remove unhealthy instances automatically. A load balancer that keeps sending traffic to a dead node turns a one-node failure into an outage.

### D.3 The edge

- **CDN** for static assets and cacheable responses; invalidate deliberately.
- **API gateway** for cross-cutting edge concerns: auth, quotas, routing, tracing.
- **DNS** for geographic routing and failover, but remember DNS caching and TTLs slow failover (Chapter 17).

### D.4 Checkpoint

- [ ] You can pick a balancing algorithm and justify it.
- [ ] You know when L4 beats L7.
- [ ] Health checks remove bad nodes automatically.
- [ ] You understand edge caching and TTLs.

---

## Part E — 🟡 Caching at scale

### E.1 Layers of cache

```mermaid
flowchart LR
    U["👤 User"] --> B["🌐 Browser cache"]
    B --> CDN["🌍 CDN"]
    CDN --> GW["🚪 Gateway"]
    GW --> APP["🐍 Service"]
    APP --> L1["🧠 In-process cache"]
    APP --> R[("⚡ Redis")]
    R --> DB[("🐘 Postgres")]
```

*Caption: closer caches are faster but smaller and more local; each layer trades freshness and scope.*

| Layer | Latency | Scope | Invalidation |
|---|---|---|---|
| Browser | ~0 ms | per user | headers/version |
| CDN | 10–50 ms | global | purge/TTL |
| In-process | ~µs | per instance | restart/TTL |
| Redis | ~1 ms | shared | delete/TTL |
| DB buffer | ~ms | per DB | automatic |

### E.2 Patterns

- **Cache-aside** (the default): read cache; on miss, load from DB and populate. Simple; correct invalidation is your job.
- **Read-through**: the cache loads on miss. Convenient; harder to control.
- **Write-through**: write to cache and store together. Consistent; slower writes.
- **Write-behind**: write cache, flush to store asynchronously. Fast; risk of loss on crash.
- **Refresh-ahead / warming**: precompute hot entries before they expire.
- **Negative caching**: cache "not found" briefly to blunt penetration.

### E.3 The four cache hazards

| Hazard | What happens | Fix |
|---|---|---|
| **Stampede / thundering herd** | A hot key expires; many requests rebuild it at once | request coalescing, locks, jittered TTL, stale-while-revalidate |
| **Penetration** | Requests for absent keys always miss and hit the DB | negative caching, Bloom filter |
| **Avalanche** | Many keys expire together | jittered TTLs, staggered warmup |
| **Hot key** | One key saturates a Redis shard/instance | local cache, key splitting, replica reads |

### E.4 Invalidation is the hard part

- **Delete on write**, not update-in-place, for cache-aside; then let the next read repopulate.
- **Version keys** (`task:{id}:v{version}`) so a stale writer cannot overwrite a newer value.
- **TTL as a backstop**: even with explicit invalidation, a TTL bounds how long drift can live.
- **Never treat the cache as the source of truth** for money, inventory, or anything an audit needs.

### E.5 Checkpoint

- [ ] You can name the cache layers and their freshness/scope trade-offs.
- [ ] You can explain stampede, penetration, avalanche, and hot keys.
- [ ] Invalidation is delete-on-write with a TTL backstop.
- [ ] The cache is never the source of truth for critical data.

---

## Part F — 🟡 Rate limiting at scale

### F.1 Algorithms

| Algorithm | Behavior | Trade-off |
|---|---|---|
| **Fixed window** | Count per fixed interval | Burst at boundaries |
| **Sliding window log** | Exact timestamps | Memory heavy |
| **Sliding window counter** | Weighted blend of windows | Good balance |
| **Token bucket** | Tokens refill over time | Allows controlled bursts |
| **Leaky bucket** | Constant drain | Smooths traffic, adds latency |

### F.2 Distributed limiting

Rate limits must be **global** across instances, so the counter lives in a shared store (Redis) and is updated atomically. Chapter 10 built fixed-window and token-bucket limiters with Lua for atomicity.

- **Key by dimension**: IP, user, API key, tenant, endpoint. One dimension alone is gameable.
- **Return `429` with `Retry-After`** and a machine-readable error (RFC 9457, Chapter 07).
- **Decide behaviour on dependency failure**: fail-open (allow, risk overload) or fail-closed (deny, risk outage) per endpoint. Document it.
- **Use the gateway/CDN** for coarse limits and the app for business limits.

```lua
-- Token bucket sketch (conceptual, atomic in Redis)
-- KEYS[1] = bucket key
-- ARGV: capacity, refill_per_sec, now_ms, cost
local tokens = tonumber(redis.call("HGET", KEYS[1], "tokens") or ARGV[1])
local last = tonumber(redis.call("HGET", KEYS[1], "ts") or ARGV[3])
local elapsed = math.max(0, (tonumber(ARGV[3]) - last) / 1000)
tokens = math.min(tonumber(ARGV[1]), tokens + elapsed * tonumber(ARGV[2]))
if tokens < tonumber(ARGV[4]) then return 0 end
tokens = tokens - tonumber(ARGV[4])
redis.call("HSET", KEYS[1], "tokens", tokens, "ts", ARGV[3])
redis.call("PEXPIRE", KEYS[1], 60000)
return 1
```

### F.3 Checkpoint

- [ ] Limits are global and atomic across instances.
- [ ] You limit by more than one dimension.
- [ ] `429` responses include `Retry-After`.
- [ ] Fail-open/closed is a documented per-endpoint decision.

---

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

## Part H — 🟡 Distributed-systems fundamentals

### H.1 CAP is about partitions

**CAP**: during a **network partition**, a system must choose **Consistency** (refuse to serve possibly stale data) or **Availability** (serve, possibly stale).

| Choice | Behaviour | Fits |
|---|---|---|
| **CP** | Reject rather than serve stale | banking, inventory counts |
| **AP** | Serve possibly stale, reconcile later | feeds, catalogues, presence |

CAP is not "pick any two all the time." Partitions are rare but real; PACELC extends it: **else** (no partition), choose **latency** or **consistency**.

### H.2 Consistency models

- **Strong**: a read sees the latest committed write.
- **Read-your-writes**: a client sees its own writes (Chapter 16's sticky/LSN strategies).
- **Monotonic reads**: a client never goes backward in time (pin to a replica).
- **Eventual**: replicas converge after a delay; bound the lag.

Choose per feature, not per system. A checkout confirmation needs strong; a "trending now" widget does not.

### H.3 ACID vs BASE

| ACID | BASE |
|---|---|
| Atomic, Consistent, Isolated, Durable | Basically Available, Soft state, Eventual consistency |
| Strong guarantees | Availability + convergence |
| Transactions, relational | Distributed, eventually consistent |

Most systems are a mix: ACID for money and orders, BASE for feeds, presence, and analytics.

### H.4 Distributed transactions: two approaches

- **Two-phase commit (2PC)**: a coordinator asks all participants to prepare, then commit. Atomic but blocking and fragile under coordinator failure. Rare across services.
- **Saga**: a sequence of local transactions with **compensating actions** for rollback. Non-blocking, eventually consistent, the practical default.

### H.5 Checkpoint

- [ ] You can explain CAP without "pick two."
- [ ] You can name PACELC's latency/consistency trade-off.
- [ ] You choose consistency per feature.
- [ ] You can compare 2PC and saga.

---

## Part I — 🟡 Sagas, idempotency, and exactly-once effects

### I.1 A saga for checkout

```mermaid
sequenceDiagram
    participant O as Orders
    participant P as Payments
    participant I as Inventory
    participant N as Notifications
    O->>O: create order (pending)
    O->>P: charge (idempotency key)
    P-->>O: captured
    O->>I: reserve stock
    I-->>O: reserved
    O->>N: OrderConfirmed event
    Note over O,I: Failure → compensate: refund, release stock
```

*Caption: each step commits locally; earlier steps are undone by compensations if a later step fails.*

### I.2 Rules that make sagas safe

- **Idempotency keys** on every external side effect (payments especially).
- **Forward recovery** preferred where possible (retry until success) over rollback, which can itself fail.
- **Idempotent consumers** that dedupe by event ID (outbox, Chapter 10).
- **Timeouts and a terminal state**: a saga must not run forever; have a "needs attention" state.
- **Visible state machine**: pending → paid → reserved → confirmed, or → refunded/cancelled. Users and support can see where it is.
- **Compensation is business logic**: a refund is not a `DELETE`; it is a new, auditable transaction (Chapter 03).

### I.3 Idempotency in practice

```sql
-- RUN IN: psql
CREATE TABLE payment_attempts (
  idempotency_key text PRIMARY KEY,
  order_id        uuid NOT NULL,
  amount_cents    bigint NOT NULL,
  status          text NOT NULL,
  provider_ref    text,
  created_at      timestamptz NOT NULL DEFAULT now()
);

INSERT INTO payment_attempts (idempotency_key, order_id, amount_cents, status)
VALUES ('order-201-charge-1', '...', 4999, 'pending')
ON CONFLICT (idempotency_key) DO NOTHING;
```

A retried request with the same key returns the existing attempt instead of charging twice. Combine with the provider's own idempotency key so a network retry at the boundary is also safe.

### I.4 Exactly-once **effects**

True exactly-once delivery is a myth across networks. What you can build is **at-least-once delivery with idempotent effects**, which yields effectively-once outcomes. Say it that way in a design review; it shows you understand the boundary.

### I.5 Checkpoint

- [ ] Each saga step is a local transaction.
- [ ] Compensations exist for completed steps.
- [ ] Idempotency keys guard every external side effect.
- [ ] Consumers dedupe by event ID.
- [ ] The saga has a visible state machine and a terminal/attention state.

---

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

Deck export: [`book/revision/19-system-design-distributed-systems.tsv`](revision/19-system-design-distributed-systems.tsv).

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
