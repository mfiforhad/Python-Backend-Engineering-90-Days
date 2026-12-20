# 18.11 — Patterns and Microservices Trade-offs

Choose useful patterns, avoid distributed monoliths, and extract services incrementally.

## Part K — 🟡 Patterns and microservices trade-offs

### K.1 Patterns you will actually use

| Pattern | Problem it solves | Example |
|---|---|---|
| **Factory** | Complex creation by type | choose a payment provider |
| **Strategy** | Swap algorithms | pricing/tax calculators |
| **Adapter** | Wrap a third-party API | `StripeAdapter`, `S3Storage` |
| **Observer** | React to events | domain-event subscribers |
| **Decorator** | Add behavior without editing | caching, retries, auth |
| **Unit of Work** | One transaction across repositories | checkout |
| **Circuit breaker** | Stop calling a failing dependency | payment gateway |
| **Outbox** | Reliable event publishing | order events |
| **Saga** | Distributed workflow with compensation | order → payment → stock |

Patterns are **vocabulary for trade-offs**, not collectibles. Introduce one when it removes a real, recurring pain. A pattern added "for the future" is complexity with no current justification.

### K.2 Microservices: what they cost

**They help when:**

- workloads need independent scaling;
- separate teams need independent deploys;
- a component needs fault isolation;
- a component genuinely needs a different data store.

**They cost:**

- network latency and partial failure on every call;
- distributed transactions and eventual consistency;
- service discovery, gateways, tracing, and retries;
- multiple deployments, databases, and on-call rotations;
- much harder local development and testing.

**Service boundary heuristics**

- Align with **business capabilities** (Orders, Payments, Inventory).
- **Own your data**: no shared database tables across services.
- Communicate through APIs or events, never direct DB access.
- Small enough to own, large enough to be useful.

### K.3 Avoid the distributed monolith

A distributed monolith is the worst of both worlds: microservice operational complexity with monolith coupling. Signs:

- services share tables;
- a single request synchronously calls six services in a chain;
- a change requires deploying many services together;
- one service's outage takes down the rest.

**Boundaries first, deployment split second.** A clean modular monolith can be extracted into services later; a tangled set of microservices rarely untangles.

### K.4 Extracting a service safely (strangler fig)

1. **Modularize** the monolith: boundaries, public services, no cross-module DB access.
2. Pick a **low-risk, high-value seam** (for example, Notifications).
3. Define an **API or event contract** and a separate data store.
4. Run **both paths** temporarily and compare behavior (shadow reads).
5. **Move data ownership** and cut reads over.
6. **Delete the old path**.
7. Repeat only when justified.

Do not split by technical layer ("the database service", "the auth service") unless it is genuinely a business capability. Split by business boundary.

### K.5 Checkpoint

- [ ] You can name a pattern's problem before adopting it.
- [ ] You can list three microservice costs and a mitigation.
- [ ] You can describe a safe extraction order.
- [ ] You can recognize a distributed monolith.

---
