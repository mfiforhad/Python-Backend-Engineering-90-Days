# P7 — Production operations and game day

P7 operates a previously built capstone (the P4 SaaS service is the initial target). Its acceptance contract is section E.2 of book/20-capstone-projects/05-projects-p6-and-p7.md.

## Deliverables in this workspace

- SLO definitions, Prometheus alert rules, Grafana dashboards and Jaeger distributed tracing.
- Game-day sequence and evidence checklist.
- Logical and physical backup/PITR restore, failover/rejoin, secret-rotation, dependency-outage and blue-green deployment/rollback drill scripts.
- Postmortem and cost-review templates.
- Five-page operations report template.

## Current status

The P7 GitHub Actions configuration-validation workflow passed on code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`, validating shell scripts, Grafana JSON, Prometheus configuration and rules, OpenTelemetry collector configs, Nginx configs and Compose manifests. This is not a completed game day. Dashboard/alert verification, P7-system restore/failover, secret rotation, dependency outage, postmortem, and cost review have not yet been executed or measured. The Chapter 16/17 PostgreSQL lab evidence remains technique evidence only and is not substituted for P7 acceptance.

## Start the disposable system

1. Copy capstones/p4-saas/.env.example to capstones/p4-saas/.env and replace the JWT secret with a random value.
2. Start P4 with docker compose up -d --build from capstones/p4-saas and wait for /readyz.
3. Start P7 monitoring with docker compose up -d from capstones/p7-operations. Prometheus and Grafana join the private p4-observe-net network.
4. Use scripts/failover-p4.sh and scripts/rejoin-old-primary.sh only after capturing a baseline and confirming this is a disposable stack.

## Safe execution boundary

Use only disposable local containers and synthetic data. Do not point these scripts at production. Record exact commit, versions, start/end timestamps, commands, raw output, and measured RTO/RPO. Do not fill report fields with targets or estimates and label them measurements.
