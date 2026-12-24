# Capstone implementation workspaces

The portfolio capstone specifications live in book/projects and remain the acceptance contracts. Executable implementations and test harnesses are kept here so the course source, project code, and measured evidence are reviewable in one repository.

| Project | Workspace | Current implementation and evidence |
|---|---|---|
| P4 — scalable multi-tenant SaaS | p4-saas | M1/M2 passed on PostgreSQL 19 + Redis 8 CI (3 tests). M3 cache/read-your-writes, M4 jobs/audit, M5 RED metrics and M6 standby/failover harness added; latest CI and measured M3–M6 drills pending. |
| P5 — distributed order processing | p5-orders | Three service databases, outboxes, concurrency-safe idempotency, idempotent charge/reservation/refund, saga compensation, RabbitMQ workers, DLQ/replay and per-consumer Prometheus metrics added. Expanded CI, full worker-driven saga, Jaeger trace and measured M5–M6 drills pending. |
| P6 — URL shortener at scale | p6-url-shortener | PostgreSQL/Redis redirect service behind a local Nginx edge cache with hot-key request coalescing, URL abuse controls, Redis Stream analytics consumer, k6 10K RPS harness, design/runbook added. CI pending; managed CDN/Redis Cluster and 10K+ RPS measurement not supplied. |
| P7 — production operations/game day | p7-operations | Prometheus/Grafana SLO harness, backup/restore, secret rotation, dependency-outage, failover/rejoin scripts and report templates added. No P7 game day has been executed; measured report, postmortem and actual cost review remain open. |

A milestone is complete only when its unchanged specification acceptance criteria pass against the declared infrastructure and the exact output is retained under docs/evidence. A source tree or passing unit-only tests do not establish load, resilience, or production-operation acceptance.
