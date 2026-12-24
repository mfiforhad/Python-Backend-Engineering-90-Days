# P4 read consistency and connection pooling

## Read-your-writes and replica staleness

- Every newly created project receives a tenant-scoped Redis read-your-writes marker for 15 seconds. Reads in that window use the primary.
- Outside the window, a read may use the PostgreSQL 19 standby only when the observed replay lag is at most 2 seconds.
- If replica lag exceeds 2 seconds, the replica is unavailable, or the replica does not contain the requested row, the API falls back to the primary.
- Cache keys include tenant_id and project_id. Cache values never cross tenant prefixes.
- This is a bounded-staleness policy, not a guarantee that every read uses the replica. It deliberately trades replica offload for correctness.

The CI acceptance test injects a synthetic 3-second replica lag and proves primary fallback. The local Compose stack includes a real streaming standby; a separate paused-replay drill is still required to validate actual PostgreSQL replication lag.

## PgBouncer transaction pool

The Compose stack routes write/API transactions through PgBouncer in transaction mode. Initial lab sizing is:

| Layer | Setting |
|---|---:|
| API/worker SQLAlchemy client pool | pool_size 10, max_overflow 10 per process (configurable) |
| PgBouncer max client connections | 200 (configurable) |
| PgBouncer default server pool | 20 |
| Pool mode | transaction |

These are starting values, not production sizing conclusions. Record client/server connection counts, wait time, DB CPU, active transactions, and p95 under load before tuning. Any change to pool size must be accompanied by a before/after load report.
