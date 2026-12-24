# Execution evidence index

This directory holds sanitized, reproducible evidence for the runtime labs and
the capstone acceptance audit for PR #2.

- **Course repo HEAD at start of execution (first pass):** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
- **Evidence-bearing commit (first pass):** `da0e38e5c55a4182e8c971570e356b143fe0123d` (contains the committed reports and lesson corrections; not the execution baseline).
- **Extended pass execution baseline:** `da0e38e5c55a4182e8c971570e356b143fe0123d` (clean working tree at execution).
- **Evidence commit:** `e9d7d20` (adds the 17-T6/17-T7 reports and supporting outputs).
- **Final course-runtime evidence head:** `25b7f32580258dca001d4b6f1045bd278d5577b7`.
- **Current PR head at last verified check:** `c32a2fa6c19e6c76a6af92898a0e9671183328d2` (later evidence-documentation commits follow this code-bearing head).
- **Local HEAD at start of extended P4–P7 evidence pass:** `696490aa308983e82eb6d0d677b1907d80e5ef43` (`docs/topic-based-curriculum-structure`). The P4–P7 fixes and evidence below are **uncommitted working-tree changes** on top of that HEAD; no push/PR update was performed.
- **Latest code-bearing capstone head with CI evidence:** `c32a2fa6c19e6c76a6af92898a0e9671183328d2`. All eight pull-request workflows passed on that exact commit: `50833585832` documentation quality, `50833585864` SQLAlchemy lab, `50833585799` security atomicity, `50833585801` checkout integrity, `50833585815` P4 acceptance, `50833585745` P5 acceptance, `50833585889` P6 acceptance, and `50833585760` P7 operations configuration. Later local edits are not covered by that run.
- **Branch:** `docs/topic-based-curriculum-structure`
- **Date:** 2026-12-24 (extended local P4–P7 runtime pass; earlier chapter lab evidence dated 2026-12-20–21)
- **Runtime:** local Docker Desktop on Windows Git Bash; 8 CPUs / 3.68 GiB Docker VM (Python 3.13.7, uv 0.12.7, Docker 29.8.2, Compose 5.5.1, PostgreSQL 19, Redis 8, Locust 2.48.0, k6 container).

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
| P4 M1–M6 local runtime | **PASS local** — 7 tests pass in 17.04 s, ruff and mypy clean; 100-RPS load 99.58 RPS, 0 failed, p95 34.88 ms; API→DB Jaeger trace; burn-rate alert firing; logical/PITR restore, failover/rejoin, rotation, Redis outage, blue-green and guard drills measured | [P4/runtime-evidence-2026-12-24.md](P4/runtime-evidence-2026-12-24.md) |
| P5 M1–M6 local runtime | **PASS local** — 9 tests/ruff clean; happy/out-of-stock/poison DLQ and replay, worker-kill recovery, Jaeger tracing, Prometheus dead-letter alert; measured end-to-end 1.42 orders/s on local VM (100 orders all confirmed) | [P5/runtime-evidence-2026-12-23.md](P5/runtime-evidence-2026-12-23.md) |
| P6 functional/edge runtime | **PASS local** — 7 tests/ruff clean; cache/expiry/TTL, concurrency, SSRF guard and analytics parity verified; managed CDN/Redis Cluster not built | [P6/runtime-2026-12-23.md](P6/runtime-2026-12-23.md) |
| P6 10K+ RPS load | **FAIL** — 230,480 requests at 2,558.17 req/s, 89.45% failures, p95 7.38 s, 369,548 dropped iterations, exit 99; shared 3.68 GiB VM | [P6/load-report-2026-12-23.md](P6/load-report-2026-12-23.md) |
| P7 local game day | **EXECUTED — sign-off withheld** — SLO/dashboard validation and short load; backup/PITR, failover/rejoin, rotation, Redis outage, blue-green and alert drills measured; postmortem, cost review and five-page report completed with disclosed gaps; independent review and final CI pending | [P7/runtime-evidence-2026-12-24.md](P7/runtime-evidence-2026-12-24.md) |

## What was NOT executed (and why)

- Off-site/encrypted/object-locked backup (Ch.17 backup-hardening lab): not run;
  no cloud object storage or HSM/KMS target was available. P7 restore drills were local-volume only.
- Chapter 16/17 local-lab partitioning, sharding and CQRS read-model exercises were not run in this pass. PgBouncer was exercised in the P4 runtime rather than as a standalone chapter lab.
- P6 managed CDN, production Redis Cluster and an independent load generator were not available; the unchanged 10K-RPS k6 run failed on the shared 3.68 GiB VM and is reported as **FAIL**, not waived.
- P4–P7 are locally executed but not production-certified; remaining gaps and exact measurements are in each P4–P7 evidence report. Final working-tree code has not been committed or re-run in CI, and no independent reviewer has signed off.

## Reproducing the full output

The reports list exact commands. Raw container logs were intentionally not
committed where large; the committed excerpts identify the command that
regenerates them. All lab objects were disposable containers/volumes created
from the public `postgres:19` image.

## CI and remaining acceptance gates (2026-12-24)

All eight pull-request workflows last passed on code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`; exact run IDs are listed above. The local P4–P7 runtime pass started from `696490aa308983e82eb6d0d677b1907d80e5ef43` and added uncommitted fixes and evidence. Local final checks: P4 7 tests passed + ruff and mypy clean; P5 9 tests passed + ruff clean; P6 7 tests passed + ruff clean; P7 configuration validation passed. These local results do not replace an exact-head CI run.

Overall P4–P7 technical sign-off is **WITHHELD**: P6 10K-RPS load is FAIL, final changes have not been committed/re-run in CI, P7 independent review is missing, and production-only prerequisites/gaps are disclosed in the individual reports. Within the local runtime scope, P4 and P5 M1–M6 and P6 functional/edge behavior passed; P7 game day was executed with named evidence gaps.
