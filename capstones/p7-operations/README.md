# P7 — Production operations and game day

P7 operates a previously built capstone (the P4 SaaS service is the initial target). Its acceptance contract is section E.2 of book/20-capstone-projects/05-projects-p6-and-p7.md.

## Deliverables in this workspace

- SLO definitions, Prometheus alert rules, Grafana dashboards and Jaeger distributed tracing.
- Game-day sequence and evidence checklist, including `scripts/redis-outage-evidence.sh` for timestamped request probes and Prometheus alert snapshots.
- Logical and physical backup/PITR restore, failover/rejoin, secret-rotation, dependency-outage and blue-green deployment/rollback drill scripts.
- **Executed reports:** [five-page operations report](docs/operations-report.md), [controlled-incident postmortem](docs/postmortem.md), and [local cost review](docs/cost-review.md).
- Templates retained for re-execution: `docs/operations-report-template.md`, `docs/postmortem-template.md`, `docs/cost-review-template.md`.

## Current status

A local disposable game day was executed against the P4 SaaS stack on 2026-12-22 through 2026-12-24 UTC. Measured results: k6 accepted load 6,001 requests at 99.58 RPS with 0 failures, p95 34.88 ms; logical restore RTO 3 s / RPO 2.342 s; PITR RTO 36 s / RPO 0.154 s; failover 78 s; rejoin 16 s; secret rotation 139 s; Redis outage about 8.2 s; blue-green deploy 72 s / rollback 7 s; `P4FastBurnRate` fired at `2026-12-22T02:41:33.548563913Z`; API→DB trace `598ec527294a8d9600845f0a7d8cc479` captured. Configuration validation passed on 2026-12-24 (`docs/evidence/P7/config-validation-2026-12-24.txt`).

Operational sign-off is **withheld**: no independent reviewer has verified the artifacts, and the original game day did not retain panel screenshots or request-level outage metrics. A new timestamped capture script is now available (`scripts/redis-outage-evidence.sh`) to collect per-request status/latency, alert snapshots and Redis recovery timing; it has not yet been executed, so it adds no new runtime evidence. The latest verified pre-tooling docs head `c4d601958604f5c82745689d2bf1004d2fd821d3` passed all eight PR workflows; commits adding this capture tooling require their own CI and runtime verification. No production or 30-day SLO attainment is claimed. The executed scope and remaining gaps are documented in `docs/evidence/P7/runtime-evidence-2026-12-24.md` and `docs/evidence/P7/audit.md`.

## Start the disposable system

1. Copy capstones/p4-saas/.env.example to capstones/p4-saas/.env and replace the JWT secret with a random value.
2. Start P4 with docker compose up -d --build from capstones/p4-saas and wait for /readyz.
3. Start P7 monitoring with docker compose up -d from capstones/p7-operations. Prometheus and Grafana join the private p4-observe-net network.
4. Use scripts/failover-p4.sh and scripts/rejoin-old-primary.sh only after capturing a baseline and confirming this is a disposable stack.

## Safe execution boundary

Use only disposable local containers and synthetic data. Do not point these scripts at production. Record exact commit, versions, start/end timestamps, commands, raw output, and measured RTO/RPO. Do not fill report fields with targets or estimates and label them measurements.
