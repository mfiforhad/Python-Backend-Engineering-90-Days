# Execution evidence index

This directory holds sanitized, reproducible evidence for the runtime labs and
the capstone acceptance audit for PR #2.

- **Course repo HEAD at start of execution:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
- **Evidence-bearing commit:** `da0e38e5c55a4182e8c971570e356b143fe0123d` (contains the committed reports and lesson corrections; not the execution baseline).
- **Branch:** `docs/topic-based-curriculum-structure`
- **Date:** 2026-12-21 (lab timestamps UTC 2026-12-20)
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
| Ch.17 pg_rewind rejoin | Partial: rejoin verified; divergence reconciliation not demonstrated (`no rewind required`) | [chapter-17/disaster-recovery-report.md](chapter-17/disaster-recovery-report.md) |
| Ch.18 domain-event dataclass example | Done | [chapter-18/verify_domain_events.py](chapter-18/verify_domain_events.py) |
| P4/P5/P6/P7 capstone acceptance | Not supplied (specs only) | [P4/audit.md](P4/audit.md) … [P7/audit.md](P7/audit.md) |

## What was NOT executed (and why)

- Controlled divergent-history `pg_rewind` reconciliation: not run; the executed rejoin reported `no rewind required` because the old primary had no divergent writes.

- PostgreSQL **logical** `pg_dump`/`pg_restore` lab: not run in this pass.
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
