# 06 — FastAPI Fundamentals

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Build a maintainable FastAPI application, implement the Task API, and verify its behavior with automated tests.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Your first FastAPI request](01-your-first-fastapi-request.md) | Request path, dependencies, first app, Pydantic request/response models, Chapter 05 data layer |
| 2 | [Application structure and dependencies](02-application-structure-and-dependencies.md) | Project layout, settings, database sessions, dependency injection, routers, versioning, lifespan, middleware |
| 3 | [Build the Task API](03-build-the-task-api.md) | Registration, task CRUD, pagination, filtering, sorting, errors, OpenAPI |
| 4 | [Test the API with pytest](04-test-the-api-with-pytest.md) | Test database, fixtures, API tests, execution |
| 5 | [Practice and reference](05-practice-and-reference.md) | Usage decisions, debugging, common errors, exercises, recall, flashcards, quick reference, resources |

## Chapter boundary

Chapter 05 establishes the SQLAlchemy data layer and migrations. This chapter exposes that layer through HTTP and FastAPI. Chapter 07 extends the application with professional production patterns.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
