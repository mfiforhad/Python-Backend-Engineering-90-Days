# P6 implementation and acceptance status

**Workspace:** capstones/p6-url-shortener  
**Acceptance contract:** book/20-capstone-projects/05-projects-p6-and-p7.md §E.1

## Implemented slice

- PostgreSQL-backed short-code mapping with optional expiry and custom aliases.
- Cryptographically random Base62 short keys.
- Redis positive cache and 15-second negative cache.
- Hostname/IP validation rejects non-HTTP(S), embedded credentials, local/metadata names, and any resolved non-global address (including mixed public/private DNS answers); optional explicit host allowlist.
- Redis-backed creation rate limiting.
- Redirect click events append to a Redis Stream, keeping synchronous PostgreSQL writes out of the redirect request path; a consumer group materializes click totals with event_id dedupe, post-commit ACK, stale pending recovery and safe trimming only after zero lag.
- A containerized FastAPI origin is fronted by an Nginx edge cache that caches 302 responses for 30 seconds and uses `proxy_cache_lock` to coalesce cold requests for hot keys; create/stats routes bypass the edge cache. Nginx mirrors every redirect (including cache hits) to a private analytics endpoint, avoiding undercounting without double-counting origin misses. This is a local CDN/cache surrogate, not a managed CDN.
- k6 constant-arrival-rate test targets 10,000 redirects/second and sets p95, failure-rate, checks, and dropped-iteration thresholds.
- Regression tests cover negative-cache invalidation after custom-code creation, timezone-aware expiry/edge TTL caps, mixed public/private DNS answers, and edge-mirror analytics parity. The positive-cache expiry TTL calculation now uses the imported UTC timezone correctly.
- Design document and operational runbook.

## Acceptance status

| Deliverable | State |
|---|---|
| Design document | Implemented; architecture and scale limitations documented |
| URL-shortener service | PASS — P6 acceptance workflow passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2` |
| Abuse/SSRF controls | PASS — P6 acceptance workflow passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2` |
| Runbook | Initial version added; operational drill pending |
| 10K+ RPS load report | **Not supplied** — must be measured on a suitable generator/service environment |
| Local edge hot-key coalescing | Implemented with Nginx `proxy_cache_lock`; runtime verification pending |
| Managed CDN/provider integration and production Redis topology | Not implemented |
| Durable analytics consumer/materialized click totals | Implemented with Redis consumer group, PostgreSQL deduplication and post-commit ACK; P6 acceptance CI passed |

CI workflow: `.github/workflows/p6-acceptance.yml` passed on commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`. It provisions PostgreSQL 19 and Redis 8, validates the Compose manifest, builds the API image, lints the project and runs integration tests. A passing CI result validates only the tested behavior; it does not establish the 10K RPS target.

A managed CDN and production Redis Cluster topology are not implemented. Local Nginx edge hot-key coalescing is implemented but runtime verification remains pending. No P6 load report or completion/sign-off is claimed.
