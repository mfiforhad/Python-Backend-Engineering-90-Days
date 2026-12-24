# P4 — Scalable Multi-Tenant SaaS Backend

**Series:** P (multi-chapter, portfolio-grade)
**Chapters:** `15`, `16`, `17`, `20` (with `05`–`14` as prerequisites)
**Estimated time:** 20–30 hours
**Prerequisite:** a working single-tenant API through Chapter 14, Docker, PostgreSQL 19, Redis, a load tool.

## 1. Problem statement

Build a backend that serves many companies (**tenants**) from one deployment. Each tenant has users, roles, projects, and usage. The system must guarantee that one tenant can never read or affect another, that one heavy tenant cannot starve the rest, and that operators can measure, alert on, and recover the system.

The interesting part is not CRUD. It is the guarantees:

- Tenant A cannot reach Tenant B's data, even through a crafted id.
- A burst from one tenant does not degrade another (no noisy neighbor).
- Reads may come from a replica without breaking read-your-writes.
- The team can see p95 latency, errors, and saturation, and can restore from backup with a measured RTO.

Real-world analogue: the multi-tenant control plane behind a B2B SaaS product — the layer that every customer logs into but none can see past their own boundary.

## 2. Requirements

### Functional

- Tenants sign up and receive a stable `slug`.
- Users belong to exactly one tenant; emails are unique **within** a tenant.
- Roles within a tenant: `owner`, `admin`, `member`.
- Projects are scoped to a tenant; members see only their tenant's projects.
- Usage events are recorded per tenant for metering and quota enforcement.
- An audit log records privileged actions (role change, delete, settings).
- Admins can list and filter tenant users; members cannot.

### Non-functional

- **Isolation:** enforced in auth, repository, and database (RLS with `FORCE`).
- **Fairness:** per-tenant rate limits and quotas; bounded background jobs per tenant.
- **Reads:** a documented staleness budget; read-your-writes preserved.
- **Observability:** RED metrics per endpoint and tenant label; traces; SLOs and burn-rate alerts.
- **Recovery:** backups plus a measured restore drill; a documented failover.
- **Quality:** unit + integration tests in CI; `ruff` and `mypy` clean.
- **Stack:** FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL 19, Redis, PgBouncer, a load tool.

## 3. Architecture

```mermaid
flowchart TD
    C[Clients] --> LB[Load balancer / Nginx]
    LB --> A1[API instance 1]
    LB --> A2[API instance 2]
    A1 --> PB[PgBouncer]
    A2 --> PB
    PB --> P[(Primary)]
    P --> R[(Read replica)]
    A1 --> RD[(Redis: cache, limits, rw-window)]
    A2 --> RD
    A1 --> Q[Worker queue]
    Q --> W[Workers]
    W --> P
    A1 -.metrics/traces.-> O[Prometheus / OTel]
```

*Figure 1 — stateless API instances behind a balancer, pooled to a primary with a replica, Redis for cache/limits, workers for jobs.*

## 4. Database and API design

### Schema

```sql
CREATE TABLE tenants (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name       text NOT NULL,
  slug       text NOT NULL UNIQUE,
  plan       text NOT NULL DEFAULT 'free',
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE users (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenants(id),
  email         text NOT NULL,
  password_hash text NOT NULL,
  role          text NOT NULL DEFAULT 'member'
                 CHECK (role IN ('owner','admin','member')),
  is_active     boolean NOT NULL DEFAULT true,
  created_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, email)
);

CREATE TABLE projects (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  uuid NOT NULL REFERENCES tenants(id),
  name       text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, name)
);

CREATE TABLE usage_events (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id   uuid NOT NULL REFERENCES tenants(id),
  metric      text NOT NULL,
  quantity    integer NOT NULL CHECK (quantity > 0),
  occurred_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_usage_tenant_time ON usage_events (tenant_id, occurred_at DESC);

CREATE TABLE audit_log (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id  uuid NOT NULL REFERENCES tenants(id),
  actor_id   uuid REFERENCES users(id),
  action     text NOT NULL,
  resource   text NOT NULL,
  metadata   jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now()
);
```

### Row-level security

```sql
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON projects
  USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Apply equivalent ENABLE + FORCE + USING + WITH CHECK policies
-- to every tenant-owned table, not just projects:
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE users FORCE ROW LEVEL SECURITY;
CREATE POLICY users_tenant_isolation ON users
  USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

ALTER TABLE usage_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_events FORCE ROW LEVEL SECURITY;
CREATE POLICY usage_tenant_isolation ON usage_events
  USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log FORCE ROW LEVEL SECURITY;
CREATE POLICY audit_tenant_isolation ON audit_log
  USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
```

