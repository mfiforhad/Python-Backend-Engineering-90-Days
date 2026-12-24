# 17.2 — Logical Backups with pg_dump

Create, inspect, and restore portable logical backups; understand their recovery limits.

## Part B — 🟡 Logical backups with `pg_dump`

### B.1 What a logical backup is

`pg_dump` reads the database through a consistent snapshot and writes SQL or a custom archive. It is **portable** (restore into another version, another provider), **selective** (one table, one schema), and **human-inspectable** in plain mode. It is also **slow** for very large databases and does not support point-in-time recovery by itself.

```bash
# RUN IN: Any shell (Git Bash or WSL2 recommended on Windows)
pg_dump \
  --format=custom \
  --file=backups/app-2026-12-13.dump \
  --dbname="postgresql://app:***@localhost:5433/app"
```

- **`--format=custom`** (`-Fc`): compressed, supports parallel restore and selective restore.
- **`--format=plain`** (default): SQL text, greppable, but slow and awkward for large data.
- **`--format=directory`** (`-Fd`): one file per table, parallel with `-j`.

A **consistent** dump matters. `pg_dump` uses a repeatable-read snapshot, so all tables are from the same instant even while traffic writes. Do not split one logical backup into several `pg_dump` invocations against a live database and assume they are mutually consistent.

### B.2 Restoring

```bash
# RUN IN: Any shell
createdb \
  --host=localhost --port=5433 --username=app \
  app_restore

pg_restore \
  --dbname="postgresql://app:***@localhost:5433/app_restore" \
  --jobs=4 \
  --verbose \
  backups/app-2026-12-13.dump
```

- Restore into a **new** database first; verify; then decide whether to swap.
- `--jobs=4` parallelizes a directory/custom restore.
- `--clean --if-exists` drops objects before recreating them — **dangerous** against a live database. Use it only on the disposable target.
- `--no-owner --no-privileges` helps when roles differ between source and target.

Roles are not in a single-database dump. Capture them separately:

```bash
# RUN IN: Any shell
pg_dumpall --globals-only --file=backups/globals.sql
```

### B.3 Dumps are not enough for RPO

A nightly `pg_dump` gives an RPO of up to 24 hours. If the business says "we can lose five minutes," a nightly dump alone cannot meet it. You need **WAL archiving** (Part C) on top of a physical base backup.

**NOT YET RUN** (no database server available). When you run these, record dump size, restore duration, and the target database name.

### B.4 Checkpoint

- [ ] You can explain the difference between logical and physical backups.
- [ ] You restore into a new database, never over the live one first.
- [ ] Roles/globals are captured separately.
- [ ] You know a nightly dump does not meet a five-minute RPO.

---
