# 18.8 — Modular Monolith and Enforced Boundaries

Enforce module boundaries in CI and identify when a module deserves its own service.

## Part H — 🟡 The modular monolith and enforced boundaries

### H.1 One deployable, strong modules

The modular monolith is the recommended default (D6, and Chapter 19's P5):

```text
app/
├── modules/
│   ├── identity/
│   │   ├── api.py          # HTTP routes (public)
│   │   ├── service.py      # public: other modules may call this
│   │   ├── repository.py   # private
│   │   └── models.py       # private
│   ├── tasks/
│   │   ├── api.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   └── models.py
│   ├── payments/
│   │   ├── api.py
│   │   ├── service.py
│   │   ├── repository.py
│   │   └── models.py
│   └── shared/
│       ├── db.py
│       └── events.py
└── composition.py
```

**Rules**

- A module exposes a small public API (`service.py` and maybe `schemas.py`).
- Other modules **must not** import another module's `models` or `repository`.
- Cross-module communication goes through the public service or an event.
- Each module owns its tables; no cross-module joins in queries.

### H.2 Enforce boundaries in CI

Conventions rot. Make the boundary executable with `import-linter`:

```ini
# FILE: pyproject.toml (addition)
[tool.importlinter]
root_package = "app"

[[tool.importlinter.contracts]]
name = "Domain has no infrastructure imports"
type = "forbidden"
source_modules = ["app.domain"]
forbidden_modules = [
  "app.api",
  "app.repositories",
  "app.models",
  "fastapi",
  "sqlalchemy",
]

[[tool.importlinter.contracts]]
name = "Modules do not import each other's internals"
type = "forbidden"
source_modules = ["app.modules.tasks"]
forbidden_modules = ["app.modules.identity.models", "app.modules.identity.repository"]

[[tool.importlinter.contracts]]
name = "Layered architecture"
type = "layers"
layers = [
  "app.api",
  "app.services",
  "app.repositories",
  "app.models",
]
```

```bash
# RUN IN: Any shell
uv run lint-imports
```

**Expected output** (shape):

```text
=============
Import Linter
=============
---------
Contracts
---------
Analyzed 42 files, 128 dependencies.
Domain has no infrastructure imports    KEPT
Modules do not import each other's internals   KEPT
Layered architecture                     KEPT
Contracts: 3 kept, 0 broken.
```

If someone imports `sqlalchemy` into `app.domain`, the contract breaks and CI fails. That is a boundary with teeth.

### H.3 When a module should be its own service

Only when you have a concrete trigger:

- **Independent scaling**: one module's load dwarfs the rest.
- **Independent deployment**: a separate team ships on its own cadence.
- **Different data store**: a genuinely different access pattern (search, time series).
- **Fault isolation**: a critical path must survive another module's failure.
- **Compliance**: data or access boundaries require physical separation.

If none apply, keep it a module. You get clear boundaries without network calls, distributed transactions, and multiple on-call rotations.

### H.4 Checkpoint

- [ ] Modules expose only a public service/schemas.
- [ ] No module imports another module's models or repositories.
- [ ] `import-linter` runs in CI and fails on a violation.
- [ ] You can state a trigger that would justify extraction.

---
