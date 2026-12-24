# 20.1 — How Capstones Work

Choose a project based on evidence, define deliverables, and use a clear definition of done.

## Part A — 🟡 How capstones work

### A.1 Choose by evidence, not by ambition

Pick the capstone whose **evidence** you can actually produce in the time you have. A smaller system that is deployed, tested, and measured beats a grand system that runs on your laptop only.

| If you have… | Pick | Because |
|---|---|---|
| 2–4 weeks, want the broadest portfolio | **P4** | One deployable exercises tenancy, caching, replicas, observability, DR |
| 3–5 weeks, want distributed-systems depth | **P5** | Outbox, saga, idempotency, DLQ, tracing are the highest-signal interviews |
| Little time but want one sharp piece | **P6** (URL shortener) | Small surface, real scale/abuse story |
| Already deployed something | **P7** (hardening) | Turns a working app into a defensible operations story |

You do **not** have to do all of them. One strong P4 or P5, documented well, is worth more than five half-finished tutorials.

### A.2 The non-negotiable deliverables

Every capstone must ship all of these, or it is not done:

- [ ] A clean-clone run path (`README` + `compose.yaml` or deploy script).
- [ ] A schema with constraints, indexes, and migrations (not `create_all`).
- [ ] Authentication plus **object-level** authorization, tested with two users.
- [ ] An automated test suite that runs in CI (unit + integration).
- [ ] Structured logs and at least one metric and one trace.
- [ ] A load-test report with numbers before and after a tuning change.
- [ ] A backup/restore or DR drill with **measured** timing.
- [ ] `docs/architecture.md` with at least one Mermaid diagram.
- [ ] At least two ADRs for real decisions.
- [ ] A ten-minute demo (live or recorded) and a one-page retrospective.

### A.3 Definition of done for a capstone

A capstone is **done** when a stranger can clone it, run it, hit the happy path and one failure path, read the docs, and understand the trade-offs — without you in the room. "It works on my machine" and "the tests passed once" are not done.

### A.4 Checkpoint

- [ ] You picked one capstone and wrote its one-paragraph goal in your own words.
- [ ] You listed the deliverables you will produce.
- [ ] You have a running Docker engine and a real PostgreSQL 19 container.
