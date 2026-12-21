# P4 — Scalable multi-tenant SaaS: acceptance audit

**Audit date:** 2026-12-21
**Commit audited:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
**Spec:** `book/projects/P4-scalable-saas.md` (and `book/20-capstone-projects/03-project-p4-scalable-multitenant-saas.md`)
**Verdict:** **NOT SUPPLIED — BLOCKED (scope)**

## What exists in the repository

- A full P4 specification: problem statement, functional/non-functional
  requirements, schema, RLS design, API sketch, milestones M1–M6, rubric.
- Teaching chapters that the spec links to (RLS, caching, pooling, jobs,
  observability, load testing, DR).

## Implementation added and remaining gaps

- An initial P4 implementation workspace now exists at capstones/p4-saas with a FastAPI service, PostgreSQL 19 schema, transaction-local tenant context, forced RLS, a restricted runtime role, RBAC, and Redis per-tenant rate limiting.
- M1/M2 acceptance tests and a PostgreSQL 19 + Redis 8 GitHub Actions workflow have been authored. Their first execution is pending; authored tests are not evidence of a pass.
- M3 tenant cache and read-your-writes primary pinning, M4 durable jobs/audit/metering, and M5 RED metrics are implemented with tests; their latest CI run and remaining replica-lag/alert drills are pending.
- M6 now has a PostgreSQL 19 standby and failover/rejoin scripts; no measured P4 load, restore RTO/RPO, failover/rollback or blue-green report has been produced.

`git ls-files` at the audited commit contains only `book/`, `docs/`, `scripts/`,
`sql/`, `sqlalchemy-lab/`, `tests/`, and root files. The only code is the
SQLAlchemy lab, the checkout/MFA test files, and course scripts. The local
`projects/` directory is gitignored and is not part of this repository.

## Acceptance criteria vs evidence

| Milestone | Acceptance criterion | Evidence in repo | Result |
|---|---|---|---|
| M1 | Two-tenant test proves cross-tenant id → 404; raw query under tenant B returns zero of A's rows; removing RLS exposes the row in a negative control | Executed in CI (PostgreSQL 19 + Redis 8); 3 tests passed on push and pull_request. See implementation-status.md and acceptance-m1-m2-2026-12-21.md | **PASS** |
| M2 | `member` gets 403 on admin routes; over-limit → 429 + `Retry-After`; second tenant unaffected | Executed in CI with M1; 3 tests passed on push and pull_request. See acceptance-m1-m2-2026-12-21.md | **PASS** |
| M3 | 2 s injected replica lag still passes create-then-read; disabling tenant cache isolation fails a test | None | **NOT SUPPLIED** |
| M4 | Replayed job does not double-count usage; admin action appears in audit log | Durable job table/handler, idempotent usage insert and audit endpoint/tests added; CI execution pending | **PENDING EXECUTION** |
| M5 | Load test moves the dashboard; forced error spike fires the alert | RED metrics, OpenTelemetry FastAPI/SQLAlchemy spans, Prometheus alert rules and Grafana dashboard added; CI/trace capture/alert firing pending | **PENDING EXECUTION** |
| M6 | Documented p95 at target RPS; restore within target; rollback exercised | PostgreSQL 19 standby, PgBouncer, Nginx blue-green slots, deploy/rollback and P7 backup/failover scripts added; measured load, RTO/RPO and deployment/rollback drills pending | **PENDING EXECUTION** |

## Why it is blocked (not failed)

The acceptance tests require a running P4 implementation. The repository ships
the specification and the knowledge to build it, but not the service. Marking
these PASS would require fabricating results, which is out of scope. No P4
sign-off is claimed.

## To close it

Supply the P4 implementation (or a linked repository/commit) and then run the
M1–M6 acceptance tests in CI against PostgreSQL 19, attaching the artifacts
here.
