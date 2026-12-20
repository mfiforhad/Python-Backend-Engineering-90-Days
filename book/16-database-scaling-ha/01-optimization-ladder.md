# 16.1 — Optimization Ladder

Use an ordered decision process before adding replicas, partitions, sharding, or CQRS.

## Part A — 🟡 The optimization ladder

### A.1 Climb in order

```mermaid
flowchart TD
    A[Slow database] --> B[1. Measure and index]
    B --> C[2. Fix queries and N+1]
    C --> D[3. Tune the pool and timeouts]
    D --> E[4. Cache read-heavy work]
    E --> F[5. Add a read replica]
    F --> G[6. Partition large tables]
    G --> H[7. CQRS read models]
    H --> I[8. Shard]
```

*Caption: each rung buys capacity at a higher operational cost; do not pay for rung 8 to fix a rung 1 problem.*

| Rung | Cost | Fixes | Does not fix |
|---|---|---|---|
| Index/query | low | scans, sorts, N+1 | write volume |
| Pool/timeouts | low | queueing, connection storms | slow queries |
| Cache | medium | repeated reads | correctness, writes |
| Read replica | medium | read throughput | write throughput |
| Partition | medium | large-table maintenance/scan pruning | single-row write rate |
| CQRS | medium-high | read shape and load | write consistency |
| Shard | very high | write/storage beyond one primary | joins, transactions, operations |

Chapter 15's tools decide rung 1–2. This chapter covers 3–8.

### A.2 A written decision

```markdown
# FILE: docs/scaling.md
# Scaling decisions

## Current
- Indexes reviewed; top statements from pg_stat_statements.
- Pool: 4 API workers × (8 + 8) + 2 workers × 4 + 20 reserve = 92/100.
- Replica: not yet; read ratio ~90%, but p95 is still improved by index work.

## Next
- Add a read replica when read volume, not query shape, is the limit.
- Partition audit_logs when the table exceeds ~20 GB or retention becomes painful.
- Sharding: not on the roadmap until a single primary cannot meet write SLO after
  pooling, partitioning, and CQRS.

## Constraints
- 5-year retention for audit rows.
- Tenant isolation is a product requirement.
```

Write it down so the next person does not "helpfully" shard a problem that an index solved.

### A.3 Checkpoint

- [ ] You can name all eight rungs and their costs.
- [ ] Your current bottleneck is measured, not assumed.
- [ ] The next scaling step is written with a trigger.

---
