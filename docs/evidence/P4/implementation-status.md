# P4 implementation and acceptance status

**Status date:** 2026-12-24

**Workspace:** `capstones/p4-saas`

**Acceptance contract:** `book/projects/P4-scalable-saas.md`

**Evidence:** [runtime-evidence-2026-12-24.md](runtime-evidence-2026-12-24.md)

**Base commit:** `696490aa308983e82eb6d0d677b1907d80e5ef43` plus uncommitted P4–P7 changes.

**Rule:** source or a test harness is not a PASS; each row below is tied to an executed artifact.

## Milestone status

| Milestone / requirement | Evidence | Status |
|---|---|---|
| M1 tenant model, transaction-local context, RLS + FORCE and negative control | 7-test local suite on ephemeral PostgreSQL 19/Redis 8; `pytest-2026-12-24.txt`; `python -m pytest`: `7 passed, 1 warning in 17.04s`; expanded workflow passed earlier on `c32a2fa6c19e6c76a6af92898a0e9671183328d2` | **PASS — local suite; final exact-head CI rerun pending** |
| M2 RBAC, per-tenant token bucket, bounded job queue | Same 7-test suite covers member 403, 429/Retry-After, unaffected second tenant and bounded queue; `runtime-worker-2026-12-22.log` | **PASS — local suite** |
| M3 tenant cache, read-your-writes, PgBouncer | Synthetic 2 s lag test; real replay-pause drill logged lag `32.295s` and API returned pinned `after-lag`; PgBouncer benchmark 81,878 tx, 8,573.97 TPS, 0 failed | **PASS — local runtime, short drill** |
| M4 durable jobs, idempotent usage, audit | Local tests plus `runtime-worker-2026-12-22.log`: duplicate key did not double-count; role change audited | **PASS — local runtime** |
| M5 RED metrics, trace, dashboards and burn-rate alert | `prometheus-after-2026-12-22.json` (6,152 total; 6,000 project requests; p95 35.2 ms); Jaeger trace `598ec527294a8d9600845f0a7d8cc479` with API server + 4 PostgreSQL spans; `alert-firing-2026-12-22.json` (P4FastBurnRate firing at 02:41:33.548563913Z); Grafana provisioning validated | **PASS — local runtime; 30-day SLO and panel screenshot not measured** |
| M6 load, backup/PITR, failover, rotation, outage, blue-green | k6 accepted run 6,001 requests, 99.58 RPS, 0 failed, 0 dropped, p95 34.88 ms, p99 125.34 ms; logical restore RTO 3 s / RPO 2.342 s; PITR RTO 36 s / RPO 0.154 s; failover 78 s; rejoin 16 s; rotation 139 s; Redis outage ~8.2 s; deploy 72 s / rollback 7 s; failed-readiness guard left `api` active | **PASS — local runtime drills; see boundaries** |
| Quality gates | `ruff check .`: `All checks passed!` (ruff 0.17.8); `mypy app`: `Success: no issues found in 3 source files` (mypy 1.20.2; added to dev deps and CI); local tests above | **PASS — local; exact-head CI pending** |

## Implementation notes

- PostgreSQL 19 has logical streaming standby, `wal_log_hints=on`, checksums and WAL archiving. The archive command now writes `%f.partial` then atomically renames to `%f`.
- Nginx blue-green upstream switching, transaction-pooled PgBouncer, tenant-safe cache keys, bounded per-tenant queue and replica reads with read-your-writes pinning are implemented.
- Prometheus multiprocess metrics and tenant labels now record endpoint and tenant RED data. SQLAlchemy and FastAPI OpenTelemetry instrumentation emits API→DB traces.
- The accepted load was run with the OTel collector/Jaeger stopped because those processes plus k6 contended in the 3.68 GiB VM; tracing was separately captured at low traffic. This limitation must be included in capacity claims.
- Failover swapped the topology: `replica` (`5440`) is now primary and `postgres` (`5439`) is rejoined standby. `P4_ACTIVE_DB_HOST` and PgBouncer point at `replica`; the failover script assumes the original topology and needs restoration before another run.

## Outstanding before overall sign-off

1. Commit the final working-tree changes and re-run the exact-head GitHub Actions workflow; the earlier pass at `c32a2fa...` predates final edits.
2. Obtain independent review of the raw local artifacts and reproduction commands.
3. Do not upgrade the short local load/SLO checks to a production 30-day SLO claim.
4. Re-run `pg_rewind` on a genuinely divergent history if a rewind-specific claim is needed; this run rejoined cleanly with `no rewind required`.
