# 18.1 — Boundaries and the Dependency Rule

Understand why architecture needs explicit boundaries and how dependencies should point inward.

## Part A — 🟡 Why boundaries, and the dependency rule

### A.1 The cost of no boundaries

Symptoms that a codebase has lost its boundaries:

- A route imports the ORM model, the email client, and the payment SDK.
- The same business rule (for example, "a task cannot be completed twice") appears in three handlers.
- A unit test for trivial logic needs a database, Redis, and an SMTP server.
- Changing the database vendor touches HTTP code.
- Nobody can say what a module is allowed to depend on.

Each of these makes the next change more expensive. Architecture fights that trend.

### A.2 The dependency rule

```mermaid
flowchart TD
    API["🌐 API / Routers / CLI"] --> UC["⚙️ Services / Use cases"]
    UC --> DOM["🧠 Domain (entities, value objects)"]
    UC --> PORTS["🔌 Ports (repository interfaces)"]
    INFRA["🗄️ Infrastructure (SQLAlchemy, Redis, HTTP)"] -.implements.-> PORTS
    INFRA -.depends on.-> DOM
```

*Caption: arrows point inward; the domain knows nothing about FastAPI, SQLAlchemy, Redis, or HTTP, so it can be tested and reasoned about in isolation.*

| Layer | Contains | May import |
|---|---|---|
| **Domain** | entities, value objects, invariants | standard library only |
| **Services (use cases)** | orchestration, transaction boundary | domain + ports |
| **Ports** | interfaces/protocols | domain |
| **Adapters (API, repositories, infrastructure)** | FastAPI, SQLAlchemy, clients | services, ports, domain |
| **Composition root** | wiring concrete implementations | everything |

If you remember one rule: **the domain must never import the framework.** That single constraint makes business logic testable without infrastructure and keeps the core stable while technology changes.

### A.3 Checkpoint

- [ ] You can list the layers and what each may import.
- [ ] You can name three symptoms of lost boundaries in your own code.
- [ ] You can state the dependency rule from memory.

---
