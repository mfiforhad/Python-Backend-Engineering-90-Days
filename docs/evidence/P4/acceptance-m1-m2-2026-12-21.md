# P4 M1/M2 acceptance execution — 2026-12-21

**Commit tested:** 997b85401e9cf2eb0534dc2de044b850538ade4c  
**Runtime:** GitHub Actions Ubuntu runner; PostgreSQL 19 service; Redis 8 service.  
**Workflow:** .github/workflows/p4-acceptance.yml  
**Result:** **PASS — both push and pull_request runs**.

- Push run: https://github.com/mfiforhad/Python-Backend-Engineering-90-Days/actions/runs/50711473362
- Pull request run: https://github.com/mfiforhad/Python-Backend-Engineering-90-Days/actions/runs/50711479488
- Schema initialization and least-privilege role creation: passed.
- Ruff lint: passed (All checks passed).
- Pytest: **3 passed, 1 warning**.

## Tests executed

1. M1: two-tenant project ID isolation (cross-tenant API lookup 404; raw SQL under tenant B returns zero of tenant A's rows).
2. M1 negative control: disabling RLS exposes the cross-tenant row to the runtime role, demonstrating the test's ability to detect disabled database enforcement; RLS is restored in a finally block.
3. M2: member receives 403; tenant A receives 429 with Retry-After after exceeding its configured bucket; tenant B remains able to use the endpoint.

## Scope boundary

This proves only the implemented M1/M2 acceptance slice on the CI PostgreSQL 19 and Redis 8 services. It does not prove M3 replica/cache/read-your-writes, M4 durable jobs/audit replay, M5 dashboards/alerts/traces, M6 target load/restore/failover/rollback, or overall P4 completion.
