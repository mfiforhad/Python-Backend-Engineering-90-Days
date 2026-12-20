# 03 — SQL and Relational Database Design

**Status:** Topic-based migration complete; automated documentation validation passed; learner review remains pending.

## Purpose

Design sound relational schemas from requirements, enforce data integrity with PostgreSQL, and write SQL confidently before introducing an ORM.

## Learning path

Read the lessons in order. The previous monolithic chapter has been split into focused units. Its SQL examples, lab instructions, expected outputs, projects, exercises, recall questions, flashcards, and resources have been retained.

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Relational modeling and normalization](01-relational-modeling-and-normalization.md) | Relational model, design levels, ERDs, cardinality, keys, normalization |
| 2 | [PostgreSQL setup and schema](02-postgresql-setup-and-schema.md) | psql, database setup, Task API tables, constraints, indexes, schema inspection |
| 3 | [Seed data and SQL queries](03-seed-data-and-sql-queries.md) | Reproducible seed data, SELECT, filtering, joins, aggregates, anti-joins, many-to-many queries |
| 4 | [Integrity and Task API design](04-integrity-and-task-api-design.md) | Constraint proofs, transactions, soft deletes, cascades, audit columns, normalization, denormalization, multi-tenancy |
| 5 | [Schema evolution](05-schema-evolution.md) | Safe schema changes, indexes, expand-migrate-contract, migrations as code |
| 6 | [E-commerce database project](06-ecommerce-database-project.md) | Requirements, ERD, customers, addresses, products, inventory, orders, payments, atomic order placement, reporting, business rules |
| 7 | [Practice and reference](07-practice-and-reference.md) | Usage guidance, production/security notes, common errors, 16 exercises, recall, spaced repetition, flashcards, SQL reference |

## Required projects

- **Task API database:** users, projects, tasks, tags, and comments, with realistic relationships and constraints.
- **E-commerce database:** customers, addresses, products, categories, inventory, orders, order items, payments, and reviews.

Each project should move from requirements to ERD, logical schema, PostgreSQL DDL, seed data, representative queries, and integrity tests.

## Chapter 04 boundary

This chapter teaches relational design and practical SQL foundations. Deeper PostgreSQL internals—query planning, advanced indexing, concurrency, isolation, locking, operations, and database security—belong in [Chapter 04 — PostgreSQL Engineering](../04-postgresql-engineering/README.md).

## Migration notes

- The original monolithic chapter has been split into the seven lesson files above.
- Shared revision and project links have been adjusted for the new directory depth.
- Keep one canonical explanation per concept; avoid duplicating Chapter 04's advanced PostgreSQL material.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring and file-structure rules.