Every request sets the tenant inside the same transaction that performs its queries. In PostgreSQL, `SET LOCAL` takes a literal; when binding a value from application code, use `SELECT set_config('app.tenant_id', :tenant_id, true)` (for example, through SQLAlchemy `text()`). The third argument makes the setting transaction-local.

### API sketch

| Method | Path | Notes |
|---|---|---|
| POST | `/api/v1/tenants` | Sign up a tenant + owner |
| POST | `/api/v1/auth/login` | Returns access + refresh tokens with `tenant_id` claim |
| GET | `/api/v1/projects` | Tenant-scoped list, cursor paginated |
| POST | `/api/v1/projects` | Create; sets read-your-writes window |
| GET | `/api/v1/projects/{id}` | 404 for another tenant's id |
| GET | `/api/v1/admin/users` | `admin`/`owner` only |
| GET | `/api/v1/usage` | Metering summary for the tenant |
| GET | `/healthz`, `/readyz` | Liveness vs readiness |

## 5. Milestones and acceptance tests

### M1 — Tenant model, scoping, RLS
- Tenant/user/project tables with constraints; `(tenant_id, email)` unique.
- Repository scoping plus RLS with `FORCE`.
- **Acceptance:** a two-tenant test proves a cross-tenant id returns 404 and a raw query under tenant B returns zero of A's rows; removing the policy fails the test.

### M2 — RBAC and limits
- Role checks on admin endpoints; object-level checks on resources.
- Per-tenant token-bucket rate limit in Redis; per-tenant job queue bound.
- **Acceptance:** a `member` gets 403 on admin routes; exceeding the limit returns 429 with `Retry-After`; a second tenant is unaffected by the first tenant's burst.

### M3 — Caching, pooling, replica reads
- Cache-aside for tenant-scoped public data, tenant id in the key.
- PgBouncer transaction pooling; documented pool sizing.
- Replica reads with a read-your-writes window.
- **Acceptance:** a 2s injected replica lag still passes a create-then-read test; disabling isolation between tenants' cache keys fails a test.

### M4 — Jobs, audit, metering
- Background jobs drain a queue; idempotent job handlers.
- Audit log written for privileged actions.
- Usage events recorded and summarized per tenant.
- **Acceptance:** a replayed job does not double-count usage; an admin action appears in the audit log.

### M5 — Observability and SLOs
- RED metrics per endpoint and tenant label; at least one trace across API → DB.
- Dashboard with availability and p95 latency; burn-rate alerts.
- **Acceptance:** a load test moves the dashboard; a forced error spike fires the alert.

### M6 — Load, DR, deploy
- Load report with before/after a tuning change.
- Backup + restore drill with measured RTO/RPO; documented failover.
- Blue-green deploy and a runbook.
- **Acceptance:** documented p95 at a target RPS; restore completes within the target; rollback path is exercised.

## 6. Testing, security, deployment, performance

- **Testing:** isolation matrix (two tenants × each endpoint), RBAC matrix, replica-lag test, job idempotency, a failure-injection test.
- **Security:** RLS + `FORCE`, object-level authz, secrets in a secret store, least-privilege DB roles, SSRF-safe outbound calls, encrypted backups with object lock.
- **Deployment:** containers, Nginx/TLS, PgBouncer, blue-green, CI gates (lint, type-check, test, image build).
- **Performance:** a load report with p50/p95/p99, RPS, and error rate; identify the first bottleneck and the change that moved it.

## 7. Rubric

| Criterion | Weight |
|---|---|
| Tenant isolation (proven by test and RLS) | 25% |
| Scalability (cache, pool, replica, fairness) | 20% |
| Observability (metrics, traces, SLOs, alerts) | 20% |
| Disaster recovery (measured RTO/RPO) | 15% |
| Tests and CI | 10% |
| Docs, ADRs, and demo | 10% |

## 8. Practice

1. Write the isolation test before the endpoint; watch it fail, then pass.
2. Inject replica lag and prove read-your-writes still holds.
3. Break the cache-key tenant prefix; confirm the test catches the leak.
4. Run a burst from one tenant and show a second tenant's p95 is unchanged.
5. Perform a restore drill and record the measured RTO and RPO.
6. Write two ADRs: RLS-vs-app-only isolation, and replica reads with a staleness budget.
7. Produce a one-page operations report with real numbers.

## 9. Chapter links

- [15 — Performance & Load Testing](../15-performance-load-testing/README.md)
- [16 — Database Scaling & HA](../16-database-scaling-ha/README.md)
- [17 — Disaster Recovery](../17-disaster-recovery/README.md)
- [20 — Capstone Projects](../20-capstone-projects/README.md)
