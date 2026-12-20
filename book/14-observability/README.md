# 14 — Observability

**Status:** Topic-based migration complete; automated documentation validation passed; learner review remains pending.

## Purpose

Make the backend understandable in production through useful telemetry, service-level objectives, incident response, and cost-aware operations.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Observability signals and design](01-observability-signals-and-design.md) | Logs, metrics, traces, events, operational questions |
| 2 | [Structured logging and redaction](02-structured-logging-and-redaction.md) | Structured logs, levels, redaction, correlation, sampling, retention |
| 3 | [Metrics and instrumentation](03-metrics-and-instrumentation.md) | RED/USE, histograms, percentiles, cardinality, business metrics |
| 4 | [Health, readiness, and synthetic checks](04-health-readiness-and-synthetic-checks.md) | Liveness, readiness, dependency health, synthetic checks |
| 5 | [Distributed tracing with OpenTelemetry](05-distributed-tracing-with-opentelemetry.md) | Auto/manual instrumentation, trace context, logs correlation, sampling |
| 6 | [Error tracking with Sentry](06-error-tracking-with-sentry.md) | Exception capture and sensitive-data controls |
| 7 | [SLOs, alerts, and runbooks](07-slos-alerts-and-runbooks.md) | SLIs/SLOs, error budgets, burn alerts, runbooks |
| 8 | [Incidents and blameless postmortems](08-incidents-and-postmortems.md) | Severity, communication, postmortems, game days |
| 9 | [Production profiling and cost](09-production-profiling-and-cost.md) | Live profiling and telemetry cost control |
| 10 | [Practice and reference](10-practice-and-reference.md) | Usage decisions, common errors, exercises, recall, flashcards, resources |

## Chapter boundary

Chapter 13 explains how to deploy and release the application. This chapter explains how to observe and operate it after release, including incidents and reliability objectives. Continue to [Chapter 15 — Performance and Load Testing](../15-performance-load-testing.md).

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
