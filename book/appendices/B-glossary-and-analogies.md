# Appendix B — Glossary and Analogies

> **You are here:** Reference → [Book index](../README.md) → **Appendix B · Glossary and Analogies**
>
> **Use for:** a fast definition, or a plain-language analogy when a term feels abstract. Terms are alphabetical.

## Glossary

| Term | Definition |
|---|---|
| **ACID** | Atomicity, Consistency, Isolation, Durability — transaction guarantees. |
| **ADR** | Architecture Decision Record: context, decision, and consequences. |
| **Aggregate** | A consistency boundary in DDD, accessed through a root entity. |
| **Alembic** | Migration tool for SQLAlchemy. |
| **API gateway** | Single entry point for routing, auth, quotas, and observability. |
| **Argon2id** | Memory-hard password hashing algorithm; recommended default. |
| **Async** | Cooperative concurrency for I/O-bound work on an event loop. |
| **At-least-once** | Delivery guarantee where messages may duplicate but are not lost. |
| **Backpressure** | Slowing producers when consumers are saturated. |
| **B-tree** | Default PostgreSQL index for equality, range, and ordering. |
| **Blue-green** | Two identical environments with traffic switched between them. |
| **Bounded context** | A boundary within which a domain model is consistent. |
| **Capstone** | An end-to-end project judged as a whole. |
| **CQRS** | Separation of write models from read models. |
| **Cache-aside** | App loads from DB on cache miss and populates the cache. |
| **CAP** | Under a partition, choose consistency or availability. |
| **Celery** | Distributed task queue for Python. |
| **Circuit breaker** | Stops calls to a failing dependency for a cool-down period. |
| **Connection pool** | Reusable set of database connections. |
| **CORS** | Browser policy controlling cross-origin requests. |
| **CSRF** | Tricking a logged-in browser into sending a state-changing request. |
| **Cursor pagination** | Pagination using a stable position token instead of offset. |
| **Deadlock** | Two transactions each waiting for a lock the other holds. |
| **Denormalization** | Deliberate redundancy for read performance. |
| **Dependency injection** | Passing dependencies in rather than constructing them internally. |
| **Dirty read** | Reading uncommitted data from another transaction. |
| **Distributed monolith** | Separately deployed but tightly coupled services. |
| **DLQ** | Dead-letter queue for messages that repeatedly fail. |
| **DNS** | System mapping domain names to IP addresses. |
| **Eventual consistency** | Replicas converge over time rather than immediately. |
| **FK** | Foreign key referencing another table's key. |
| **GIN** | Inverted index type for JSON, arrays, and full-text search. |
| **Idempotency** | Repeating an operation has the same effect as doing it once. |
| **IDOR** | Insecure Direct Object Reference; accessing another user's resource by ID. |
| **Index** | Auxiliary structure that speeds lookups at a write/storage cost. |
| **Isolation level** | How much concurrent transactions can see of each other. |
| **JWT** | Signed token carrying claims; stateless authentication. |
| **KMS** | Key Management Service for encryption keys. |
| **Load shedding** | Dropping low-priority work to protect capacity. |
| **Materialized view** | Stored query result that must be refreshed. |
| **Metering** | Recording usage per tenant for billing or limits. |
| **Microservice** | Independently deployable service owning its data. |
| **Modular monolith** | One deployable with strong internal module boundaries. |
| **Multi-tenancy** | One running system serving many isolated customers. |
| **N+1 query** | One query for parents plus one per child; a performance bug. |
| **Normalization** | Organizing data to reduce redundancy and anomalies. |
| **Noisy neighbor** | One tenant's heavy usage degrading service for others. |
| **OAuth2** | Authorization framework for delegated access. |
| **OIDC** | Identity layer on top of OAuth2 (ID tokens). |
| **ORM** | Object-relational mapper (SQLAlchemy). |
| **Outbox** | Table storing events in the same transaction as data changes. |
| **Partitioning** | Splitting a table into smaller physical pieces. |
| **PgBouncer** | External PostgreSQL connection pooler. |
| **PITR** | Point-in-time recovery using base backup + WAL. |
| **PK** | Primary key uniquely identifying a row. |
| **Presigned URL** | Time-limited URL granting scoped access to object storage. |
| **RPO** | Maximum acceptable data loss. |
| **RTO** | Maximum acceptable downtime. |
| **RBAC** | Role-based access control. |
| **Read replica** | Read-only copy of a primary database. |
| **Replication lag** | Delay between primary write and replica apply. |
| **Repository** | Abstraction over persistence. |
| **REST** | Architectural style for resource-oriented APIs. |
| **RLS** | Row-level security; database-enforced row filtering. |
| **Saga** | Multi-step distributed workflow with compensating actions. |
| **Sharding** | Splitting data across independent databases by a key. |
| **SLI / SLO / SLA** | Indicator / objective / contractual agreement. |
| **SSRF** | Server-side request forgery. |
| **Structured logging** | Machine-readable logs with consistent fields. |
| **Tenant isolation** | Guarantee one tenant cannot read or affect another. |
| **Testcontainers** | Real dependencies (e.g., Postgres) in tests via Docker. |
| **TOTP** | Time-based one-time password for MFA. |
| **Tracing** | Following one request across services via spans. |
| **TTL** | Time-to-live for cached data. |
| **Unit of Work** | One transaction spanning multiple repository operations. |
| **VACUUM** | Reclaims dead row space in PostgreSQL. |
| **WAL** | Write-ahead log enabling durability and replication. |
| **Webhook** | Inbound HTTP callback from a provider. |
| **XSS** | Cross-site scripting via injected client-side code. |
| **Zero-downtime deploy** | Releasing without dropping live traffic. |

