# 18.2 — Layered Architecture

Organize API, services, repositories, models, domain, and core responsibilities around a request.

## Part B — 🟡 The layered default

### B.1 A practical layout

You do not need full clean architecture to get most of the benefit. The **layered default** is enough for a growing backend:

```text
app/
├── api/              # HTTP: routers, schemas, dependencies
│   └── v1/tasks.py
├── services/         # use cases: business workflows + transaction boundaries
│   └── tasks.py
├── repositories/     # persistence interfaces + implementations
│   ├── tasks.py
│   └── uow.py
├── domain/           # pure business rules (optional but valuable for money)
│   ├── task.py
│   ├── money.py
│   └── events.py
├── models/           # SQLAlchemy persistence models
│   └── task.py
└── core/             # config, security, logging, errors
```

**Rules**

- **Routers** do HTTP: parse, validate, call a service, map results/errors to status codes. No SQL, no business rules.
- **Services** own business rules, orchestration, and the transaction boundary. No HTTP status codes.
- **Repositories** own queries. They expose methods named after business operations, not generic CRUD.
- **Models** are persistence details. Do not let `api` import `models` directly.
- **Domain** holds invariants that must hold regardless of storage or transport.
- **`core/`** holds cross-cutting concerns.

### B.2 The shape of a request

```text
HTTP request
  → router (schema validation)
    → service (business rules, unit of work)
      → repository (query/persist)
        → SQLAlchemy model + database
    ← service returns a domain result
  ← router maps to response schema
```

Every layer has one reason to change: transport, policy, persistence, or storage.

### B.3 Checkpoint

- [ ] You can describe the request flow through the layers.
- [ ] Your routers contain no SQL and no business rules.
- [ ] Your services contain no HTTP status codes.

---
