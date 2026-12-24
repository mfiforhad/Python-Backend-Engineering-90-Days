# P7 operations game-day evidence — 2026-12-22 to 2026-12-24

**Target system:** P4 SaaS (`capstones/p4-saas`)  
**P7 harness:** `capstones/p7-operations`  
**Spec:** `book/20-capstone-projects/05-projects-p6-and-p7.md` §E.2  
**Base commit:** `696490aa308983e82eb6d0d677b1907d80e5ef43` plus uncommitted P4–P7 changes.  
**Environment:** disposable local Docker Desktop on Windows Git Bash; 8 CPUs / 3.68 GiB Docker VM; P4 PostgreSQL 19 primary/standby, PgBouncer 1.24.1, Redis 8; Prometheus 3.2.1, Grafana 11.5.2, Jaeger 1.65.0, OTel Collector Contrib 0.120.0. Synthetic local data only.

## Verdict

**Local game-day execution: COMPLETE for the measured drills below; overall operational sign-off WITHHELD.** The drills ran against the P4 system; artifacts and five-page report are present. Sign-off is withheld because there is no independent reviewer, no final exact-head CI run after the working-tree changes, and several drill event timestamps/panel snapshots were not retained. No production-readiness claim is made.

## Deliverables in `capstones/p7-operations`

- Five-page report: `docs/operations-report.md`
- Incident postmortem: `docs/postmortem.md`
- Cost review: `docs/cost-review.md`
- SLOs: `docs/slo.md`
- Game-day plan with execution record: `docs/game-day-plan.md`
- Runbooks/links: Prometheus alert annotations and `README.md`
- Report/postmortem/cost templates retained for re-execution.

## Measured results

| Requirement | Actual result | Evidence |
|---|---|---|
| SLOs and dashboards | SLO definitions persisted; Grafana dashboard JSON and provisioning validated; Prometheus RED metrics moved from 98 total requests before load to 6,152 after, with `project_requests_total=6000` and p95 `0.0351984 s` (35.2 ms). No panel screenshot was retained; 30-day SLO window not measured. | P4 `prometheus-before/after-2026-12-22.json`; local load below |
| Alerts with runbooks | `P4FastBurnRate` critical/firing at `2026-12-22T02:41:33.548563913Z` (value `1`, 14.4x burn); `P4SlowBurnRate` warning/pending (6x); alert annotations include summary and runbook. | P4 `alert-firing-2026-12-22.json` |
| Backup + PITR restore | Logical: dump 2 s, restore/RTO 3 s, total 5 s, RPO window 2.342 s, 18,899-byte dump, SHA-256 `3f5ffaed0c1f7587f9ecbf9f0af528de7dc570074bbb7c5c98d5517d4effc4f9`. Physical PITR: target `2026-12-22 02:53:42.598467+00`, RTO 36 s, RPO window 0.154 s; pre-target marker present, post-target marker absent. Both within RTO ≤ 15 min / RPO ≤ 5 min targets. | P4 `backup-restore-drill-2026-12-22.log`, `pitr-drill-2026-12-22.log` |
| Failover | 78 s fence/promote/API-ready, rc 0; zero-lag precheck enforced; post-failover primary is `replica:5440`. Old primary rejoin: 16 s, rc 0; `pg_rewind` completed with `no rewind required` and rejoined as streaming standby. | P4 `failover-drill-2026-12-22.log`, `rejoin-drill-2026-12-22.log` |
| Secret rotation | 139 s, rc 0; old JWT `401`; fresh login/new JWT accepted; old DB password revoked; new DB password accepted through PgBouncer; API, worker, PgBouncer and Nginx recreated. | P4 `secret-rotation-2026-12-22.log` |
| Dependency outage | Redis stopped and restarted; measured outage about 8.2 s; API `/readyz` returned HTTP `500` while down and `200` after recovery. Request-level 5xx/p95 and alert firing delay during the outage were not captured. | P4 `redis-outage-2026-12-22.log` |
| Incident postmortem | Completed for the controlled forced-error burn-rate incident with actual alert state/timestamp and cleanup facts; exact injection duration/recovery timestamp not retained. | `capstones/p7-operations/docs/postmortem.md`; P4 alert JSON/log |
| Cost review | No billable cloud deployment; actual provider bill is USD 0 for this local-lab scope. Resource snapshots and workload recorded; no invented cloud unit prices or cost-per-million estimate. | `capstones/p7-operations/docs/cost-review.md` |
| Blue-green deploy/rollback | Deploy 72 s, rc 0, switched traffic to `api-green`; rollback 7 s, rc 0, switched back to `api`; failed-readiness guard left `server api:8000;` active. | P4 `bluegreen-*.log` |
| Five-page operations report | Written from the actual measurements above with boundaries and gaps disclosed. | `capstones/p7-operations/docs/operations-report.md` |

## Supporting load/SLO observation

The P4 accepted local load ran for about 60.26 s at 99.580 RPS: 6,001 HTTP requests / 6,000 iterations, 0 failed, 0 dropped, checks 6,001/6,001, p50 9.539 ms, p95 34.882 ms, p99 125.338 ms. This supports a short local observation only; it is not a 30-day 99.9% SLO measurement. Full details and limitations are in `docs/evidence/P4/runtime-evidence-2026-12-24.md`.

## Configuration validation

`config-validation-2026-12-24.txt` records: all 9 P7 shell scripts pass `bash -n`; Grafana dashboard JSON valid; Prometheus config and 4 rules valid via `promtool`; OTel collector configs validated; P4 and P6 Nginx configs pass `nginx -t`; P4/P5/P6/P7 Compose manifests parse. Configuration validation is not a substitute for runtime acceptance.

## Boundaries / corrections

1. No cloud provider deployment or bill exists for this run; cost review is a local-lab resource review, not cloud unit economics.
2. Alert firing is proven, but injection start and cleanup readiness were not timestamped, so alert detection delay and incident MTTR are not quantified.
3. Redis outage readiness failure and recovery are proven; request error rate, p95 and alert delay during that specific outage were not retained.
4. The accepted P4 load did not run with OTel Collector/Jaeger active due to local VM contention; API→DB trace `598ec527294a8d9600845f0a7d8cc479` was captured separately.
5. Blue-green deployment uses Nginx slot switching on one Compose host, not a multi-host production rollout.
6. Final working-tree edits have not been committed or re-run through GitHub Actions; independent review/sign-off remains outstanding.
