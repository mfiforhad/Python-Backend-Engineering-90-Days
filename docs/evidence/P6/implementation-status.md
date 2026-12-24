# P6 implementation and acceptance status

**Workspace:** capstones/p6-url-shortener  
**Acceptance contract:** book/20-capstone-projects/05-projects-p6-and-p7.md §E.1

**Latest verification:** 2026-12-23 local functional runtime PASS; unchanged 10K-RPS load test FAIL. The new asynchronous edge-log pipeline is committed but its CI/runtime verification is pending.

## Implemented slice

- PostgreSQL-backed short-code mapping, optional expiry and custom aliases.
- Cryptographically random Base62 short keys.
- Redis positive cache and 15-second negative cache; custom-code creation invalidates a prior negative entry.
- URL abuse/SSRF controls and Redis-backed creation rate limiting.
- Redis Stream analytics consumer with event_id dedupe, post-commit ACK, XAUTOCLAIM recovery and safe trimming.
- Local Nginx redirect cache with cache lock and bounded 302 TTL.
- New: Nginx records successful 302 redirects to a privacy-limited JSON access log on a shared volume. A separate shipper transfers complete records to Redis Streams; a separate analytics worker materializes them to PostgreSQL. Redirects no longer use the old per-request Nginx mirror subrequest to FastAPI.
- New unit tests cover record validation, partial-line handling, cursor resume and replacement-inode restart.
- k6 constant-arrival-rate test continues to target 10,000 redirects/second with unchanged thresholds.

## Acceptance status

| Deliverable / gate | State | Evidence |
|---|---|---|
| Design and runbook | Implemented | capstones/p6-url-shortener/docs/ |
| Service and SSRF controls | PASS in prior host-loopback tests | docs/evidence/P6/live-runtime-2026-12-23.txt |
| Existing edge cache and analytics parity | PASS in prior Nginx runtime | docs/evidence/P6/runtime-2026-12-23.md |
| Async edge-log shipper implementation | Implemented; CI/runtime verification pending | app/edge_log_shipper.py, tests/test_edge_log_shipper.py, Compose |
| Crash/replay and rotation runtime proof | Pending | Must be executed in disposable Docker environment |
| 10K+ RPS load acceptance | FAIL | 2,558.17 req/s, 89.45% failures, p95 7.38 s, 369,548 dropped iterations |
| Managed CDN/provider and production Redis Cluster | Not implemented | Scope gap |

## Verdict

**PARTIAL — prior functional and local edge gates PASS; 10K-RPS load target FAIL; asynchronous analytics implementation awaits verification; production scale topology not implemented.** The new architecture must pass CI, runtime integration, crash/replay, privacy and independent-generator load tests before any acceptance status changes. Do not reduce the 10K target.
