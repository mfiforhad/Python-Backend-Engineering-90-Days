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

## What does not exist

- No URL-shortener service, no key-generation/sharding design doc, no redirect
  service, no analytics pipeline, no P6 load report, no P6 runbook.

## Criteria vs evidence

| Deliverable | Evidence in repo | Result |
|---|---|---|
| Design document | None (only the brief) | **NOT SUPPLIED** |
| Load report with actual measurements for the shortener | None | **NOT SUPPLIED** |
| Runbook | None | **NOT SUPPLIED** |

## Why it is blocked (not failed)

The deliverables are project artifacts for a service that is not in this
repository. The Ch.15 load evidence is explicitly for the Task API, not for a
P6 shortener, so it cannot be repurposed as a P6 pass. No P6 sign-off is
claimed.

## To close it

Supply the shortener implementation, its design doc, a measured load report at
the target redirect RPS, and a runbook; link them here.
