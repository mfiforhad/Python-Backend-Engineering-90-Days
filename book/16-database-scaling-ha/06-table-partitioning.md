# 16.6 — Table Partitioning

Use declarative partitioning, pruning, retention, and partition-aware constraints.

## Part F — 🟡 Partitioning large tables

### F.1 When to partition

Partition when a table is large enough that one or more of these hurts:

- **Retention**: deleting old rows is a huge `DELETE` with bloat.
- **Maintenance**: vacuum/index rebuild takes too long.
- **Scan pruning**: most queries touch a small time range, but the table is huge.
- **Hot/cold separation**: old data can live on cheaper storage.

Partitioning does **not** make a single-row lookup faster by itself, and it adds planning/constraint complexity. Do not partition a 2 GB table with 90 days of data.

### F.2 Declarative range partitioning

```sql
-- RUN IN: psql
CREATE TABLE audit_logs (
  id          bigint GENERATED ALWAYS AS IDENTITY,
  user_id     uuid NOT NULL,
  action      text NOT NULL,
  entity      text NOT NULL,
  entity_id   text,
  created_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (created_at, id)
) PARTITION BY RANGE (created_at);

CREATE TABLE audit_logs_2026_11 PARTITION OF audit_logs
  FOR VALUES FROM ('2026-11-01') TO ('2026-12-01');
CREATE TABLE audit_logs_2026_12 PARTITION OF audit_logs
  FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
CREATE TABLE audit_logs_default PARTITION OF audit_logs DEFAULT;
```

Notes:

- **The partition key must be in the primary key** (`created_at, id`): a unique constraint on a partitioned table must include the partition key, so the same `id` could exist in two months otherwise. This is a design consequence, not a bug.
- **Indexes on the parent** are created on each partition (and future ones). `CREATE INDEX ON audit_logs (user_id)` is a partitioned index.
- **A `DEFAULT` partition** catches out-of-range rows, but adding a new partition that overlaps default data can require a scan/lock. Monitor the default and pre-create partitions.
- **Foreign keys** referencing a partitioned table and `ON CONFLICT` have version-specific limits; verify on your PostgreSQL version and keep the partition key in uniqueness.
- **Autovacuum** runs per partition; analyze each.

### F.3 Pruning

```sql
-- RUN IN: psql
EXPLAIN (ANALYZE, BUFFERS)
SELECT count(*) FROM audit_logs
WHERE created_at >= '2026-12-01' AND created_at < '2027-01-01';
```

A good plan scans one partition (`audit_logs_2026_12`), not all of them. Pruning needs a comparison against the partition key with a value the planner can see. A query with no bound on `created_at` scans everything; a prepared statement with a generic plan can prune less effectively — check the actual plan.

### F.4 Retention without a giant DELETE

```sql
-- RUN IN: psql
ALTER TABLE audit_logs DETACH PARTITION audit_logs_2025_12 CONCURRENTLY;
```

`DETACH ... CONCURRENTLY` avoids a long `ACCESS EXCLUSIVE` lock on the parent for the common case (it has restrictions; verify your version). Then archive or drop the detached table on your schedule. Retention becomes metadata, not a row-by-row delete.

### F.5 Hash and list partitioning

- **List**: partition by a discrete value (region, tenant group).
- **Hash**: distribute rows evenly across N partitions by `tenant_id` or `id` (`MODULUS 4, REMAINDER 0`). Useful for even distribution, but you lose range pruning and range drops.
- **Range**: dates and monotonic keys; best for retention.

Choose by the **query and retention pattern**, not by aesthetics.

### F.6 The lab: partition audit logs

```sql
-- RUN IN: psql
CREATE TABLE audit_logs_partitioned (LIKE audit_logs INCLUDING ALL)
  PARTITION BY RANGE (created_at);
```

Then move data in month batches, create indexes, and verify a retention query prunes. **NOT YET RUN** here. In a real migration, do this with an expand/contract plan (Chapter 13): new partitioned table, dual-write/backfill, cut reads over, then remove the old table.

### F.7 Checkpoint

- [ ] Partitioning is justified by retention/maintenance/pruning.
- [ ] The partition key is in the uniqueness design.
- [ ] `EXPLAIN` shows pruning.
- [ ] Retention uses detach/drop, not huge deletes.
- [ ] A default partition is monitored.

---
