# P6 implementation and acceptance status

**Workspace:** capstones/p6-url-shortener  
**Acceptance contract:** book/20-capstone-projects/05-projects-p6-and-p7.md §E.1

## Implemented slice

- PostgreSQL-backed short-code mapping with optional expiry and custom aliases.
- Cryptographically random Base62 short keys.
- Redis positive cache and 15-second negative cache.
- Hostname/IP validation rejects non-HTTP(S), embedded credentials, local/metadata names, and any resolved non-global address; optional explicit host allowlist.
- Redis-backed creation rate limiting.
- Redirect click events append to a Redis Stream, keeping synchronous PostgreSQL writes out of the redirect request path; a consumer group materializes click totals with event_id dedupe, post-commit ACK, stale pending recovery and safe trimming only after zero lag.
- k6 constant-arrival-rate test targets 10,000 redirects/second and sets p95, failure-rate, checks, and dropped-iteration thresholds.
- Design document and operational runbook.

## Acceptance status

| Deliverable | State |
|---|---|
| Design document | Implemented; architecture and scale limitations documented |
| URL-shortener service | Initial implementation added; CI execution pending |
| Abuse/SSRF controls | Initial implementation and tests added; CI execution pending |
| Runbook | Initial version added; operational drill pending |
| 10K+ RPS load report | **Not supplied** — must be measured on a suitable generator/service environment |
| CDN/hot-key request coalescing and production Redis topology | Not implemented |
| Durable analytics consumer/materialized click totals | Implemented with Redis consumer group, PostgreSQL deduplication and post-commit ACK; CI execution pending |

CI workflow: .github/workflows/p6-acceptance.yml. It provisions PostgreSQL 19 and Redis 8 and runs integration tests. A passing CI result validates only the tested behavior; it does not establish the 10K RPS target.

CDN, edge hot-key coalescing and production Redis Cluster topology are not implemented. No P6 load report or completion/sign-off is claimed.
