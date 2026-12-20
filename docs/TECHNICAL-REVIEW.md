# Technical Review and Acceptance Evidence

**Review date:** 2026-12-21  
**PR:** #2 — keep draft and unmerged  
**Review scope:** migrated lessons with production-sensitive examples in Chapters 15–20, the P4/P5 project specifications, and the relevant course hand-offs.

## Executive status

| Gate | Status | Evidence |
|---|---|---|
| Existing latest-head CI (before this review's corrective commits) | Passed | Documentation, SQLAlchemy, MFA atomicity, checkout integrity |
| Corrective technical review | In progress; findings below corrected in documentation | Commit history on this PR branch |
| PostgreSQL backup/PITR/replication/failover execution | Not run | This execution environment has no Docker, PostgreSQL client/server utilities, or container runtime |
| Load-test execution | Not run | k6 and Locust are unavailable; no isolated Task API load-test target is provisioned |
| Capstone acceptance evidence | Not supplied | Repository contains project specifications and teaching material, not P4/P5/P6/P7 implementation artifacts or measured acceptance reports |
| Final technical sign-off | **Withheld** | Runtime lab and capstone evidence are required |

A documentation correction is not evidence that the corresponding production lab has executed successfully.

## Corrective findings

### Chapter 15 — Performance and load testing

- Corrected the seed example to use the actual course SQLAlchemy `User` fields; removed non-existent `is_verified` and `role` constructor arguments.
- Replaced the invalid dummy password with a hash supplied by the application's configured password hasher.
- Changed the Locust example to use a dedicated short-lived bearer token instead of assuming a JSON login contract.
- Corrected the k6 arrival-rate arithmetic: the iteration contains two HTTP requests, so 100 iterations/second targets approximately 200 HTTP requests/second.
- Added explicit thresholds for failed checks and dropped iterations.
- Marked API routes as examples that must be verified against the learner's actual Task API.

### Chapter 16 — Database scaling and HA

- Restricted the sample replication `pg_hba.conf` rule to a private replica subnet instead of `0.0.0.0/0`.
- Replaced password-on-command-line guidance with a protected `PGPASSFILE`.
- Added a replication slot and explicit application name to the sample base-backup command.
- Added byte-lag queries and clarified that synchronous commit `on` waits for flush, while `remote_apply` waits for replay.
- Corrected the failover drill so the old primary is fenced **before** promotion.

### Chapter 17 — Disaster recovery

- Standardized the base-backup lab on plain format so the restore steps can copy the data directory directly; PostgreSQL 19 also supports verifying tar-format backups.
- Corrected the verification target to the actual backup directory, not a guessed manifest filename. PostgreSQL 19's verifier accepts a plain or tar backup and checks its `backup_manifest`; a successful verification still does not replace a test restore.
- Made the PITR restore procedure explicit: same major version, fresh empty data directory, restore files, configure recovery, create `recovery.signal`, then start.
- Made the archive command safe for an already-present identical segment and fail closed on a conflicting segment.
- Clarified that `archive_timeout` requests a segment switch but does not guarantee an RPO.
- Added the `pg_rewind` prerequisites: stopped target, same major version, checksums or `wal_log_hints`, `full_page_writes`, retained common WAL/timeline history, least-privilege source grants, archive WAL retrieval, and generated standby configuration.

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

The following commands and exercises remain **NOT RUN** in this environment:

| Lab | Required runtime | Status |
|---|---|---|
| PostgreSQL logical backup and restore (`pg_dump`/`pg_restore`) | PostgreSQL server and client utilities | Not run |
| Physical base backup and WAL archiving | PostgreSQL primary, durable archive volume | Not run |
| PITR to timestamp and named restore point | Disposable restore instance plus complete WAL archive | Not run |
| Physical streaming replication and lag measurement | Two PostgreSQL nodes | Not run |
| Fencing, promotion, and failover | Two nodes plus a reliable fencing mechanism | Not run |
| Old-primary rewind and rejoin | Same-major-version PostgreSQL cluster with rewind prerequisites | Not run |
| Load tests | Dedicated Task API, realistic isolated dataset, k6/Locust | Not run |

The current execution container has no Docker/Podman, PostgreSQL server/client utilities (`psql`, `pg_dump`, `pg_basebackup`, `pg_ctl`), k6, or Locust. An attempt to clone the repository into the execution container also failed because outbound DNS/network access is unavailable. Running these commands against a production database is not an acceptable substitute.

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

## Required closure before sign-off

1. Run the PostgreSQL logical/physical backup, PITR, replication, fencing, promotion, rewind, and rejoin labs on disposable PostgreSQL 19 infrastructure. Attach command output and measured RPO/RTO.
2. Run the Locust and k6 scenarios against an isolated, seeded Task API. Record commit SHA, dataset, machine, load model, three-run median, p50/p95/p99, errors, dropped iterations, and saturation.
3. Supply the P4/P5/P6/P7 implementation artifacts and evidence listed above, or explicitly narrow the PR's scope so the project specifications are not represented as completed capstones.
4. Re-run and inspect all required GitHub Actions on the final PR head.
5. Have a reviewer verify the evidence and record the final sign-off.

**Decision:** structural migration is complete, but final technical sign-off is withheld. Keep PR #2 draft and unmerged until the runtime and capstone evidence is supplied and verified.
