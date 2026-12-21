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


## Edge cache and analytics parity

1. Check the redirect response's `X-Cache-Status`: the first request should be `MISS`, subsequent requests should be `HIT` while the link remains cacheable.
2. Send a burst to one warm short code and compare edge requests with Redis Stream events and materialized PostgreSQL click totals. Every edge request must be counted, including `HIT` responses.
3. Confirm `/_p6_click` is an Nginx-internal location and the API service port is not published to the host. Do not expose the internal analytics endpoint publicly.
4. For expiring links, verify `Cache-Control: max-age` never exceeds remaining link lifetime and that Nginx stops serving the redirect after expiry.
5. If edge request count and click totals diverge, stop trimming the stream, inspect mirror subrequest errors and pending consumer entries, then replay safely by event ID.
