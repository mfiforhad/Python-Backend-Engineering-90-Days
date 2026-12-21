# P6 URL shortener — design

## Workload and target

Read-heavy redirect service. The acceptance target is at least 10,000 successful redirect requests per second with p95 below 100 ms, error rate below 0.1%, and zero dropped k6 iterations in the declared load window. These are acceptance targets, not measured results.

## Request path

1. Validate link creation requests; only HTTP(S), no embedded credentials, and no private, loopback, link-local, reserved, local, or metadata hosts.
2. Generate an eight-character cryptographically random Base62 key, or accept a validated custom key.
3. Persist mapping and optional expiry in PostgreSQL.
4. Redirect path checks Redis first. Positive entries are cached with bounded TTL; missing keys receive a short negative-cache entry to protect PostgreSQL from cache penetration.
5. Click events append to a Redis Stream without trimming unacknowledged events. A consumer group materializes click totals in PostgreSQL using a unique event_id, commits before XACK, and uses XAUTOCLAIM to recover stale pending deliveries. Stream length and pending count are exposed by the stats endpoint; trimming is allowed only when the group has zero pending entries and zero unread lag.

## Abuse controls

- Creation rate limit is keyed by the observed client IP; deployments behind a proxy must configure trusted proxy handling before relying on forwarded headers.
- Optional P6_ALLOWED_HOSTS provides an explicit domain allowlist.
- URL validation rejects private/reserved IP literals and resolves hostnames before accepting them. The service does not fetch target URLs, which avoids server-side preview-fetch SSRF; any future preview feature must use a separate hardened egress proxy and revalidate DNS at connection time.
- Custom codes are restricted to 4–16 URL-safe characters; collisions return 409.

## Scale and cache design

Redis is the redirect hot-path cache. Cache TTL is bounded to five minutes and capped by link expiry. Negative lookups are cached for 15 seconds. A production deployment should put a CDN in front, protect hot keys with request coalescing at the edge, and use Redis Cluster/replication. Those topology components are not implemented in this local slice. The current code and tests do not demonstrate the 10K RPS acceptance target.

## Measurement

Run the k6 script only after warming a real link through the application and recording its code:

    k6 run -e BASE_URL=http://127.0.0.1:8006 -e WARM_CODE=abc12345 -e TARGET_RPS=10000 -e DURATION=60s k6/redirect.js

Capture the `X-Cache-Status` response header and verify the Redis application cache produces `HIT` responses after the first `MISS`. This project currently has no Nginx/CDN edge or request-coalescing layer; do not claim an edge-cache or 10K+ RPS pass.

Record generator CPU, API CPU, Redis CPU/memory, PostgreSQL pool wait, RPS, p50/p95/p99, error rate, dropped iterations, and cache hit ratio. A run that fails a threshold is a failure, not a reason to lower the target.
