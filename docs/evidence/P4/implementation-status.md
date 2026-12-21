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
| Database isolation | ENABLE + FORCE RLS with USING and WITH CHECK on users, projects, usage_events, audit_log | Implemented; runtime pending |
| Login | Narrow SECURITY DEFINER lookup function; application role has no BYPASSRLS | Implemented; runtime pending |
| Project access | Tenant-scoped project create/list/get; cross-tenant object lookup maps to 404 | Implemented; runtime pending |
| RBAC | Owner/admin dependency protects admin user listing; member receives 403 | Implemented; runtime pending |
| Fairness | Redis counter key is tenant-scoped; 429 includes Retry-After | Implemented; runtime pending |

## Acceptance tests authored

- M1 cross-tenant project ID returns 404 and raw SQL under tenant B sees zero rows belonging to tenant A.
- M1 negative control disables RLS in a disposable test database and demonstrates the same raw query can see the foreign row. The test restores RLS in a finally block.
- M2 member role receives 403 from the admin endpoint.
- M2 exhausting tenant A's rate bucket yields 429 and Retry-After while tenant B remains able to use the endpoint.

CI workflow: .github/workflows/p4-acceptance.yml. It provisions PostgreSQL 19 and Redis 8, initializes the schema as the admin role, then runs the acceptance tests using the restricted p4_app role.

## Explicitly not yet implemented

- M3: tenant-keyed cache and 15-second read-your-writes primary pinning are implemented with tests. A real injected PostgreSQL replica-lag drill and PgBouncer sizing remain unverified.
- M4: tenant-scoped durable jobs, replay-safe usage metering, role mutation and audit-log endpoint are implemented with tests; CI execution pending.
- M5: Prometheus RED metrics, bounded tenant labels, FastAPI/SQLAlchemy OpenTelemetry instrumentation, Prometheus alerts, Grafana dashboard, and P7 OTLP Collector/Jaeger are implemented; CI verification, trace capture in Jaeger and burn-rate alert firing drill pending.
- M6: PostgreSQL 19 streaming standby with checksums/WAL archiving, PgBouncer, Nginx blue-green API slots, physical PITR and failover/rejoin/deploy/rollback scripts are present; measured load, restore RTO/RPO, failover/rejoin and blue-green drills remain pending.

M1/M2 passed on GitHub Actions CI; no separate local Docker runtime report has been supplied. M3–M6 and overall P4 sign-off remain open. No overall P4 acceptance or sign-off is claimed until M3–M6 runtime and measured operational gates pass.
