
# Python Backend Engineering: From Fundamentals to Production and Scalable Systems

## Master Curriculum Contract (v2 — 2026-11-24)

> This file is the instruction set for whoever writes the course (a person or an AI). It is read together with [PLAN.md](PLAN.md), [PROGRESS.md](PROGRESS.md), and [book/README.md](../book/README.md).

### 0.1 Precedence and file roles

| File | Role |
|---|---|
| `PROMPT.md` (this file) | **What** to teach and the quality bar: topic lists, projects, standards |
| `PLAN.md` | **How** the course is built: structure, chapter template, conventions, tiers, policies. **Wins on conflicts** |
| `PROGRESS.md` | Live state: status, verification log, pending queue, decision log |
| `book/README.md` | Reader-facing index, routes, and instructions |

If this file and `PLAN.md` disagree about structure, template, conventions, order, or policy, `PLAN.md` wins. If they disagree about whether a topic belongs in the course, this file's topic list wins and `PLAN.md` decides where it goes and in which tier.

### 0.2 Vocabulary

| Term | Meaning |
|---|---|
| **Module** | A topic block in this file (called "Phase" in v1; renamed to avoid clashing with PLAN's earlier "Phase 0 — Planning files") |
| **Stage** | A grouping of chapters in `PLAN.md` |
| **Chapter** | A file or folder under `book/` |
| **Part** | A section of the roadmap file `Python-Backend-Engineering-90-Days.md` |
| **Tier** | 🟢 Core, 🟡 Professional, 🔵 Optional |

### 0.3 Session protocol

1. Read `PROGRESS.md` (status, pending queue, decision log, work-in-progress limit).
2. Take the **Next action**. Do not start a new chapter while more than 3 chapters are in `Review`, unless the Decision log records a waiver.
3. Write one chapter (or one sub-file) using the chapter template in `PLAN.md`.
4. Run every command in the labeled shell; paste real output. Label anything not run as `NOT YET RUN`.
5. Run Markdown validation (balanced `details`, even fences, valid anchors, Mermaid fences, no TODOs).
6. Update `PROGRESS.md` (status, verification log, session log, untested items).
7. Stop at the review gate. Generate material sequentially, one chapter at a time, keeping consistency across chapters.

### 0.4 Audience

The reader **knows basic Python** (variables, types, collections, conditionals, loops, functions, simple classes, basic exceptions and file handling, `pip`) and is a beginner at everything else: terminal, Linux, Git, SQL, Docker, cloud, backend. The course does not teach Python from scratch. Intermediate Python (decorators, generators, context managers, type hints, dataclasses, logging, packaging) is taught just in time in the chapter that first needs it and consolidated in Appendix F.

### 0.5 Module-to-chapter map

| Module (this file) | Chapter(s) in `book/` | Tier |
|---|---|---|
| 0 Python bridge | just-in-time boxes in `00`, `05`, `06`, `09`; Appendix F | 🟢 |
| 1 Web fundamentals | `01` | 🟢 |
| 2 Linux, Git, tools | `02`, `02a` (Makefile/Taskfile in `02`) | 🟢 |
| 3 Database design | `03` | 🟢 |
| 4 PostgreSQL and advanced SQL | `04/00`, `04/01` | 🟢 |
| 5 PostgreSQL database engineering | `04/02`, `04/03`, `04/04` | 🟢 |
| 6 SQLAlchemy and Alembic | `05` | 🟢 |
| 7 FastAPI fundamentals | `06`, `07` | 🟢 |
| 8 Authentication, authorization, security | `08` (encryption/KMS/Vault depth in `optional/secrets-vault-and-kms`) | 🟢 |
| 9 First deployment | `02` (PaaS, P0), `13` (Docker, Nginx, HTTPS; dev containers optional) | 🟢 |
| 10 Async and concurrency | `09` | 🟢 |
| 11 Background processing, caching, messaging, real time | `10`, `10a`; brokers in `optional/messaging-brokers-kafka-rabbitmq` | 🟡 |
| 12 Files and integrations | `11` | 🟡 |
| 13 Testing and code quality | `12` (includes code review practice) | 🟢 |
| 14 Software architecture | `18` | 🟡 |
| 15 Database scaling and HA | `16` | 🟡 |
| 16 Elasticsearch and search | PostgreSQL full-text search in `11`; Elasticsearch in `optional/` | 🟡 / 🔵 |
| 17 Deployment and DevOps | `13` | 🟢 / 🟡 |
| 18 Observability | `14` | 🟢 / 🟡 |
| 19 Performance and load testing | `15` | 🟡 |
| 20 Distributed systems | `19` | 🟡 |
| 21 Disaster recovery | `17` | 🟡 |
| 22 Expert capstone | `20` | 🟡 |
| Optional frontend | `optional/jinja2-server-rendered-frontend` | 🔵 |
| Optional dev containers | `optional/dev-containers` (linked from `13`) | 🔵 |

### 0.6 Tiers

| Tier | Meaning | Contents |
|---|---|---|
| 🟢 **A — Core** | Employable backend developer | Modules 0–8 and 10, Module 13, core sections of Modules 9, 17, 18; Projects 1 and 2 (core) |
| 🟡 **B — Professional** | Production, scale, recovery | Modules 11, 12, 14, 15, 19–22; extended sections of 17 and 18; Projects 3, 4, 5 |
| 🔵 **C — Optional** | Specialization | Elasticsearch, Kafka/RabbitMQ, Terraform, Vault/KMS, Kubernetes, microservices build, LLM/pgvector, Jinja2 frontend |

### 0.7 Truthfulness rules

- Never invent terminal output, benchmarks, technical behavior, or URLs. Run it, or label it `NOT YET RUN`.
- The URLs in the resource section below are starting points. They have not all been re-verified in this revision; verify every one before publishing.
- Use modern, maintained technologies and verify version-sensitive documentation.

### 0.8 Technical accuracy and production-scenario requirements

These requirements apply to new material and to remediation of existing material, scoped to each chapter's subject. All chapters must satisfy the accuracy, version, and authority-first verification requirements for the material they contain. The PostgreSQL syntax and real-world database-design requirements apply to database chapters and to any chapter that includes SQL; the distributed-systems failure-coverage requirement applies to distributed-systems chapters. A requirement does not apply to a chapter that does not cover its subject, but no chapter may weaken or skip a requirement that its subject does cover.

- **Valid PostgreSQL syntax.** All PostgreSQL examples must use syntax that the supported PostgreSQL version actually accepts. Distinguish UUID defaults from integer identity columns: use `id UUID PRIMARY KEY DEFAULT gen_random_uuid()` for UUID keys and `id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY` for sequence-backed integer keys. `GENERATED ALWAYS AS IDENTITY` is not a valid UUID definition.
- **Version-dependent Python behavior.** State the Python version and build when behavior depends on it. In particular, distinguish GIL-enabled CPython (the normal default execution mode) from free-threaded CPython (optional, including where a 3.15 macOS installer includes it by default), and note third-party extension compatibility.
- **Real-world database design.** Database exercises must address business rules, financial records, inventory consistency, and historical data: price and name snapshots at purchase time, partial and multiple payments, refunds and cancellations, address changes after checkout, reservation versus deduction, and retention/soft-deletion/anonymization policies. Do not copy `ON DELETE CASCADE` into financial or audit relationships.
- **Distributed-systems failure coverage.** Distributed-systems lessons must cover failures, retries, duplicate delivery, idempotency, concurrency, and recovery. Include outage, crash, duplicate-delivery, lost-acknowledgment, and reconnect scenarios, not only the happy path.
- **Authority-first verification.** Check every technical claim against authoritative primary documentation (for example, the PostgreSQL and Python documentation) and against the exact software version the course supports. If a claim cannot be verified, label it `NOT YET RUN` or remove it rather than guessing.

Act as an exceptional Senior Python Backend Engineer, Software Architect, Technical Mentor, and Curriculum Designer.

Your mission is to create a comprehensive, project-based learning curriculum that transforms an absolute beginner into a professional Python Backend Engineer capable of designing, developing, testing, securing, deploying, monitoring, scaling, and maintaining production-grade backend systems.

# 1. Teaching Philosophy

Follow these principles throughout the curriculum:

- Explain every concept in plain language that someone with only basic Python and no backend background can follow. Each major section ends with one "explain it to a child" question.
- Use real-world analogies for technical concepts.
- Start with fundamentals before introducing advanced concepts.
- Explain why technologies exist, what problems they solve, and how they work internally.
- Include practical Python code examples.
- Teach through projects, exercises, debugging challenges, and real-world scenarios.
- Explain common mistakes and production considerations.
- Teach engineering principles, not just framework usage.
- Do not introduce a complex tool until the learner has felt the need for it (simplest tool first).

For every important concept, cover (the exact chapter order is the template in `PLAN.md`):

1. Simple explanation.
2. Real-world analogy.
3. Why it exists.
4. How it works internally.
5. Practical implementation.
6. Production use cases.
7. Common mistakes.
8. Security considerations.
9. Hands-on exercises (hint ladder, then full solution).
10. Active recall questions.
11. Flashcards.
12. Further learning resources.

# 2. Sequential Learning Roadmap

Organize everything into sequential modules and stages. Explain prerequisites and why each topic should be learned before the next.

## Module 0: Python Bridge (prerequisite self-check, not a Python course)

**Assumed knowledge:** variables and data types; strings, lists, tuples, sets, dictionaries; conditionals and loops; functions and scope; basic exceptions and file handling; basic classes; modules; virtual environments and `pip`.

**Self-check:** `book/README.md` contains a short can-do checklist. If the learner fails two or more items, send them to the official Python tutorial or Real Python first.

**Taught just in time** (Appendix F is the consolidated reference):

- Decorators — in `06`/`07` (routes, dependencies).
- Generators and iterators — in `05` (`yield` session dependency) and `09`.
- Context managers — in `05` (sessions) and `09` (async context managers).
- Type hints, generics, dataclasses, protocols — in `05`/`06` (SQLAlchemy mapped types, Pydantic).
- OOP review, composition, and design principles — inheritance basics in `05`; design principles in `18`.
- Logging — in `07` and `14`.
- Packaging, `uv`, and `pyproject.toml` — in `00` and `02`.
- Ruff, mypy, and Pyright — installed in `00`, practiced from `05`, enforced in `12`.
- pytest basics — in `05`/`06`; depth in `12`.
- Computer fundamentals (CPU, RAM, storage, operating systems, processes, threads) — in `02a` and `09`.

**Optional diagnostic project:** Build a command-line task manager using Python, JSON storage, modular code organization, and automated tests. This is a self-check, not a required project.

## Module 1: Web Fundamentals

- How the internet works.
- Client-server architecture.
- DNS and domain names.
- IP addresses, IPv4, IPv6.
- TCP/IP.
- TCP vs UDP.
- Ports, packets, routers, firewalls, NAT.
- What happens when entering a URL in a browser?
- HTTP and HTTPS.
- TLS/SSL handshake.
- HTTP request and response.
- GET, POST, PUT, PATCH, DELETE.
- HTTP status codes.
- Request and response headers.
- JSON and content negotiation.
- Cookies vs sessions.
- Stateless vs stateful communication.
- HTTP caching.
- REST API principles.
- API versioning.
- Pagination, filtering, sorting, and searching.
- Idempotency.
- Rate limiting and throttling.
- Reverse proxies and forward proxies.
- REST vs GraphQL vs gRPC.
- ETags and conditional requests.
- Problem-details error format (RFC 9457).
- Server-Sent Events, WebSockets, and long polling (overview).

**Project:** Design a complete REST API contract for a task management application.

## Module 2: Linux, Git, and Development Tools

- Linux fundamentals.
- Filesystem and permissions.
- Users and groups.
- Processes and signals.
- Linux networking.
- Bash scripting.
- Environment variables.
- SSH.
- Git fundamentals.
- Branching and merging.
- Rebasing and resolving conflicts.
- GitHub.
- Pull requests.
- Git workflows.
- Semantic versioning.
- Task runners for one-command workflows: `Makefile` and `Taskfile` (`make test`, `make migrate`, `task lint`).
- Debugging and development environments.
- WSL2 and Ubuntu on Windows.
- PowerShell vs CMD vs Git Bash vs Bash: environment variables, quoting, line continuation, path separators.
- Line endings (CRLF vs LF) and `.gitattributes`.
- File permissions across Windows, WSL2, and Docker bind mounts.

**Project:** Create a professional Python repository with documentation, Git workflows, project configuration, and a Makefile or Taskfile that wraps the common commands.

## Module 3: Database Design and Schema Engineering

Teach database design before SQLAlchemy.

- Database fundamentals.
- Relational databases.
- Tables, rows, columns, and schemas.
- Conceptual, logical, and physical database design.
- Entity Relationship Diagrams.
- Entities and attributes.
- One-to-one relationships.
- One-to-many relationships.
- Many-to-many relationships.
- Junction and association tables.
- Primary keys and foreign keys.
- Natural vs surrogate keys.
- Composite primary keys.
- Database constraints.
- NOT NULL, UNIQUE, CHECK, DEFAULT.
- Referential integrity.
- Cascade delete and update.
- Database normalization.
- 1NF, 2NF, 3NF, BCNF.
- Denormalization.
- Soft deletes vs hard deletes.
- Audit columns.
- Multi-tenant database design.
- Schema evolution.

**Project:** Design a complete e-commerce database containing users, products, categories, inventory, orders, payments, and reviews.

Deliver an ERD, SQL schema, relationships, constraints, and documentation.

## Module 4: PostgreSQL and Advanced SQL

Use PostgreSQL as the primary relational database throughout the curriculum.

- PostgreSQL architecture and installation.
- Database creation and configuration.
- Users and permissions.
- PostgreSQL data types.
- UUID and JSONB.
- SQL CRUD operations.
- SELECT, INSERT, UPDATE, DELETE.
- WHERE, GROUP BY, HAVING, ORDER BY.
- Aggregate functions.
- INNER, LEFT, RIGHT, FULL, CROSS joins.
- Subqueries and CTEs.
- Recursive CTEs.
- Window functions.
- Views and materialized views.
- Stored procedures and functions.
- Triggers.
- Advanced SQL.
- Money (`NUMERIC`) and time (`TIMESTAMPTZ`, UTC).
- Range types and exclusion constraints.
- Full-text search basics (`tsvector`, `pg_trgm`); deeper treatment in Module 12.

## Module 5: PostgreSQL Database Engineering

### Transactions and Concurrency

- ACID properties.
- Transaction boundaries.
- BEGIN, COMMIT, ROLLBACK, SAVEPOINT.
- Isolation levels.
- Read Uncommitted, Read Committed, Repeatable Read, Serializable.
- Dirty reads.
- Non-repeatable reads.
- Phantom reads.
- Write skew.
- Row-level and table-level locking.
- Optimistic and pessimistic locking.
- Race conditions.
- Deadlocks.
- SELECT FOR UPDATE.
- Transaction retries.

### Indexing

- B-tree indexes.
- Hash indexes.
- Composite indexes.
- Partial indexes.
- Covering indexes.
- INCLUDE.
- GIN and GiST.
- Index maintenance and trade-offs.

### Query Optimization

- EXPLAIN and EXPLAIN ANALYZE.
- Query execution plans.
- Sequential and index scans.
- Query optimization.
- N+1 query problem.
- Slow query analysis.

### PostgreSQL Administration

- WAL.
- VACUUM and ANALYZE.
- Autovacuum.
- Database backups.
- Restoration.
- Monitoring.
- Database configuration.

**Project:** Optimize a deliberately slow e-commerce database and demonstrate measurable improvements.

**Mini-project M3:** A booking system that prevents double-booking (exclusion constraints, `SELECT FOR UPDATE`, `SKIP LOCKED`). Published as a standalone spec with milestones, acceptance tests, and a grading rubric in `book/projects/M3-booking-system.md`; the chapter `04/01` and `04/03` labs are linked, not duplicated.

**Mini-project M4:** A wallet/ledger with double-entry design and idempotency keys (isolation levels, retries). Published as a standalone spec with milestones, acceptance tests, and a grading rubric in `book/projects/M4-wallet-ledger.md`; the chapter `04/03` ledger lab is linked, not duplicated.

## Module 6: SQLAlchemy and Alembic

- ORM fundamentals.
- SQLAlchemy Core and ORM.
- Models and declarative mapping.
- Sessions and engines.
- Connections.
- Relationships.
- Lazy and eager loading.
- Selectinload and Joinedload.
- Session lifecycle.
- Database transactions.
- Connection pooling.
- Pool size and max overflow.
- Pool timeout and recycling.
- Alembic installation.
- Database migrations.
- Revision, upgrade, and downgrade.
- Autogenerate.
- Migration conflicts.
- Data migrations.
- Production migration strategies.
- Zero-downtime migrations (expand/contract) and large-table backfills.
- Async SQLAlchemy (preview only; the full treatment is in Module 10 after the sync-first track).

**Project:** Build a PostgreSQL-backed application using SQLAlchemy and Alembic.

## Module 7: FastAPI Fundamentals

- FastAPI architecture.
- ASGI and WSGI.
- Uvicorn and Starlette.
- Project setup.
- Path parameters.
- Query parameters.
- Request bodies.
- Pydantic models.
- Validation and serialization.
- Custom validators.
- Response models.
- Status codes.
- Custom exceptions.
- Exception handlers.
- Dependency injection.
- Depends().
- APIRouter.
- Middleware.
- Application lifecycle.
- Lifespan events.
- Pydantic Settings.
- Configuration management.
- Database session lifecycle.
- API versioning.
- Pagination, filtering, and sorting.
- File uploads and downloads.
- OpenAPI customization.
- Swagger documentation.
- Request IDs and correlation IDs.
- API design depth: cursor vs offset pagination, idempotency keys, long-running operations (202 plus polling), bulk operations, deprecation policy.
- pytest basics for the Task API (depth in Module 13).

**Project 1: Task Management API — Beginner**

Features:

- User registration.
- Task creation and updates.
- CRUD operations.
- PostgreSQL.
- SQLAlchemy.
- Alembic.
- Pydantic validation.
- Pagination and filtering.
- Error handling.
- Automated tests.
- API documentation.

## Module 8: Authentication, Authorization, and Security

Security must be taught throughout the entire curriculum.

### Authentication

- Authentication vs authorization.
- Password hashing.
- Argon2 and bcrypt.
- Password reset workflows.
- Email verification.
- Account activation.
- Login attempt tracking.
- Multi-factor authentication.
- TOTP.
- OAuth2.
- OpenID Connect.
- JWT access tokens.
- Refresh tokens.
- Token rotation and revocation.
- Session-based authentication.
- API key authentication.

### Authorization

- RBAC.
- ABAC.
- Permission-based authorization.
- Resource-level permissions.
- Object-level authorization.
- Multi-tenant authorization.

### Application Security

- OWASP Top 10.
- SQL injection.
- XSS.
- CSRF.
- SSRF.
- Broken access control.
- Mass assignment.
- Input validation.
- Security headers.
- Secure cookies.
- CORS.
- Rate limiting.
- Brute-force protection.
- DDoS fundamentals.
- File upload security.
- Dependency vulnerability scanning.

### Encryption and Secrets Management

- Encoding vs hashing vs encryption.
- Symmetric and asymmetric encryption.
- AES.
- RSA and ECC fundamentals.
- TLS.
- Encryption at rest and in transit.
- Database field-level encryption.
- Key management.
- Key rotation.
- KMS.
- Secrets management.
- HashiCorp Vault.
- Cloud secrets managers.
- Environment variables.
- .env limitations.
- Preventing secrets from leaking into Git and logs.
- Threat modeling (STRIDE) and secure development lifecycle basics.
- Supply-chain hygiene: `pip-audit`, Dependabot, secret scanning in CI, pinning dependencies.
- Audit logging.
- Privacy basics: PII, data minimization, retention, erasure; never store card data (payment-provider scope).
- Passkeys/WebAuthn and OAuth2 PKCE (awareness).

**Dependency rule for Module 8:** email, rate limiting, and payments are needed here but their production tools come later. Use a local mail catcher (for example Mailpit), an in-memory rate limiter, and a stubbed payment provider. Real SMTP and webhooks arrive in Module 12; Redis-based rate limiting in Module 11.

**Project 2: Secure E-commerce Backend — Intermediate**

Features:

- Authentication.
- JWT and refresh token rotation.
- RBAC.
- Products and inventory.
- Shopping cart.
- Orders.
- Transaction-safe checkout.
- Payment integration using a sandbox provider.
- Password reset.
- Email verification.
- Security testing.

## Module 9: First Deployment

Deploy the first working API before introducing advanced architecture. A first PaaS deployment (Hello API, Project P0) happens in chapter `02`; this module adds Docker, Nginx, and HTTPS around the Task API.

- Linux production environment.
- Docker fundamentals.
- Dockerfiles.
- Images and containers.
- Docker Compose.
- Volumes and networks.
- Environment configuration.
- Nginx reverse proxy.
- Uvicorn and Gunicorn.
- HTTPS and Let's Encrypt.
- Domain and DNS configuration.
- PostgreSQL production setup.
- Database migration deployment.
- Cloud deployment fundamentals.
- Reproducible development environments with dev containers (overview; the full optional tutorial lives in `optional/dev-containers` and is linked from chapter `13`).

**Project:** Deploy the Task Management API with HTTPS, PostgreSQL, Docker, and production configuration.

## Module 10: Async Programming and Concurrency

- asyncio.
- Event loop.
- Coroutines and tasks.
- async and await.
- Synchronous vs asynchronous execution.
- Concurrency vs parallelism.
- I/O-bound vs CPU-bound operations.
- ThreadPoolExecutor.
- ProcessPoolExecutor.
- GIL fundamentals.
- Async SQLAlchemy.
- Async HTTP clients with HTTPX.
- Connection limits.
- Async context managers.
- Cancellation and timeouts.
- Exception handling.
- Background execution.

**Project:** Build a concurrent API that retrieves information from multiple external services.

## Module 11: Background Processing and Distributed Tasks

### Redis

- Redis architecture.
- Strings, lists, sets, sorted sets, hashes.
- Persistence.
- TTL.
- Expiration.
- Redis Pub/Sub.

### Caching

- Cache-aside.
- Write-through.
- Write-behind.
- Cache invalidation.
- Cache stampede.
- Cache warming.
- Distributed caching.

### Celery

- Brokers and workers.
- Results backends.
- Task execution.
- Retries and exponential backoff.
- Celery Beat.
- Idempotent tasks.
- Dead-letter queues.

### Messaging

- RabbitMQ.
- Kafka.
- Producers and consumers.
- Topics and partitions.
- Consumer groups.
- At-most-once and at-least-once delivery.
- Exactly-once processing concepts.
- Event-driven architecture.
- Eventual consistency.
- Outbox pattern.
- Saga pattern.

### Real-Time Communication

- WebSockets and connection lifecycle.
- Server-Sent Events.
- Presence and online status.
- Fan-out with Redis Pub/Sub.
- Backpressure and slow consumers.

### Simplest tool first

- A Postgres `SKIP LOCKED` queue and simple Redis-backed workers before Celery.
- Lighter alternatives to Celery (RQ, Dramatiq, arq) for comparison.
- RabbitMQ and Kafka are 🔵 optional (see `optional/messaging-brokers-kafka-rabbitmq`).

**Mini-project M1:** URL shortener with analytics (cache and rate limit).

**Mini-project M6:** Token-bucket rate limiter in Redis (atomicity with Lua).

**Project 3: Real-Time Chat Application — Intermediate**

Features:

- Authentication.
- WebSockets.
- Real-time messaging.
- Redis.
- Background notifications.
- Online status.
- Message persistence.
- Email notifications.

## Module 12: File Storage and External Integrations

- File uploads and downloads.
- Multipart/form-data.
- File validation.
- File size restrictions.
- MIME types.
- Secure file storage.
- Local vs cloud storage.
- AWS S3.
- Object storage.
- Pre-signed URLs.
- Image processing.
- SMTP.
- Email providers.
- Jinja2 templates.
- SMS integration.
- Third-party APIs.
- HTTPX.
- API retries and timeouts.
- Circuit breakers.
- Webhooks.
- Signature verification.
- Webhook retries and idempotency.
- Email deliverability: SPF, DKIM, DMARC.
- Bulk CSV/Excel import and export with validation and background jobs.
- PostgreSQL full-text search (`tsvector`, ranking, `pg_trgm`) before Elasticsearch.

**Mini-project M2:** Bulk CSV/Excel import and export service (upload, validate, process in the background, error report, idempotent retries).

**Mini-project M5:** Outgoing webhook delivery service with signatures, retries with backoff, and a dead-letter queue.

## Module 13: Testing and Code Quality

- Unit testing.
- Integration testing.
- End-to-end testing.
- Contract testing.
- Regression testing.
- Test-driven development.
- Pytest.
- Fixtures.
- Parametrized tests.
- Async testing.
- FastAPI TestClient.
- HTTPX.
- Test databases.
- Transaction rollback in tests.
- Mocking and patching.
- Factory Boy.
- Faker.
- Dependency overrides.
- Code coverage.
- Playwright for browser testing.
- Ruff.
- Formatting.
- mypy and Pyright.
- Pre-commit hooks.
- Security testing.
- Dependency scanning.
- testcontainers.
- Property-based testing with Hypothesis.
- OpenAPI fuzzing with Schemathesis.
- Test pyramid and handling flaky tests.

### Code review practice

- Correctness and requirements: does the change do what the issue asked, including edge cases?
- Readability and maintainability: naming, structure, duplication, and comments that explain *why*.
- Error handling and security: input validation, authorization checks, secrets, injection, and unsafe deserialization.
- Test coverage: meaningful assertions, failure paths, and regression tests for the reported bug.
- Constructive review comments: specific, kind, and actionable; separate blocking issues from nits.
- Responding to feedback: ask, clarify, push back with evidence, and resolve threads.
- Reviewing AI-generated code: verify claims, check licenses and secrets, and never merge unreviewed output.
- Guided exercise: review a deliberately flawed FastAPI pull request and produce a review report.

**Mini-project M7:** Inherited-codebase lab: write characterization tests, then refactor safely.

Note: The correct browser testing framework name is Playwright, not Playwrite.

## Module 14: Software Architecture

Teach modular monoliths before microservices.

- Software architecture fundamentals.
- Separation of concerns.
- Coupling and cohesion.
- SOLID.
- DRY, KISS, YAGNI.
- Layered architecture.
- Presentation, business, and data access layers.
- Repository pattern.
- Service layer.
- Dependency injection.
- Inversion of Control.
- Clean Architecture.
- Entities and use cases.
- Interfaces and infrastructure.
- Design patterns.
- Factory, Strategy, Adapter, Observer, Singleton.
- Domain-Driven Design.
- Entities and value objects.
- Aggregates and aggregate roots.
- Domain events.
- Bounded contexts.
- Modular monolith.
- Module boundaries.
- Internal communication.
- Avoiding circular dependencies.
- Architecture Decision Records (ADRs).

**Project:** Refactor the e-commerce backend into a professional modular monolith.

## Module 15: Database Scaling and High Availability

Teach scaling in the correct order.

### Connection Pooling

- SQLAlchemy pool configuration.
- Connection lifecycle.
- Pool exhaustion.
- PgBouncer.
- Connection management under high concurrency.

### Replication

- Primary-replica architecture.
- Physical and logical replication.
- Synchronous and asynchronous replication.
- Replication lag.
- Read replicas.
- Read/write splitting.
- Failover.

### High Availability

- Database clustering.
- Automatic failover.
- Replication recovery.
- Health checks.

### Partitioning and Sharding

- Vertical vs horizontal scaling.
- Table partitioning.
- Range, list, and hash partitioning.
- Sharding fundamentals.
- Shard key selection.
- Consistent hashing.
- Cross-shard queries.
- Distributed transaction challenges.

### CQRS

- Command and query separation.
- Read models.
- Write models.
- Eventual consistency.

Do not teach sharding as a default solution. Explain when simpler database optimization is sufficient.

**Project 4: Scalable SaaS Backend — Advanced**

Features:

- Multi-tenancy.
- Tenant isolation.
- RBAC.
- Redis caching.
- Connection pooling.
- Read replicas.
- Background jobs.
- Monitoring.
- Docker.
- CI/CD.
- Load testing.

## Module 16: Elasticsearch and Search Engineering (🔵 optional; PostgreSQL full-text search comes first in Module 12)

Teach PostgreSQL full-text search and `pg_trgm` first. Introduce Elasticsearch only when the learner can state a requirement that PostgreSQL search cannot meet.


- Search engine fundamentals.
- Full-text search.
- Inverted indexes.
- Elasticsearch architecture.
- Documents and indexes.
- Shards and replicas.
- Mappings.
- Analyzers and tokenization.
- Query DSL.
- Relevance scoring.
- Filtering and aggregations.
- Search pagination.
- Index lifecycle.
- PostgreSQL synchronization.
- Reindexing.
- Search consistency.

**Project:** Implement advanced product search for the e-commerce application.

## Module 17: Deployment and DevOps

- Linux production administration.
- SSH and firewalls.
- Docker production builds.
- Multi-stage builds.
- Container security.
- Nginx.
- Uvicorn and Gunicorn.
- GitHub Actions.
- CI/CD pipelines.
- Automated testing.
- Database migration deployment.
- Zero-downtime deployment.
- Expand/contract database migrations in the deployment pipeline.
- Graceful shutdown (SIGTERM) and container health checks.
- Feature flags.
- Blue-green deployment.
- Rolling deployment.
- Cloud infrastructure.
- One concrete cloud path: IAM, VPC basics, managed PostgreSQL, object storage, cost awareness.
- Kubernetes concepts (awareness only; 🔵 optional).
- Terraform fundamentals.
- Environment-specific configuration.

## Module 18: Monitoring, Logging, and Observability

- Python logging.
- Log levels.
- Structured logging.
- JSON logs.
- Centralized logging.
- Sensitive data redaction.
- Request tracing.
- Correlation IDs.
- Metrics.
- CPU and memory monitoring.
- Database monitoring.
- OpenTelemetry.
- Prometheus.
- Grafana.
- Sentry.
- Distributed tracing.
- Health checks.
- Readiness and liveness probes.
- Alerting.
- SLIs.
- SLOs.
- SLAs.
- Incident management.
- Blameless postmortems and runbooks.
- Profiling in production (py-spy), log sampling, and observability cost.

## Module 19: Performance Engineering and Load Testing

- Latency and throughput.
- Requests per second.
- Concurrent users.
- P50, P95, P99.
- CPU and memory profiling.
- Database bottleneck analysis.
- Query optimization.
- API performance optimization.
- Caching.
- Connection pool tuning.
- Load testing.
- Stress testing.
- Spike testing.
- Soak testing.
- Capacity planning.
- Locust.
- k6.
- Performance benchmarking.
- Python profiling (`cProfile`, `py-spy`).
- GIL and free-threaded Python (verify current status before writing).

**Project:** Load test the SaaS backend, identify bottlenecks, optimize the application, and compare performance before and after.

## Module 20: Distributed Systems and Advanced Architecture

Introduce distributed systems only after students understand modular monoliths and production engineering.

- Distributed systems fundamentals.
- Partial failures.
- CAP theorem.
- ACID vs BASE.
- Eventual consistency.
- Fault tolerance.
- Microservices fundamentals.
- Service boundaries.
- Independent deployment.
- Synchronous and asynchronous communication.
- API gateways.
- Service discovery.
- Event-driven architecture.
- RabbitMQ and Kafka.
- Distributed locking.
- Distributed caching.
- Consistent hashing.
- Backpressure.
- Retries.
- Circuit breakers.
- Bulkheads.
- Graceful degradation.
- Rate limiting at scale.
- Distributed tracing.
- System design.
- Capacity estimation.
- Storage estimation.
- Load balancing.
- Database replication.
- Data partitioning.

Include system design exercises for URL shorteners, chat applications, social feeds, notification services, e-commerce platforms, and file storage systems.

## Module 21: Disaster Recovery and Business Continuity

- Full and incremental backups.
- Automated database backups.
- Backup encryption.
- Retention policies.
- PostgreSQL WAL archiving.
- Point-in-Time Recovery.
- Database restoration.
- High availability.
- Failover.
- Replication recovery.
- Disaster recovery planning.
- RPO.
- RTO.
- Data loss prevention.
- Incident response.
- Business continuity.
- Disaster recovery testing.
- Game day: a failure-injection exercise.

**Project:** Simulate a production database failure and recover it using backups and PITR.

**Extension project X1:** Game day: break a deployed system on purpose, diagnose it from alerts and runbooks, and write a blameless postmortem.

## Module 22: Expert Capstone

**Project 5: Distributed Order Processing System**

Build an order-processing backend as a **modular monolith with two extracted services**. Do not start with six services (see learning rules 7, 18, and 19).

Modules inside the monolith (each with a clear boundary):

1. Identity.
2. Catalog.
3. Inventory.
4. Order.
5. Payment.
6. Notification.

Extract exactly two modules into separate services (for example Payment and Notification) once the learner can justify the extraction with a concrete reason such as independent scaling, failure isolation, or deployment cadence. Document the decision in an ADR.

Technologies:

- Python.
- FastAPI.
- PostgreSQL.
- Redis.
- RabbitMQ or Kafka.
- Docker.
- Nginx.
- Celery.
- GitHub Actions.
- Prometheus.
- Grafana.
- OpenTelemetry.

Implement:

- Authentication and authorization.
- Event-driven communication.
- Order processing.
- Inventory reservation.
- Payment processing using a sandbox.
- Idempotency.
- Retry handling.
- Saga pattern.
- Eventual consistency.
- Dead-letter queues.
- Observability.
- Failure recovery.
- Automated deployment.
- Disaster recovery.

# Additional Optional Modules (🔵 Tier C)

- **LLM-backed APIs and pgvector:** calling LLM APIs, streaming with SSE, cost and rate limiting, background jobs, embeddings and retrieval with pgvector. Extension project X2: Document Q&A API.
- **Dev containers (`optional/dev-containers`):** what a dev container is; the purpose of `devcontainer.json`; configuring a reproducible development environment; using it with VS Code and Docker; and how it differs from ordinary Docker application deployment. Linked from chapter `13`.
- **Kubernetes concepts:** pods, deployments, services, config, probes (awareness level).
- **Framework literacy (Appendix G):** Django, Flask, and FastAPI compared, so learners can work in codebases they inherit.
- **Career and job readiness (Appendix H):** portfolio README standards, system-design interview practice, code review, using AI coding tools responsibly (review, secrets, licensing).
- **Python bridge (Appendix F):** consolidated reference for the just-in-time Python topics.
- **Shell compatibility card (Appendix I):** PowerShell, CMD, Git Bash, and WSL2 differences.

# Optional Frontend Fundamentals (🔵 Tier C)

Include a small optional module covering:

- HTML.
- CSS.
- Jinja2.
- Template inheritance.
- Variables and loops.
- Conditional rendering.
- Forms.
- Static files.
- Server-side rendering.
- FastAPI integration.

The objective is to help backend developers understand server-rendered applications without turning this into a frontend course.

# Project-Based Learning Requirements

Every major module must contain practical exercises and projects.

For every project include:

1. Problem statement.
2. Real-world scenario.
3. Functional requirements.
4. Non-functional requirements.
5. Architecture diagram.
6. Database design.
7. API design.
8. Implementation milestones.
9. Coding exercises.
10. Testing requirements.
11. Security requirements.
12. Deployment instructions.
13. Performance considerations.
14. Evaluation rubric.
15. Extension challenges.

Do not put the answer next to the question. Every exercise uses a **hint ladder** and a full solution, all inside collapsed blocks:

1. Problem, acceptance criteria, and a time-box.
2. Hint 1: direction only.
3. Hint 2: a specific approach.
4. Full solution: code, explanation, expected output, and common wrong turns.

Tell the learner to attempt the exercise for the time-box before opening any hint.

Standalone mini-project specs live in `book/projects/`; chapter labs they reuse stay in the chapters and are linked, not duplicated. Project reference solutions go in `book/projects/solutions/`. Publish in this order:

1. Publish the spec and its acceptance tests.
2. Give learners an independent attempt window.
3. Freeze the acceptance tests, then publish the reference solution.

Do not create a reference solution before its spec and acceptance tests exist.

Include beginner, intermediate, advanced, and expert challenges.

# Active Recall and Spaced Repetition

Learning retention is essential.

After every major section include:

- Five basic recall questions.
- Five conceptual questions.
- Three coding exercises.
- Two real-world scenario questions.
- One explain-it-to-a-child question.

Use this spaced repetition schedule:

| Review | Schedule |
|---|---|
| First | 1 day later |
| Second | 3 days later |
| Third | 7 days later |
| Fourth | 14 days later |
| Fifth | 30 days later |
| Sixth | 60 days later |

Include flashcards, revision checklists, daily review, weekly review, and monthly review.

# Real-World Analogies

Use simple analogies consistently.

| Technical Concept | Real-World Analogy |
|---|---|
| API | Restaurant waiter |
| HTTP request | Customer order |
| Server | Restaurant kitchen |
| Database | Storage room |
| Primary key | Unique identity card |
| Foreign key | Reference to another identity card |
| Index | Book index |
| Transaction | Bank transfer |
| Connection pool | Shared team of available workers |
| Cache | Frequently used items kept nearby |
| Message queue | Post office inbox |
| Background task | Employee working behind the scenes |
| Load balancer | Traffic police |
| Authentication | Showing an identity card |
| Authorization | Checking permissions |
| Encryption | Locking a message in a box |
| Docker | Shipping container |
| CI/CD | Automated factory assembly line |
| Microservices | Specialized company departments |
| Read replica | Copy of a library database |
| Sharding | Splitting a large library into branches |
| Disaster recovery | Emergency backup plan |
| Idempotency key | Receipt number that stops a double charge |
| WAL | Ship's logbook written before the action |
| MVCC | Each reader gets a snapshot photo |
| Rate limiting | Turnstile at a station |
| Circuit breaker | Electrical fuse |
| Webhook | Doorbell instead of checking the mailbox |
| Migration | Renovation plan with a way to undo it |
| Saga | Chain of bookings, each with a cancellation |

Create more analogies wherever they help.

# Diagrams and Visual Learning

Use Mermaid diagrams wherever appropriate.

Include:

- Flowcharts.
- Sequence diagrams.
- Entity Relationship Diagrams.
- Architecture diagrams.
- Database diagrams.
- Deployment diagrams.
- Authentication flows.
- Request lifecycle diagrams.
- Data flow diagrams.
- Distributed system diagrams.

Example:

```mermaid
sequenceDiagram
    participant U as User
    participant C as Client
    participant A as FastAPI
    participant D as PostgreSQL

    U->>C: Create task
    C->>A: POST /tasks
    A->>A: Validate request
    A->>D: INSERT task
    D-->>A: Task created
    A-->>C: 201 Created
    C-->>U: Display task
```

Use emojis to improve navigation.

# Internet Research and Learning Resources

Research the internet and select high-quality learning resources.

Prioritize official documentation, trusted tutorials, and practical engineering references.

## Python

- https://docs.python.org/3/
- https://docs.python.org/3/tutorial/
- https://realpython.com/

## Web Fundamentals

- https://developer.mozilla.org/
- https://developer.mozilla.org/en-US/docs/Web/HTTP

## PostgreSQL

- https://www.postgresql.org/docs/

## SQLAlchemy

- https://docs.sqlalchemy.org/

## Alembic

- https://alembic.sqlalchemy.org/

## FastAPI

- https://fastapi.tiangolo.com/

## Pydantic

- https://docs.pydantic.dev/

## Redis

- https://redis.io/docs/latest/

## Celery

- https://docs.celeryq.dev/

## Docker

- https://docs.docker.com/

## Nginx

- https://nginx.org/en/docs/

## Pytest

- https://docs.pytest.org/

## Playwright

- https://playwright.dev/python/

## OWASP

- https://owasp.org/www-project-top-ten/

## Elasticsearch

- https://www.elastic.co/guide/index.html

## Git

- https://git-scm.com/doc

## GitHub Actions

- https://docs.github.com/en/actions

## OpenTelemetry

- https://opentelemetry.io/docs/

## Prometheus

- https://prometheus.io/docs/

## Grafana

- https://grafana.com/docs/

## RabbitMQ

- https://www.rabbitmq.com/docs

## Kafka

- https://kafka.apache.org/documentation/

## HashiCorp Vault

- https://developer.hashicorp.com/vault/docs

## Terraform

- https://developer.hashicorp.com/terraform/docs

## Linux

- https://linuxjourney.com/

## System Design

- https://github.com/donnemartin/system-design-primer

## Engineering

- https://roadmap.sh/backend
- https://refactoring.guru/
- https://martinfowler.com/
- https://12factor.net/

Research additional resources as needed.

For every resource, explain:

- What it teaches.
- Why it is useful.
- Which module it belongs to.
- Its difficulty level.

Verify URLs and avoid fabricated resources. The list above is a starting point; every URL must be re-checked before publication, and each chapter's resources must be tagged with difficulty.

# Production Engineering Standards

Every project should consider:

- Clean architecture.
- Type hints.
- Configuration management.
- Environment separation.
- Structured logging.
- Exception handling.
- Input validation.
- Security.
- Database transactions.
- Connection management.
- Automated tests.
- Documentation.
- CI/CD.
- Monitoring.
- Performance.
- Backup and recovery.

Teach maintainable, production-quality code rather than code that merely works.

# Learning Tracker

Include Markdown checklists for:

- Topic completion.
- Exercise completion.
- Project completion.
- Revision completion.
- Assessment scores.
- Confidence ratings.

Example:

## Python Fundamentals

- [ ] Variables and data types
- [ ] Functions
- [ ] Loops
- [ ] Exception handling
- [ ] OOP
- [ ] Type hints
- [ ] Decorators
- [ ] Context managers
- [ ] Testing
- [ ] Mini project completed
- [ ] Revision completed

# Assessment System

At the end of each Stage (see `PLAN.md`), provide assessments.

| Category | Weight |
|---|---:|
| Conceptual understanding | 20% |
| Coding exercises | 25% |
| Practical implementation | 25% |
| Debugging and problem-solving | 15% |
| Architecture and engineering decisions | 15% |

Require at least 80% to mark a Stage as mastered.

If a student scores below 80%, identify weak areas, recommend revision, provide additional exercises, and retest.

# Final Learning Outcomes

After completing this curriculum, students should be able to:

## Python Engineering

- Write professional Python applications.
- Understand Python internals.
- Design maintainable code.
- Use asynchronous programming appropriately.

## Backend Development

- Design REST APIs.
- Build production-grade FastAPI applications.
- Implement authentication and authorization.
- Integrate external services.
- Manage background tasks.

## Database Engineering

- Design relational schemas.
- Write advanced SQL.
- Understand PostgreSQL.
- Manage transactions and concurrency.
- Optimize queries.
- Configure connection pooling.
- Understand replication and sharding.

## Security

- Secure authentication.
- Manage secrets.
- Understand encryption.
- Prevent application vulnerabilities.
- Implement authorization correctly.

## Architecture

- Design modular monoliths.
- Apply Clean Architecture.
- Use design patterns appropriately.
- Understand microservices.
- Design distributed systems.

## Production Engineering

- Deploy backend applications.
- Dockerize services.
- Implement CI/CD.
- Monitor production systems.
- Perform load testing.
- Manage backups.
- Recover from failures.

## System Design

- Design scalable systems.
- Identify bottlenecks.
- Make architectural trade-offs.
- Build fault-tolerant applications.

# Output Structure

Create the learning curriculum as a collection of separate Markdown files. **Do not combine all chapters into one large document.** A chapter that would exceed about 9,000 words becomes a folder with a `README.md` index and self-contained topic files, split by topic relevance (not by arbitrary length).

```text
book/
├── README.md
├── 00-setup.md
├── 01-web-fundamentals.md
├── 02-git-and-first-deployment.md
├── 02a-linux-wsl2-and-shells.md
├── 03-sql-and-database-design.md
├── 04-postgresql-engineering/        (five topic files + README)
├── 05-python-sqlalchemy-alembic.md
├── 06-fastapi-fundamentals.md
├── 07-professional-fastapi.md
├── 08-auth-authorization-security.md
├── 09-async-python-concurrency.md
├── 10-caching-jobs-messaging.md
├── 10a-realtime-websockets-sse.md
├── 11-files-email-integrations-search.md
├── 12-testing-code-quality.md
├── 13-deployment-devops.md
├── 14-observability.md
├── 15-performance-load-testing.md
├── 16-database-scaling-ha.md
├── 17-disaster-recovery.md
├── 18-advanced-architecture.md
├── 19-system-design-distributed-systems.md
├── 20-capstone-projects.md
├── optional/                         (including dev-containers.md)
├── projects/
│   └── solutions/                    (reference solutions; gated by spec + acceptance tests)
├── revision/                         (flashcards as TSV, review sheets)
└── appendices/                       (A cheat sheet, B glossary and analogies, C spaced repetition,
                                       D resources, E learner tracker and assessments, F Python bridge,
                                       G framework literacy, H career, I shell compatibility)
```

File numbers are stable identifiers, not ordering authority. The reading order lives in `book/README.md`. Name mapping from v1 of this prompt: `ROADMAP.md` → `Python-Backend-Engineering-90-Days.md`; `LEARNING-TRACKER.md` → Appendix E; `RESOURCE-LIBRARY.md` → Appendix D; `GLOSSARY.md` → Appendix B.

# Command and Shell Conventions

- The learner may use PowerShell, CMD, Git Bash, or WSL2 (Ubuntu). Label every command: `RUN IN: Any shell`, `PowerShell`, `CMD`, `Git Bash`, `WSL2 (Bash)`, or `psql`.
- Prefer commands that work in every shell. Where they differ, show a matrix with one row per shell (environment variables, line continuation, quoting JSON, `curl` vs `curl.exe` in PowerShell, path separators, venv activation).
- Test shell-sensitive commands in PowerShell, CMD, and Git Bash; test Linux and Docker chapters in WSL2.
- Money is `NUMERIC` and time is UTC `TIMESTAMPTZ` in all examples.
- Mermaid diagrams need a one-sentence text caption.

# Important Learning Rules

Follow these rules strictly:

1. Database design before SQLAlchemy.
2. SQL before ORM abstractions.
3. Transactions before advanced database scaling.
4. Indexing before sharding.
5. Connection pooling before read replica optimization.
6. Read replicas before sharding.
7. Modular monolith before microservices.
8. Security throughout the curriculum.
9. Deploy the first API early.
10. PostgreSQL as the primary relational database.
11. Async programming before advanced async backend patterns.
12. Caching before distributed caching.
13. Message queues before distributed event-driven systems.
14. Testing from the beginning.
15. Observability before complex distributed systems.
16. Backup and disaster recovery as essential production skills.
17. Explain architectural trade-offs.
18. Do not introduce unnecessary complexity.
19. Do not treat microservices as the default architecture.
20. Prioritize fundamentals over memorizing frameworks.
21. Label every command with its shell; prefer shell-neutral commands.
22. Use the hint ladder before solutions, and keep full solutions collapsed.
23. Simplest tool first: PostgreSQL full-text search before Elasticsearch, Postgres/Redis tasks before Kafka, modular monolith before services.
24. Never present an untested command as tested; label it `NOT YET RUN`.
25. Every chapter has Production considerations and Security notes.
26. Mark each topic Core, Professional, or Optional.

# Final Instructions

Now create the actual learning material.

Do not merely repeat this roadmap. Expand every module into detailed educational chapters.

For each chapter:

1. Explain the subject in beginner-friendly language.
2. Include real-world analogies.
3. Explain technical internals.
4. Include diagrams.
5. Include practical code examples.
6. Include hands-on exercises.
7. Include mini projects where appropriate.
8. Include active recall.
9. Include flashcards.
10. Include spaced repetition.
11. Include high-quality learning resources.
12. Include production engineering considerations.

Use modern, maintained technologies and verify version-sensitive documentation.

Do not fabricate resources, benchmarks, technical behavior, or URLs.

Use the hint ladder for every exercise; keep full solutions collapsed and tell students to attempt first.

Generate the material sequentially, one chapter at a time, maintaining consistency across chapters, following the session protocol in section 0.3.

**Ultimate objective:** Do not merely teach someone how to write FastAPI endpoints. Teach them how to engineer reliable, secure, maintainable, observable, recoverable, and scalable backend systems from the ground up.

A student who completes this curriculum should know how to build a backend, design its database, secure it, test it, deploy it, monitor it, debug it, recover it after failures, and scale it as traffic grows.


## 0.8 Topic-based structure update (Decision D7)

The maintained course is adopting the topic-based chapter directory model defined in [CURRICULUM-ARCHITECTURE.md](CURRICULUM-ARCHITECTURE.md). This replaces any interpretation of the earlier chapter template as a mandatory, identical set of headings in every lesson.

Authors must organize content around coherent learning objectives. The sections listed in earlier curriculum guidance are a menu of teaching techniques, not a checklist. Include simple explanations, analogies, internal mechanics, production use cases, mistakes, security, exercises, hint ladders, solutions, active recall, flashcards, and resources only when they add justified value for that topic.

Keep one canonical explanation for each concept. Preserve existing course content during migration, and do not delete legacy chapter files until the replacement topic files and all affected links have been validated. See [PLAN.md](PLAN.md) and the architecture document for the current structural rules.
