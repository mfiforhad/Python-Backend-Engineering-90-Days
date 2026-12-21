# Chapter 15 — Performance and load-testing execution report

**Test date:** 2026-12-21 (UTC 2026-12-20)
**Commit under test:** course repo `4a5d6ed65ebdb23bcafc2189b112a3a7e65c1f9e`; Task API (local, gitignored) `d764bd3`
**Environment:** local Docker Desktop; PostgreSQL 19.0, Redis 7, Task API (uvicorn,
1 worker), Locust 2.48.0, k6 v2.4.0. Generator, server, and database share one host.
**Dataset:** 50,000 tasks + 1 verified perf user, seeded through the app's own
`hash_password`; authentication used the real `/api/v1/auth/login` flow (900 s token).
**Database:** isolated `perf_load` database (never production).

## Test IDs and results

### 15-T1 — Locust closed-user model (50 users, 3 min)

- **Acceptance criterion:** Run a realistic Locust journey with think time and
  record p50/p95/p99, error rate, request count.
- **Exact command:**
  ```
  PERF_TOKEN=... PERF_OWNER_ID=... locust -f locustfile.py \
    --headless -u 50 -r 5 -t 3m --host http://127.0.0.1:8000 \
    --csv locust-baseline --only-summary
  ```
- **Actual result:** 4,126 requests, **0 failures (0.00%)**, 23.07 req/s.
  Aggregated p50 82 ms, p90 170 ms, p95 **240 ms**, p99 400 ms, max 800 ms.
  - `GET /api/v1/tasks?limit=50`: p95 200 ms (2,564 reqs)
  - `GET /api/v1/search/tasks?q=...`: p95 280–310 ms
  - `POST /api/v1/tasks`: p95 220 ms (525 reqs)
- **Expected result:** summary with percentiles, error rate, request count.
- **Status:** **PASS** (closed model met the p95 < 300 ms SLO on this host).
- **Artifacts:** `locust/locust-summary.txt`, `locust/locust-baseline_stats.csv`,
  `locust/locust-baseline_failures.csv` (header only), `locust/locustfile.py`.
- **Limitations:** closed model hides coordinated omission; generator shares the
  host with server and DB.

### 15-T2 — k6 open arrival-rate model (100 iterations/s ≈ 200 req/s, 3 min)

- **Acceptance criterion:** Run k6 with constant-arrival-rate and SLO thresholds;
  record p50/p95/p99, error rate, throughput, dropped iterations.
- **Exact command:**
  ```
  docker run --rm -i -e BASE_URL=http://host.docker.internal:8000 \
    -e PERF_TOKEN=... grafana/k6 run - < k6.js
  ```
- **Actual result:** 19,322 HTTP requests (104.52 req/s), 9,661 iterations
  (52.26/s), **dropped_iterations 8,340 (45.12/s)**.
  - checks succeeded 3.56% (688/19,322); `list 200` 432/9,661, `search 200` 256/9,661
  - `http_req_failed` **96.43%**
  - `http_req_duration{expected_response:true}` avg 12.79 s, med 12.43 s,
    p90 20.04 s, **p95 24.32 s**, max 52.31 s
  - exit code **99** (all four thresholds crossed)
- **Expected result:** p95 < 300 ms, `http_req_failed` < 1%, `checks` > 99%,
  `dropped_iterations == 0`.
- **Status:** **FAILED** (thresholds crossed).
- **Artifacts:** `k6/k6-100iter-3m-excerpt.txt`, `k6/resources.csv`.
- **Root cause (diagnosed):**
  - The API logged `sqlalchemy.exc.TimeoutError: QueuePool limit of size 10
    overflow 20 reached, connection timed out, timeout 30.00`; the pool is fixed
    at 10+20 and is not env-configurable.
  - Host CPU reached **100%** (samples 63–100%), DB container CPU spiked to
    **360%**; the generator, server, and DB share one host.
  - Many k6 "failures" never reached the app (app access log shows ~717 `200`
    and 246 `500` during the run), i.e. connection-level saturation.
- **Interpretation:** This is a capacity/host-saturation failure, not proof that
  the API meets 200 req/s. It is recorded as a failed result; thresholds were not
  relaxed.

### 15-T3 — k6 sustainable-rate baseline (10 iterations/s ≈ 20 req/s, 60 s)

- **Acceptance criterion:** Establish a baseline at a rate the environment can
  sustain (lesson Exercise 3 guidance).
- **Actual result:** 1,200 requests (19.06 req/s), 600 iterations (9.53/s),
  dropped 0; checks 99.83% (1,198/1,200), `list 200` 598/600, `search 200`
  600/600; `http_req_failed` 0.16%; duration med 142.76 ms, p90 3.76 s,
  **p95 4.84 s**, max 10.41 s; exit **99** (p95 threshold).
- **Status:** **FAILED on p95** due to a heavy tail and environment overhead.
- **Cause:** Windows `localhost` IPv6 fallback added ~200 ms connect time
  (`connect≈0.21s` via `localhost` vs `≈0.002s` via `127.0.0.1`), and the same
  host runs generator+server+DB. Median latency (143 ms) is healthy; the tail is
  environmental.
- **Artifacts:** `k6/k6-baseline-rate10-clean.txt`.
- **History preserved:** an earlier baseline attempt that overlapped server
  startup is kept as `k6/k6-baseline-first-attempt-excerpt.txt` (not used as the
  baseline).

### 15-T4 — Deliberate threshold break (k6)

- **Acceptance criterion:** Break a threshold on purpose and confirm the test
  fails with a non-zero exit (lesson Exercise 3).
- **Exact command:** `k6 run` with `p(95)<1` at rate 5 for 15 s.
- **Actual result:** `✗ 'p(95)<1' p(95)=109.67ms`; exit code **99**; other
  thresholds passed.
- **Status:** **PASS** (thresholds genuinely fail the run).
- **Artifacts:** `k6/k6-threshold-break.txt`, `k6/k6-break.js`.

## Resource utilisation (during 15-T2)

From `k6/resources.csv` (10 s samples):

- Host CPU: 63%, 82%, 96%, 99%, 100% (saturated).
- `task-api-db-1` CPU: up to 360%; memory ~160–165 MiB.
- `task-api-redis-1` CPU: ~1–19%; memory ~7.5–8.3 MiB.
- Host memory percentage was not captured reliably (sampling limitation).

## Findings surfaced during execution

1. **Create-task contract (Low/Medium).** The lesson's Locust/k6 examples post
   `{"title": ...}`. The reference Task API requires `owner_id` (UUID) in the
   body for a member, returning `422 validation_error` without it. The lesson
   already says to verify routes; the executed scripts were adapted to send
   `owner_id`. Recommended: state that `POST /tasks` may require `owner_id` and
   show the field.
2. **Open-model capacity (High for the criterion, environmental).** At
   ~200 req/s the single-host setup exhausts the DB pool and saturates CPU.
   The lesson's threshold cannot be demonstrated in this environment; a
   production-grade load test needs a separate generator host and a tuned pool.
3. **localhost overhead (Low).** On Windows, `localhost` incurs ~200 ms connect
   overhead from IPv6 fallback; prefer `127.0.0.1` for local generators.

## Verdict

Chapter 15 labs were executed with real routes, real seeded data, and real
authentication. The Locust closed-model run passed its SLO; the k6 open-model
SLO run failed due to host/pool saturation and is recorded as failed, not
relaxed. The throughput/SLO claim is therefore **environment-limited**, not
established for production.
