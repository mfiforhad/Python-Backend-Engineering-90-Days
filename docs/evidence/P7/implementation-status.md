# P7 operations harness and acceptance status

**Status date:** 2026-12-24

**Target system:** P4 SaaS (`capstones/p4-saas`)

**Acceptance contract:** `book/20-capstone-projects/05-projects-p6-and-p7.md` §E.2

**Evidence:** [runtime-evidence-2026-12-24.md](runtime-evidence-2026-12-24.md) and [config-validation-2026-12-24.txt](config-validation-2026-12-24.txt)

**Runtime evidence baseline:** `696490aa308983e82eb6d0d677b1907d80e5ef43`; changes/evidence committed at `a6a0ad8e880e57fbfc69c08944c0d57b1f1ebacd`.

## Implemented harness

- SLO definitions, Prometheus multi-window burn-rate rules with runbook annotations, Grafana dashboard provisioning, P4 RED metrics, OpenTelemetry FastAPI/SQLAlchemy traces, OTLP Collector and Jaeger on a private Docker monitoring network.
- Logical `pg_dump`/`pg_restore`, physical base backup/PITR, PostgreSQL 19 streaming failover/rejoin, JWT + DB password rotation, Redis outage, blue-green deploy/rollback and guarded forced-error scripts.
- Five-page operations report, incident postmortem, cost review, game-day plan with execution record, and reproducible templates.

## Acceptance matrix — executed local game day

| Requirement | Measured result | Status |
|---|---|---|
| SLOs and dashboards | Short local observation: 6,001 requests, 99.58 RPS, 0 failed, p95 34.88 ms; Prometheus total moved 98 → 6,152 with 6,000 project requests; Grafana dashboard/provisioning validated. No panel screenshot or 30-day window. | **EXECUTED — short local scope** |
| Alerts with runbooks | `P4FastBurnRate` critical/firing at `2026-12-22T02:41:33.548563913Z` (14.4x); `P4SlowBurnRate` warning/pending (6x); summary + runbook annotations present. | **PASS local** |
| Backup + PITR restore | Logical dump 2 s, restore/RTO 3 s, total 5 s, RPO 2.342 s, 18,899 bytes, checksum retained; PITR RTO 36 s, RPO 0.154 s, markers verified. Targets met. | **PASS local** |
| Failover drill | 78 s, rc 0; fence/promote/API-ready; rejoin 16 s, rc 0 (`pg_rewind`: no rewind required, rejoined as streaming standby). | **PASS local** |
| Secret rotation | 139 s, rc 0; old JWT 401; new login/token accepted; old DB password revoked; new DB password accepted through PgBouncer. | **PASS local** |
| Dependency outage | Redis outage ~8.2 s, rc 0; `/readyz` 500 during outage, 200 after; no cache/side-effect defect observed. Request 5xx/p95 and alert delay not captured. | **PASS local with gaps** |
| Incident postmortem | `docs/postmortem.md` completed for the controlled forced-error incident with actual alert timestamp/state; injection/cleanup timing gaps recorded. | **COMPLETED — controlled drill** |
| Cost review | `docs/cost-review.md`: actual local resource observations; no billable cloud deployment; USD 0.00 out-of-pocket provider spend; no invented price/unit economics. | **COMPLETED — local scope** |
| Five-page operations report | `docs/operations-report.md` written from actual measurements, with limits and sign-off gaps disclosed. | **COMPLETED** |
| Blue-green deployment/rollback | Deploy 72 s / rc 0; rollback 7 s / rc 0; failed-readiness guard left `api` active. | **PASS local** |

## Additional evidence-capture tooling (not yet executed)\n\n- Added `capstones/p7-operations/scripts/redis-outage-evidence.sh`. It requires an explicit disposable-lab guard and representative probe/readiness URLs; records UTC/epoch timestamps, request status and duration samples, Prometheus alert snapshots, Redis restart attempt and readiness recovery. The EXIT trap attempts to restart Redis and fails if readiness does not recover within 30 seconds.\n- The game-day plan now documents how to run and review the generated evidence. Until the script is executed and its output reviewed, the original request-level outage metrics and alert-delay gaps remain open. It does not retroactively change the earlier Redis outage result.\n\n## Verification and boundaries

- 2026-12-24 configuration validation passed for all 9 P7 scripts (`bash -n`), Grafana JSON, Prometheus config and 4 rules, OTel collector configs, P4/P6 Nginx configs, and P4/P5/P6/P7 Compose manifests.
- The docs-only head `c4d601958604f5c82745689d2bf1004d2fd821d3` passed all eight `pull_request` workflows. The new capture-tooling commits are later than that head and require a fresh exact-head CI run. Operational sign-off remains **WITHHELD** because independent review is outstanding and runtime evidence gaps remain.
- The P4 accepted load ran with OTel Collector/Jaeger stopped because of 3.68 GiB local VM contention; tracing was verified separately.
- No production system, production credentials, provider bill, offsite backup, or 30-day SLO window was involved. No dashboard panel screenshot was retained; alert detection/recovery timestamps are incomplete; request-level 5xx/p95 and alert-delay measurements during the Redis outage were not captured. Local evidence is not a production-readiness certification.

No P7 operational sign-off is claimed.
