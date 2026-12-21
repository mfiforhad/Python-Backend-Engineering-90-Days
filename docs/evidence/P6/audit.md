# P6 — URL shortener at scale: acceptance audit

**Audit date:** 2026-12-21
**Commit audited:** `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`
**Spec:** `book/20-capstone-projects/05-projects-p6-and-p7.md` §E.1
**Verdict:** **PARTIAL IMPLEMENTATION — ACCEPTANCE PENDING**

## Required deliverables (from the spec)

1. A design document.
2. A load report (with actual measurements).
3. A runbook.

## What exists in the repository

- A runnable FastAPI/PostgreSQL/Redis URL-shortener service, acceptance tests and a 10K RPS k6 harness.
- Chapter 15 Task API load evidence remains method evidence only; it is not a P6 shortener load report.

## Implementation added and remaining gaps

- An initial FastAPI/PostgreSQL/Redis URL-shortener implementation now exists under capstones/p6-url-shortener, with positive and negative caching, expiry, custom keys, rate limiting, and URL abuse validation.
- A k6 constant-arrival-rate script targets the unchanged 10K redirects/second threshold; no P6 load run has yet been executed.
- A containerized API origin now sits behind a local Nginx edge cache with 30-second 302 caching and `proxy_cache_lock` hot-key coalescing. This is a local CDN/cache surrogate, not managed CDN proof.
- Clicks are appended to a Redis Stream and an idempotent consumer materializes click totals in PostgreSQL with event_id deduplication, post-commit ACK, XAUTOCLAIM recovery and safe trimming after zero pending/lag; CI execution pending.
- CI acceptance tests, a design document, and a runbook have been added. Additional tests now cover negative-cache invalidation after custom-code creation, timezone-aware expiry, and mixed public/private DNS answers; CI execution on the expanded test head, edge-cache runtime verification and operational use remain pending.

## Criteria vs evidence

| Deliverable | Evidence in repo | Result |
|---|---|---|
| Design document | capstones/p6-url-shortener/docs/design.md | **IMPLEMENTED — review pending** |
| Load report with actual measurements for the shortener | k6 harness exists; no measured P6 run | **NOT SUPPLIED** |
| Runbook | capstones/p6-url-shortener/docs/runbook.md | **IMPLEMENTED — drill pending** |

## Why it is blocked (not failed)

The service, regression suite and local edge-cache surrogate now exist, but the unchanged 10K+ RPS target has not been measured. Managed CDN/provider integration, purge policy and production Redis Cluster topology remain unimplemented; edge-cache runtime behavior and cache hit ratio also require verification. The Ch.15 load evidence is explicitly for the Task API, not for a P6 shortener, so it cannot be repurposed as a P6 pass. No P6 sign-off is claimed.

## To close it

Run the expanded CI suite, verify the local Nginx edge-cache/hot-key coalescing behavior, complete managed CDN/provider integration and production Redis topology, then execute the unchanged 10K+ RPS k6 acceptance target on a suitably provisioned independent load generator. Attach raw output and resource metrics; run the incident/abuse runbook and retain drill evidence.
