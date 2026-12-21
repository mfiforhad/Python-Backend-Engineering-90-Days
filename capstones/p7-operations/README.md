# P7 — Production operations and game day

P7 operates a previously built capstone (the P4 SaaS service is the initial target). Its acceptance contract is section E.2 of book/20-capstone-projects/05-projects-p6-and-p7.md.

## Deliverables in this workspace

- SLO definitions and Prometheus alert rules.
- Game-day sequence and evidence checklist.
- Backup/restore and dependency-outage drill scripts.
- Postmortem and cost-review templates.
- Five-page operations report template.

## Current status

This is an operations harness, not a completed game day. No P7 dashboard, alert firing, P7-system restore/failover, secret rotation, dependency outage, postmortem, or cost review is claimed as executed. The Chapter 16/17 PostgreSQL lab evidence remains technique evidence only and is not substituted for P7 acceptance.

## Safe execution boundary

Use only disposable local containers and synthetic data. Do not point these scripts at production. Record exact commit, versions, start/end timestamps, commands, raw output, and measured RTO/RPO. Do not fill report fields with targets or estimates and label them measurements.
