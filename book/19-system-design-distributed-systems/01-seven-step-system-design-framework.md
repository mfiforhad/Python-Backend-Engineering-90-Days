# 19.1 — Seven-Step System Design Framework

Clarify requirements, estimate, design APIs/data, sketch the system, deep-dive, and explain trade-offs.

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
