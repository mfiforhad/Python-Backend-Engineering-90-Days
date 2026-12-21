# P6 — URL shortener at scale

Implementation workspace for the P6 brief in book/20-capstone-projects/05-projects-p6-and-p7.md.

## Implemented slice

- PostgreSQL mapping storage, generated short keys and custom-key collision handling.
- Containerized FastAPI origin behind an Nginx edge-cache layer; redirect responses use a bounded 30-second cache and `proxy_cache_lock` coalesces concurrent cold requests for hot keys. Create/stats endpoints bypass the edge cache. Nginx mirrors every redirect request (including edge hits) to a private origin analytics endpoint, so cached redirects still increment click analytics exactly once.
- Redis positive cache and 15-second negative cache.
- Optional host allowlist, HTTP(S)-only validation, no embedded credentials, and rejection of private/reserved/loopback/link-local/metadata targets.
- Redis-backed creation rate limit.
- Redirect click events are appended to a Redis Stream so PostgreSQL is not on the redirect hot path.
- Redis consumer-group analytics worker materializes click totals in PostgreSQL with event_id deduplication, post-commit ACK and stale-pending XAUTOCLAIM recovery.
- k6 constant-arrival-rate script targets 10,000 redirects/second with p95/error/drop thresholds.
- Design and operator runbook.

## Acceptance status

This is an implementation slice, not a P6 pass. A 10K+ RPS run has not been executed. CDN, edge request coalescing and Redis cluster topology remain outstanding. The analytics consumer is implemented. Regression tests cover negative-cache invalidation, expiry and mixed DNS answers; expanded CI execution is pending. A 10K+ RPS run has not been executed. The target must not be reduced to accommodate a weak generator.

## Run locally

    docker compose down -v
    docker compose up -d
    uv sync
    uv run pytest -q
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8006
    uv run python -m app.analytics_worker

Create a real link, record the returned code, then run the k6 command in docs/design.md. Keep generator and service resource measurements with the result. Do not publish PostgreSQL or Redis outside loopback for this lab.
