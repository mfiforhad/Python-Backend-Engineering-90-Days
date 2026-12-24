# 18.10 — Architecture Decision Records

Record context, options, decisions, and consequences in lightweight ADRs.

## Part J — 🟡 Architecture Decision Records (ADRs)

### J.1 Record the "why"

An ADR is a short, dated Markdown file that captures one decision, the context, the options, the choice, and the consequences. It is immutable: you supersede it with a new ADR rather than editing history.

```markdown
# FILE: docs/adr/0001-modular-monolith-first.md
# 1. Build the order system as a modular monolith first

- Status: Accepted
- Date: 2026-12-13
- Deciders: backend team, engineering manager

## Context
We need Orders, Payments, Inventory, and Notifications. One team owns the
codebase. Traffic is moderate and predictable. We have no platform team to
operate a service mesh.

## Options
1. Microservices from day one.
2. Modular monolith with strict module boundaries.
3. Traditional layered monolith without module boundaries.

## Decision
Option 2. One deployable with modules that expose a public service and own
their tables, enforced by import-linter.

## Consequences
- Positive: single deploy, simple local dev, boundaries can be extracted later.
- Negative: one deploy blast radius; we must invest in architecture tests.
- Follow-up: extract Notifications first if independent scaling is needed.
- Revisit: when a module needs an independent deploy cadence or data store.

## Supersedes
None.
```

### J.2 When to write one

- Choosing a database, broker, or framework.
- Setting a boundary or module policy.
- Accepting a trade-off (synchronous vs asynchronous).
- Changing an earlier decision (supersede, do not rewrite).

ADRs prevent the classic meeting where the team re-argues a decision nobody remembers making.

### J.3 Checkpoint

- [ ] Every significant decision has an ADR.
- [ ] ADRs are immutable and superseded, not edited.
- [ ] Each ADR lists consequences and a revisit trigger.
- [ ] ADRs live next to the code.

---
