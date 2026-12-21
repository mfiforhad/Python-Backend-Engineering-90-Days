# P7 operations harness and acceptance status

**Target system:** P4 SaaS  
**Acceptance contract:** book/20-capstone-projects/05-projects-p6-and-p7.md §E.2

## Implemented harness

- Proposed availability/latency SLOs and Prometheus alert rules.
- P4 RED metrics endpoint and Grafana dashboard provisioning.
- Private Docker monitoring network shared by P4 API and P7 Prometheus/Grafana.
- Backup/restore measurement script (requires a fresh restore target and known-write marker).
- JWT + P4 runtime DB password rotation script with old-token rejection check.
- Redis dependency-outage script.
- Game-day plan, five-page report template, postmortem template, and cost-review template.

## Acceptance matrix

| Requirement | Current state |
|---|---|
| SLOs and dashboards | SLO definitions, metrics and dashboard configuration implemented; actual measurement window and dashboard verification pending |
| Alerts with runbooks | Prometheus alert rules and response guidance authored; firing/notification drill pending |
| Backup + PITR restore (measured) | Script authored; P7-system restore and measured RTO/RPO pending |
| Failover drill (measured) | **BLOCKED** — P4 compose and failover/rejoin scripts now define a PostgreSQL 19 streaming standby; execution and measured RTO/RPO are pending. Chapter 16/17 evidence is not substituted |
| Secret rotation | Script authored; execution and new-token/database-credential verification pending |
| Dependency outage | Redis outage script authored; execution, alert delay and recovery measurement pending |
| Incident postmortem | Template only; no P7 incident executed |
| Cost review | Template only; no actual deployment bill or measured cost supplied |
| Five-page operations report | Template only; no acceptance report until all measurements exist |

No P7 game-day pass or sign-off is claimed.
