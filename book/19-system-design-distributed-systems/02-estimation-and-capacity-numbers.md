# 19.2 — Estimation and Capacity Numbers

Use latency reference points, Little's law, and back-of-the-envelope estimates to test design assumptions.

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
