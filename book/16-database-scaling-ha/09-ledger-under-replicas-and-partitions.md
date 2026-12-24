# 16.9 — M4 Ledger Under Replicas and Partitions

Revisit wallet/ledger invariants under replication lag and partitioned data.

## Part I — M4 under replicas and partitions

Chapter 04's M4 wallet/ledger invariants assumed one primary. Scaling changes the failure modes.

### I.1 Ledger invariants

1. Every entry is append-only; corrections are new entries.
2. A debit and credit for one transfer sum to zero.
3. An idempotency key prevents a duplicate transfer.
4. The balance is derived from entries or a snapshot, never edited in place.
5. Money is `NUMERIC`, time is UTC `TIMESTAMPTZ`.

### I.2 What replicas add

- **A replica can return a stale balance.** A user who just transferred may see the old balance. For money decisions, read the primary or a version token; do not “round” the lag away.
- **A promotion can move the primary.** A connection pool full of old connections must reconnect and must not retry a debit blindly (the request may have committed). Idempotency keys make retries safe.
- **A read replica is not an audit log.** Do not use it as the record for a dispute; the primary/PITR is the record.

### I.3 What partitions add

- **The partition key must be in uniqueness.** For ledger entries partitioned by month, a global idempotency key needs its own table or a key that includes the partition (for example `(account_id, idempotency_key)` within a partition, plus a global dedupe table).
- **Cross-partition balances** need an aggregate table or a query over the needed months.
- **Retention** must never delete financial history casually; partition for maintenance, archive per policy, and keep the audit trail.

### I.4 Lab

- [ ] Read a balance from the primary and from a lagging replica; demonstrate the difference.
- [ ] Replay a transfer with the same idempotency key after a simulated failover; prove one entry.
- [ ] Partition ledger entries by month and prove a same-month transfer stays atomic.
- [ ] Write the decision: which ledger reads may use a replica (none for balances; yes for an admin trend with a lag label).

### I.5 Checkpoint

- [ ] Money reads do not come from a lagging replica.
- [ ] Idempotency survives failover and retries.
- [ ] Partitioning preserves global uniqueness and invariants.
- [ ] Retention never destroys financial history by accident.

---
