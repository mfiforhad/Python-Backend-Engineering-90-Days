# P7 five-page operations report — P4 SaaS game day

**Status:** EXECUTED LOCAL GAME-DAY REPORT — measured in a disposable local environment; operational sign-off withheld pending independent review and final exact-head CI.  
**Target:** P4 SaaS (`capstones/p4-saas`) operated with the P7 harness (`capstones/p7-operations`).  
**Base commit:** `696490aa308983e82eb6d0d677b1907d80e5ef43` (`docs/topic-based-curriculum-structure`) plus uncommitted P4–P7 working-tree changes.  
**Environment:** Windows Git Bash, Docker Desktop 29.8.2, Compose 5.5.1, Docker VM 8 CPUs / 3.68 GiB; PostgreSQL 19, Redis 8, PgBouncer 1.24.1, Prometheus 3.2.1, Grafana 11.5.2, Jaeger 1.65.0, OTel Collector Contrib 0.120.0, k6 container.  
**Execution window:** drill artifacts dated 2026-12-22 through 2026-12-24 UTC (forced-error alert at `2026-12-22T02:41:33.548563913Z`; failover/rotation/outage/blue-green artifacts on 2026-12-23 UTC).  
**Data boundary:** disposable local synthetic data only; no production credentials, endpoints, or customers.

## Page 1 — Service objectives and observability

**Declared objectives (proposed until a sustained production measurement window exists):**

| SLI | Objective | Window |
|---|---|---|
| Availability | 99.9% successful eligible requests | rolling 30 days |
| Latency | p95 below 300 ms | 5 minutes |
| Error rate | 5xx below 0.1% | 5 minutes |
| Restore RTO | ≤ 15 minutes | per restore drill |
| RPO | ≤ 5 minutes | per restore drill |

**Actual local measurement:** the accepted k6 run generated 6,001 HTTP requests / 6,000 iterations at 99.580 RPS over about 60.26 s. Checks passed 6,001/6,001; failed requests 0 (`0%`); dropped iterations 0. Latency: p50 9.539 ms, p90 24.906 ms, p95 34.882 ms, p99 125.338 ms, max 1,458.715 ms. This meets the RTO/RPO and short-run p95 criteria, but it is a roughly one-minute local observation, **not** a 30-day 99.9% SLO measurement.

**Prometheus RED movement:** before load `requests_total=98`; after load `requests_total=6152`, `project_requests_total=6000`, duration count 6,000, duration sum 73.1776 s, calculated p95 0.0351984 s (35.2 ms). Artifacts: `docs/evidence/P4/prometheus-before-2026-12-22.json` and `prometheus-after-2026-12-22.json`.

**Tracing:** Jaeger trace `598ec527294a8d9600845f0a7d8cc479` contains 9 spans for service `p4-saas`, root `POST /api/v1/projects` HTTP 201 and four PostgreSQL client spans (`connect`, two `INSERT`, one `SELECT`). Artifact: `docs/evidence/P4/trace-api-db-2026-12-24.json`.

**Alerting:** guarded 500 injection produced `P4FastBurnRate` critical/firing (`activeAt=2026-12-22T02:41:33.548563913Z`, value 1, 14.4x burn) and `P4SlowBurnRate` warning/pending (6x burn). The rule annotations include summary and runbook links. Artifact: `docs/evidence/P4/alert-firing-2026-12-22.json`. Alert-rule and Grafana configuration validation passed on 2026-12-24 (`docs/evidence/P7/config-validation-2026-12-24.txt`). No Grafana panel screenshot or long-window availability dashboard export was retained, and alert detection delay from injection start is not quantified.

**Load limitation:** the OTel Collector/Jaeger were stopped during the accepted 100-RPS load because running them with k6 in the 3.68 GiB VM stalled P4; tracing was verified separately at low traffic.

## Page 2 — Backup and point-in-time recovery

**Logical `pg_dump`/`pg_restore` drill** (`docs/evidence/P4/backup-restore-drill-2026-12-22.log`):

- Dump duration 2 s; restore duration/RTO 3 s; total elapsed 5 s.
- RPO window 2.342 s; dump size 18,899 bytes; SHA-256 `3f5ffaed0c1f7587f9ecbf9f0af528de7dc570074bbb7c5c98d5517d4effc4f9`.
- Tenant row count verified; `logical-before-...` and `logical-after-...` markers verified in the restored database.
- Boundary: the logical format excludes roles/ownership/ACLs and requires a pre-created empty target database. This was not an off-site/encrypted/object-locked backup.

**Physical base backup + PITR** (`docs/evidence/P4/pitr-drill-2026-12-22.log`):

- Physical base backup completed and verified; WAL archive target was the disposable local volume.
- Restore target timestamp `2026-12-22 02:53:42.598467+00`; pre-target marker `pitr-before-...` present and post-target marker absent (RPO window 0.154 s).
- Measured RTO 36 s. The restore target was isolated/disposable and cleaned up by the script.
- Boundary: local Docker volume only; no offsite copy, KMS encryption, object lock, or cloud provider restore was exercised.

Both measured RTO/RPO results are within the declared 15-minute RTO and 5-minute RPO targets.

## Page 3 — Failover and rollback

**Topology before drill:** Compose `postgres` (`127.0.0.1:5439`) primary, streaming `replica` (`127.0.0.1:5440`) standby, WAL checksums and archiving enabled; PgBouncer transaction pooling in front; API in two Nginx blue-green slots.

