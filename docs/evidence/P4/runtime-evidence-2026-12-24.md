# P4 runtime acceptance evidence — 2026-12-22 to 2026-12-24

**Workspace:** `capstones/p4-saas`  
**Acceptance contract:** `book/projects/P4-scalable-saas.md`  
**Git base:** `696490aa308983e82eb6d0d677b1907d80e5ef43` (`docs/topic-based-curriculum-structure`) plus uncommitted P4–P7 changes described below.  
**Runtime:** local Docker Desktop on Windows Git Bash; 8 CPUs / 3.68 GiB Docker VM; PostgreSQL 19, Redis 8, PgBouncer 1.24.1, Prometheus 3.2.1, Grafana 11.5.2, Jaeger 1.65.0, k6 in a container.  
**Scope:** synthetic, disposable local data only. No production system or credentials were used.

## Verdict

**M1–M6 local runtime evidence: PASS, within the disclosed local scope.** This is not a production sign-off: the final working-tree changes have not been re-run in CI, there is no independent review, the accepted load ran without the tracing collector due to the VM limit, and the P4 SLO was not measured over a 30-day window.

## M1–M4: tests, isolation, fairness, cache and jobs

- Final host test command executed against an ephemeral PostgreSQL 19 container (`p4test-pg`) and Redis 8 container (`p4test-redis`): `7 passed, 1 warning in 17.04s` (`pytest-2026-12-24.txt`). The warning is the upstream Starlette `TestClient`/httpx deprecation notice. This rerun followed the final mypy type-annotation/Redis-argument normalization edits.
- `ruff check .` with ruff 0.17.8: `All checks passed!` (`ruff-2026-12-24.txt`). `mypy app` with mypy 1.20.2: `Success: no issues found in 3 source files` (`mypy-2026-12-24.txt`); mypy is now declared in the P4 dev group and the CI workflow type-checks `app`. Two earlier import-format findings in `app/main.py` were fixed with `ruff check --fix .`.
- Acceptance tests cover cross-tenant project 404 plus raw-SQL RLS isolation, a negative control that disables RLS and observes the row exposed, member 403, per-tenant 429 with `Retry-After` and unaffected second tenant, bounded per-tenant jobs, tenant-prefixed cache and 2-second synthetic replica lag/read-your-writes, replay-safe usage, audit logging, and durable job behavior.
- Earlier CI pass on code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2` covered the expanded M1–M5 workflow; it predates the final local edits and is not treated as final-head validation.

### M3 real replay-pause and PgBouncer measurements

- Real standby replay-pause drill (`replica-lag-2026-12-22.log`): baseline API read `200`; standby lag before pause `11.102s`; paused replay lag `32.295s` while the direct replica still held the prior row and the API returned `200` with the newly written `after-lag` value through read-your-writes pinning; after resume, lag `111.674s` while catching up and the replica row showed `after-lag`.
- PgBouncer transaction-pooling benchmark (`pgbouncer-2026-12-22.log`): `pgbench` PostgreSQL 19, 40 clients, 4 threads, 10 seconds: 81,878 transactions, 8,573.972583 TPS, average latency 4.594 ms, 0 failed transactions.

### M4 durable worker runtime

`runtime-worker-2026-12-22.log` records signup `201`, login `200`, project create `201`, job enqueue `202`, worker-completed usage `api.calls=7` and `project.created=1`, duplicate enqueue with the same idempotency key `202` and unchanged usage, role change `200`, audit entry `user.role_changed`, and the created project read `200`. This is a live API/worker run, not only a unit test.

## M5: observability, trace, and burn-rate alert

### Load moved Prometheus RED metrics

- Before load (`prometheus-before-2026-12-22.json`): `requests_total=98`; project request labels not yet present.
- After load (`prometheus-after-2026-12-22.json`): `requests_total=6152`, `project_requests_total=6000`, duration count `6000`, duration sum `73.1776s`, calculated p95 `0.0351984s` (35.2 ms). The before/after snapshots prove the load was recorded in the exported RED metrics; Grafana dashboard/provisioning configuration was validated, but no screenshot or panel-by-panel audit was retained.

### API → DB trace captured in Jaeger

Live request through Nginx → API on 2026-12-24, with the P7 OTLP collector and Jaeger running:

- Trace `598ec527294a8d9600845f0a7d8cc479`, service `p4-saas`, 9 spans.
- Root server span `POST /api/v1/projects`, HTTP `201`.
- Four `client` spans with `db.system=postgresql`: `connect`, `INSERT p4`, another `INSERT p4`, and `SELECT p4`.
- Sanitized span summary: `trace-api-db-2026-12-24.json`. The query/statement parameters and credentials are intentionally not retained.

The earlier guarded failure-injection drill produced five Jaeger traces for `GET /__test/fail` with server status `500`, error tags and tenant tag `other`; those traces proved error capture but had no DB span, so the trace above is the acceptance trace.

### Forced-error burn-rate alert

`alert-firing-2026-12-22.json` is the Prometheus alert query output during the guarded failure-injection drill:

- `P4FastBurnRate` (`severity=critical`, `state=firing`, value `1`) at `2026-12-22T02:41:33.548563913Z`; annotation: burning 99.9% availability error budget at 14.4x.
- `P4SlowBurnRate` (`severity=warning`, `state=pending`, value `1`) at the same evaluation timestamp; annotation: 6x burn.
- The guard was disabled and both API slots were recreated by the drill cleanup (`/tmp/p4-alert2.log`). The script-observed firing flag was `True`; exact injection start and post-cleanup readiness timestamps were not retained, so no MTTR is claimed for this drill.

## M6: load, restore, failover, rotation, outage and deployment

### Target load and tuning comparison

- **Earlier pre-tuning baseline** (same local VM, `p4-baseline100-summary.json`): 5,465 requests, 60.49 RPS achieved, 54.84% failed, p95 8,132.96 ms, 327 dropped iterations. This was an earlier diagnostic run and is not a controlled before/after experiment.
- **Final accepted run** (`load-summary-2026-12-22.json`): 6,001 HTTP requests / 6,000 iterations at 99.580 RPS over about 60.26 s; 100% checks passed; `http_req_failed=0`; 0 dropped iterations; p50 9.539 ms, p90 24.906 ms, p95 34.882 ms, p99 125.338 ms; max 1,458.715 ms; checks `6001/6001`. Target was 100 RPS with p95 below 300 ms over the short run.
- Tuning/configuration changes included Nginx upstream keepalive/worker settings, PgBouncer and SQLAlchemy pool sizing, multiprocess Prometheus metrics, and the P4 blue-green slots. The OTel collector and Jaeger were stopped for this accepted load because running them together with the load generator in the 3.68 GiB VM stalled P4; traces were verified separately at low traffic. This is a local capacity limitation, not a production topology.
- Selected k6 metrics are in `load-summary-2026-12-22.json`. The source summary's `setup_data` contained an ephemeral synthetic JWT and was deliberately omitted; the extraction retains only the listed numeric metrics.

### Recovery and deployment drills

| Drill | Measured result | Raw artifact |
|---|---|---|
| Logical backup/restore | dump 2 s; restore RTO 3 s; total 5 s; RPO window 2.342 s; dump 18,899 bytes; marker recovered; SHA-256 `3f5ffaed0c1f7587f9ecbf9f0af528de7dc570074bbb7c5c98d5517d4effc4f9`. Target 15 min RTO / 5 min RPO met. | `backup-restore-drill-2026-12-22.log` |
| Physical base backup + PITR | base backup verified; target `2026-12-22 02:53:42.598467+00`; pre-target marker present, post-target marker absent; RTO 36 s; RPO window 0.154 s. Target met. | `pitr-drill-2026-12-22.log` |
| Streaming failover | 78 s; fence → promote → API ready; rc 0; no split-brain write observed; API `/readyz` returned ready. | `failover-drill-2026-12-22.log` |
| Old-primary rejoin | 16 s; rc 0; `pg_rewind` completed (`no rewind required` in this run), old primary rejoined and streamed from promoted standby. | `rejoin-drill-2026-12-22.log` |
| Secret rotation | 139 s; rc 0; old JWT `401`; fresh login/new token accepted; old DB password revoked; new DB password accepted through PgBouncer. | `secret-rotation-2026-12-22.log` |
| Redis dependency outage | about 8.2 s; rc 0; API `/readyz` returned `500` while Redis was down and `200` after restart; no cache cross-tenant leakage or duplicate side effect observed in the drill assertions. | `redis-outage-2026-12-22.log` |
| Blue-green deploy | 72 s; rc 0; Nginx syntax test passed and traffic switched to `api-green`; rollback path then exercised. | `bluegreen-deploy-2026-12-22.log` |
| Blue-green rollback | 7 s; rc 0; traffic returned from `api-green` to `api`. | `bluegreen-rollback-2026-12-22.log` |
| Failed-readiness guard | Inactive slot failed readiness; script left `server api:8000;` active in Nginx and did not switch traffic. | `bluegreen-failed-readiness-2026-12-22.log` |

**Post-failover topology note:** the promoted primary is the Compose service `replica` (`127.0.0.1:5440`); the original `postgres` service (`127.0.0.1:5439`) was rejoined as standby. `P4_ACTIVE_DB_HOST` and PgBouncer were switched accordingly. Do not run `failover-p4.sh` again without restoring/switching topology first.

## Evidence index

- Tests and static checks: `pytest-2026-12-24.txt`, `ruff-2026-12-24.txt`, `mypy-2026-12-24.txt`
- Load/RED evidence: `load-summary-2026-12-22.json`, `prometheus-before-2026-12-22.json`, `prometheus-after-2026-12-22.json`
- Trace: `trace-api-db-2026-12-24.json`
- Alert: `alert-firing-2026-12-22.json`
- Runtime drills: the dated `.log` files listed above
- Earlier M1/M2-only CI record: `acceptance-m1-m2-2026-12-21.md`

## Remaining boundaries

1. Re-run the exact-head GitHub Actions workflow after committing the final code; local test results do not replace CI on the final commit.
2. Obtain independent review of raw artifacts; no independent reviewer sign-off is recorded.
3. The 100-RPS run is a ~60-second local VM measurement, not a 30-day SLO or a production capacity guarantee.
4. The accepted load had OTel collector/Jaeger stopped because of local VM memory/CPU contention; tracing was verified separately.
5. `pg_rewind` in the rejoin drill reported no rewind required because the old primary had shut down cleanly; it proves the rejoin procedure, not a divergent-history rewind.
