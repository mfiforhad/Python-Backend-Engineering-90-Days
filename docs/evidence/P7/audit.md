# P7 — Production hardening and game day: acceptance audit

**Audit date:** 2026-12-24

**Base commit:** `696490aa308983e82eb6d0d677b1907d80e5ef43` plus uncommitted P4–P7 changes.

**Spec:** `book/20-capstone-projects/05-projects-p6-and-p7.md` §E.2

**Verdict:** **LOCAL GAME DAY EXECUTED — operational sign-off WITHHELD pending independent review and final exact-head CI.** No production-readiness claim.

## Required checklist and evidence

- [x] **SLOs and dashboards** — declared in `capstones/p7-operations/docs/slo.md`; Grafana dashboard/provisioning validated; Prometheus total moved 98 → 6,152 with `project_requests_total=6000`, p95 35.2 ms; accepted local k6: 6,001 requests, 99.58 RPS, 0 failed, p95 34.88 ms, p99 125.34 ms. **Gap:** short ~60 s observation only, no 30-day SLO window or panel screenshot.
- [x] **Alerts with runbooks** — `P4FastBurnRate` critical/firing at `2026-12-22T02:41:33.548563913Z` (14.4x); `P4SlowBurnRate` warning/pending (6x); rule annotations carry summary and runbook. Evidence: `docs/evidence/P4/alert-firing-2026-12-22.json`.
- [x] **Backup + PITR restore drill (measured)** — logical: 2 s dump, 3 s RTO, 5 s total, RPO 2.342 s, 18,899 bytes, checksum; physical PITR: RTO 36 s, RPO 0.154 s, markers verified. Both within declared targets. Evidence: P4 backup/PITR drill logs.
- [x] **Failover drill (measured)** — 78 s fence/promote/API-ready, rc 0; old-primary rejoin 16 s, rc 0 (`pg_rewind`: `no rewind required`, streaming standby). Evidence: P4 failover/rejoin logs.
- [x] **Secret rotation drill** — 139 s, rc 0; old JWT 401; new login/token accepted; old DB password revoked; new DB password accepted through PgBouncer. Evidence: P4 `secret-rotation-2026-12-22.log`.
- [x] **Dependency outage simulation** — Redis stopped/restarted, about 8.2 s, rc 0; `/readyz` HTTP 500 while down and 200 after. **Gap:** request-level 5xx/p95 and alert delay were not captured. Evidence: P4 `redis-outage-2026-12-22.log`.
- [x] **Incident postmortem** — `capstones/p7-operations/docs/postmortem.md` documents the controlled forced-error incident with actual alert timestamp/state and cleanup facts; injection/cleanup timing gaps are explicit.
- [x] **Cost review** — `capstones/p7-operations/docs/cost-review.md` records actual local resource observations, USD 0.00 out-of-pocket provider spend, no billable cloud deployment, and no invented prices or cost-per-million estimate.
- [x] **Five-page operations report** — `capstones/p7-operations/docs/operations-report.md`, five pages of actual measurements, raw artifact links and disclosed limits.
- [x] **Blue-green deploy/rollback** — deploy 72 s (rc 0), rollback 7 s (rc 0), failed-readiness guard left `api` active; single-host Nginx slot switching only.
- [x] **Configuration validation (2026-12-24)** — P7 shell scripts, Grafana JSON, Prometheus config/rules, OTel configs, Nginx configs and Compose manifests validated (`docs/evidence/P7/config-validation-2026-12-24.txt`).
- [ ] **Independent reviewer checked raw artifacts and reproduced critical results** — not supplied.

## What remains open

1. Commit the final working-tree changes and run GitHub Actions on that exact head; earlier pass at `c32a2fa6c19e6c76a6af92898a0e9671183328d2` predates these local changes.
2. Independent reviewer verification/sign-off.
3. Re-run the alert drill with structured start/cleanup/readiness timestamps and dashboard/panel captures; capture request-level Redis outage metrics and alert delay.
4. If production claims are required: longer SLO measurement, real provider bill/price evidence, offsite/encrypted backup exercise, and multi-host rollout design.

## Scope boundaries

- Game-day target was the local disposable P4 SaaS stack, not a production deployment. Chapter 16/17 labs are not substituted for P7 execution.
- Accepted load ran without OTel Collector/Jaeger because of local VM contention; the API→DB trace `598ec527294a8d9600845f0a7d8cc479` was captured separately.
- Post-failover topology is swapped (`replica:5440` primary; `postgres:5439` standby); `failover-p4.sh` assumes the original topology.
- Local USD 0 cost reflects an unbilled local workstation, not free production infrastructure.

No P7 operational sign-off is claimed.
