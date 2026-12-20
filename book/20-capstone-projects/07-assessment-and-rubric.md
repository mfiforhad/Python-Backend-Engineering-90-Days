# 20.7 — Assessment and Rubric

Evaluate capstone quality with a transparent rubric and structured retrospective.

## Part G — 🟡 Assessment

### G.1 Capstone rubric (100 points)

| Criterion | Weight | What "good" looks like |
|---|---|---|
| Correctness | 20 | Constraints, transactions, idempotency proven by tests |
| Security | 15 | Object-level authz, secrets out of code, safe defaults |
| Architecture | 15 | Clear boundaries; ADRs explain the trade-offs |
| Testing | 15 | Unit + integration + one failure-injection test, in CI |
| Performance | 10 | A load report with a measured before/after |
| Operability | 15 | Logs, metrics, traces, SLOs, runbook, restore drill |
| Documentation & demo | 10 | Sixty-second README and a ten-minute demo |

### G.2 Project retrospective (active recall)

For **each** capstone, answer from memory before reading your notes:

1. What was the hardest bug, and what was its **root cause**?
2. Which constraint or index saved you, and what happens without it?
3. Where is the authorization check, and how did you test it with two users?
4. What happens when the database, the cache, or a dependency is down?
5. Which endpoint was slowest, and how did you measure the improvement?
6. What would you change if traffic grew 100×?
7. What did you deploy, and how would you roll it back?
8. Which design decision would you defend in a review, and why?

### G.3 Checkpoint

- [ ] You scored your own capstone against the rubric, honestly.
- [ ] You recorded a five-minute walkthrough and re-watched it once.