## Analogies

Use these when a definition is not sticking.

| Concept | Analogy |
|---|---|
| **Monolith vs microservices** | A single well-organized workshop vs separate specialist shops connected by delivery trucks. |
| **Modular monolith** | A company with clear departments, all in one building. |
| **Microservices** | Separate towns connected by highways; each town owns its warehouse. |
| **Distributed monolith** | Separate towns that must call each other for every decision — worst of both. |
| **Outbox** | Writing an order in the ledger and putting the shipping slip in the same sealed envelope. |
| **Saga** | A relay race: if a runner fails, the previous runners undo their legs. |
| **Idempotency key** | A numbered claim ticket; showing the same ticket twice does not create a second coat. |
| **Circuit breaker** | A fuse that stops the current before the house burns. |
| **Cache-aside** | A desk drawer you check first, then refill from the archive. |
| **Cache stampede** | Everyone waiting for the elevator at once when the doors open. |
| **Row-level security** | Every row carries a name badge the guard checks automatically. |
| **Tenant isolation** | Apartment walls, not just a sign on each door. |
| **Read replica** | A photocopy of the ledger you can read without touching the original. |
| **Replication lag** | The photocopy is a few pages behind the original. |
| **RPO / RTO** | How much work you may lose / how long you may be closed. |
| **Sharding** | Splitting one giant phone book into per-letter volumes. |
| **Index** | The index at the back of a book. |
| **N+1 query** | Asking the librarian one question per book instead of asking once. |
| **Backpressure** | A queue that tells new arrivals to wait when it is full. |
| **Graceful degradation** | Dimming the lights instead of blowing the fuse. |
| **Little's law** | Lines in a shop = arrival rate × time each person spends. |
| **Eventual consistency** | Everyone gets the news, just not at the same instant. |
| **CAP** | When the phone line drops, choose: give an answer or give the right answer. |
| **Idempotent consumer** | A bouncer who recognizes a repeat guest and does not double-count them. |

## See also

- [Appendix C — Spaced Repetition](C-spaced-repetition.md) to drill these terms.
- [Appendix F — Python Bridge](F-python-bridge.md) for the language concepts behind them.
