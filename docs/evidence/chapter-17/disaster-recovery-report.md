# Chapter 17 — Backup, PITR, and rewind execution report

**Test date:** 2026-12-21 (UTC 2026-12-20)
**Execution baseline commit:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`  
**Evidence-bearing commit (first pass):** `da0e38e5c55a4182e8c971570e356b143fe0123d`. The report and execution-driven documentation corrections were committed after the execution baseline; this does not assert that the final evidence-bearing tree was independently rerun in full.
**Environment:** PostgreSQL 19.0. Primary `lab17_pg` with `/archive` and
`/backups` volumes; restore targets `lab17_restore`, `lab17_restore2`.

**Extended pass (17-T6, 17-T7):** 2026-12-21, commit under test
`da0e38e5c55a4182e8c971570e356b143fe0123d` (clean working tree); fresh
disposable PostgreSQL 19.0 containers on isolated network `lab19_accept_net`
(`172.30.0.0/24`) with no published ports. Full reports and sanitized command
output: [logical-backup/report.md](logical-backup/report.md),
[logical-backup/commands-output.txt](logical-backup/commands-output.txt),
[rewind-divergence/report.md](rewind-divergence/report.md),
[rewind-divergence/commands-output.txt](rewind-divergence/commands-output.txt).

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
- **Status:** **PARTIAL for this drill — rejoin verified; divergent-history reconciliation not verified in this run.** `pg_rewind` returned `no rewind required` because the old primary was fenced before any divergent writes; test 17-T7 below verified genuine divergent-history reconciliation.
- **Artifacts:** `rewind/pg-rewind-rejoin.txt`, `rewind/post-rejoin.txt`.
- **Limitation:** the old primary was fenced before any divergent write, so this
  pass proved rejoin but not `pg_rewind` reconciliation (`no rewind required`).
  Test 17-T7 below covers genuine divergent-history reconciliation.

### 17-T6 — Logical backup and restore (`pg_dump` / `pg_restore`)

- **Acceptance criterion:** Create a custom-format logical backup from a
  database with representative application data, inspect the archive, restore
  error-on-failure into a completely fresh database, and prove schema, constraints,
  indexes, row counts, business invariants, sequence usability, and a
  representative read/write match.
- **Actual result:** Source `shop` on `lab19_logical_src`: 4 tables, 1 view,
  33 constraints, 9 indexes, 5 customers / 6 products / 8 orders / 13 order_items,
  paid revenue `118.23`, all invariants 0 violations. `pg_dump --format=custom
  --no-owner --no-acl` rc=0 in **476 ms**, artifact **10,681 bytes**, 31 TOC
  entries (gzip custom archive). Restore into fresh cluster database
  `restore_verification` on `lab19_logical_restore`: `pg_restore --exit-on-error
  --no-owner --no-acl` rc=0 in **611 ms**. Restored schema/constraint/index sets
  are identical; counts and invariants match; per-table row-data MD5 digests on
  a second pristine restore match all four tables; identity values 5/8/6;
  post-restore insert returned `customer_id=6` and `order_id=9` and the view
  returned `order_total=9.99`.
- **Expected result:** usable restored database with matching schema, data, and
  invariants.
- **Limitations:** `--no-owner --no-acl` omits ownership/ACL metadata and roles;
  only built-in `plpgsql` was present; database-level settings/tablespaces/large
  objects are not dumped; same-image locale (`en_US.utf8`/`UTF8`); `--clean` was
  not used against the source.
- **Status:** **PASS**.
- **Artifacts:** `logical-backup/report.md`,
  `logical-backup/commands-output.txt`, `logical-backup/seed_shop.sql`,
  `logical-backup/verify_shop.sql`, `logical-backup/digest.sql`.

### 17-T7 — Genuine divergent-history `pg_rewind` reconciliation and rejoin

- **Acceptance criterion:** Force genuinely divergent WAL histories between a
  fenced former primary and a promoted standby, reconcile the former primary with
  `pg_rewind` (real reconciliation, not "no rewind required"), rejoin it as a
  streaming standby, and prove the new-primary-only marker is present while the
  old-primary-only divergent marker is absent on both nodes.
- **Topology:** Fresh disposable PostgreSQL 19.0 nodes on `lab19_accept_net`:
  A `lab19_rewind_a` (`172.30.0.4`) and B `lab19_rewind_b` (`172.30.0.5`), same
  system identifier `7721546274559578155`, no published ports. Prerequisites:
  `full_page_writes=on`, `wal_log_hints=on`, `data_checksums=on`, replicated
  `repl_probe` table, least-privilege `rewind_user` (all 8 PG19 function
  overloads granted in `postgres`), `replicator` REPLICATION role, subnet-scoped
  `pg_hba.conf`.
- **Sequence:** A primary with baseline rows and `pre-failover-write`; B standby
  streaming (`standby_b`). A stopped cleanly (`Exited (0)`), write rejected
  (split-brain blocked). B promoted via `pg_promote(true,10)` to timeline 2 and
  received `new-primary-only-marker`. A restarted in isolation (no clients, no
  published port) on timeline 1 and received controlled divergent write
  `old-primary-divergent-marker` (row id 4), then stopped cleanly.
- **Actual `pg_rewind` output:** `servers diverged at WAL location 0/04050D88 on
  timeline 1`; `rewinding from last common checkpoint at 0/04050D08 on timeline
  1`; `need to copy 52 MB (total source directory size is 79 MB)`; `54152/54152
  kB (100%) copied`; `Done!`; **rc=0**. Real reconciliation performed (not
  "no rewind required").
- **Rejoin:** `-R` wrote `primary_conninfo` with `rewind_user` and no slot
  existed on promoted B (slots are not copied by base backup). Rewrote A's
  `postgresql.auto.conf` to `replicator` with `application_name=standby_a`,
  created slot `standby_a` on B, started A: `pg_is_in_recovery=t`,
  `pg_stat_wal_receiver` streaming from `lab19_rewind_b`, `received_tli=2`;
  B `pg_stat_replication` showed `standby_a` streaming, replay byte lag `0`.
- **Data assertions:** `new-primary-only-marker` present on A and B;
  `old-primary-divergent-marker` count `0` on A and B; post-rejoin write streamed
  to A (final 5 rows each); final LSN `0/0405B368` on both with zero lag.
- **Status:** **PASS**.
- **Artifacts:** `rewind-divergence/report.md`,
  `rewind-divergence/commands-output.txt`.

## Verdict

The first pass recorded physical base backup, idempotent fail-closed WAL
archiving with demonstrated failure/recovery, and PITR by named restore point
and timestamp with the recorded invariants; its old-primary rejoin reported
`no rewind required`. The extended pass (17-T6, 17-T7) executed the logical
`pg_dump`/`pg_restore` backup/restore with verified schema/data/invariants and
genuine divergent-history `pg_rewind` reconciliation/rejoin. Documentation
corrections for PG19 privileges, `-R` conninfo, and replication-slot recreation
are applied. Off-site/encrypted/object-locked backup hardening (no object-storage
target) and production game-day RPO/RTO measurement remain outside this local
lab evidence.
