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

## What does not exist

- No P4 service source tree, migrations, RLS policies, tenant middleware, RBAC,
  rate limiting, cache layer, replica routing, job runner, metering, dashboards,
  or deployment manifests.
- No P4 test suite, no measured load report, no restore/rollback run, no
  two-tenant isolation test artifacts.

`git ls-files` at the audited commit contains only `book/`, `docs/`, `scripts/`,
`sql/`, `sqlalchemy-lab/`, `tests/`, and root files. The only code is the
SQLAlchemy lab, the checkout/MFA test files, and course scripts. The local
`projects/` directory is gitignored and is not part of this repository.

## Acceptance criteria vs evidence

| Milestone | Acceptance criterion | Evidence in repo | Result |
|---|---|---|---|
| M1 | Two-tenant test proves cross-tenant id → 404; raw query under tenant B returns zero of A's rows; removing the policy fails the test | None | **NOT SUPPLIED** |
| M2 | `member` gets 403 on admin routes; over-limit → 429 + `Retry-After`; second tenant unaffected | None | **NOT SUPPLIED** |
| M3 | 2 s injected replica lag still passes create-then-read; disabling tenant cache isolation fails a test | None | **NOT SUPPLIED** |
| M4 | Replayed job does not double-count usage; admin action appears in audit log | None | **NOT SUPPLIED** |
| M5 | Load test moves the dashboard; forced error spike fires the alert | None | **NOT SUPPLIED** |
| M6 | Documented p95 at target RPS; restore within target; rollback exercised | None | **NOT SUPPLIED** |

## Why it is blocked (not failed)

The acceptance tests require a running P4 implementation. The repository ships
the specification and the knowledge to build it, but not the service. Marking
these PASS would require fabricating results, which is out of scope. No P4
sign-off is claimed.

## To close it

Supply the P4 implementation (or a linked repository/commit) and then run the
M1–M6 acceptance tests in CI against PostgreSQL 19, attaching the artifacts
here.
