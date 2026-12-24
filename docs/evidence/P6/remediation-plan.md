# P6 10K-RPS remediation and re-test plan

**Status:** remediation design only; not an implementation or acceptance result.  
**Current acceptance:** FAIL. The 2026-12-23 run remains the authoritative failed measurement until a new, reproducible run passes every unchanged threshold.

## Findings from the failed run

The 2026-12-23 test targeted 10,000 redirects/s for 60 seconds but measured 2,558.17 requests/s, 89.45% HTTP failures, p95 7.38 s and 369,548 dropped iterations. The load generator and target shared a 3.68 GiB Docker VM. The generator reached 362% CPU and about 1.52 GiB; the single FastAPI API container reached 87–127% CPU and Nginx reached 164%.

The current Nginx redirect location mirrors every client request to `/_p6_click`, which proxies to the same single FastAPI API container. Thus a warm Nginx cache HIT still creates an origin-side HTTP subrequest for analytics. The request path is not independent of analytics ingestion.

These measurements demonstrate a failed end-to-end acceptance run. They do not establish the isolated maximum capacity of the service because the generator was co-located with the target.

## Required architecture work

1. **Remove analytics HTTP work from the redirect critical path.** Replace the per-request Nginx mirror-to-FastAPI design with an asynchronous, durable edge-event pipeline (for example, structured Nginx access logs on a shared volume plus a dedicated tail/shipper process). Only successful redirect responses should create click events.
2. **Preserve delivery semantics.** Include a stable request/event identifier such as Nginx `$request_id`; use at-least-once delivery and retain database uniqueness on `click_events.event_id`. Persist the shipper cursor only after the event is durably handed off. Document crash/replay behavior and prove no lost acknowledged events or double-counted events.
3. **Isolate scaling domains.** Keep redirect-serving capacity independent from analytics ingestion and PostgreSQL materialization. Expose worker concurrency and resource limits as explicit configuration; do not increase DB connection pools blindly per worker.
4. **Preserve privacy and abuse controls.** Do not log target query strings, authorization headers, cookies, or full destination URLs. Log only the short code, response status, stable event ID, timestamp and cache outcome. Keep Redis/PostgreSQL private.
5. **Retain observability.** Measure edge cache HIT/MISS ratio, redirect status/error rate, p50/p95/p99, dropped requests, CPU/memory per service, analytics queue lag/pending count, and materialization parity.

## Required implementation tests

- Unit tests for structured log parsing, malformed/truncated lines, event ID stability, cursor recovery, rotation/restart, and retry behavior.
- Integration test: generate a known set of successful redirects and failed lookups; verify only successful redirects become events and counts match exactly after drain.
- Crash/replay test: terminate the shipper between reading and acknowledging an event; restart it and prove eventual materialization exactly once at the database layer.
- Load test with analytics ingestion enabled; verify redirect response path remains independent of PostgreSQL writes and analytics backlog drains after load.
- Security test: assert logs contain no destination URL, query, cookies, authorization headers, or other sensitive request headers.

## Re-test matrix — acceptance thresholds stay unchanged

| Stage | Generator / target arrangement | Purpose | Acceptance interpretation |
|---|---|---|---|
| A | Independent generator host; one target instance | Remove generator contention as a confounder | Diagnostic only |
| B | Independent generator; scaled edge/API and dedicated analytics worker | Measure capacity after architecture change | Diagnostic until all thresholds pass |
| C | Same as B, sustained 60 seconds at 10,000 arrivals/s | Final acceptance | Must achieve p95 < 100 ms, HTTP failure rate < 0.1%, checks > 99.9%, and zero dropped iterations |

Record exact commit SHA, image digests, hardware/VM allocations, generator CPU/memory, target CPU/memory, commands, raw k6 summary and service metrics. Warm a real code before the run. Do not discard failed attempts; append each run with its own verdict.

## Exit criteria

P6 load acceptance remains **FAIL / NOT SIGNED OFF** until Stage C passes every original threshold in a reproducible run. Managed CDN and production Redis Cluster requirements remain separate deployment-scope gaps and must not be represented as implemented by a local Nginx cache.
