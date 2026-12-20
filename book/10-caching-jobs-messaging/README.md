# 10 — Caching, Background Jobs, and Messaging

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Choose and implement caching, durable background work, and event delivery patterns with explicit consistency and failure semantics.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Cache, queue, and event bus](01-cache-queue-and-event-bus.md) | Mental models, delivery guarantees, why in-process background tasks are not a durable queue |
| 2 | [Redis caching](02-redis-caching.md) | Redis setup, cache-aside, invalidation, failure policy |
| 3 | [Durable PostgreSQL job queue](03-durable-postgresql-job-queue.md) | SKIP LOCKED, workers, retries, backoff, dead letters |
| 4 | [Transactional outbox](04-transactional-outbox.md) | Atomic event recording, relay leases, dual-write prevention |
| 5 | [Redis rate limiting](05-redis-rate-limiting.md) | Distributed limits, retry behavior, token bucket |
| 6 | [Celery, brokers, and tool selection](06-celery-brokers-and-tool-selection.md) | Celery, PostgreSQL queues, lighter alternatives, Kafka decision criteria |
| 7 | [Failure drills and practice](07-failure-drills-and-practice.md) | Failure scenarios, usage decisions, production/security notes, exercises, recall, flashcards |

## Chapter boundary

Chapter 09 establishes async execution and concurrency concepts. This chapter focuses on shared state, durable work, delivery guarantees, and rate limiting. Chapter 11 covers file, email, integration, and search workflows.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
