# P6 — URL shortener at scale: acceptance audit

**Audit date:** 2026-12-23

**Spec:** `book/20-capstone-projects/05-projects-p6-and-p7.md` §E.1

**Verdict:** **PARTIAL — functional/edge runtime PASS; 10K RPS load FAIL; production scale topology missing**

## Required deliverables

1. A design document.
2. A load report with actual measurements.
3. A runbook.

## What exists and was executed

- FastAPI/PostgreSQL/Redis shortener with expiry, custom keys, positive/negative caching, rate limiting, URL abuse validation, analytics stream and consumer group.
- Local Nginx edge cache (30s 302 cache, expiry-bounded `Cache-Control`, `proxy_cache_lock`) and mirror-based analytics.
- Host-loopback acceptance tests on 2026-12-23: **7 passed, 1 warning in 9.31s**; ruff passed.
- Live Nginx drill on 2026-12-23: negative-cache `!missing` TTL 15s; create custom code invalidated it and redirect became `302 MISS` then `302 HIT` (positive TTL 300s); duplicate custom code `409`; 20 concurrent cold requests yielded one origin `GET`, 19 HITs, 20 mirror `POST`s and `+20` stream events; expiring link served `302` then `404 EXPIRED` after expiry with `Cache-Control: public, max-age=6`; external `POST /internal/click/...` returned Nginx `404`; analytics materialized 25 events with zero pending and exact per-code parity.
- Two defects were found and fixed during runtime verification: escaped braces in the Nginx redirect regex bypassed the cache location; and external `/internal/` was reachable through the catch-all and allowed click forgery.
- Unchanged 10,000-RPS k6 run on 2026-12-23: **FAIL**. 230,480 HTTP requests at 2,558.17 req/s; 89.45% HTTP failures; p95 7.38s; 369,548 dropped iterations (4,101.73/s); all thresholds crossed; exit 99. Generator and target shared the 3.68 GiB Docker VM; generator used up to 362% CPU / 1.548 GiB, API ~87–127% CPU (single process), Nginx up to 164%.

## Criteria vs evidence

| Deliverable | Evidence | Result |
|---|---|---|
| Design document | `capstones/p6-url-shortener/docs/design.md` | **PASS** — updated with edge design and measured constraints |
| Functional service + controls | `docs/evidence/P6/live-runtime-2026-12-23.txt`; host pytest | **PASS** for tested behavior |
| Runbook / edge procedures | `capstones/p6-url-shortener/docs/runbook.md`; runtime evidence | **PASS** for exercised procedures |
| 10K+ RPS load report | `docs/evidence/P6/load-report-2026-12-23.md` | **FAIL** — measured, target missed |
| Managed CDN + production Redis Cluster | none | **BLOCKED / NOT IMPLEMENTED** |

## Remaining work

- Improve the architecture/deployment (scale API/mirror ingestion, independent generator, managed CDN and production Redis topology) and rerun the unchanged 10K RPS acceptance test.
- Rerun P6 CI on a code-bearing commit containing the Nginx fixes.
- Preserve the 10K target; do not count the local VM result as a pass.

No P6 overall sign-off is claimed.
