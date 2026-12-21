# P7 operations harness and acceptance status

**Target system:** P4 SaaS  
**Acceptance contract:** book/20-capstone-projects/05-projects-p6-and-p7.md §E.2

## Implemented harness

- Proposed availability/latency SLOs, Prometheus multi-window burn-rate rules and Grafana dashboard provisioning.
- P4 RED metrics, OpenTelemetry FastAPI/SQLAlchemy traces, OTLP Collector and Jaeger.
- Private Docker monitoring network shared by P4 API slots and P7 Prometheus/Grafana/Jaeger.
- Logical pg_dump/pg_restore and physical basebackup/PITR measurement scripts.
- PostgreSQL 19 standby promotion (with explicit replica `application_name`), pg_rewind rejoin, JWT/DB credential rotation, Redis outage, blue-green deploy/rollback and forced-error alert scripts. Failover now restarts services if the zero-lag precheck aborts before fencing, and never auto-restarts a fenced primary.
- Game-day plan, five-page report template, postmortem template, and cost-review template.

## Acceptance matrix

| Requirement | Current state |
|---|---|
| SLOs and dashboards | SLO definitions, metrics and dashboard configuration implemented; P7 configuration-validation workflow passed; actual measurement window and dashboard verification pending |
| Alerts with runbooks | Multi-window fast/slow burn-rate rules and response guidance authored; P7 configuration-validation workflow passed; Prometheus firing drill pending |
| Backup + PITR restore (measured) | Logical restore and physical basebackup/PITR scripts authored; target restore and measured RTO/RPO pending |
| Failover drill (measured) | P4 PostgreSQL 19 streaming standby, zero-lag fence/promote, pg_rewind rejoin and verification scripts implemented; execution and measured RTO/RPO pending |
| Secret rotation | JWT + active-primary DB password rotation script checks old-token rejection and old-password revocation; execution/new-token verification pending |
| Dependency outage | Redis outage script authored; execution, alert delay and recovery measurement pending |
| Incident postmortem | Template only; no P7 incident executed |
| Cost review | Template only; no actual deployment bill or measured cost supplied |
| Blue-green deployment/rollback | Nginx two-slot deployment and rollback scripts authored; execution and measured rollback pending |
| Dashboard/alert drill | Guarded 500 injection script checks P4FastBurnRate and disables injection on exit; P7 configuration-validation workflow passed; runtime execution pending |
| Five-page operations report | Template only; no acceptance report until all measurements exist |

No P7 game-day pass or sign-off is claimed.
