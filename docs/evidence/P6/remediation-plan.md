# P6 10K-RPS remediation and re-test plan

**Status:** first implementation slice committed; runtime verification and acceptance remain pending.  
**Current acceptance:** FAIL. The 2026-12-23 run remains the authoritative failed measurement until a new reproducible run passes every unchanged threshold.

## Failed-run findings

The 2026-12-23 test targeted 10,000 redirects/s for 60 seconds but measured 2,558.17 requests/s, 89.45% HTTP failures, p95 7.38 s and 369,548 dropped iterations. The generator and target shared a 3.68 GiB Docker VM. The generator reached 362% CPU and about 1.52 GiB; the single FastAPI API container reached 87–127% CPU and Nginx reached 164%.

The former Nginx redirect location mirrored every client request to the same single FastAPI API container. A warm edge-cache HIT therefore still created an origin-side HTTP subrequest.

## Implemented first slice

1. Nginx now writes a JSON access record for successful 302 redirects to a shared log volume. The record contains only request ID, captured short code and timestamp; it excludes destination URLs, query strings, cookies, authorization headers and client IPs.
2. A dedicated app.edge_log_shipper process tails complete newline-terminated records and sends them to the existing Redis Stream.
3. The shipper stores file inode/offset in Redis only after XADD succeeds. A crash between XADD and cursor persistence can replay an event; the stable request ID and existing SQL UNIQUE(event_id) materializer make this at-least-once path idempotent.
4. The existing analytics materializer runs as a separate Compose service. Redirect requests no longer issue the former Nginx mirror subrequest to FastAPI.
5. Added unit tests for malformed records, incomplete final lines, cursor resume and replacement-inode restart.

This is an implementation slice, not yet verified in the Docker runtime. The current shipper handles append and replacement-inode restart; production log rotation policy and draining of renamed files still need an explicit operational procedure. Do not use copytruncate because it can lose bytes between read and truncate.

## Required verification still outstanding

- Run the new unit tests and Ruff; validate Nginx config and Compose.
- Runtime integration: issue successful and failed redirect requests; prove only successful 302s create events and event counts reconcile after the stream drains.
- Crash/replay: terminate shipper after XADD but before cursor persistence; restart and prove database counts are not inflated.
- Exercise container restart, file replacement/rotation and malformed-line alerting.
- Verify privacy by inspecting actual access-log records.
- Load test with analytics ingestion enabled and verify queue lag drains after the run.
- Run the unchanged 10K arrivals/s test from a separate generator host.

## Re-test matrix — thresholds unchanged

| Stage | Arrangement | Purpose | Interpretation |
|---|---|---|---|
| A | Independent generator; one target instance | Remove generator contention | Diagnostic |
| B | Independent generator; scaled edge/API and dedicated analytics worker | Measure capacity after architecture change | Diagnostic |
| C | Same as B, sustained 60 seconds at 10,000 arrivals/s | Final acceptance | Must pass every original threshold |

Final thresholds: p95 < 100 ms, HTTP failure rate < 0.1%, checks > 99.9%, and zero dropped iterations. Record exact commit SHA, image digests, host allocations, commands, raw k6 output and service metrics. Do not discard failed attempts or weaken thresholds.

Managed CDN/provider integration and production Redis Cluster remain separate scope gaps. P6 acceptance stays FAIL / NOT SIGNED OFF until the final Stage C run passes.
