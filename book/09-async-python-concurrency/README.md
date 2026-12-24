# 09 — Async Python and Concurrency

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Use asynchronous execution deliberately, understand where concurrency helps, and prevent blocking work from degrading API responsiveness.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Event loop and concurrency model](01-event-loop-and-concurrency-model.md) | Event loop, tasks, cancellation, blocking, GIL, threads, processes |
| 2 | [Async database and Task API](02-async-database-and-task-api.md) | Async SQLAlchemy, lifespan, async dependencies, streaming, background jobs, tests |
| 3 | [Concurrent HTTP fan-out with HTTPX](03-concurrent-http-fanout-with-httpx.md) | Gather, bounded concurrency, timeouts, partial failures, test seams |
| 4 | [CPU work, blocking, and cancellation](04-cpu-work-blocking-and-cancellation.md) | Offloading, cancellation safety, transaction boundaries, timeout layers |
| 5 | [Test async features](05-test-async-features.md) | Async suite, static checks, live server, concurrency regression tests |
| 6 | [Practice and reference](06-practice-and-reference.md) | Mini-project, common errors, exercises, recall, flashcards, quick reference |

## Chapter boundary

Chapter 06 builds the synchronous FastAPI foundation. This chapter explains the event loop and then upgrades selected parts of the Task API to async. Use async for I/O-bound concurrency; CPU-bound work needs a different execution strategy.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
