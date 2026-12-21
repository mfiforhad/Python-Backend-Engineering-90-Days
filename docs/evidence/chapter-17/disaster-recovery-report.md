# Chapter 17 — Backup, PITR, and rewind execution report

**Test date:** 2026-12-21 (UTC 2026-12-20)
**Execution baseline commit:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`  
**Evidence-bearing commit:** `da0e38e5c55a4182e8c971570e356b143fe0123d`. The report and execution-driven documentation corrections were committed after the execution baseline; this does not assert that the final evidence-bearing tree was independently rerun in full.
**Environment:** PostgreSQL 19.0. Primary `lab17_pg` with `/archive` and
`/backups` volumes; restore targets `lab17_restore`, `lab17_restore2`.

## Test IDs and results

### 17-T1 — Physical base backup + verification

- **Acceptance criterion:** Take a base backup, verify it, and confirm it can be
  restored (bootstrap check).
- **Exact command:**
  ```
  docker exec lab17_pg pg_basebackup -U postgres -D /backups/base_pitr \
    -Ft -z -X stream -c fast
  docker exec lab17_pg pg_verifybackup /backups/base_pitr
  ```
- **Actual result:** `base_pitr` 47 MB, ~3 s; `pg_verifybackup` →
  "backup successfully verified", rc=0.
- **Expected result:** verifiable backup.
- **Status:** **PASS**.
- **Artifacts:** `backup/base-backup-and-verify.txt`.

### 17-T2 — WAL archiving with idempotent, fail-closed command

- **Acceptance criterion:** Archive WAL, prove idempotency, inject an archive
  failure, and show recovery.
- **archive_command:**
  ```
  if test -f /archive/%f; then cmp -s %p /archive/%f; else install -m 0600 %p /archive/%f; fi
  ```
- **Actual result:**
  - Idempotency: identical segment → rc=0; conflicting segment → rc=1 (fail
    closed).
  - Failure injection (`chmod 500 /archive`): `failed_count` 4 → 7;
    `last_failed_wal=...0005`.
  - Recovery (`chmod 700 /archive`): `archived_count` 5 → 7; `last_archived_wal`
    advanced to `...0006`; `failed_count` stopped at 7.
- **Expected result:** failed archive retried with backoff and archived after
  the directory became writable.
- **Status:** **PASS**.
- **Artifacts:** `wal-archive/idempotency-and-failure-injection.txt`,
  `wal-archive/archiver-state.txt`.
- **Note:** the `failed_count` baseline includes container startup before
  `/archive` was chowned to `postgres`; the controlled chmod test is the
  meaningful evidence.

### 17-T3 — PITR to a named restore point

- **Acceptance criterion:** Recover to a named restore point and prove
  before/after invariants.
- **Actual result:** Restore point `before_delete` at LSN `0/080000C8`; restore
  container ready in 4 s; log "recovery stopping at restore point"; timeline 2;
  invariants: seed3=1, before-target=2, after-target=0.
- **Expected result:** state exactly at the restore point.
- **Status:** **PASS**.
- **Artifacts:** `pitr/named-restore-point.txt`.

### 17-T4 — PITR to a timestamp

- **Acceptance criterion:** Recover to a target timestamp and prove invariants.
- **Actual result:** target `2026-12-20 23:13:48+00`; restore ready in 4 s; log
  "recovery stopping before commit of transaction 674, time
  2026-12-20 23:13:52.984678+00"; same correct data (seed3=1, before=2, after=0).
- **Status:** **PASS**.
- **Artifacts:** `pitr/timestamp-target.txt`.

### 17-T5 — pg_rewind rejoin

- **Acceptance criterion:** Rejoin the fenced old primary without full rebuild.
- **Actual result:** Initially failed: `permission denied for function
  pg_read_binary_file`. Fixed by granting **all** PG19 overloads and applying
  grants in the database named by `--source-server` (`postgres`, not `app`).
  `pg_rewind` then reported "servers diverged at WAL location 0/0A0000A8 on
  timeline 1; no rewind required"; `-R` wrote `primary_conninfo` using
  `rewind_user` (no REPLICATION), so it was rewritten to `replicator` with
  `application_name=replica1` before start. Rejoined node streamed as `replica1`
  with all 10 rows including `post-failover-write`.
- **Status:** **PARTIAL — rejoin verified; divergent-history reconciliation not verified.** `pg_rewind` returned `no rewind required` because the old primary was fenced before any divergent writes.
- **Artifacts:** `rewind/pg-rewind-rejoin.txt`, `rewind/post-rejoin.txt`.

## Verdict

The physical base backup, idempotent fail-closed WAL archiving with demonstrated
failure/recovery, and PITR by named restore point and timestamp were executed
with the recorded invariants. The old primary rejoined after fencing, but the
`pg_rewind` invocation reported `no rewind required`; divergent-history
reconciliation remains unverified. PostgreSQL 19 privilege and `-R` conninfo
corrections are documented.
