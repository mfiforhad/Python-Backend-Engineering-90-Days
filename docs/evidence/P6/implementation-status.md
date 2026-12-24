# P6 implementation and acceptance status

**Workspace:** capstones/p6-url-shortener  
**Acceptance contract:** book/20-capstone-projects/05-projects-p6-and-p7.md §E.1

**Latest verification:** 2026-12-23 local runtime pass (functional), unchanged 10K RPS load test FAIL; exact-head PR CI passed at `a6a0ad8e880e57fbfc69c08944c0d57b1f1ebacd`

## Implemented slice

- PostgreSQL-backed short-code mapping with optional expiry and custom aliases.
- Cryptographically random Base62 short keys.
- Redis positive cache and 15-second negative cache; custom-code creation invalidates a prior negative entry.
- Hostname/IP validation rejects non-HTTP(S), embedded credentials, local/metadata names, and any resolved non-global address (including mixed public/private DNS answers); optional explicit host allowlist.
- Redis-backed creation rate limiting.
- Redirect click events append to a Redis Stream; consumer-group materialization uses event_id dedupe, post-commit ACK, XAUTOCLAIM recovery and trimming only after zero pending callbacks.
- Containerized FastAPI origin behind local Nginx edge cache: 30-second 302 caching bounded by upstream expiry `Cache-Control`, `proxy_cache_lock` cold-key coalescing, every redirect mirrored to private `/internal/click/{code}` analytics, and external `/internal/` blocked. Fixes applied after live verification: quoted `{4,16}` regex (escaped braces bypassed the cache location) and explicit `/internal/` 404 block.
- k6 constant-arrival-rate test targeting 10,000 redirects/second with unchanged p95, failure-rate, checks, and dropped-iteration thresholds.
- Design document, runbook, and measured local load report.

## Acceptance status

| Deliverable / gate | State | Evidence |
|---|---|---|
| Design document | Implemented and updated with local edge design and measured limitations | `capstones/p6-url-shortener/docs/design.md` |
| Service + abuse/SSRF controls | PASS in host-loopback tests; prior CI passed on `c32a2fa6c19e6c76a6af92898a0e9671183328d2` | `docs/evidence/P6/live-runtime-2026-12-23.txt`; `7 passed`; `ruff` pass |
| Local edge caching, coalescing, expiry, invalidation, private route, analytics parity | PASS — live Nginx runtime | `docs/evidence/P6/runtime-2026-12-23.md` |
| Runbook | Implemented; edge-cache/analytics procedures exercised live | `capstones/p6-url-shortener/docs/runbook.md`; `docs/evidence/P6/runtime-2026-12-23.md` |
| 10K+ RPS load report with actual measurements | Measured, **FAIL** — 2,558.17 req/s, 89.45% failures, p95 7.38s, 369,548 dropped iterations; all thresholds crossed | `docs/evidence/P6/load-report-2026-12-23.md` |
| Managed CDN/provider integration and production Redis Cluster topology | Not implemented | Scope gap |

## Remediation direction\n\nThe failed run is confounded by a co-located load generator, but the current hot path also mirrors every redirect to the same single FastAPI origin for analytics. A warm Nginx cache HIT therefore still creates origin-side HTTP work. The required architecture changes and unchanged-threshold re-test matrix are documented in [remediation-plan.md](remediation-plan.md). The plan is not implementation evidence; no P6 load gate has changed state.\n\n## Verdict

**PARTIAL — functional and local edge gates PASS; 10K-RPS load target FAIL; production scale topology not implemented.** The load report records 2,558.17 req/s, 89.45% failures, p95 7.38 s, and 369,548 dropped iterations. Exact-head PR CI passed at `a6a0ad8e880e57fbfc69c08944c0d57b1f1ebacd`, but CI success does not change the runtime load result. P6 overall acceptance/sign-off is not claimed. Do not reduce the 10K target to accommodate the local VM.
