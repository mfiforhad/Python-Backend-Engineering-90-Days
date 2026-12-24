# P4 — Scalable multi-tenant SaaS

Runnable implementation workspace for the P4 acceptance contract in book/projects/P4-scalable-saas.md.

## Implemented

- Tenant signup with stable slug and signed access-token login.
- PostgreSQL 19 schema with RLS + FORCE on tenant-owned users, projects, usage events, audit log and jobs.
- Transaction-local tenant context with set_config.
- Cross-tenant object IDs return 404; raw SQL isolation and RLS-disabled negative control.
- Owner/admin role gate, filtered admin user listing, and audit logging for role changes.
- Redis per-tenant token-bucket rate limiting with 429/Retry-After and independent tenant buckets.
- Bounded per-tenant durable usage-job queue, idempotent handler, usage summary endpoint, and worker.
- Tenant-prefixed project cache, 15-second read-your-writes window, 2-second replica staleness budget, and primary fallback.
- Prometheus RED metrics with bounded tenant labels.
- PostgreSQL 19 primary/streaming standby initialized with data checksums and WAL archiving, PgBouncer transaction pooling, Redis, blue/green API slots behind Nginx, and a durable job worker.
- P7 scripts provide physical PITR, failover/rejoin and blue-green rollout/rollback drills; none is considered passed until executed with measured evidence.

## Acceptance status

- M1–M5: expanded GitHub Actions acceptance workflow passed on code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2` using PostgreSQL 19 and Redis 8. The workflow executed lint and the M1–M5 acceptance suite.
- M3: tenant-prefixed cache isolation, 15-second read-your-writes primary pinning, synthetic 2.0/2.01-second lag-boundary tests, and pool configuration passed in the expanded CI suite; real replica pause/lag and PgBouncer pool saturation drills remain pending.
- M4: durable jobs, replay-safe usage metering, audit endpoint and worker passed the expanded CI acceptance suite; runtime worker replay and audit evidence under the live stack remain to be captured.
- M5: RED metrics endpoint and associated acceptance checks passed in CI; live load-driven dashboard, burn-rate alert firing and API→DB trace capture in Jaeger remain pending.
- M6: load, measured restore RTO/RPO, failover/rejoin, blue-green and rollback drills remain pending. The standby `primary_conninfo` now explicitly sets `application_name=p4_replica` for the zero-lag failover gate; the k6 HTTP module import is corrected.

No overall P4 completion or sign-off is claimed.

## Run

This is a destructive disposable lab. To ensure a fresh cluster with data checksums for pg_rewind, remove only this lab's volumes before the first run:

    docker compose down -v
    cp .env.example .env

Set a random JWT_SECRET and keep the local P4_APP_DB_PASSWORD and replication password values confined to this lab. Then start:

    docker compose up -d --build
    curl http://127.0.0.1:8004/readyz
    uv sync
    uv run pytest -q

The stack starts PostgreSQL 19 primary/standby, PgBouncer, Redis, blue/green API slots, Nginx and the job worker. Use capstones/p7-operations/scripts/deploy-blue-green.sh to switch slots and rollback-blue-green.sh to revert. PostgreSQL, PgBouncer, Redis, and API host ports bind to loopback; internal services share a private Docker network. The API and worker connect through PgBouncer as p4_app. Replica reads use the restricted app role and transaction-local tenant context. ADMIN_DATABASE_URL/P4_ADMIN_PGURI are for disposable test setup and recovery tooling only; do not use local credentials outside this isolated lab.

The acceptance tests require disposable PostgreSQL and Redis. Test files are not execution evidence; record actual output, versions, commit and environment under docs/evidence/P4/. For P7, start this stack before starting the monitoring compose project so the shared network exists.
