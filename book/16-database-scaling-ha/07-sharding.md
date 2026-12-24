# 16.7 — Sharding

Evaluate shard-key selection, cross-shard costs, rebalancing, and why sharding is a last resort.

## Part G — 🟡 Sharding: the last resort

### G.1 When sharding is justified

Shard only when a **single primary** cannot meet the write/storage SLO after:

1. indexing and query fixes,
2. pool and timeout tuning,
3. caching,
4. read replicas,
5. partitioning,
6. CQRS/offloading analytics.

Sharding multiplies operational complexity: schema migrations across shards, cross-shard queries, distributed transactions, rebalancing, backups, and per-shard observability.

### G.2 Choosing a shard key

Good candidates keep **related data together** and distribute load evenly:

- **`tenant_id`** for multi-tenant SaaS: all of a tenant's rows live on one shard, so tenant-scoped queries stay single-shard.
- **`user_id`** for user-centric data, if cross-user queries are rare.
- **Time** keys create a hot shard for current writes; use only with care.

Bad keys create hotspots or force cross-shard joins: random UUIDs are fine for distribution but bad for locality; low-cardinality enums are terrible.

### G.3 What breaks

- **Joins across shards** need application-side joins or duplicated reference data.
- **Unique constraints** are now local unless you use a global ID service or a coordination table.
- **Transactions** across shards need two-phase commit or a saga with compensating actions (Chapter 19).
- **Migrations** run N times; a partial failure leaves a mixed schema.
- **Analytics** must aggregate from every shard or a warehouse.
- **Rebalancing** moves data while serving traffic.

### G.4 Consistent hashing and rebalancing

Consistent hashing maps keys to a ring so adding a shard moves only a fraction of keys, not `(N−1)/N`. Virtual nodes smooth distribution. Even so, moving a shard's data live requires dual-write or a copy-and-cutover plan, and a rollback story.

### G.5 A shard-key decision record

```markdown
# FILE: docs/shard-key.md
# Shard key decision (deferred)

## Candidate: tenant_id
- Pros: tenant-scoped queries and writes stay single-shard; tenant isolation.
- Cons: a very large tenant becomes a hotspot; cross-tenant admin queries fan out.
- Mitigation: cap tenant size or isolate large tenants on dedicated shards.

## Not chosen: created_at
- Every current write hits one shard; a hot partition under load.

## Trigger to revisit
Single-primary write SLO missed after pooling, partitioning, and CQRS for two
consecutive quarters. Until then, do not shard.
```

### G.6 Checkpoint

- [ ] Sharding is deferred with a written trigger.
- [ ] A shard key is chosen by access pattern and hotspot risk.
- [ ] Cross-shard joins/transactions/uniqueness are acknowledged.
- [ ] Rebalancing and rollback are someone's job.

---
