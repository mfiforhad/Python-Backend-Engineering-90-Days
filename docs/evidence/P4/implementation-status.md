# P4 implementation and acceptance status

**Status date:** 2026-12-21  
**Workspace:** capstones/p4-saas  
**Acceptance contract:** book/projects/P4-scalable-saas.md  
**Rule:** implementation or test code is not a PASS until the exact test is executed against the declared runtime and its output is retained.

## Implemented in this slice

| Area | Implementation | Acceptance status |
|---|---|---|
| Tenant model and signup | PostgreSQL tenants/users schema; signup creates tenant and owner atomically | PASS — CI executed |
| Tenant context | Request token tenant claim is applied with transaction-local set_config | PASS — CI executed |
| Database isolation | ENABLE + FORCE RLS with USING and WITH CHECK on users, projects, usage_events, audit_log and jobs | PASS — expanded M1–M5 GitHub Actions acceptance workflow passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2` |
| Login | Narrow SECURITY DEFINER lookup function; application role has no BYPASSRLS | M1/M2 earlier CI pass; expanded suite rerunning |
| Project access | Tenant-scoped project create/list/get; cross-tenant object lookup maps to 404 | M1/M2 earlier CI pass; expanded suite rerunning |
| RBAC | Owner/admin dependency protects filtered admin user listing and role changes; member receives 403 | M1/M2 earlier CI pass; expanded suite rerunning |
| Fairness | Redis Lua token bucket per tenant, bounded pending-job queue and 429/Retry-After | PASS — expanded M1–M5 GitHub Actions acceptance workflow passed on commit c32a2fa6c19e6c76a6af92898a0e9671183328d2 |

## Acceptance tests authored

- M1 cross-tenant project ID returns 404 and raw SQL under tenant B sees zero rows belonging to tenant A.
- M1 negative control disables RLS in a disposable test database and demonstrates the same raw query can see the foreign row. The test restores RLS in a finally block.
- M2 member role receives 403 from the admin endpoint.
- M2 exhausting tenant A's token bucket yields 429 and Retry-After while tenant B remains able to use the endpoint; a separate test proves the per-tenant durable job queue is bounded.

CI workflow: .github/workflows/p4-acceptance.yml. It provisions PostgreSQL 19 and Redis 8, initializes the schema as the admin role, then runs the acceptance tests using the restricted p4_app role.

## Additional implementation and outstanding evidence

- M3: tenant-keyed cache, 15-second read-your-writes primary pinning, exact 2-second synthetic replica-lag acceptance test, and PgBouncer transaction pooling are implemented. A real PostgreSQL replay-pause/lag drill and pool saturation measurement remain unverified.
- M4: tenant-scoped bounded durable jobs, background worker, replay-safe usage metering, usage summary, role mutation and audit-log endpoint are implemented with tests; expanded M1–M5 GitHub Actions acceptance workflow passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`.
- M5: Prometheus RED metrics, bounded tenant labels, FastAPI/SQLAlchemy OpenTelemetry instrumentation, Prometheus multi-window burn-rate alerts, Grafana dashboard, P7 OTLP Collector/Jaeger, and guarded failure injection are implemented; P4 M1–M5 acceptance CI passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`; load-driven dashboard, trace capture in Jaeger and burn-rate alert firing drill pending.
- M6: PostgreSQL 19 streaming standby with checksums/WAL archiving and explicit `application_name` in `primary_conninfo`, PgBouncer, Nginx blue-green API slots, physical PITR and failover/rejoin/deploy/rollback scripts are present; measured load, restore RTO/RPO, failover/rejoin and blue-green drills remain pending. The P4 k6 harness HTTP import was corrected.

The expanded M1–M5 suite passed on GitHub Actions commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`. No separate local Docker runtime report has been supplied. No separate local Docker runtime report has been supplied. Real M3 replica/PgBouncer, M5 dashboard/trace/alert, M6 load/restore/failover/blue-green measurements and overall P4 sign-off remain open. No overall P4 acceptance or sign-off is claimed until M3–M6 runtime and measured operational gates pass.
