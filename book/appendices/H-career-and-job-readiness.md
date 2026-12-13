# Appendix H — Career and Job Readiness

> **You are here:** Reference → [Book index](../README.md) → **Appendix H · Career and Job Readiness**
>
> **Use for:** turning the course into interviews and offers. This is not career advice for every path; it is the concrete backend-engineer playbook the book has been preparing you for.

## 1. What employers actually screen for

Backend interviews test four things, roughly in this order of signal:

1. **Can you build and ship a correct service?** (projects, take-homes, code)
2. **Can you reason about failure and scale?** (system design, debugging)
3. **Can you work with others?** (behavioral, code review, communication)
4. **Do you know the fundamentals?** (data structures, SQL, HTTP, concurrency)

Your capstone is the evidence for #1 and #2. Your demo and retro are the evidence for #3.

## 2. The portfolio that gets callbacks

| Asset | Bar |
|---|---|
| **1–2 strong repositories** | Deployed or one-command local run; README with architecture diagram |
| **README** | Sixty-second test: what, who, demo link, how to run, evidence |
| **Tests + CI** | Green badge; a reviewer can trust the code |
| **Docs** | `architecture.md`, two ADRs, a runbook |
| **Load report** | Real numbers with a before/after |
| **Demo** | A ten-minute video; failure path included |
| **Retro** | What you would do differently, and why |

Quality beats quantity. Three polished repos outrank ten tutorials.

## 3. Writing resume bullets

Use **action + scope + result + evidence**. Avoid adjectives.

**Weak:** "Worked on a FastAPI backend with PostgreSQL."

**Strong:** "Built a multi-tenant FastAPI backend with row-level security and read replicas; cut p95 latency from 180 ms to 55 ms at 900 RPS (k6 report)."

**Strong:** "Designed a transactional outbox and idempotent consumers that eliminated double charges on webhook replay (0 duplicates across 1,000 replayed events)."

Template:

```text
<Verb> <what> using <stack>, achieving <measurable result> (<evidence>).
```

## 4. The interview loop

### 4.1 Coding

- Practice readable code, not clever code.
- Talk through trade-offs; ask clarifying questions first.
- Test edge cases: empty, boundary, duplicate, large.
- Python: lists/dicts, strings, sorting, two pointers, basic graphs.

### 4.2 System design

Use the seven steps from [19 — System Design & Distributed Systems](../19-system-design-distributed-systems.md):

1. Clarify requirements and scope.
2. Estimate (DAU, RPS, storage, latency).
3. Design the API.
4. Model the data.
5. Sketch the high-level design.
6. Deep-dive the hard part.
7. State bottlenecks and trade-offs.

Always end with **what breaks first** and **what you gave up**.

### 4.3 Behavioral

Use **STAR** (Situation, Task, Action, Result). Prepare six stories:

- A hard bug you found and fixed.
- A design decision you defended.
- A disagreement you resolved.
- A failure and what you learned.
- A time you shipped under pressure.
- A time you improved a process.

### 4.4 Take-home

- Read the whole brief; restate acceptance criteria.
- Ship the smallest complete thing; tests and a README matter.
- Do not gold-plate; note what you would add with more time.
- Submit with a short "how to run" and a one-paragraph trade-off note.

## 5. Questions to ask the interviewer

- How do you deploy, and how long does a rollback take?
- What does on-call look like, and what are the SLOs?
- How are design decisions recorded?
- What does a junior engineer own in the first 90 days?
- How do you handle incidents and postmortems?

The answers tell you whether the team operates like the second half of this book.

## 6. Thirty-sixty-ninety plan for a new job

| Window | Goal |
|---|---|
| First 30 days | Ship one small, safe change; learn the deploy and on-call paths; read the ADRs. |
| First 60 days | Own one service or area; add a test or metric that was missing; review others' code. |
| First 90 days | Lead one small improvement end-to-end; write an ADR; present at a team meeting. |

## 7. Negotiation basics

- Know a market range before the first call.
- Interview for multiple options; leverage is real.
- Negotiate total compensation, not just base: bonus, equity, learning budget, remote.
- Ask for the number you want once, clearly, with a reason.
- Get the offer in writing before resigning.

## 8. Common mistakes

| Mistake | Fix |
|---|---|
| Only tutorial projects | Ship one capstone with evidence |
| No README or demo | Apply the sixty-second test |
| Can build, cannot explain | Practice the demo and retro out loud |
| Ignoring behavioral prep | Prepare six STAR stories |
| Over-indexing on LeetCode | Balance coding with design and projects |
| Hiding failures | Frame failures with root cause and lesson |

## 9. A four-week job-search sprint

| Week | Focus |
|---|---|
| 1 | Polish capstone README, demo video, and resume bullets. |
| 2 | Apply in batches; tailor each resume to the posting's stack. |
| 3 | Mock interviews: two system design, two coding, one behavioral. |
| 4 | Iterate on feedback; follow up; negotiate offers. |

## See also

- [20 — Capstone Projects](../20-capstone-projects.md) for the portfolio checklist.
- [Appendix E — Learner Tracker](E-learner-tracker-and-assessments.md) for self-assessment.
- [Appendix G — Framework Literacy](G-framework-literacy-django-flask-fastapi.md) for reading unfamiliar stacks.
