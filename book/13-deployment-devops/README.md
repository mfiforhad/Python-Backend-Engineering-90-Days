# 13 — Deployment and DevOps

**Status:** Topic-based migration complete; automated documentation validation passed; learner review remains pending.

## Purpose

Package, deploy, and safely operate the backend service with reproducible builds, controlled releases, and graceful failure handling.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Production container image](01-production-container-image.md) | Multi-stage Dockerfile, image hygiene, container security |
| 2 | [Deployable Compose stack](02-deployable-compose-stack.md) | Production-shaped Compose, service wiring, configuration/secrets |
| 3 | [Reverse proxy and TLS](03-reverse-proxy-and-tls.md) | Nginx, HTTPS, WebSockets, edge validation |
| 4 | [CI/CD from test to deploy](04-ci-cd-from-test-to-deploy.md) | Release workflow, image publishing, migration and deploy ordering |
| 5 | [Zero-downtime migrations](05-zero-downtime-migrations.md) | Expand/contract, backfills, lock-safe indexes |
| 6 | [Graceful shutdown, readiness, and releases](06-graceful-shutdown-readiness-and-releases.md) | Draining, health/readiness, feature flags, rolling/blue-green/canary, rollback |
| 7 | [Cloud deployment and failure drills](07-cloud-deployment-and-failure-drills.md) | Render path, smoke tests, cloud concepts, cost |
| 8 | [Practice and reference](08-practice-and-reference.md) | Usage decisions, production/security, common errors, exercises, recall, resources |

## Chapter boundary

Chapter 12 establishes automated test and quality gates. This chapter packages and releases the tested application. Chapter 14 develops the observability and incident-response capabilities needed to operate it. Continue to [Chapter 14 — Observability](../14-observability/README.md).

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
