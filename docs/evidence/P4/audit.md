# P4 — Scalable multi-tenant SaaS: acceptance audit

**Audit date:** 2026-12-24

**Acceptance contract:** `book/projects/P4-scalable-saas.md`

**Base commit:** `696490aa308983e82eb6d0d677b1907d80e5ef43` plus uncommitted P4–P7 changes.

**Verdict:** **LOCAL RUNTIME ACCEPTANCE — PASS for M1–M6 within the disclosed local scope; overall technical sign-off WITHHELD pending final exact-head CI and independent review.**

## Criteria vs evidence

| Milestone | Required acceptance | Evidence | Result |
|---|---|---|---|
| M1 | Two-tenant isolation, cross-tenant 404, raw-SQL RLS proof and RLS-disabled negative control | 7-test local suite on ephemeral PostgreSQL 19/Redis 8; `pytest-2026-12-24.txt` (7 passed in 17.04s); earlier expanded CI pass on `c32a2fa...` | PASS local / CI rerun pending |
| M2 | RBAC 403, per-tenant 429 + Retry-After with second tenant unaffected, bounded job queue | Same acceptance suite; local runtime worker log | PASS local |
| M3 | Tenant cache isolation, read-your-writes under lag, PgBouncer sizing | Synthetic 2 s lag test; real replay-pause drill (lag 32.295 s, pinned API read returned `after-lag`); PgBouncer benchmark 8,573.97 TPS, 0 failed | PASS local |
| M4 | Replay-safe durable jobs/metering; audited privileged action | Acceptance suite plus `runtime-worker-2026-12-22.log` (duplicate key no double-count; role mutation audited) | PASS local |
| M5 | Load moves RED dashboard/metrics, forced error fires alert, API→DB trace | Prometheus before/after: 98 → 6,152 total, 6,000 project requests, p95 35.2 ms; Jaeger trace `598ec527294a8d9600845f0a7d8cc479` with 4 PostgreSQL client spans; `P4FastBurnRate` firing at `2026-12-22T02:41:33.548563913Z` | PASS local |
| M6 | Target-RPS load with p95, measured restore RTO/RPO, failover/rejoin, secret rotation, outage and blue-green deploy/rollback | k6: 6,001 requests, 99.58 RPS, 0 failed, 0 dropped, p95 34.88 ms, p99 125.34 ms; logical RTO 3 s/RPO 2.342 s; PITR RTO 36 s/RPO 0.154 s; failover 78 s; rejoin 16 s; rotation 139 s; Redis outage ~8.2 s; deploy 72 s / rollback 7 s; failed-readiness guard left old slot active | PASS local |

Full measurements, raw drills and boundaries: [runtime-evidence-2026-12-24.md](runtime-evidence-2026-12-24.md).

## Test and CI boundary

- Final local host run: `7 passed, 1 warning in 17.04s` against disposable PostgreSQL 19 and Redis 8; `ruff check .` (0.17.8): `All checks passed!`; `mypy app` (1.20.2): `Success: no issues found in 3 source files`. Mypy is declared in the P4 dev group and added as a CI step.
- CI workflow passed on code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2` (including P4 acceptance). The current worktree has additional P4–P7 fixes and evidence documents and has not been committed or re-run in CI. No CI PASS is claimed for the final head.

## Disclosed limitations / non-claims

- The 99.58 RPS load ran about 60 seconds on a 3.68 GiB local Docker VM, not a production or 30-day SLO window.
- The accepted load ran with OTel collector/Jaeger stopped to avoid local VM contention; API→DB tracing was verified separately at low traffic.
- Rejoin reported `no rewind required` because the fenced primary had shut down cleanly; no divergent-history rewind claim is made.
- Grafana panels are provisioned and validated; no panel screenshot audit was retained. Prometheus queries and alert-query output are retained.
- After failover, the promoted primary is Compose service `replica` at `127.0.0.1:5440`; `postgres` at `5439` is standby.

## To close overall sign-off

1. Commit final changes and run CI on that exact commit.
2. Independent reviewer verifies raw artifacts and reproduces critical drills.
3. Record an owned, longer-window SLO measurement and production-like resource plan if the claim needs to exceed local acceptance.
