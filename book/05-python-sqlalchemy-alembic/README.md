# 05 — Python, SQLAlchemy, and Alembic

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Connect Python application code to PostgreSQL with SQLAlchemy, manage schema changes with Alembic, and verify persistence behavior with tests.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Project setup and database connection](01-project-setup-and-database-connection.md) | Project setup, dependencies, configuration, engine, session lifecycle |
| 2 | [ORM data modeling](02-orm-data-modeling.md) | SQLAlchemy models, relationships, metadata, model registration |
| 3 | [Database migrations with Alembic](03-database-migrations-with-alembic.md) | Alembic setup, autogenerate review, upgrade/downgrade, multiple heads |
| 4 | [Querying and performance](04-querying-and-performance.md) | ORM queries, N+1, eager loading, repository preview, keyset pagination |
| 5 | [Safe schema evolution](05-safe-schema-evolution.md) | Expand-migrate-contract, backfills, lock-aware changes |
| 6 | [Pydantic schemas and database tests](06-pydantic-schemas-and-database-tests.md) | Validation schemas and pytest for the persistence layer |
| 7 | [Practice and reference](07-practice-and-reference.md) | Usage decisions, common errors, exercises, recall, flashcards, quick reference, resources |

## Chapter boundary

Chapter 03 teaches relational design and SQL fundamentals. Chapter 04 covers advanced PostgreSQL behavior and operations. This chapter focuses on Python's persistence layer and migration workflow. Chapter 06 builds the HTTP application on top of the data layer.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
