# 07 — Professional FastAPI

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Harden the FastAPI application with production-ready lifecycle management, observability, API contracts, streaming, and contract tests.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [App factory, settings, and lifespan](01-app-factory-settings-and-lifespan.md) | Validated settings, app factory, lifespan, engine/session lifecycle, docs and CORS |
| 2 | [Request IDs, structured logging, and Problem Details](02-request-ids-logging-and-problem-details.md) | Request tracing, structured logs, middleware, RFC 9457 error contracts |
| 3 | [Advanced API design](03-advanced-api-design.md) | Cursor pagination, idempotency, bounded bulk operations, jobs, deprecation, versioning |
| 4 | [Advanced schemas, streaming, and tests](04-advanced-schemas-streaming-and-tests.md) | Computed fields, CSV streaming, dependency overrides, contract tests |
| 5 | [Practice and reference](05-practice-and-reference.md) | Usage decisions, common errors, exercises, recall, flashcards, quick reference, resources |

## Chapter boundary

Chapter 06 teaches FastAPI fundamentals and builds the first Task API. This chapter hardens that application for production. Chapter 08 adds identity, authentication, authorization, and application security.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
