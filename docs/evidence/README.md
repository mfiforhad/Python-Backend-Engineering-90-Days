# Execution evidence index

This directory holds sanitized, reproducible evidence for the runtime labs and
the capstone acceptance audit for PR #2.

- **Course repo HEAD at start of execution (first pass):** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
- **Evidence-bearing commit (first pass):** `da0e38e5c55a4182e8c971570e356b143fe0123d` (contains the committed reports and lesson corrections; not the execution baseline).
- **Extended pass execution baseline:** `da0e38e5c55a4182e8c971570e356b143fe0123d` (clean working tree at execution).
- **Evidence commit:** `e9d7d20` (adds the 17-T6/17-T7 reports and supporting outputs).
- **Final course-runtime evidence head:** `25b7f32580258dca001d4b6f1045bd278d5577b7`.
- **Current PR head at last verified check:** `c32a2fa6c19e6c76a6af92898a0e9671183328d2` (later evidence-documentation commits follow this code-bearing head).
- **Latest code-bearing capstone head:** `3418754f1593db5a5dfc84d6923287a429d312cd`.
- **Final code-bearing CI head:** `c32a2fa6c19e6c76a6af92898a0e9671183328d2`. All eight pull-request workflows passed on this exact commit: `50833585832` documentation quality, `50833585864` SQLAlchemy lab, `50833585799` security atomicity, `50833585801` checkout integrity, `50833585815` P4 acceptance, `50833585745` P5 acceptance, `50833585889` P6 acceptance, and `50833585760` P7 operations configuration. The individual P4/P5/P6/P7 job steps were inspected. Later evidence-documentation commits update status records only; CI results above apply to the code-bearing head, not arbitrary later code changes.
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
| P4 M1–M5 acceptance | Passed on the code-bearing CI head with PostgreSQL 19 and Redis 8 | [P4/implementation-status.md](P4/implementation-status.md) |
| P4 M3–M6 | M1–M5 CI passed; measured replica/load/DR/observability drills and M6 remain pending | [P4/implementation-status.md](P4/implementation-status.md) |
| P5 M1–M4 | P5 acceptance workflow passed, including contracts, outbox, idempotency and saga tests | [P5/implementation-status.md](P5/implementation-status.md) |
| P5 M5/M6 | RabbitMQ publisher, poison DLQ/replay, trace propagation, consumer-restart test and per-consumer Prometheus metrics added; Jaeger capture, full worker-driven saga and measured process-kill/throughput drills pending | [P5/implementation-status.md](P5/implementation-status.md) |
| P6 | P6 acceptance workflow passed; edge runtime verification and actual 10K+ RPS report pending | [P6/implementation-status.md](P6/implementation-status.md) |
| P7 | Configuration-validation workflow passed; all game-day measurements, postmortem, cost review and five-page report pending | [P7/implementation-status.md](P7/implementation-status.md) |

## What was NOT executed (and why)

- Off-site/encrypted/object-locked backup (Ch.17 backup-hardening lab): not run;
  no cloud object storage or HSM/KMS target was available.
- PgBouncer, partitioning, sharding, CQRS read-model labs (Ch.16 exercises):
  not run in this pass.
- P4 M3–M6 measured acceptance, P5 live RabbitMQ end-to-end failure drills, P6 10K+ RPS measurement, and all P7 game-day measurements remain unexecuted. Implementation and test harnesses are now in capstones/; do not equate source presence with acceptance.

## Reproducing the full output

The reports list exact commands. Raw container logs were intentionally not
committed where large; the committed excerpts identify the command that
regenerates them. All lab objects were disposable containers/volumes created
from the public `postgres:19` image.

## Final-head CI verification (2026-12-21)

All eight pull-request workflows passed on code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`; exact run IDs and job scopes are recorded above. Subsequent commits in this evidence-documentation update do not alter capstone application code. Runtime acceptance gaps listed above remain open; no P4–P7 overall sign-off is claimed.
