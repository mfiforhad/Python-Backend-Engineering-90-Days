# 20.3 — Project P4 — Scalable Multi-Tenant SaaS

Build a tenant-safe SaaS backend with isolation, replica reads, caching, observability, and SLOs.

## Part C — 🟡 Project P4: scalable multi-tenant SaaS

Full spec: [P4 — Scalable multi-tenant SaaS](../projects/P4-scalable-saas.md). This part is the teaching tour; the spec is the acceptance contract.

### C.1 The problem

Build a backend that serves many companies (tenants) from one deployment. Each tenant has users, projects, and usage. The hard requirements are **isolation**, **fairness**, and **operability**: tenant A must never see tenant B's data, one heavy tenant must not starve others, and operators must be able to see and recover the system.

### C.2 Requirements

**Functional**

- Tenants can sign up; users belong to exactly one tenant.
- Roles within a tenant: `owner`, `admin`, `member`.
- Projects are scoped to a tenant; members see only their tenant's projects.
- Usage events are recorded per tenant for metering and limits.
- Audit log records privileged actions.

**Non-functional**

- Tenant isolation enforced in the database, not only in code.
- Per-tenant rate limits and quotas.
- Reads may be served from a replica with a documented staleness budget.
- SLOs: availability and p95 latency, with dashboards and alerts.
- Backups plus a measured restore drill; a documented failover.

### C.3 Schema hint

```sql
CREATE TABLE tenants (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name        text NOT NULL,
  slug        text NOT NULL UNIQUE,
  plan        text NOT NULL DEFAULT 'free'
);
CREATE TABLE users (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenants(id),
  email         text NOT NULL,
  password_hash text NOT NULL,
  role          text NOT NULL DEFAULT 'member',
  is_active     boolean NOT NULL DEFAULT true,
  UNIQUE (tenant_id, email)
);
CREATE TABLE projects (
  id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid NOT NULL REFERENCES tenants(id),
  name      text NOT NULL,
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
CREATE INDEX ix_usage_tenant_time ON usage_events (tenant_id, occurred_at);
```

> 🧠 **Why `(tenant_id, email)` is unique, not `email`:** the same human may belong to two tenants. Make the business rule explicit in the constraint.

### C.4 Tenant isolation: defense in depth

Isolation is a stack of layers. Relying on any single one is a common and expensive mistake.

```mermaid
flowchart TD
    A[Request] --> B[Auth: token carries tenant_id]
    B --> C[Repository: every query filters tenant_id]
    C --> D[Row-Level Security: DB enforces tenant_id = current_setting]
    D --> E[Data]
```

*Figure C.1 — isolation is enforced at auth, repository, and database layers.*

```sql
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON projects
  USING (tenant_id = current_setting('app.tenant_id')::uuid);
```

Set the tenant at the start of each transaction:

```sql
SET LOCAL app.tenant_id = '...';
```

> ⚠️ RLS is a safety net, not a replacement for application-level scoping. A superuser or table owner bypasses RLS unless `FORCE ROW LEVEL SECURITY` is set. Test the isolation, do not assume it.

### C.5 Replica reads and the staleness budget

Writes go to the primary; a documented subset of reads go to a replica. The dangerous case is **read-your-writes**: a user creates a project and immediately does not see it.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant P as Primary
    participant R as Replica
    C->>A: POST /projects
    A->>P: INSERT ... RETURNING id
    A-->>C: 201 with id
    C->>A: GET /projects/{id}
    A->>R: SELECT ... (may be stale)
    R-->>A: 404 (lag)  ← the bug
```

*Figure C.2 — replica lag can break read-your-writes right after a write.*

Fixes: route reads for recent writes to the primary, carry a write timestamp and require a replica at least that fresh, or pin a user to the primary briefly after a write. Document the staleness budget in `docs/architecture.md`.

### C.6 Caching and noisy neighbors

- Cache per-tenant public data with **tenant id in the key** so tenants never share entries.
- Add jitter to TTLs and a single-flight lock to avoid a stampede after a deploy.
- Enforce per-tenant rate limits (token bucket) so one tenant cannot consume the whole pool.
- Bound the background job queue per tenant; a big import should not starve everyone else.

### C.7 Observability and SLOs

Emit RED metrics (rate, errors, duration) per endpoint and per tenant label. Define:

- **Availability SLI:** successful requests / total.
- **Latency SLI:** p95 under a target (e.g., 300 ms).
- **Error budget:** the allowed failure rate in a window.
- **Alerts:** burn-rate alerts, not raw threshold spikes.

### C.8 Milestones

- [ ] M1: tenant model, repository scoping, RLS, isolation tests.
- [ ] M2: RBAC, per-tenant rate limits and quotas.
- [ ] M3: caching, pool sizing, replica reads with a staleness budget.
- [ ] M4: background jobs, audit log, usage metering.
- [ ] M5: metrics, traces, SLOs, dashboards, alerts.
- [ ] M6: load test, DR drill, blue-green deploy, runbook.

### C.9 Checkpoint

- [ ] A second tenant cannot see the first tenant's projects (proven by test and by RLS).
- [ ] You can explain your staleness budget in one sentence.
- [ ] Your dashboard shows rate, errors, and p95 latency.
