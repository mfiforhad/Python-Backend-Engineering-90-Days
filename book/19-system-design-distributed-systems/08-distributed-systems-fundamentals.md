# 19.8 — Distributed-Systems Fundamentals

Understand partitions, CAP, consistency models, ACID/BASE, and distributed transactions.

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
