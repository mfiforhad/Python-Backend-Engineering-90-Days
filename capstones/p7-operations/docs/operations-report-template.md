# P7 five-page operations report — evidence template

**Status:** TEMPLATE — not an acceptance report until every required measurement is filled from an executed game day.  
**System:** P4 SaaS  
**Commit:**  
**Environment and versions:**  
**Execution date/time (UTC):**  

## Page 1 — Service objectives and observability

State the availability and latency SLOs. Attach dashboard snapshots. Record the actual measurement window, eligible request count, successful request count, p50/p95/p99, 5xx ratio, and alert firing delay. Link raw Prometheus query exports and alert history.

## Page 2 — Backup and point-in-time recovery

Record the exact backup command, dump checksum/size, restore target, schema/data verification, start/end timestamps, measured RTO, and measured RPO from a known-write marker. Record failures and data excluded by backup flags.

## Page 3 — Failover and rollback

Record primary/standby topology, fencing evidence, promotion timeline, client reconnection time, measured RTO/RPO, split-brain negative control, old-primary rejoin, and rollback. If no standby exists, mark this page BLOCKED; Chapter 16/17 technique drills are not P7 evidence.

## Page 4 — Secret rotation and dependency outage

For secret rotation, record old-token rejection, new-token success, DB credential revocation, readiness and restart times. For dependency outage, record the injected Redis outage window, 5xx/p95, alert timestamps, recovery time, and data/cache correctness checks.

## Page 5 — Incident review and cost

Attach an incident postmortem with an actual game-day timeline, root cause, impact, and corrective actions. Include actual provider bill/resource cost, utilization, egress, observability and backup cost, cost per million successful requests, and optimization actions. If there was no billable deployment, state the scope and do not invent costs.

## Sign-off checklist

- [ ] SLO dashboard and alert evidence attached.
- [ ] Backup/PITR measured RTO and RPO meet the declared targets.
- [ ] Failover measured RTO/RPO and rollback verified on the P4 system.
- [ ] Secret rotation verified, old secrets revoked.
- [ ] Dependency outage injected, alerted, and recovered.
- [ ] Incident postmortem completed.
- [ ] Cost review uses actual usage and price evidence.
- [ ] Independent reviewer checked raw artifacts and reproduced critical results.

**Verdict:** NOT SIGNED OFF until every box is supported by evidence.
