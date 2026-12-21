# P4 — Scalable multi-tenant SaaS

Runnable implementation workspace for the P4 acceptance contract in book/projects/P4-scalable-saas.md.

## Implemented slice: M1 and M2

- Tenant signup and signed access-token login.
- PostgreSQL 19 schema with row-level security and FORCE on users, projects, usage events, and audit log.
- Transaction-local tenant context with set_config.
- Cross-tenant object IDs return 404; raw SQL isolation and RLS-disabled negative control.
- Owner/admin role gate; member receives 403 on the admin endpoint.
- Redis per-tenant request counter; 429 with Retry-After; tenant B remains usable when tenant A is throttled.

## Not yet implemented

M3 replica/cache/read-your-writes; M4 durable jobs and replay-safe metering/audit; M5 metrics, traces, dashboards and burn-rate alerts; M6 load report, measured restore/failover, blue-green deploy and rollback. No P4 completion claim is made.

## Run

Copy .env.example to .env, set a random JWT_SECRET, then:

    docker compose up -d
    uv sync
    uv run pytest -q

PostgreSQL and Redis ports bind to loopback only. The API connects as p4_app, not the database owner, so RLS is active. ADMIN_DATABASE_URL is for disposable test setup and the RLS-disabled negative control only. Do not use the local credentials outside this isolated lab.

The acceptance tests require disposable PostgreSQL and Redis. Test files are not execution evidence; after running, record the actual output, tool versions, commit and environment in docs/evidence/P4/. For P7, start this stack before starting the monitoring compose project so the shared network exists.
