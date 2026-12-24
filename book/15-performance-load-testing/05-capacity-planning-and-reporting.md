# 15.5 — Capacity Planning and Reporting

Turn measured results into capacity, saturation, cost, and before/after recommendations.

## Part E — 🟡 Capacity planning and the report

### E.1 From result to recommendation

Capacity is not "the max rps we saw". It is:

```text
safe capacity = load that meets the SLO with headroom for peaks and failure
```

If the knee is at 600 rps and you want 30% headroom, run at ~420 rps. If one of three instances can fail, size for N−1. If traffic doubles on Black Friday, that is a separate plan.

### E.2 Saturation signals to watch

| Resource | Signal | Bad sign |
|---|---|---|
| API CPU | utilization | > 70% sustained |
| API memory | RSS | climbing during a soak |
| Event loop | lag | p99 rising with no CPU |
| DB pool | checked out / wait | near 100%, wait > 0 |
| PostgreSQL | CPU, disk, locks | high CPU or lock waits |
| Redis | ops, memory, latency | evictions, slow commands |
| Queue | age of oldest pending job | beyond the SLO |
| Network | bandwidth | near link capacity |

### E.3 The before/after report

Write it even for yourself. A template:

```markdown
# FILE: docs/performance/baseline.md
# Performance baseline

- Commit: <sha>
- Date / machine / CPU / RAM / region:
- Dataset: 50,000 tasks, 1,000 users, cache warm
- Load model: k6 constant-arrival-rate 200 rps, 3 minutes, 3 runs

## Results (median of 3)
| Metric | Value |
|---|---|
| Throughput | 198 rps |
| p50 | 42 ms |
| p95 | 410 ms |
| p99 | 980 ms |
| 5xx rate | 0.4% |
| DB pool max checked out | 10 / 10 |
| Oldest job age | 3 s |

## Bottleneck
Pool exhaustion and a missing composite index on (owner_id, status, created_at).

## Change
- Added the composite index (migration ...).
- Raised pool from 10 to 20 per worker with max_connections headroom.

## After (median of 3)
| Metric | Before | After | Delta |
|---|---|---|---|
| p95 | 410 ms | 180 ms | −56% |
| p99 | 980 ms | 340 ms | −65% |
| 5xx | 0.4% | 0.0% | fixed |
| Throughput | 198 rps | 200 rps | capped by test |

## Conclusion
At 200 rps the SLO is met with headroom. The next limit is database CPU at ~400 rps; see capacity.md.
```

The **test is capped at 200 rps**, so a throughput "improvement" would be an artefact; the real gain is latency and errors at a fixed arrival rate. This is exactly the kind of honesty a percentage without context destroys.

### E.4 Cost per request

```text
monthly cost = instances + database + cache + bandwidth + observability
cost per request = monthly cost / monthly requests
```

Use it to answer "is this optimization worth it?" A 30% latency win that doubles infrastructure cost may be a bad trade for an internal admin route and a good one for checkout. Optimize what users and the business value.

### E.5 Project P4 milestone (begins here)

P4 is the scalable multi-tenant SaaS backend. In this chapter, complete its performance milestone:

- [ ] Seed a multi-tenant dataset (at least two tenants, 50k+ rows total).
- [ ] Record a baseline with an SLO and a 3-run median.
- [ ] Identify the top bottleneck with a plan, a profile, or a metric.
- [ ] Make one targeted change and re-measure identically.
- [ ] Write `baseline.md`, `after.md`, and `capacity.md`.
- [ ] State the safe capacity, headroom, and scaling trigger.

Chapters 16 and 20 extend P4 with pooling, replicas, and the full capstone.

### E.6 Checkpoint

- [ ] A capacity number includes headroom and an SLO.
- [ ] Before/after uses identical data, environment, and load.
- [ ] The report names the bottleneck and the next limit.
- [ ] Cost per request is at least estimated.

---
