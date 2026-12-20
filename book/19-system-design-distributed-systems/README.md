# 19 — System Design & Distributed Systems

> **You are here:** Stage 5 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](../10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](../12-testing-code-quality/README.md) → [13 Deployment & DevOps](../13-deployment-devops/README.md) → [14 Observability](../14-observability/README.md) → [15 Performance & Load Testing](../15-performance-load-testing/README.md) → [16 Database Scaling & HA](../16-database-scaling-ha/README.md) → [17 Disaster Recovery](../17-disaster-recovery/README.md) → [18 Advanced Architecture](../18-advanced-architecture/README.md) → **19 System Design & Distributed Systems** → 20 Capstone Projects
>
> **Roadmap reference:** [Part 19 — System Design and Distributed Systems](../../archive/Python-Backend-Engineering-90-Days.md#part-19-system-design-and-distributed-systems)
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


## Learning path

This is a Professional chapter. Complete the production, scaling, recovery, and architecture foundations first (Chapters 10–18, with the prerequisites listed above). Read the lessons in order: begin with the reusable design framework, then estimation and component choices, then reliability/distributed-systems patterns, and finish with case studies and a design document.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [The seven-step system-design framework](01-seven-step-system-design-framework.md) | Clarify requirements, estimate, design APIs/data, sketch the system, deep-dive, and explain trade-offs. |
| 2 | [Estimation and the numbers](02-estimation-and-capacity-numbers.md) | Use latency reference points, Little's law, and back-of-the-envelope estimates to test design assumptions. |
| 3 | [System-design building blocks](03-system-design-building-blocks.md) | Choose databases, queues, caches, object stores, search, and other components by requirements. |
| 4 | [Load balancing and the edge](04-load-balancing-and-the-edge.md) | Compare balancing algorithms and Layer 4/7 responsibilities, and design the public edge. |
| 5 | [Caching at scale](05-caching-at-scale.md) | Apply cache layers and patterns while reasoning about invalidation, stampedes, and stale data. |
| 6 | [Rate limiting at scale](06-rate-limiting-at-scale.md) | Choose algorithms and distributed enforcement strategies for multi-instance systems. |
| 7 | [Backpressure and graceful degradation](07-backpressure-and-graceful-degradation.md) | Bound queues, concurrency, and resource use; degrade deliberately under overload. |
| 8 | [Distributed-systems fundamentals](08-distributed-systems-fundamentals.md) | Understand partitions, CAP, consistency models, ACID/BASE, and distributed transactions. |
| 9 | [Sagas, idempotency, and exactly-once effects](09-sagas-idempotency-and-exactly-once-effects.md) | Design retry-safe workflows with explicit compensation and idempotent effects. |
| 10 | [System-design case studies](10-system-design-case-studies.md) | Apply the framework to URL shorteners, feeds, chat, checkout, and distributed order processing. |
| 11 | [Design documents and interview practice](11-design-documents-and-interview-practice.md) | Write a reusable design document and present trade-offs clearly under interview constraints. |
| 12 | [Practice and reference](12-practice-and-reference.md) | Consolidate system-design methods, failure analysis, exercises, recall, flashcards, and resources. |

## Chapter outcome

You will be able to produce a defensible system design with explicit requirements, estimates, data and API contracts, failure handling, consistency choices, and operational trade-offs.

## Next

Continue to [Chapter 20 — Capstone Projects](../20-capstone-projects/README.md).

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
