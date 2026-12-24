# 17.3 — Physical Backups and WAL Archiving

Build a base-backup and WAL-archive foundation for point-in-time recovery.

## Part C — 🟡 Physical backups and WAL archiving

### C.1 Why physical plus WAL

A physical backup copies the data directory. On its own it is a snapshot. Combined with the **write-ahead log**, it becomes a replayable history: restore the base, then replay WAL forward to any moment before the last archived segment.

```mermaid
flowchart LR
    BB["Base backup<br/>Sunday 00:00"] --> R["Restore to target"]
    W1["WAL 00:00 → 10:41"] --> R
    R --> P["Replay to 10:41<br/>before the DELETE"]
    P --> V["Verify invariants"]
```

*Caption: PITR = base backup + every WAL segment up to the target; without the WAL, you can only return to the base.*

### C.2 Enable WAL archiving

```text
# FILE: postgresql.conf (primary)
wal_level = replica
archive_mode = on
archive_timeout = 60s
archive_command = 'if test -f /var/lib/postgresql/archive/%f; then cmp -s %p /var/lib/postgresql/archive/%f; else install -m 0600 %p /var/lib/postgresql/archive/%f; fi'
```

- **`wal_level = replica`** keeps enough information for physical replication and archiving. (`logical` is only needed for logical decoding.)
- **`archive_mode = on`** enables the archiver process.
- **`archive_timeout = 60s`** requests a segment switch on low-traffic systems. It does **not** guarantee a one-minute RPO: archive-command duration, network/storage latency, failures, and the time since the last successful archive still matter. Measure and alert on actual archive lag.
- **`archive_command`** must return **zero only after the exact segment is durably stored** and non-zero on failure so PostgreSQL retries. The example accepts an already-present segment only when its bytes match; a conflicting file fails closed. The archive directory shown is for a disposable lab only. Production WAL must be copied to durable off-host storage with encryption, access controls, monitoring, and retention.

Changing `archive_mode` requires a PostgreSQL restart; changing `archive_command` can be reloaded. Ensure the archive directory exists and is writable by the PostgreSQL service account before enabling archiving.

Production tools do this better than a shell `cp`: **pgBackRest**, **wal-g**, or your cloud provider's managed PITR. They verify checksums, retry, compress, encrypt, and upload off-host. Use one; understand the shell version so you know what it replaces.

```sql
-- RUN IN: psql (primary) -- confirm archiving works
SELECT pg_switch_wal();
SELECT archived_count, failed_count, last_archived_wal, last_failed_wal
FROM pg_stat_archiver;
```

`failed_count` climbing means the archive command is broken and your RPO is quietly growing. Alert on it.

### C.3 Take a base backup

```bash
# RUN IN: WSL2 (Bash)
pg_basebackup \
  --host=primary --username=replicator \
  --pgdata=/backups/base-2026-12-13 \
  --format=plain --checkpoint=fast --progress \
  --wal-method=stream
```

- **`--wal-method=stream`** includes the WAL needed to make the base backup consistent.
- **`--checkpoint=fast`** starts a checkpoint immediately instead of waiting.
- **`--format=plain`** creates a directory-form backup that can be verified directly and copied into a fresh restore data directory.

Verify the backup directory (not a guessed manifest filename):

```bash
# RUN IN: Any shell (PostgreSQL 13+)
pg_verifybackup /backups/base-2026-12-13
```

Keep the backup directory immutable after verification. A successful manifest check is not a substitute for a full restore drill.

### C.4 Know your recovery window

Your oldest restorable point is the **oldest retained base backup**; your newest is the head of the WAL archive. If either is missing, PITR to that range fails.

- Keep at least **two** base backups so one bad backup does not erase your window.
- Monitor the **age of the newest base backup** and the **lag of the newest archived WAL**.
- Prune WAL only after the base backup that needs it has expired.

**EXECUTED (2026-12-21, PostgreSQL 19.0).** A 47 MB base backup verified with `pg_verifybackup` ("backup successfully verified"); the archive command returned 0 for an identical existing segment and 1 for a conflicting one. Injecting a failure with `chmod 500 /archive` moved `failed_count` 4→7 and `last_failed_wal` to `…0005`; restoring `chmod 700` let the archiver recover (`archived_count` 5→7, `last_archived_wal` `…0006`). This is the single most common DR failure: archiving was "enabled" but never verified, and the restore fails at the WAL step. Evidence: `docs/evidence/chapter-17/disaster-recovery-report.md`.

### C.5 Checkpoint

- [ ] `wal_level`, `archive_mode`, and `archive_command` are set and verified.
- [ ] `pg_stat_archiver` shows a low, stable `failed_count`.
- [ ] A base backup exists and verifies.
- [ ] You can state the oldest and newest restorable timestamps.

---
