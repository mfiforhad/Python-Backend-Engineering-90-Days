# Projects

This folder holds project specifications. Chapter lessons teach the concepts; these specs define what to build, how it is judged, and what "done" means. Do not duplicate chapter explanations in a spec — link to them.

## Series

| Series | Size | Examples |
|---|---|---|
| **P** | Multi-chapter, portfolio-grade | P0 Hello API, P1 Task API, P2 e-commerce, P5 order processing |
| **M** | Short, single-chapter spec | M1 URL shortener, M3 booking system |
| **X** | Special lab | X1 game day, X2 pgvector Q&A |

## P-series projects

| ID | Project | Chapter(s) | Status |
|---|---|---|---|
| P0 | [Hello API](P0-hello-api.md) | `02`, `06`, `07` | **Spec published** |
| P1 | [Task management API](P1-task-management-api.md) | `03`–`09` | **Spec published** |
| P2 | [Secure e-commerce backend](P2-secure-ecommerce.md) | `03` Part I, `04`–`11` | **Spec published**; payments stubbed |

## Mini-projects

| ID | Project | Chapter(s) | Status |
|---|---|---|---|
| M1 | URL shortener with analytics | `10` | Planned |
| M2 | Bulk CSV/Excel import and export | `11` | Planned |
| M3 | [Booking system — prevent double-booking](M3-booking-system.md) | `03`, `04/01`, `04/03`, `05` | **Spec published**; solution deferred |
| M4 | [Wallet and ledger](M4-wallet-ledger.md) | `04/01`, `04/03`, `05`, `16` | **Spec published**; solution deferred |
| M5 | Outgoing webhook delivery | `11` | Planned |
| M6 | Token-bucket rate limiter in Redis | `10` | Planned |
| M7 | Inherited-codebase lab | `12` | Planned |

## Specification format

Every project spec includes:

1. Problem statement and real-world scenario.
2. Functional and non-functional requirements.
3. Architecture diagram.
4. Database and API design.
5. Milestones with acceptance tests.
6. Testing, security, deployment, and performance requirements.
7. A grading rubric and extension challenges.
8. Links to the chapter lessons it relies on.

## Reference solutions

Reference solutions live in [`solutions/`](solutions/README.md) and are published only after a strict gate:

1. Publish the specification and its acceptance tests.
2. Give learners an independent attempt window.
3. Freeze the acceptance tests.
4. Publish the solution.

A solution that appears before its acceptance tests are frozen is a process error, not a shortcut.
