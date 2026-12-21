# P6 — URL shortener at scale: acceptance audit

**Audit date:** 2026-12-21
**Commit audited:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
**Spec:** `book/20-capstone-projects/05-projects-p6-and-p7.md` §E.1
**Verdict:** **NOT SUPPLIED — BLOCKED (scope)**

## Required deliverables (from the spec)

1. A design document.
2. A load report (with actual measurements).
3. A runbook.

## What exists in the repository

- The P6 brief (redirect path, read-heavy workload, key design, caching, rate
  limiting, analytics) and links to the relevant chapters.
- Chapter 15 load-testing material and the executed Ch.15 evidence in this
  directory (Locust/k6 against the local Task API) — this is evidence that the
  load-testing *method* runs, not a P6 URL-shortener load report.

## Implementation added and remaining gaps

- An initial FastAPI/PostgreSQL/Redis URL-shortener implementation now exists under capstones/p6-url-shortener, with positive and negative caching, expiry, custom keys, rate limiting, and URL abuse validation.
- A k6 constant-arrival-rate script targets the unchanged 10K redirects/second threshold; no P6 load run has yet been executed.
- Clicks are appended to a Redis Stream and an idempotent consumer materializes click totals in PostgreSQL; CI execution pending.
- CI acceptance tests, a design document, and a runbook have been added; their runtime execution and operational use remain pending.

## Criteria vs evidence

| Deliverable | Evidence in repo | Result |
|---|---|---|
| Design document | capstones/p6-url-shortener/docs/design.md | **IMPLEMENTED — review pending** |
| Load report with actual measurements for the shortener | k6 harness exists; no measured P6 run | **NOT SUPPLIED** |
| Runbook | capstones/p6-url-shortener/docs/runbook.md | **IMPLEMENTED — drill pending** |

## Why it is blocked (not failed)

The deliverables are project artifacts for a service that is not in this
repository. The Ch.15 load evidence is explicitly for the Task API, not for a
P6 shortener, so it cannot be repurposed as a P6 pass. No P6 sign-off is
claimed.

## To close it

Complete the analytics consumer and remaining production scale controls, run CI, then execute the unchanged 10K+ RPS k6 acceptance target on a suitably provisioned independent load generator. Attach raw output and resource metrics; run the incident/abuse runbook and retain drill evidence.
