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

The P6 GitHub Actions workflow passed on code-bearing commit `c32a2fa6c19e6c76a6af92898a0e9671183328d2`: Compose validation, API image build, lint and integration tests all passed. That run predates the local Nginx regex and private-route fixes below; rerun CI on the next code-bearing commit before treating them as CI-certified.

Local runtime verification on 2026-12-23 (working tree with Nginx fixes):

- Host-loopback acceptance suite: `7 passed, 1 warning in 9.31s`; `ruff check .` passed.
- Live Nginx edge behavior: PASS — negative-cache invalidation (`!missing` TTL 15s -> delete -> MISS/HIT), 20 concurrent cold requests coalesced to 1 origin GET plus 19 HITs with 20 mirrored click events, expiry `302` -> `404 EXPIRED` with bounded `max-age`, private `/internal/` blocked externally, and analytics parity (`25` stream events materialized, pending `0`). See `docs/evidence/P6/runtime-2026-12-23.md`.
- Unchanged 10,000 RPS k6 acceptance run: **FAIL** — 2,558.17 req/s, 89.45% failures, p95 7.38 s, 369,548 dropped iterations; all thresholds crossed. This is a measured load report, not a pass. See `docs/evidence/P6/load-report-2026-12-23.md`.

A managed CDN and production Redis Cluster topology remain unimplemented. No P6 overall acceptance or 10K+ RPS sign-off is claimed.

## Run locally

    docker compose down -v
    docker compose up -d
    uv sync
    uv run pytest -q
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8006
    uv run python -m app.analytics_worker

Create a real link, record the returned code, then run the k6 command in docs/design.md. Keep generator and service resource measurements with the result. Do not publish PostgreSQL or Redis outside loopback for this lab.
