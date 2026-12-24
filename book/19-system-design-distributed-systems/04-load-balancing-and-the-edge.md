# 19.4 — Load Balancing and the Edge

Compare balancing algorithms and Layer 4/7 responsibilities, and design the public edge.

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
