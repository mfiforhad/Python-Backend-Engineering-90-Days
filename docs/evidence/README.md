# Execution evidence index

This directory holds sanitized, reproducible evidence for the runtime labs and
the capstone acceptance audit for PR #2.

- **Course repo HEAD at start of execution (first pass):** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
- **Evidence-bearing commit (first pass):** `da0e38e5c55a4182e8c971570e356b143fe0123d` (contains the committed reports and lesson corrections; not the execution baseline).
- **Extended pass execution baseline:** `da0e38e5c55a4182e8c971570e356b143fe0123d` (clean working tree at execution).
- **Evidence commit:** `e9d7d20` (adds the 17-T6/17-T7 reports and supporting outputs).
- **Final validated PR head:** `25b7f32580258dca001d4b6f1045bd278d5577b7`.
- **Branch:** `docs/topic-based-curriculum-structure`
- **Date:** 2026-12-21 (lab timestamps UTC 2026-12-20–21)
- **Runtime:** local Docker Desktop (PostgreSQL 19.0, Redis 7, Locust 2.48.0, k6 v2.4.0)

## What was actually executed

| Area | Status | Report |
|---|---|---|
| Environment inventory | Done | [environment/environment-report.md](environment/environment-report.md) |
| Ch.15 Locust closed-model load test | Done (passed) | [chapter-15/performance-report.md](chapter-15/performance-report.md) |
| Ch.15 k6 open-model load test | Done (thresholds failed; cause analysed) | [chapter-15/performance-report.md](chapter-15/performance-report.md) |
| Ch.16 streaming replication + lag | Done | [chapter-16/replication-report.md](chapter-16/replication-report.md) |
| Ch.16 synchronous vs async | Done | [chapter-16/replication-report.md](chapter-16/replication-report.md) |
| Ch.16 fencing + promotion + failover | Done | [chapter-16/replication-report.md](chapter-16/replication-report.md) |
| Ch.17 physical backup + verify | Done | [chapter-17/disaster-recovery-report.md](chapter-17/disaster-recovery-report.md) |
| Ch.17 WAL archiving + failure injection | Done | [chapter-17/disaster-recovery-report.md](chapter-17/disaster-recovery-report.md) |
| Ch.17 PITR (named point + timestamp) | Done | [chapter-17/disaster-recovery-report.md](chapter-17/disaster-recovery-report.md) |
| Ch.17 pg_rewind rejoin after fencing (17-T5) | Partial for that run: rejoin verified; divergence reconciliation not demonstrated (`no rewind required`) | [chapter-17/disaster-recovery-report.md](chapter-17/disaster-recovery-report.md) |
| Ch.17 logical backup + restore (17-T6) | Done (PASS) | [chapter-17/logical-backup/report.md](chapter-17/logical-backup/report.md) |
| Ch.17 genuine divergent-history pg_rewind + rejoin (17-T7) | Done (PASS) | [chapter-17/rewind-divergence/report.md](chapter-17/rewind-divergence/report.md) |
| Ch.18 domain-event dataclass example | Done | [chapter-18/verify_domain_events.py](chapter-18/verify_domain_events.py) |
| P4/P5/P6/P7 capstone acceptance | Not supplied (specs only) | [P4/audit.md](P4/audit.md) … [P7/audit.md](P7/audit.md) |

## What was NOT executed (and why)

- Off-site/encrypted/object-locked backup (Ch.17 backup-hardening lab): not run;
  no cloud object storage or HSM/KMS target was available.
- PgBouncer, partitioning, sharding, CQRS read-model labs (Ch.16 exercises):
  not run in this pass.
- P4/P5/P6/P7 capstones: the repository contains specifications and teaching
  material, not runnable P4–P7 services, so their acceptance criteria cannot be
  demonstrated from this tree.

## Reproducing the full output

The reports list exact commands. Raw container logs were intentionally not
committed where large; the committed excerpts identify the command that
regenerates them. All lab objects were disposable containers/volumes created
from the public `postgres:19` image.

## Final-head CI verification (2026-12-21)

All four GitHub Actions workflows passed on final PR head `25b7f32580258dca001d4b6f1045bd278d5577b7` for both `push` and `pull_request` (8/8 runs). Exact run links are maintained in PR #2. This remote CI result is separate from the local runtime evidence above.
