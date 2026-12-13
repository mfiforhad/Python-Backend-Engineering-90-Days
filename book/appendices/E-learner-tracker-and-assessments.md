# Appendix E — Learner Tracker and Assessments

> **You are here:** Reference → [Book index](../README.md) → **Appendix E · Learner Tracker and Assessments**
>
> **Use for:** tracking progress and self-assessing honestly. Check a box only when you can **build it and explain it**, not when you have merely read it.

## 1. How to use this appendix

- Print the weekly tracker or copy it into your notes.
- At the end of each Stage, take the assessment **before** re-reading the chapters.
- A Stage is "passed" when you can answer the questions out loud and complete the build check.
- Re-assess on days 7 and 30; the gaps you find are your next study plan.

## 2. Weekly tracker

| Week | Theme | Build shipped | Recall done | Flashcards | Retro |
|---|---|---|---|---|---|
| 1 | Web + Git + Deploy | ☐ | ☐ | ☐ | ☐ |
| 2 | DB design + SQL | ☐ | ☐ | ☐ | ☐ |
| 3 | Postgres + ORM | ☐ | ☐ | ☐ | ☐ |
| 4 | FastAPI fundamentals | ☐ | ☐ | ☐ | ☐ |
| 5 | Auth + security | ☐ | ☐ | ☐ | ☐ |
| 6 | Professional FastAPI + tests | ☐ | ☐ | ☐ | ☐ |
| 7 | Async + cache + jobs | ☐ | ☐ | ☐ | ☐ |
| 8 | Advanced Postgres | ☐ | ☐ | ☐ | ☐ |
| 9 | E-commerce | ☐ | ☐ | ☐ | ☐ |
| 10 | Docker + CI/CD | ☐ | ☐ | ☐ | ☐ |
| 11 | Observability + load | ☐ | ☐ | ☐ | ☐ |
| 12 | Scaling + DR | ☐ | ☐ | ☐ | ☐ |
| 13 | Architecture + capstone | ☐ | ☐ | ☐ | ☐ |

## 3. Weekly review template

```markdown
## Week N Review

**Shipped:**

**Hardest concept:**

**Bug I fixed and its root cause:**

**What I can now explain without notes:**

**What still feels fuzzy (schedule review):**

**One thing I would do differently:**
```

## 4. Stage assessments

Each assessment has three parts: **explain**, **build check**, and **failure question**. Pass all three before moving on.

### Stage 1 — Foundations (`00`–`02a`)

**Explain:**
- What happens, step by step, between typing a URL and seeing an HTTP response?
- Why is HTTP stateless, and how does a session add state?
- What does a `git revert` do to history?

**Build check:**
- [ ] Deploy a Hello API and hit `/health` from another machine.
- [ ] Create a branch, open a PR, and merge it.
- [ ] Run a Python script in WSL2 and in Git Bash.

**Failure question:** Your deploy is up but `/health` times out. What do you check first, and why?

### Stage 2 — Data and persistence (`03`–`05`)

**Explain:**
- Why not store money as a float?
- When does a composite index help, and when is it wasted?
- What is expand–contract, and why does it enable zero-downtime migrations?

**Build check:**
- [ ] Design a normalized schema with constraints and indexes.
- [ ] Write and run migrations both up and down.
- [ ] Fix an N+1 query and show the plan before and after.

**Failure question:** A query is fast in dev and slow in production. Give three plausible causes and how you would confirm each.

### Stage 3 — APIs, auth, async (`06`–`10a`)

**Explain:**
- Why does business logic live in a service layer?
- What is the difference between 401 and 403, and what is object-level authorization?
- Why does async not speed up CPU-bound work?

**Build check:**
- [ ] Ship an authenticated CRUD API with pagination and error contract.
- [ ] Add refresh-token rotation and reuse detection.
- [ ] Run one async fan-out with timeouts and a concurrency cap.

**Failure question:** Two users report seeing each other's tasks. Where do you look, and what test proves it is fixed?

### Stage 4 — Professional operations (`10`–`16`)

**Explain:**
- Why is at-least-once delivery the realistic guarantee?
- What does the outbox pattern prevent?
- Why is a replica not a backup?

**Build check:**
- [ ] Add a cache with invalidation and a stampede guard.
- [ ] Add a durable job queue with retries and a dead letter.
- [ ] Produce a load report with before/after numbers.
- [ ] Restore from a backup and measure RTO.

**Failure question:** Redis is down. Describe what degrades, what still works, and how you prevent a thundering herd on recovery.

### Stage 5 — Architecture and capstone (`17`–`20`)

**Explain:**
- What is the dependency rule, and how do you enforce it?
- What is a saga, and why is compensating better than a distributed transaction?
- What breaks first in your capstone, and what did you give up to delay it?

**Build check:**
- [ ] Ship a capstone with tests, CI, docs, and a demo.
- [ ] Prove tenant isolation or saga idempotency with a failing-then-passing test.
- [ ] Deliver the ten-minute demo without notes.

**Failure question:** Traffic grows 100× overnight. What do you do in the first hour, the first day, and the first week?

## 5. Self-scoring rubric

Score each Stage 1–5 after its assessment.

| Dimension | 1 | 3 | 5 |
|---|---|---|---|
| Conceptual understanding | Cannot explain | Explains with notes | Explains and teaches |
| Hands-on | Cannot build | Builds with references | Builds from scratch |
| Debugging | Guesses | Uses logs | Forms and tests hypotheses |
| Security | Forgets authz | Adds authz | Threat-models first |
| Operations | Ignores failure | Handles happy path | Designs for failure |

Target: at least 3 in every dimension before claiming a Stage is complete.

## 6. Final checklist

- [ ] Every Stage assessment passed (explain + build + failure question).
- [ ] One capstone deployed and documented.
- [ ] A load report with real numbers.
- [ ] A restore drill with measured RTO/RPO.
- [ ] Two ADRs and an architecture diagram.
- [ ] A sixty-second README and a ten-minute demo.
- [ ] A written retrospective with next steps.

## See also

- [Appendix C — Spaced Repetition](C-spaced-repetition.md) for the recall cards behind these assessments.
- [20 — Capstone Projects](../20-capstone-projects.md) for the capstone rubric.