**Failover** (`docs/evidence/P4/failover-drill-2026-12-22.log`): the script stopped API writes (API slots, worker, PgBouncer), required zero sent/replay WAL difference for the standby, fenced the old primary by stopping `postgres`, promoted `replica`, switched the active DB host, recreated PgBouncer/API/worker/Nginx, and waited for API readiness. Measured failover time **78 s**, exit code 0, API ready on the promoted standby. No split-brain write was observed: the old primary was stopped before promotion and remained fenced until rejoin.

**Rejoin** (`docs/evidence/P4/rejoin-drill-2026-12-22.log`): 16 s, exit code 0; a physical slot was created on the promoted primary; `pg_rewind` reported `no rewind required` (the old primary had been shut down cleanly); the old primary rejoined as a streaming standby. This does not prove divergent-history rewind.

**Post-failover topology:** the active primary is Compose service `replica` (`127.0.0.1:5440`); `postgres` (`5439`) is the rejoined standby. `P4_ACTIVE_DB_HOST` and PgBouncer point at `replica`. `failover-p4.sh` still expects the original topology and must not be re-run blindly in this state.

**Blue-green deploy/rollback:**

- Deploy (`bluegreen-deploy-2026-12-22.log`): 72 s, exit code 0; inactive `api-green` became healthy, Nginx syntax test passed, traffic switched to `api-green`, API `/readyz` returned ready.
- Rollback (`bluegreen-rollback-2026-12-22.log`): 7 s, exit code 0; traffic switched from `api-green` back to `api`, `/readyz` ready.
- Failed-readiness guard (`bluegreen-failed-readiness-2026-12-22.log`): inactive slot failed readiness; the script left `server api:8000;` active and did not switch traffic to the failed slot.

Boundary: this is single-host Nginx slot switching, not a production multi-host rollout with image registry promotion.

## Page 4 — Secret rotation and dependency outage

**Secret rotation** (`docs/evidence/P4/secret-rotation-2026-12-22.log`): **139 s**, exit code 0. The script generated new JWT and application DB passwords, updated `.env`, altered the active-primary `p4_app` role, recreated PgBouncer/API slots/worker/Nginx, waited for API readiness, and verified:

- old JWT rejected with HTTP **401**;
- fresh login/new token accepted;
- old DB password revoked; new DB password accepted through PgBouncer (`SELECT 1` succeeded).

All old JWT bearer sessions are therefore invalid after rotation and clients must re-authenticate. No generated secret or login credential is included in this report. Rollback would require another rotation to a new secret pair; no operator downtime SLI was separately measured beyond the 139 s script duration.

**Dependency outage** (`docs/evidence/P4/redis-outage-2026-12-22.log`): the disposable P4 Redis container was stopped and restarted; measured outage **about 8.2 s**, exit code 0. During the outage API `/readyz` returned HTTP **500** (curl exit 22); after Redis returned, `/readyz` returned `200` with `{"status":"ready"}`. The drill log and script assertions retained no cross-tenant cache exposure or duplicate side effect. Request-level 5xx rate, p95 latency and a specific alert-firing timestamp during this Redis outage were not captured; those are disclosed gaps, not zero values.

## Page 5 — Incident review and cost

**Controlled incident postmortem:** the synthetic forced-error burn-rate exercise is documented in `docs/postmortem.md`. The alert was detected at `2026-12-22T02:41:33.548563913Z`; the guarded failure route was disabled and both API slots recreated by the drill cleanup. Exact injection start, cleanup readiness time and MTTR were not retained. No real customer data, availability impact or financial loss occurred; this was a controlled local fault-injection drill.

**Cost review:** there was no billable cloud deployment for this game day. Out-of-pocket provider/cloud spend for the measured scope was **USD 0.00**; no provider invoice, unit prices, egress charges, or backup charges exist to report. Actual local-lab resource observations during the accepted P4 load (collector/Jaeger stopped) were: API container about 68.14% CPU / 398.7 MiB, Nginx 11.48% / 19.87 MiB, PostgreSQL 7.77% / 77.24 MiB, PgBouncer 7.21% / 8.445 MiB, Redis 2.26% / 31.26 MiB, Prometheus 0.00% CPU / 21.48 MiB, Grafana 1.45% / 88.23 MiB, and the k6 loader 16.00% / 28.48 MiB in the 3.68 GiB VM. These are snapshots, not continuous averages; the separate earlier diagnostic run (`p4-final-stats.txt`) reached API 142.82% CPU and PostgreSQL 22.14% CPU with the collector present and is not the accepted-run snapshot. Because no billed price exists, cost per 1M successful requests is **not calculated** rather than using invented prices; under the local-lab cash boundary, billed spend was zero. See `docs/cost-review.md` for risks/actions (no off-site backup or observability retention costs were incurred; production unit economics require a real provider bill).

## Sign-off checklist

- [x] SLO definitions, Prometheus rules and Grafana provisioning validated; short local observation and RED movement recorded. **Gap:** no 30-day window or panel screenshot.
- [x] Backup/PITR measured within declared targets.
- [x] Failover/rejoin measured; blue-green deploy/rollback and failed-readiness guard exercised.
- [x] Secret rotation verified with old-secret rejection.
- [x] Redis outage readiness failure and recovery verified. **Gap:** request-level 5xx/p95/alert delay not captured.
- [x] Postmortem drafted from actual controlled-incident facts. **Gap:** injection start/recovery timestamps incomplete.
- [x] Cost review states actual zero bill and measured local resources; no invented provider pricing.
- [ ] Independent reviewer checked raw artifacts and reproduced critical results.

**Report verdict:** local game-day execution evidence is recorded and reproducible, but **overall P7 operational sign-off is WITHHELD** until independent review and final exact-head CI complete. No production readiness or 30-day SLO attainment is claimed.
