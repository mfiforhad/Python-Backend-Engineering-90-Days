# P4 — Scalable multi-tenant SaaS: acceptance audit

**Audit date:** 2026-12-21  
**Acceptance contract:** `book/projects/P4-scalable-saas.md` and the P4 portfolio brief  
**Verdict:** **IMPLEMENTATION ADDED — MILESTONE ACCEPTANCE PENDING**

## What exists in the repository

- Runnable implementation workspace: `capstones/p4-saas/`.
- PostgreSQL 19 schema with tenant-owned RLS tables, SECURITY DEFINER login lookup, restricted runtime role and transaction-local tenant context.
- FastAPI endpoints for signup/login, project CRUD/list, admin users/role changes, audit, usage summary and durable job enqueue.
- Redis per-tenant Lua token bucket, tenant-prefixed cache, read-your-writes marker, and bounded durable job queue with background worker.
- PostgreSQL 19 primary/streaming standby with data checksums and WAL archiving; PgBouncer transaction pooling.
- Prometheus RED metrics, bounded tenant labels, FastAPI/SQLAlchemy OpenTelemetry instrumentation, Nginx blue-green slots, and P7 Jaeger/Prometheus/Grafana operations harness.
- Load, physical PITR, failover/rejoin, blue-green and forced-error alert scripts.

## Acceptance criteria vs current evidence

| Milestone | Required acceptance | Implementation/test artifact | Current result |
|---|---|---|---|
| M1 | Two-tenant isolation, cross-tenant 404, raw SQL RLS proof and RLS-disabled negative control | `capstones/p4-saas/tests/test_acceptance.py` | Earlier 3-test CI run passed; rerun on current expanded head pending |
| M2 | Owner/admin/member RBAC, tenant-isolated token-bucket 429/Retry-After, bounded per-tenant queue | Token-bucket and queue-cap tests added | Earlier 3-test CI run passed before token-bucket/queue expansion; current run pending |
| M3 | Tenant cache isolation, 15-second read-your-writes, 2-second injected replica lag behavior, PgBouncer sizing | Synthetic 2.0s/2.01s lag boundary test, cache isolation, PgBouncer and pool configuration | CI pending; real PostgreSQL replay-pause/lag and pool-saturation drill pending |
| M4 | Replay-safe jobs/metering and auditable privileged action | Durable job table/worker, replay test, usage summary, role mutation and audit endpoint | CI pending |
| M5 | Load moves RED dashboard, forced error spike fires alert, API→DB trace | RED metrics, guarded 500 injection, multi-window burn-rate alerts, Grafana, OTLP Collector/Jaeger | CI pending; load/dashboard, alert firing and Jaeger trace capture pending |
| M6 | Measured target-RPS load/tuning, restore RTO/RPO, failover/rollback, blue-green deploy/rollback | k6 load harness, logical/physical restore, WAL archive, standby, failover/rejoin and blue-green scripts | Scripts authored; all measured drills pending |

## Execution boundaries

- A prior CI run passed three initial M1/M2 tests on an earlier commit. It does not certify the expanded implementation or current head.
- The latest workflow includes M1–M5 acceptance tests on PostgreSQL 19 + Redis 8; inspect its exact-head result before recording a pass.
- Synthetic replica-lag tests do not replace a real PostgreSQL standby replay-pause drill.
- A configured dashboard/alert/trace pipeline does not prove that load moved the dashboard, an alert fired, or a trace arrived in Jaeger.
- Scripts and load thresholds are harnesses, not runtime evidence. No P4 milestone is marked complete from source presence alone.

## To close P4

1. Pass the latest exact-head P4 acceptance workflow without weakening criteria.
2. Execute real replica-lag and PgBouncer saturation drills.
3. Run k6 baseline/tuning comparison and retain raw output plus Prometheus snapshots.
4. Verify API→DB trace in Jaeger and prove P4FastBurnRate fires under sustained injected errors.
5. Execute logical restore, physical PITR, zero-lag failover, genuine pg_rewind rejoin, and blue-green rollback; record measured RTO/RPO and deployment recovery.
6. Obtain independent review. No overall P4 sign-off is claimed.
