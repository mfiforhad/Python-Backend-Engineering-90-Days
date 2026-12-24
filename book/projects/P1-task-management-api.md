# P1 — Task Management API

**Series:** P (multi-chapter, portfolio-grade)
**Chapters:** `03`, `04`, `05`, `06`, `07`, `08`, `09`
**Estimated time:** 20–30 hours
**Prerequisite:** the `task-api` project from Chapters 05–09.

## 1. Problem statement

Build a production-shaped task management API: users register, log in, create projects and tasks, filter and paginate them, and every object is authorized. This is the through-line project for the backend half of the course.

Real-world analogue: the internal task service a product team builds before buying a SaaS tool.

## 2. Requirements

Functional:

- Register, verify email, log in, refresh, log out.
- Users own projects; projects contain tasks.
- Tasks have title, notes, status, priority, due date, and tags.
- CRUD for projects, tasks, and tags.
- Filter tasks by status, priority, project, tag, and due date.
- Cursor pagination for task lists.
- Object-level authorization on every read and write.
- Audit rows for login, role change, and task status change.

Non-functional:

- PostgreSQL 19, SQLAlchemy 2.1, Alembic, FastAPI.
- Migrations are reversible and reviewed.
- `pytest` suite with isolated database transactions.
- OpenAPI schema is the contract.
- Structured logs with request ids.
- No secrets in code or logs.

## 3. Architecture

```text
client -> FastAPI routers -> services -> repositories -> SQLAlchemy -> PostgreSQL
                    |             |
                    |             +-> authorization policy
                    +-> Pydantic schemas
```

Keep route handlers thin. Put transactions and invariants in services.

## 4. Database and API design

Core tables:

- `users`, `email_verification_tokens`, `refresh_tokens`
- `projects`, `tasks`, `tags`, `task_tags`, `comments`
- `audit_events`

Routes:

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/register` | Create an unverified user |
| POST | `/auth/login` | Issue tokens or an MFA challenge |
| POST | `/auth/refresh` | Rotate the refresh token |
| GET | `/v1/projects` | List the caller's projects |
| POST | `/v1/projects` | Create a project |
| GET | `/v1/projects/{id}` | Read one project |
| PATCH | `/v1/projects/{id}` | Update a project |
| DELETE | `/v1/projects/{id}` | Delete a project |
| GET | `/v1/tasks` | Filter and paginate tasks |
| POST | `/v1/tasks` | Create a task |
| GET | `/v1/tasks/{id}` | Read one task |
| PATCH | `/v1/tasks/{id}` | Update a task |
| DELETE | `/v1/tasks/{id}` | Delete a task |
| POST | `/v1/tasks/{id}/tags` | Attach a tag |

Use RFC 9457 problem details for errors. Document `401`, `403`, `404`, `409`, `422`, and `429`.

## 5. Milestones and acceptance tests

### M1.1 — Schema and migrations

- [ ] ERD and invariants are documented.
- [ ] `alembic upgrade head` and `alembic downgrade -1` work on a scratch database.
- [ ] Foreign keys, `NOT NULL`, `CHECK`, and unique constraints match the invariants.
- [ ] Indexes exist for the documented list queries.

### M1.2 — Auth

- [ ] Register, verify, login, refresh, and logout work.
- [ ] Refresh rotation revokes a reused token family.
- [ ] Password reset revokes existing sessions.
- [ ] MFA setup, enable, verify, and recovery codes work.

### M1.3 — CRUD and authorization

- [ ] A user cannot read or mutate another user's project or task.
- [ ] Admin routes require the right role.
- [ ] Mass assignment cannot change `owner_id`, `role`, or `created_at`.
- [ ] `PATCH` rejects unknown fields.

### M1.4 — Query quality

- [ ] Task list supports status, priority, project, tag, and due-date filters.
- [ ] Cursor pagination is stable under concurrent inserts.
- [ ] No N+1 query in the task list or task detail response.
- [ ] `EXPLAIN (ANALYZE, BUFFERS)` for the list query uses the intended index.

### M1.5 — Tests and operations

- [ ] Integration tests cover auth, CRUD, authorization, pagination, and errors.
- [ ] Tests roll back after each test.
- [ ] `/health` checks the database.
- [ ] Logs include method, route template, status, latency, and request id.

## 6. Testing, security, deployment, performance

- Testing: at least one test per route and one test per authorization boundary.
- Security: Argon2id passwords, hashed refresh tokens, rate limiting, CSRF-safe cookie settings, IDOR tests.
- Deployment: container or platform build, migrations run as a release step, health check.
- Performance: list endpoint `p95 < 200 ms` on seeded data; document the seed size.

## 7. Rubric

| Criterion | Points |
|---|---|
| Schema and migrations | 15 |
| Auth and MFA | 20 |
| CRUD and authorization | 20 |
| Query quality and pagination | 15 |
| Tests | 15 |
| Operations and documentation | 15 |

Extension challenges:

- Add tags with per-task color and filter by tag.
- Add a `SKIP LOCKED` reminder worker.
- Add an audit export endpoint for admins.
- Add OpenAPI contract tests in CI.

## 8. Practice

Database design (time-box: 20 minutes each):

1. Write the DDL for `tags` and `task_tags` with the uniqueness rule that makes attaching a tag idempotent, and the indexes that serve filtering by tag.
2. Design `audit_events` for login, role change, task delete, and tag attach. Choose the actor, entity, and `before`/`after` shape, and say what must never be logged.
3. Decide soft delete vs hard delete for projects and tasks. State the invariant, the indexes it affects, and how a deleted task behaves in list queries.
4. Write the query plan for the task list with `status`, `priority`, `project_id`, and due-date filters; add only the indexes that plan needs.

Coding (time-box: 25 minutes each):

5. Implement cursor pagination with a tie-breaker and prove stability under concurrent inserts.
6. Eliminate an N+1 in the task detail response with `selectinload` or a join, and prove it with query logging.
7. Add IDOR tests for project and task routes, including a staff-but-not-owner case.
8. Add a `SKIP LOCKED` reminder worker and a test that two workers never claim the same row.

## 9. Chapter links

- [Chapter 03 — SQL and database design](../03-sql-and-database-design/README.md)
- [Chapter 04 — PostgreSQL engineering](../04-postgresql-engineering/README.md)
- [Chapter 05 — Python, SQLAlchemy, Alembic](../05-python-sqlalchemy-alembic/README.md)
- [Chapter 06 — FastAPI fundamentals](../06-fastapi-fundamentals/README.md)
- [Chapter 07 — Professional FastAPI](../07-professional-fastapi/README.md)
- [Chapter 08 — Auth, authorization, security](../08-auth-authorization-security/README.md)
- [Chapter 09 — Async Python and concurrency](../09-async-python-concurrency/README.md)
