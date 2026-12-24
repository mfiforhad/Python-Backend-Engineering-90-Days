# P7 game-day plan and evidence checklist

**Target system:** P4 SaaS  
**Environment:** disposable local Docker only  
**Operator:** record name/role in the private execution log, not in this public report  
**Commit under test:** `696490aa308983e82eb6d0d677b1907d80e5ef43` (`docs/topic-based-curriculum-structure`) plus uncommitted P4–P7 changes

**Start/end UTC:** artifacts span 2026-12-22 through 2026-12-24 UTC; first retained alert timestamp `2026-12-22T02:41:33.548563913Z`

## Pre-flight

- [ ] Confirm no production credentials or production endpoints are configured.
- [ ] Record Docker, PostgreSQL, Redis, API, Prometheus and Grafana versions.
- [ ] Confirm synthetic tenant data and a known-write marker.
- [ ] Confirm dashboards and alert rules loaded.
- [ ] Capture baseline request rate, p95, 5xx rate, CPU, memory, DB pool use and Redis health.

## Drill 1 — backup and PITR restore

1. Create a unique marker row and record its commit timestamp.
2. Set P4_ADMIN_PGURI to a libpq PostgreSQL URI and P4_RESTORE_DATABASE_URL to a fresh, empty restore database URI; run scripts/backup-restore.sh.
3. Verify schema, row counts, marker presence, constraints and application readiness.
4. Record backup duration, restore duration, total RTO, recovered marker, and RPO.
5. Preserve command output and dump checksum.

**Pass:** measured RTO ≤ 15 minutes and RPO ≤ 5 minutes. Otherwise record FAIL with actual values.

## Drill 2 — failover

- [ ] Capture the last committed marker and current primary/replica LSNs.
- [ ] Run scripts/failover-p4.sh; it stops API writes, requires zero WAL replay difference, fences the old primary, promotes the standby, switches the active DB host, and recreates the API without starting the fenced primary.
- [ ] Record detection, fencing, promotion, reconnect and recovery timestamps.
- [ ] Verify no split-brain writes and no lost acknowledged marker.
- [ ] Run scripts/rejoin-old-primary.sh; verify pg_rewind and standby streaming on the new primary.
- [ ] Record measured RTO/RPO and rollback/rejoin result.

**Status:** EXECUTED 2026-12-22 to 2026-12-24 UTC on the disposable local P4 stack. Failover/rejoin measured 78 s / 16 s; secret rotation 139 s; Redis outage about 8.2 s; blue-green deploy/rollback 72 s / 7 s; logical restore 5 s total; PITR RTO 36 s. Raw evidence: `docs/evidence/P4/` and `docs/evidence/P7/`. Some event-level timestamps and dashboard screenshots were not retained; these gaps are stated in the operations report and postmortem.

## Drill 3 — secret rotation

Before running `scripts/rotate-secrets.sh`, export `P4_OLD_TOKEN` plus `P4_LOGIN_TENANT_SLUG`, `P4_LOGIN_EMAIL`, and `P4_LOGIN_PASSWORD` for a disposable owner account. The script changes the JWT and active-primary application DB password, then verifies old-token rejection, a fresh login/token, and old DB-password revocation. Do not record these values in the public evidence.

- [ ] Rotate the P4 JWT signing secret and restart every API instance.
- [ ] Prove old tokens are rejected and newly issued tokens work.
- [ ] Rotate database application credentials with an overlap/rollback plan.
- [ ] Prove old credentials fail after revocation and new credentials work.
- [ ] Record rotation time, affected sessions, and rollback.

## Drill 4 — dependency outage

1. Choose a representative, safe GET endpoint that exercises Redis-backed application behavior; set `P4_PROBE_URL` to it and `P4_READY_URL` to the P4 readiness endpoint.
2. Confirm `P7_CONFIRM_DISPOSABLE=YES` only after verifying the compose project and endpoints are disposable local resources.
3. From `capstones/p7-operations`, run `P7_CONFIRM_DISPOSABLE=YES P4_PROBE_URL=http://127.0.0.1:8004/<safe-read-route> P4_READY_URL=http://127.0.0.1:8004/readyz bash scripts/redis-outage-evidence.sh`. Adjust the route to a real, non-mutating endpoint in the local P4 API; do not use a guessed route.
4. The script records UTC/epoch start and end times, one-second HTTP status/latency samples, Prometheus alert snapshots every five seconds, Redis restart attempt, and readiness recovery time under `docs/evidence/P7/redis-outage-<timestamp>/`. It restarts Redis in an EXIT trap and fails if readiness does not recover within 30 seconds.
5. Review the CSV for request-level 5xx and latency. Calculate the observed p95 from the recorded successful and failed probe durations, and compare alert snapshots to the drill start. Do not claim an alert fired if none transitioned to firing.
6. Verify no cross-tenant cache exposure or duplicate side effects and preserve the complete generated directory.

The older `scripts/redis-outage.sh` remains a quick readiness-only smoke test; it is not sufficient evidence for request-level outage behavior.

## Drill 5 — physical backup and PITR

1. Ensure the primary's WAL archive directory is writable and archiving is healthy.
2. Set P4_ADMIN_PGURI and P4_REPLICATION_PGURI to the active primary. Create a fresh logical restore database (destructive to this lab target only): psql "$P4_ADMIN_PGURI" -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS p4_restore WITH (FORCE)" -c "CREATE DATABASE p4_restore OWNER p4_admin".
3. Run scripts/backup-restore.sh for logical backup/restore, then scripts/pitr-restore-drill.sh for physical PITR.
4. Verify the pre-target marker exists and the post-target marker does not exist in the isolated restore container.
5. Record base-backup verification, target timestamp, archived WAL segment, measured RTO and measured RPO window. Preserve the backup and command output.

## Drill 6 — blue-green deployment and rollback

1. Capture the active slot and current API image digest.
2. Run scripts/deploy-blue-green.sh to build and health-check the inactive slot, switch Nginx, and probe the new route.
3. Inject a failed readiness probe in a disposable change and verify the script leaves the old slot active.
4. Run scripts/rollback-blue-green.sh and verify the previous slot serves traffic.
5. Record deployment and rollback durations, error rate, p95, and image digests.

## Drill 7 — dashboard movement and burn-rate alert

1. Set P4_ENABLE_FAILURE_INJECTION=true in the disposable P4 .env and recreate both API slots.
2. Confirm Prometheus scrapes both slots and Grafana panels show baseline request rate/p95.
3. Run scripts/force-error-spike.sh; it sends sustained 500 responses, waits for P4FastBurnRate to fire, then disables the injection route and recreates both slots in its EXIT cleanup.
4. Record dashboard snapshots, alert state and timestamps, error ratio, and Jaeger traces.

## Post-incident

- [ ] Preserve dashboard snapshots and alert timestamps (include the raw Grafana render/export, not only a statement that the dashboard was validated).
- [ ] Complete postmortem-template.md with actual facts.
- [ ] Complete cost-review-template.md using actual resource usage and measured workload.
- [ ] Produce the five-page operations report; targets and estimates are not measurements.
