# P4 load, tuning and observability plan

This is a reproducible harness; no P4 load result is claimed until the test is run and its raw output is committed.

## Prepare

1. Start the P4/P7 disposable stack and verify API readiness.
2. Create a dedicated synthetic tenant and test user. Do not use a learner's or production account.
3. Configure a high enough token-bucket capacity for the test (for example RATE_LIMIT_REQUESTS=10000 and RATE_LIMIT_WINDOW_SECONDS=60) so the load generator measures service capacity rather than the intentional tenant quota. Restore the normal quota after the test.
4. Set P4_TENANT_SLUG, P4_EMAIL and P4_PASSWORD in the local shell.
5. Start P7 Prometheus/Grafana and verify both API slots are scraped.

## Baseline

Run with the default pool sizes (SQLAlchemy pool_size 10/max_overflow 10; PgBouncer default server pool 20):

    k6 run -e TARGET_RPS=100 -e DURATION=60s -e BASE_URL=http://127.0.0.1:8004 load/k6-projects.js

Capture k6 JSON output, Prometheus dashboard snapshots, API/worker CPU and memory, PostgreSQL CPU/active connections, PgBouncer client/server pool stats and Redis memory/latency. Record p50/p95/p99, RPS, 5xx, dropped iterations and saturation.

## Tuning comparison

Change one variable at a time. Candidate experiments: SQLAlchemy pool_size/max_overflow, PgBouncer DEFAULT_POOL_SIZE, and read-replica/cache hit ratio. Keep the target RPS and test duration unchanged between baseline and tuned runs. Record each exact configuration and compare p95, error rate, queue wait and DB saturation. Do not select a larger pool solely because it increases throughput if it overloads PostgreSQL.

## Observability acceptance

The k6 load should move request-rate and p95 panels. Run scripts/force-error-spike.sh after enabling the guarded failure-injection route to prove the P4FastBurnRate alert fires; the script disables injection in its EXIT cleanup. Record alert state/timestamps and Jaeger trace IDs.

## Required evidence

- Commit SHA, tool versions, exact command, k6 raw JSON and terminal summary.
- Before/after pool settings and Prometheus snapshots.
- CPU/memory/connection/pool saturation measurements.
- The first bottleneck and the measured effect of the tuning change.
- Any failed threshold is retained as a failure; do not lower the target to manufacture a pass.
