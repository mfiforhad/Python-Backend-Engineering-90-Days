# 15.1 — Performance Model

Understand latency, throughput, concurrency, percentiles, utilization, and Amdahl's law.

## Part A — 🟡 The performance model

### A.1 Latency, throughput, concurrency

Three numbers describe a system's speed, and they are related:

```text
concurrency ≈ throughput × latency
```

This is **Little's law**. If the API handles 200 requests per second and each takes 0.2 seconds, about 40 requests are in flight at any moment. Rearranged, it answers capacity questions:

- Need 500 rps at 200 ms? You need about 100 concurrent requests.
- Your async workers can hold 50 in flight at 200 ms? That is about 250 rps, before queueing.

Little's law ignores queueing, so it is a **lower bound** and a sanity check, not a capacity plan on its own.

### A.2 Percentiles, not averages

| Metric | Question | Why it matters |
|---|---|---|
| p50 | What does a typical user see? | the middle of the experience |
| p95 | What does one in twenty see? | a good engineering target |
| p99 | What does the unlucky tail see? | support tickets, retries, cascades |
| max | What is the worst case? | dominated by outliers; do not alert on it alone |
| average | A number that hides both ends | easy to compute, easy to mislead |

An average is dangerously seductive: 950 fast requests and 50 requests waiting 5 seconds average to 250 ms, which sounds fine and is not. Report the distribution.

### A.3 The utilization knee

Latency does not rise linearly with load. As a resource approaches capacity, queues form and latency knees upward:

```mermaid
flowchart LR
    A[0–50% utilization\nlatency flat] --> B[50–80%\nlatency rises gently]
    B --> C[80–95%\nqueueing dominates]
    C --> D[near 100%\nlatency explodes]
```

*Caption: keep production below the knee (often 60–70%); the exact point is workload-specific.*

Headroom exists because traffic is bursty and failures remove capacity. A single instance at 95% utilization has no room for a deploy, a retry storm, or a lost replica.

### A.4 Where the time goes: Amdahl's law

If a request spends 60% in the database, speeding up the Python code by 2× changes total time from 100 to 70 units — a 30% improvement, not 50%. Optimize the largest measured slice first, then re-measure. Chasing a 2% slice because it is easy is how teams spend a week for noise.

### A.5 Checkpoint

- [ ] You can use Little's law to convert concurrency, throughput, and latency.
- [ ] You report p50/p95/p99, not the mean.
- [ ] You have a target utilization with headroom.
- [ ] You can name the largest measured slice before optimizing.

---
