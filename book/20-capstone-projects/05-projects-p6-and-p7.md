# 20.5 — Projects P6 and P7

Extend the portfolio with a URL shortener at scale and a production-hardening game day.

## Part E — 🟡 Project P6 and P7

### E.1 P6 — URL shortener at scale

Small surface, serious scale. Build create/redirect/expiry/analytics with:

- 10K+ RPS reads, cache-aside with a CDN in front.
- Hot-key protection and cache-penetration defense (cache negative lookups).
- Abuse controls: rate limits, target-URL allow/deny rules, SSRF checks.
- Deliverables: a design doc, a load report, and a runbook.

### E.2 P7 — Production hardening and game day

Take a system you already built and prove you can operate it:

- [ ] SLOs and dashboards.
- [ ] Alerts with runbooks.
- [ ] Backup + PITR restore drill (measured).
- [ ] Failover drill (measured).
- [ ] Secret rotation drill.
- [ ] Dependency outage simulation.
- [ ] Incident postmortem.
- [ ] Cost review.

Deliverable: a five-page operations report with **actual measurements**, not promises.

### E.3 Checkpoint

- [ ] You can state your system's p95 latency and its availability SLO.
- [ ] You have a runbook that another engineer could follow.
