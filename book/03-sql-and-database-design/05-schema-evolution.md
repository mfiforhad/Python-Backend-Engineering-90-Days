# 03.5 — Schema Evolution

Change a live schema safely using migration discipline and expand-migrate-contract sequencing.

## Part H — Schema evolution

Schemas change. Treat every change as a migration.

### H.1 Add a column

`RUN IN: psql`

```sql
ALTER TABLE tasks
ADD COLUMN estimate_minutes INTEGER CHECK (estimate_minutes >= 0);
```

`EXPECTED:`

```text
ALTER TABLE
```

Check:

```sql
\d tasks
```

`EXPECTED:` a new `estimate_minutes` column and a check constraint.

### H.2 Add an index

```sql
CREATE INDEX tasks_due_at_idx
ON tasks (due_at)
WHERE deleted_at IS NULL;
```

This is a partial index: it indexes only active tasks. It is smaller and matches queries that filter `deleted_at IS NULL`.

### H.3 Expand → migrate → contract

For a live system, do not rename or drop a column in one step:

1. **Expand:** add the new column, nullable or with a safe default.
2. **Migrate:** backfill in batches and dual-write from the application.
3. **Switch reads:** change the application to read the new column.
4. **Contract:** remove the old column in a later release.

This avoids breaking running instances during a deploy.

### H.4 Migrations are code

In Part 5 you will use **Alembic** to version schema changes. Until then, keep every SQL change in a file:

```text
sql/
├── 001_schema.sql
├── 002_add_estimate_minutes.sql
└── 003_add_due_index.sql
```

Never make an undocumented change in production and hope you remember it.

### Checkpoint H

- [ ] I added `estimate_minutes` with a check constraint.
- [ ] I added a partial index.
- [ ] I can explain expand → migrate → contract.
- [ ] I know migrations are versioned files, not ad-hoc clicks.

### Active recall — Part H

Answer with the book closed.

**Basic (5)**
1. What does `ALTER TABLE ... ADD COLUMN` do?
2. What is a partial index?
3. What is the expand → migrate → contract pattern?
4. Why version migrations as files?
5. What does `CHECK (estimate_minutes >= 0)` do?

**Conceptual (5)**
6. Why add a nullable column first, then backfill, then add NOT NULL?
7. What is the risk of running `ALTER TABLE` on a large table in production?
8. When would you use a partial index?
9. How does `expand → migrate → contract` prevent downtime?
10. What is the difference between a migration and a schema dump?

**Coding (3)**
11. Write the SQL to add a nullable `priority` column to `tasks`.
12. Write the SQL to create a partial index on `tasks(status)` where `deleted_at IS NULL`.
13. Write the three-step expand → migrate → contract to make `priority` NOT NULL.

**Real-world scenario (2)**
14. You need to rename a column in production. What's the safe process?
15. A migration fails halfway through. What do you do?

**Explain it to a child (1)**
16. How would you explain a database migration to a 10-year-old?

---
