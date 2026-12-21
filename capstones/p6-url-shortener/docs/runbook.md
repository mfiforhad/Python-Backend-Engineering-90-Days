# P6 URL shortener — runbook

## Redirect latency or error spike

1. Check /readyz, API instance health, Redis availability, PostgreSQL connectivity, and recent deploys.
2. Inspect redirect p50/p95/p99, 3xx/4xx/5xx rate, Redis hit/miss ratio, connection-pool wait, and stream backlog.
3. If Redis is unavailable, expect PostgreSQL fallback load. Shed creation traffic first; do not allow unbounded DB connection growth.
4. If a hot key overloads the service, apply CDN caching and edge request coalescing; do not purge the hot key during the incident.
5. Roll back the last release if error or latency budget continues to burn. Verify a known short link and its expiry after rollback.

## Abuse report

1. Disable the affected code with the administrative database procedure after recording the incident and preserving the mapping.
2. Add the target domain to the configured deny/allow policy and invalidate its Redis cache key.
3. Review creation rate, source IP, and target host. Preserve privacy-minimizing evidence.
4. Do not fetch or preview the target from the service.

## Analytics backlog

Check Redis Stream length and consumer-group pending count. Scale the analytics consumer, inspect poison events, and use the documented idempotent replay process. Never trim unprocessed events to make the backlog metric look healthy.
