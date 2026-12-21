# Technical Review and Acceptance Evidence

**Review date:** 2026-12-21  
**PR:** #2 — keep draft and unmerged  
**Review scope:** migrated lessons with production-sensitive examples in Chapters 15–20, the P4/P5 project specifications, and the relevant course hand-offs.

## Executive status

| Gate | Status | Evidence |
|---|---|---|
| Existing latest-head CI (before this review's corrective commits) | Passed | Documentation, SQLAlchemy, MFA atomicity, checkout integrity |
| Corrective technical review | Findings corrected in documentation | Commit history on this PR branch |
| Runtime execution of lab commands | **Executed** on local disposable PostgreSQL 19.0 containers for logical backup/restore, physical backup/WAL archiving/PITR, streaming replication, synchronous commit, fencing/promotion/failover, and both no-rewind-required rejoin and genuine divergent-history `pg_rewind` reconciliation/rejoin | [docs/evidence/chapter-16/](evidence/chapter-16/replication-report.md), [docs/evidence/chapter-17/](evidence/chapter-17/disaster-recovery-report.md) |
| Load-test execution | **Executed** on an isolated seeded Task API (Locust 50 users/3 min passed its p95 SLO; k6 100 iter/s ≈ 200 req/s **failed** on host/pool capacity; deliberate threshold break exited 99) | [docs/evidence/chapter-15/](evidence/chapter-15/performance-report.md) |
| Local CI-equivalent checks | Passed: docs validator (235 files), checkout 7 passed, MFA 5 passed, sqlalchemy-lab ruff/mypy/alembic/seed/pytest/demo all rc=0 | [docs/evidence/validation/local-ci-equivalent.txt](evidence/validation/local-ci-equivalent.txt), [runtime-acceptance-2026-12-21.txt](evidence/validation/runtime-acceptance-2026-12-21.txt) |
| Remote CI on evidence-bearing head `da0e38e...` | **Passed** | Four workflows completed successfully; run links recorded in PR #2 |
| Remote CI on logical-backup/divergence evidence head `e9d7d20...` | **Passed** | Eight runs (four workflows for push and pull_request) completed successfully; run links recorded in PR #2 |
| Capstone acceptance evidence | Not supplied | Repository contains project specifications and teaching material, not P4/P5/P6/P7 implementation artifacts or measured acceptance reports ([P4](evidence/P4/audit.md)–[P7](evidence/P7/audit.md)) |
| Final technical sign-off | **Withheld** | P4–P7 acceptance evidence absent; independent reviewer verification pending |

A documentation correction is not evidence that the corresponding production lab has executed successfully. The executed results below are local, disposable-container evidence; the k6 200 req/s SLO run failed and is recorded as failed, not relaxed.

## Corrective findings

### Chapter 15 — Performance and load testing

- Corrected the seed example to use the actual course SQLAlchemy `User` fields; removed non-existent `is_verified` and `role` constructor arguments.
- Replaced the invalid dummy password with a hash supplied by the application's configured password hasher.
- Changed the Locust example to use a dedicated short-lived bearer token instead of assuming a JSON login contract.
- Corrected the k6 arrival-rate arithmetic: the iteration contains two HTTP requests, so 100 iterations/second targets approximately 200 HTTP requests/second.
- Added explicit thresholds for failed checks and dropped iterations.
- Marked API routes as examples that must be verified against the learner's actual Task API.
- **Execution finding:** the reference Task API requires `owner_id` in `POST /api/v1/tasks`; the Locust/k6 examples were adapted and the lessons now note this contract requirement.
- **Execution result:** Locust 50 users/3 min against a 50,000-row dataset passed (4,126 requests, 0 failures, p95 240 ms); k6 at ≈200 req/s failed (96.43% failed, 8,340 dropped iterations, p95 24.32 s, exit 99) because the DB pool (10+20) exhausted and the shared host hit 100% CPU. The run is recorded as failed; a production SLO needs a separate generator host and tuned pool.

### Chapter 16 — Database scaling and HA

- Restricted the sample replication `pg_hba.conf` rule to a private replica subnet instead of `0.0.0.0/0`.
- Replaced password-on-command-line guidance with a protected `PGPASSFILE`.
- Added a replication slot and explicit application name to the sample base-backup command.
- Added byte-lag queries and clarified that synchronous commit `on` waits for flush, while `remote_apply` waits for replay.
- Corrected the failover drill so the old primary is fenced **before** promotion.
- **Execution finding (PostgreSQL 19.0):** `application_name=replica1` supplied to `pg_basebackup --dbname` is **not** propagated into the standby's `primary_conninfo`; the primary reports `walreceiver`, so `synchronous_standby_names='ANY 1 (replica1)'` never matches until `application_name=replica1` is added to `primary_conninfo`. Corrected in the replication and synchronous-replication lessons (and noted that `ANY 1` yields `sync_state=quorum`).
- **Execution result:** streaming replication, zero lag, sync-commit blocking, fenced promotion to timeline 2, split-brain rejection, and rejoin all executed on two PostgreSQL 19.0 containers. Evidence: [docs/evidence/chapter-16/](evidence/chapter-16/replication-report.md).

### Chapter 17 — Disaster recovery

- Standardized the base-backup lab on plain format so the restore steps can copy the data directory directly; PostgreSQL 19 also supports verifying tar-format backups.
- Corrected the verification target to the actual backup directory, not a guessed manifest filename. PostgreSQL 19's verifier accepts a plain or tar backup and checks its `backup_manifest`; a successful verification still does not replace a test restore.
- Made the PITR restore procedure explicit: same major version, fresh empty data directory, restore files, configure recovery, create `recovery.signal`, then start.
- Made the archive command safe for an already-present identical segment and fail closed on a conflicting segment.
- Clarified that `archive_timeout` requests a segment switch but does not guarantee an RPO.
- Added the `pg_rewind` prerequisites: stopped target, same major version, checksums or `wal_log_hints`, `full_page_writes`, retained common WAL/timeline history, least-privilege source grants, archive WAL retrieval, and generated standby configuration.
- **Execution finding (PostgreSQL 19.0):** the least-privilege `rewind_user` grants in the lesson were incomplete (`permission denied for function pg_read_binary_file`); PostgreSQL 19's `pg_rewind` also calls `pg_read_binary_file(text)`, `(text, boolean)`, and `(text, bigint, bigint)`, plus `pg_stat_file(text)`/`pg_ls_dir(text)`. Function `EXECUTE` grants are per-database, so they must be applied in the database named by `--source-server` (`postgres`), not the application database. Also, `pg_rewind -R` writes the source user (`rewind_user`, no REPLICATION) into `primary_conninfo`; it must be replaced with the replication role and an explicit `application_name` before starting. All three corrections are now in the rejoin lesson.
- **Execution result:** base backup verified, idempotent fail-closed archiving with failure injection/recovery, PITR by named restore point and timestamp (ready in ~4 s, correct invariants), and `pg_rewind` rejoin executed on PostgreSQL 19.0. The initial rejoin reported "no rewind required" because the old primary was fenced before divergent writes; a follow-up drill (17-T7) created a genuine divergent write, and `pg_rewind` reported divergence at `0/04050D88`, copied 54,152 kB of changed blocks, and `Done!`, after which the old primary rejoined as a streaming standby on timeline 2 with the divergent row removed. The follow-up also confirmed that `-R` does not create replication slots on the promoted primary (slots are not copied by base backup), so `primary_slot_name` requires a new slot there. Evidence: [docs/evidence/chapter-17/](evidence/chapter-17/disaster-recovery-report.md).

### Chapter 18 — Advanced architecture

- Corrected domain-event dataclass defaults to use `default_factory`, producing a fresh UUID and timestamp for each event.
- Made event-specific identifiers required rather than defaulting them to `None`.
- Executed the corrected Python dataclass example locally; independent event IDs and timezone-aware timestamps passed.

### P4/P5 project specifications

- Extended P4 RLS guidance to every tenant-owned table (users, projects, usage events, and audit log), with both `USING` and `WITH CHECK` and `FORCE ROW LEVEL SECURITY`.
- Corrected parameterized tenant context guidance to use transaction-local `set_config(..., true)`, rather than an invalid bind placeholder in `SET LOCAL`.
- Updated P4/P5 links to the topic-based chapter landing pages.
- Corrected P5 outbox acceptance language: `FOR UPDATE SKIP LOCKED` prevents concurrent claims, but the relay remains at-least-once if it crashes after broker acknowledgement and before the database commit. Consumer deduplication is mandatory.

## Technical references

- [PostgreSQL 19 — pg_basebackup](https://www.postgresql.org/docs/19/app-pgbasebackup.html)
- [PostgreSQL 19 — pg_verifybackup](https://www.postgresql.org/docs/19/app-pgverifybackup.html)
- [PostgreSQL 19 — pg_rewind](https://www.postgresql.org/docs/19/app-pgrewind.html)
- [PostgreSQL 19 — WAL configuration](https://www.postgresql.org/docs/19/runtime-config-wal.html)

## Runtime lab execution record

Executed on 2026-12-21 with Docker Desktop available, against disposable
PostgreSQL 19.0 containers and an isolated local Task API. Sanitized outputs and
exact commands are in the evidence reports linked below.

| Lab | Runtime used | Status |
|---|---|---|
| PostgreSQL logical backup and restore (`pg_dump`/`pg_restore`) | PostgreSQL 19.0 source and fresh restore cluster | **Executed — PASS** (custom dump 10,681 bytes, 31 TOC entries; fresh `pg_restore --exit-on-error`; schema, 33 constraints, 9 indexes, counts, invariants, all 4 table digests, sequences and write/read verified) |
| Physical base backup and WAL archiving | PostgreSQL 19.0 primary, disposable archive/backup volumes | **Executed — PASS** (47 MB backup verified; idempotent fail-closed archive; chmod failure injection `failed_count` 4→7 then recovery `archived_count` 5→7) |
| PITR to timestamp and named restore point | Disposable restore instances plus complete WAL archive | **Executed — PASS** (both ready in ~4 s, correct before/after invariants) |
| Physical streaming replication and lag measurement | Two PostgreSQL 19.0 nodes on an isolated network | **Executed — PASS** (streaming, active slot, 0 lag, row propagated) |
| Fencing, promotion, and failover | Two nodes; container-stop fencing | **Executed — PASS** (fenced before promotion, timeline 2, split-brain write rejected) |
| Old-primary rejoin after fencing (17-T5) | Same-major-version cluster with rewind prerequisites | **Executed — PARTIAL for this run** (rejoined, streamed, 10 rows; `pg_rewind` reported `no rewind required`, so divergent-history reconciliation was not tested in this drill) |
| Genuine divergent-history rewind and rejoin (17-T7) | Same-major-version cluster with controlled divergent writes | **Executed — PASS** after correcting PG19 grants and `-R` conninfo (diverged at `0/04050D88`, 54,152 kB copied, replayed timeline 2 streaming, new-primary marker present, divergent marker absent, 0 lag; new slot `standby_a` created on the new primary) |
| Load tests | Isolated seeded local Task API (50,000 tasks), Locust 2.48.0, k6 v2.4.0 | **Executed — Locust PASS; k6 ≈200 req/s FAILED on capacity** (recorded as failed; baseline and threshold-break runs also captured) |

Follow-up execution baseline (2026-12-21, `da0e38e5c55a4182e8c971570e356b143fe0123d`; evidence commit `e9d7d20...`; final validated PR head `25b7f32580258dca001d4b6f1045bd278d5577b7`):
logical backup/restore evidence is in
[docs/evidence/chapter-17/logical-backup/report.md](evidence/chapter-17/logical-backup/report.md)
and genuine divergent-history rewind/rejoin evidence is in
[docs/evidence/chapter-17/rewind-divergence/report.md](evidence/chapter-17/rewind-divergence/report.md).
Off-site/encrypted/object-locked backup hardening was not run (no object-storage
target).

Execution limitations: the load generator, API server, PostgreSQL, and Redis
shared one Windows Docker Desktop host; the k6 run was therefore capacity-bound
(host CPU 100%, DB pool 10+20 exhausted) and no production throughput claim is
made. The local CI-equivalent checks (docs validator; checkout 7 passed; MFA 5
passed; sqlalchemy-lab ruff/mypy/alembic/seed/pytest/demo) passed and are
recorded in [docs/evidence/validation/local-ci-equivalent.txt](evidence/validation/local-ci-equivalent.txt);
remote GitHub Actions on final head `25b7f32580258dca001d4b6f1045bd278d5577b7` passed all four workflows for both `push` and `pull_request` (8/8 successful runs). Running commands
against a production database is not an acceptable substitute for disposal
infrastructure.

## Capstone acceptance evidence audit

The repository currently contains P4 and P5 project specifications and Chapter 20 teaching material. The tree contains no P4/P5 implementation workspace, no P6/P7 implementation artifacts, and no measured acceptance reports. Therefore, the acceptance criteria below are **defined but not demonstrated**.

### P4 — Scalable multi-tenant SaaS

| Milestone | Required evidence | Status |
|---|---|---|
| M1 tenant isolation | Two-tenant cross-ID tests, raw SQL RLS tests, policy-removal negative test | Not supplied |
| M2 RBAC and limits | Role matrix, 429/Retry-After test, noisy-neighbour isolation test | Not supplied |
| M3 cache/pool/replica | Injected replica-lag read-your-writes test, tenant cache-key isolation test | Not supplied |
| M4 jobs/audit/metering | Replayed-job idempotency test and audit/metering evidence | Not supplied |
| M5 observability | Dashboard, trace, load-triggered alert and burn-rate evidence | Not supplied |
| M6 load/DR/deploy | Reproducible load report, measured RTO/RPO, failover and rollback evidence | Not supplied |

### P5 — Distributed order processing

| Milestone | Required evidence | Status |
|---|---|---|
| M1 contracts | Service skeletons and event contract tests | Not supplied |
| M2 outbox | Crash-after-commit recovery and relay/duplicate-delivery tests | Not supplied |
| M3 idempotency | Duplicate message tests proving one charge and one reservation | Not supplied |
| M4 saga | Injected OutOfStock, refund-once, terminal-state evidence | Not supplied |
| M5 DLQ/tracing | Poison-message DLQ, replay evidence, trace across services | Not supplied |
| M6 failure handling | Consumer-kill test, incident runbook, successful drill record | Not supplied |

### P6/P7

- P6 requires a measured 10K+ RPS design/load report, abuse/SSRF controls, and an operations runbook; no implementation or load report is present.
- P7 requires an SLO dashboard, alert/runbook evidence, measured PITR and failover drills, secret rotation, dependency-outage simulation, postmortem, and cost review; no game-day evidence is present.

Detailed per-project audits: [P4](evidence/P4/audit.md), [P5](evidence/P5/audit.md), [P6](evidence/P6/audit.md), [P7](evidence/P7/audit.md). The Chapter 16/17 lab drills prove the backup/PITR/failover *techniques* run on PostgreSQL 19, but they are not P7 game-day evidence for a production system. The local checkout and MFA tests pass, but they do not demonstrate P4/P5 acceptance criteria.

## Required closure before sign-off

1. **Done for logical backup/restore, physical backup, PITR, replication, fencing, promotion, genuine divergent-history rewind, and rejoin** — results in `docs/evidence/chapter-16/` and `docs/evidence/chapter-17/` (including `logical-backup/` and `rewind-divergence/`). Off-site/encrypted/object-locked backup hardening was not run (no object-storage target) and is outside this local lab evidence.
2. **Done** — Locust and k6 results in `docs/evidence/chapter-15/performance-report.md`. The k6 ≈200 req/s run failed on capacity and is recorded as failed; the SLO is not established in this single-host environment.
3. Supply the P4/P5/P6/P7 implementation artifacts and evidence listed above, or explicitly narrow the PR's scope so the project specifications are not represented as completed capstones. **Open** — not supplied.
4. **Done** — all four GitHub Actions workflows passed for both `push` and `pull_request` (8/8) on the final PR head `25b7f32580258dca001d4b6f1045bd278d5577b7`; run links are in PR #2.
5. Have a reviewer verify the evidence and record the final sign-off. **Open**.

**Decision:** structural migration and runtime lab execution are complete for the executed scope, but final technical sign-off remains **withheld** because P4–P7 acceptance evidence is not supplied and independent reviewer verification is pending. Keep PR #2 draft and unmerged until the remaining items are supplied and verified.
