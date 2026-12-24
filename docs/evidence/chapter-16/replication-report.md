# Chapter 16 — Replication and high-availability execution report

**Test date:** 2026-12-21 (UTC 2026-12-20)
**Commit under test:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
**Environment:** two PostgreSQL 19.0 containers (`lab_pg_primary`,
`lab_pg_standby`) on isolated Docker network `pg_lab_net` (172.22.0.0/16).

## Test IDs and results

### 16-T1 — Streaming replication and lag

- **Acceptance criterion:** Configure a primary and standby; confirm streaming
  state, slot usage, and zero replay lag; propagate a row.
- **Configuration:** `wal_level=replica`, `max_wal_senders=10`,
  `max_replication_slots=10`, `hot_standby=on`, `full_page_writes=on`,
  `wal_log_hints=on`. Least-privilege role `replicator` (REPLICATION, not
  superuser); `pg_hba` restricted to the lab subnet. Standby built with
  `pg_basebackup --format=plain --wal-method=stream -R --create-slot
  --slot=replica1`.
- **Actual result:** `pg_stat_replication` `state=streaming`; slot `replica1`
  active with `retained_wal=0`; `pg_stat_wal_receiver` streaming; standby
  `pg_is_in_recovery=t`; replay lag 0; inserted row `hello-replica` present on
  the standby.
- **Expected result:** streaming, active slot, zero lag, data visible.
- **Status:** **PASS**.
- **Artifacts:** `replication/streaming-replication.txt`.
- **Finding (Medium):** `application_name=replica1` passed on the
  `pg_basebackup` command line is **not** written into the standby's
  `primary_conninfo`, so the primary initially saw `application_name=walreceiver`.
  `synchronous_standby_names='ANY 1 (replica1)'` would never match until
  `application_name=replica1` is added to `primary_conninfo`. Fixed in the lab by
  editing `postgresql.auto.conf` and reloading.

### 16-T2 — Synchronous vs asynchronous commit

- **Acceptance criterion:** Enable synchronous replication; show commits block
  while the standby is unavailable and complete when it returns; compare with
  async.
- **Actual result:** With `synchronous_standby_names='ANY 1 (replica1)'` and
  `synchronous_commit=on`, `sync_state=quorum`. With the standby stopped, an
  insert did not return (client `timeout` rc=124) and the row was not visible.
  After the standby returned, previously blocked inserts committed (rows 3, 5,
  7, 8). Resetting `synchronous_standby_names=''` returned `sync_state=async`.
- **Expected result:** sync commit waits for the standby; async does not.
- **Status:** **PASS**.
- **Artifacts:** `replication/synchronous-vs-asynchronous.txt`.
- **Note:** `ANY 1 (...)` reports `sync_state=quorum` (quorum sync), which is the
  expected PostgreSQL behaviour.

### 16-T3 — Fencing, promotion, and split-brain prevention

- **Acceptance criterion:** Fence the old primary before promotion; promote the
  standby; reject writes on the fenced old primary; keep data consistent.
- **Actual result:** Pre-failover LSN `0/090000E8`, 9 rows. Old primary stopped
  (`Exited (0)`); a write attempt against it failed (`container is not running`).
  `pg_promote(true,10)` returned `t`; new primary `pg_is_in_recovery=f`,
  `timeline_id=2`; `post-failover-write` accepted (10 rows). A split-brain write
  against the fenced old primary was rejected.
- **Expected result:** no writes on the fenced node; promotion succeeds; new
  primary accepts writes on a new timeline.
- **Status:** **PASS**.
- **Artifacts:** `failover/failover-drill.txt`, `failover/post-rejoin.txt`.
- **Caveat:** Container stop is a lab fencing mechanism. Production needs
  STONITH/network isolation/provider credential revocation plus consensus
  leadership, as the lesson states.

### 16-T4 — Rejoin the old primary

- **Acceptance criterion:** Rejoin the old primary as a standby without data
  loss.
- **Actual result:** `pg_rewind` reported "servers diverged at WAL location
  0/0A0000A8 on timeline 1; no rewind required" (old primary was fenced before
  divergent writes). After rewriting `primary_conninfo` to the replication role
  and starting, the old primary was `pg_is_in_recovery=t`, streamed as
  `replica1`, and held all 10 rows including `post-failover-write`.
- **Status:** **PARTIAL for this drill — rejoin verified, divergent-history reconciliation not exercised.** The command reported `no rewind required`, so this run did not prove divergent writes are discarded; the separate controlled drill 17-T7 (`../chapter-17/rewind-divergence/report.md`) verified divergent-history `pg_rewind` reconciliation.
- **Artifacts:** `failover/post-rejoin.txt`,
  `../chapter-17/rewind/pg-rewind-rejoin.txt`.

## Verdict

Chapter 16's streaming replication, sync/async behaviour, fencing, and promotion
were executed on PostgreSQL 19. The former primary rejoined and streamed; the
`pg_rewind` command in that run reported `no rewind required`. The separate
controlled divergent-history drill 17-T7 verified `pg_rewind` reconciliation
(`../chapter-17/rewind-divergence/report.md`). Documentation corrections cover
`application_name` propagation and rewind-user privileges/conninfo.
