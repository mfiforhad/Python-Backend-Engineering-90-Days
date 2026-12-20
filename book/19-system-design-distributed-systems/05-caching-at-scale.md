# 19.5 — Caching at Scale

Apply cache layers and patterns while reasoning about invalidation, stampedes, and stale data.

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
