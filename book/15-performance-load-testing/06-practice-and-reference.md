# 15.6 — Practice and Reference

Consolidate decision guidance, troubleshooting, exercises, recall, flashcards, and resources.

## When to use / when not to

**Profile when:**
- a route is slower than its SLO, or a change is suspected of a regression.

**Load-test when:**
- you need a capacity number, a regression gate, or confidence before a launch.

**Run a soak test when:**
- the service is long-lived and leaks are plausible (they usually are).

**Optimize when:**
- the measured bottleneck is on the user path and the change has a measurable target.

**Do not:**
- optimize before profiling;
- load-test from the same saturated box;
- test with toy data and generalize;
- raise pools past the database's capacity;
- compare runs with different data/cache/commit;
- call a single run a result;
- chase p99 with a mean fix;
- load-test production without permission.

## Production considerations

- **Regression gates.** Run a small load test in CI or nightly against a staging environment; fail on a p95 or error threshold.
- **Warm-up.** JIT, connection pools, caches, and autoscaling need time; exclude warm-up from steady-state numbers and say so.
- **Autoscaling signals.** CPU alone is a poor signal for I/O-bound services; use RPS, queue age, and pool saturation too.
- **Graceful degradation.** Under overload, return `429`/`503` quickly rather than timing out; protect the database with timeouts and concurrency limits.
- **Timeouts everywhere.** A load spike plus a slow dependency without timeouts equals thread/connection exhaustion.
- **Retry budgets.** Retries multiply load; cap and jitter them.
- **Database headroom.** Leave connections and IOPS for migrations, backups, and failover.
- **Observability during tests.** Watch p95, pool, CPU, queue age, and error breakdown, not only the generator's summary.
- **Cost.** Performance work that doubles spend needs a business case, not a chart.

## Security notes

- **Load tests are attacks.** Run them only against systems you own or have written permission to test. A sudden traffic spike can trigger security controls, pages, and bills.
- **Do not use production data.** Seed synthetic or anonymized data; generating load with real PII increases exposure and may violate policy.
- **Protect test credentials.** Use scoped, disposable accounts; never the admin token from production.
- **Watch for amplification.** A load test that writes, emails, charges, or delivers webhooks has side effects far beyond reads. Disable outbound integrations in the load environment or use fakes.
- **Rate-limiter interaction.** Your own limiter may return `429`; that is correct behaviour, not a test failure — decide what you are measuring.
- **Tooling permissions.** `py-spy` and debug endpoints expose process state; restrict them.
- **Clean up.** Delete test tenants, files, and jobs afterward; a load test can otherwise poison search indexes and billing.

## Common errors and fixes

### 1. The load generator is the bottleneck

**Symptom:** the server is at 20% CPU, but the run reports high latency and the generator's CPU is pegged.

**Cause:** Locust/k6 and the app share one laptop, or the generator runs in a container with too little CPU.

**Fix:** run the generator on a separate machine, lower per-VU work, and monitor the generator. If it cannot generate the target rate, the result measures the generator.

### 2. p50 is fine and users complain

**Symptom:** dashboards look healthy; support reports timeouts.

**Cause:** averages or p50 hide the tail; a subset of requests (large tenants, cold cache, a specific route) is slow.

**Fix:** segment by route/tenant/status; report p95/p99; look for N+1s and lock waits. Add a trace for the slow cohort.

### 3. The test passes locally and fails in staging

**Symptom:** 50 users pass on a laptop; the same test fails against staging.

**Cause:** different data size, network latency, TLS, proxy, database plan, or instance size.

**Fix:** make the environment part of the method; seed comparable data; measure through the real proxy; record versions and topology.

### 4. Connection pool exhausted under load

**Symptom:** errors like `QueuePool limit of size 10 overflow 20 reached` or PostgreSQL `too many clients`.

**Cause:** too few connections per worker, too many workers, leaked sessions, or long-running queries holding connections.

**Fix:** compute the pool math, fix leaks (context-managed sessions), add `pool_timeout`, and consider PgBouncer. Raising the pool without fixing the query just moves the failure into the database.

### 5. The soak test shows memory climbing

**Symptom:** RSS rises steadily over hours; OOM eventually restarts the container.

**Cause:** an unbounded cache, a list that grows per request, a leaked client/session, or retained request bodies.

**Fix:** reproduce with `tracemalloc`, bound the cache, close clients in `finally`/lifespan, and add a soak or memory alert. A restart hides the leak; it does not fix it.

### 6. Latency improves but the tail worsens

**Symptom:** p50 drops 40%, p99 rises; some users are worse off.

**Cause:** batching or caching helps the common case but creates a slow path (cache miss, batch wait) for a subset.

**Fix:** keep the tail in the acceptance criteria; stratify by cohort; add a timeout/fallback for the slow path. Revert a "win" that harms the tail.

### 7. `EXPLAIN` looks fine but production is slow

**Symptom:** the plan uses an index; the query is still slow in production.

**Cause:** different data distribution/statistics, a plan chosen for a different parameter, cache misses, or lock waits.

**Fix:** run `EXPLAIN (ANALYZE, BUFFERS)` with production-like data and the real parameters; check `pg_stat_activity` for waits; update statistics (`ANALYZE`).

### 8. Numbers move every run

**Symptom:** p95 varies by 2× between identical runs.

**Cause:** too short a test, too few samples, background load, autoscaling warm-up, garbage collection, or cache state.

**Fix:** longer steady state, more samples, isolated environment, fixed cache state, and report median + spread. Treat a difference smaller than the spread as no difference.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — Profile and fix a hot loop (time-box: 40 minutes)

Profile `build_report` from B.1. Then reduce its cost without changing output — for example, avoid re-encoding the same title, or switch to a cheaper hash — and show the before/after with the same row count.

<details><summary>Hint 1 — direction</summary>
Use `python -m cProfile -s tottime` to see self-time. Determine whether the cost is the hash, the string formatting, or the join. Change one thing and re-run with the same 20,000 rows.
</details>

<details><summary>Hint 2 — specific approach</summary>
If hashing dominates and inputs repeat, cache by title (`functools.lru_cache`). If formatting dominates, build a list of pieces and join once. Keep the exact output and add a test that compares it to the old output.
</details>

<details><summary>Full solution</summary>
A cache is appropriate only because titles repeat in this synthetic benchmark; in real data, measure first.

```python
# FILE: benchmarks/profile_report.py (optimized)
import hashlib
from functools import lru_cache


@lru_cache(maxsize=10_000)
def checksum(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def build_report(rows: list[dict]) -> str:
    return "\n".join(f"{row['id']},{checksum(row['title'])}" for row in rows)
```

```bash
# RUN IN: Any shell
python -m cProfile -s tottime benchmarks/profile_report.py
```

**Expected output:** the same report length, fewer `checksum` executions for repeated titles, and a lower `tottime` for `checksum`. **Captured baseline:** `100,933` calls, `0.218 s`; your optimized numbers depend on the machine. Report median of several runs.

**Common wrong turns:** caching when titles are unique (no gain, more memory), changing the output format, and claiming a win inside the run-to-run noise.
</details>

### Exercise 2 — A Locust journey with think time (time-box: 50 minutes)

Write a Locust user that logs in once, then lists, searches, and occasionally creates a task. Run three minutes at 50 users and record p50/p95/p99, error rate, and request count.

<details><summary>Hint 1 — direction</summary>
Use `on_start` for login and a `wait_time = between(1, 3)`. Weight read tasks higher than writes. Do not create a task on every request.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `@task(5)`, `@task(2)`, `@task(1)` to model the read/write mix. Seed data first. Run headless with `-u 50 -r 5 -t 3m`. Export the CSV to compare runs.
</details>

<details><summary>Full solution</summary>
Use D.3 and the seed from D.2.

```bash
# RUN IN: Any shell
PERF_EMAIL=perf@example.com PERF_PASSWORD=... \
  uv run locust -f benchmarks/locustfile.py \
  --headless -u 50 -r 5 -t 3m --host http://localhost:8000 \
  --csv docs/performance/locust-baseline
```

**Expected output:** a summary with request counts, failures, and percentiles; `locust-baseline_stats.csv` for the report. **EXECUTED (2026-12-21):** run with a seeded 50,000-task database and a real login token at `127.0.0.1` (50 users, `-r 5`, 3 m) → 4,126 requests, 0 failures, p95 240 ms, p50 82 ms, 23.07 req/s. Results: `docs/evidence/chapter-15/performance-report.md`.

**Common wrong turns:** no think time (unrealistic load), only reads (hides write locks), and testing an empty database.
</details>

### Exercise 3 — k6 with SLO thresholds (time-box: 45 minutes)

Write a k6 script with a constant-arrival-rate and thresholds for p95 < 300 ms and failure rate < 1%. Run it, then break the threshold deliberately (lower p95 to 50 ms) and confirm the test fails.

<details><summary>Hint 1 — direction</summary>
Use `executor: "constant-arrival-rate"`, set `rate` and `timeUnit`, and put the assertions under `options.thresholds`. k6 exits non-zero when a threshold fails.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `http_req_duration{expected_response:true}` and `http_req_failed`. Start with a rate your environment can sustain; otherwise the threshold fails for capacity, which is a valid finding but a different exercise.
</details>

<details><summary>Full solution</summary>
Use D.4.

```bash
# RUN IN: Any shell
k6 run benchmarks/k6.js
# then edit thresholds to p(95)<50 and confirm a non-zero exit
k6 run benchmarks/k6.js; echo $?
```

**Expected output:** a threshold table with ✓/✗ and a non-zero exit when p95 exceeds the limit. **EXECUTED (2026-12-21):** a deliberate `p(95)<1` threshold produced `✓`→`✗` (p95 = 109.67 ms) and exit code 99. The full 200 req/s run failed on capacity (96.43% failed, 8,340 dropped iterations, p95 24.32 s, exit 99); at a sustainable 10 iter/s the median was 143 ms while a shared-host tail pushed p95 to 4.84 s (exit 99). Results: `docs/evidence/chapter-15/performance-report.md`.

**Common wrong turns:** a closed model when you meant arrivals, thresholds that no run can meet (so the check is ignored), and `http_req_failed` including expected `4xx` business responses.
</details>

### Exercise 4 — Find and fix the slow query (time-box: 60 minutes)

With the 50k-row dataset, capture the top five queries by total time, `EXPLAIN (ANALYZE, BUFFERS)` the task-list query, add the composite index, and show the plan before/after.

<details><summary>Hint 1 — direction</summary>
Reset `pg_stat_statements` before the run (`SELECT pg_stat_statements_reset()`), generate load, then query it. Look for a Seq Scan and a Sort on the list query.
</details>

<details><summary>Hint 2 — specific approach</summary>
The likely index is `(owner_id, status, created_at DESC)`, which serves the filter and the order. Compare `EXPLAIN (ANALYZE, BUFFERS)` before and after; keep the actual times and buffer counts.
</details>

<details><summary>Full solution</summary>

```sql
-- RUN IN: psql
SELECT pg_stat_statements_reset();
-- generate load with Locust/k6, then:
SELECT calls, round(total_exec_time::numeric, 1) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms, rows, left(query, 60)
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 5;
```

```sql
-- RUN IN: psql
CREATE INDEX CONCURRENTLY ix_tasks_owner_status_created
  ON tasks (owner_id, status, created_at DESC);

EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, status FROM tasks
WHERE owner_id = '...' AND status = 'todo'
ORDER BY created_at DESC LIMIT 50;
```

**Expected output:** before: `Seq Scan` + `Sort` with high shared buffers; after: `Index Scan` (or `Index Only Scan` if covering) with far fewer buffers and a lower actual time. **NOT YET RUN** (no database here).

**Common wrong turns:** adding four single-column indexes instead of one composite that matches the query, using `CREATE INDEX` (locking) in production, and trusting a plan run on 100 rows.
</details>

### Exercise 5 — Pool math and a ramp (time-box: 45 minutes)

Compute the maximum safe pool for four API workers and two worker processes against `max_connections=100`, leaving 20 connections for admin and migrations. Then run a ramp from 10 to 200 users and record pool wait and errors.

<details><summary>Hint 1 — direction</summary>
`4 × (pool + overflow) + 2 × pool + 20 ≤ 100`. Choose a pool that leaves headroom and use a short `pool_timeout` so exhaustion fails fast instead of hanging.
</details>

<details><summary>Hint 2 — specific approach</summary>
Start with `pool_size=8, max_overflow=8` per API worker and `pool_size=4` for workers: `4×16 + 2×4 + 20 = 92`. Export checked-out/wait metrics and watch them during the ramp.
</details>

<details><summary>Full solution</summary>

```text
4 API workers × (8 + 8) = 64
2 job workers × 4        = 8
admin/migrations reserve = 20
total                     = 92 ≤ 100
```

```bash
# RUN IN: Any shell
uv run locust -f benchmarks/locustfile.py \
  --headless -u 200 -r 10 -t 5m --host http://localhost:8000
```

**Expected output:** pool checked-out approaches but does not sit at the maximum; `pool_timeout` errors do not appear; p95 stays under the SLO or degrades gracefully. **NOT YET RUN.**

**Common wrong turns:** ignoring worker processes in the math, setting a huge overflow to silence errors (it just hits PostgreSQL's limit), and leaving sessions open across requests.
</details>

### Exercise 6 — Write the capacity report (time-box: 50 minutes)

Using the results above, write `docs/performance/capacity.md`: safe capacity at the SLO, headroom, the next bottleneck, the scaling trigger, and a cost-per-request estimate.

<details><summary>Hint 1 — direction</summary>
State the SLO, the knee, the headroom rule (for example 30%), and the N−1 failure case. Name the next resource that saturates and the metric that triggers scaling.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use Little's law as a sanity check, the stress-test knee, and the cost line items. Give one number for safe capacity and one for the scale trigger.
</details>

<details><summary>Full solution</summary>

```markdown
# Capacity

- SLO: p95 < 300 ms, 5xx < 1%
- Knee (stress): ~600 rps, database CPU the limiter
- Safe capacity (30% headroom): ~420 rps
- Failure case (one of three instances lost): ~280 rps until replacement
- Scale trigger: p95 > 240 ms or DB CPU > 70% for 5 minutes
- Next bottleneck: database CPU; mitigate with index/pool tuning before replicas
- Cost: $X/month at 420 rps ⇒ $Y per 1M requests
```

**Expected output:** a one-page recommendation with a number, a trigger, and a named next limit. **NOT YET RUN** (needs the measurements).

**Common wrong turns:** quoting the max rps seen in a spike as capacity, omitting durable headroom, and recommending sharding before exhausting indexes and pooling (Chapter 16).
</details>

## Active recall

Answer before opening the details.

<details><summary>1. State Little's law and one use.</summary>
`concurrency ≈ throughput × latency`. At 200 rps and 0.2 s latency, about 40 requests are in flight. Use it for a sanity check on capacity, not as a full queueing model.
</details>

<details><summary>2. Why is the average latency misleading?</summary>
It blends fast and slow requests. A small slow cohort can be invisible in the mean while dominating support tickets. Report p50/p95/p99.
</details>

<details><summary>3. Why does latency explode near 100% utilization?</summary>
Queues grow non-linearly as a resource saturates; arrival variability turns spare capacity into waiting. Keep headroom below the knee.
</details>

<details><summary>4. `cProfile` vs `py-spy`?</summary>
`cProfile` is deterministic, adds overhead, and is best for a script/benchmark. `py-spy` samples a live process with low overhead and is best for production diagnosis.
</details>

<details><summary>5. What does a wide `socket.recv` frame in a profile mean?</summary>
Time is spent waiting on I/O, not CPU. Fix with concurrency limits, connection reuse, batching, timeouts, or a faster dependency — not a micro-optimization.
</details>

<details><summary>6. How do you detect an N+1 query?</summary>
Query counts grow with row count; `pg_stat_statements` shows many identical small queries; the plan shows a high-loop nested loop. Fix with eager loading or a join.
</details>

<details><summary>7. Why can adding an index make a query slower?</summary>
Every index adds write cost and storage; a low-selectivity or unused index can be ignored or mislead the planner. Prove the plan and measure the whole workload.
</details>

<details><summary>8. How do you size a connection pool?</summary>
`workers × (pool + overflow) + worker pools + admin reserve ≤ max_connections`. Leave headroom; treat exhaustion as a symptom, not a tuning target.
</details>

<details><summary>9. Closed vs open load model?</summary>
Closed: fixed users, each waiting for a response; can hide coordinated omission. Open: fixed arrival rate independent of completion; exposes queues and the true tail.
</details>

<details><summary>10. What is coordinated omission?</summary>
In a closed test, a stalled server reduces the request rate, so the measured latency misses the requests that would have arrived meanwhile. Open models avoid it.
</details>

<details><summary>11. What does a soak test find that a short test does not?</summary>
Leaks and slow degradation: memory, file descriptors, connections, cache growth, log growth. It must run long enough for the leak to appear.
</details>

<details><summary>12. What makes a before/after comparison credible?</summary>
Same commit baseline, same data, same environment, same load model, multiple runs, a stated variance, and a threshold tied to an SLO.
</details>

<details><summary>13. Why is a throughput "win" capped by the test meaningless?</summary>
If the test drives a fixed arrival rate, throughput cannot exceed the cap; the real change is latency or errors at that rate. Report what the test measures.
</details>

<details><summary>14. What is safe capacity?</summary>
The load that meets the SLO with headroom for bursts and failure (for example 30% headroom and N−1 capacity), not the maximum observed.
</details>

<details><summary>15. Which signals trigger scaling?</summary>
Sustained p95/latency, error rate, RPS, queue age, and pool/CPU saturation. CPU alone misses I/O-bound services.
</details>

<details><summary>16. Explain performance testing to a child <span aria-hidden="true">🧸</span></summary>
You have a lemonade stand. You time how long one customer waits (latency), count how many you can serve in a minute (throughput), and see how many can line up before the line gets too long (capacity). You try a busy afternoon to find where you need a second helper, and you keep some spare cups so a rush does not ruin the day.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Profile `build_report`; read `tottime` vs `cumtime` and explain the hot frame. |
| **Day 3** | Compute Little's law for 500 rps at 150 ms; write the pool math for four workers. |
| **Day 7** | Seed 50k rows, run a Locust baseline, and record p50/p95/p99. |
| **Day 14** | Run k6 with an SLO threshold; break the threshold on purpose. |
| **Day 30** | Do the slow-query hunt: top statements, plan before/after, index. |
| **Day 60** | Write a before/after capacity report with headroom, next bottleneck, and cost. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 15-001 | Latency | Time for one request |
| 15-002 | Throughput | Requests completed per unit time |
| 15-003 | Little's law | Concurrency ≈ throughput × latency |
| 15-004 | p95 | Value below which 95% of requests fall |
| 15-005 | Tail latency | The slow end of the distribution (p99+) |
| 15-006 | Saturation | How close a resource is to its limit |
| 15-007 | Headroom | Spare capacity kept for peaks and failure |
| 15-008 | Open model | Fixed arrival rate independent of responses |
| 15-009 | Closed model | Fixed users, each waiting for a response |
| 15-010 | Coordinated omission | Under-measuring latency during pauses |
| 15-011 | Soak test | Sustained load to find leaks and degradation |
| 15-012 | Spike test | Sudden burst, then normal load |
| 15-013 | Stress test | Ramp beyond capacity to find the knee |
| 15-014 | cProfile | Deterministic Python function profiler |
| 15-015 | py-spy | Sampling profiler for a live process |
| 15-016 | Flame graph | Stack samples drawn as nested bars |
| 15-017 | N+1 query | One query per row instead of one for the set |
| 15-018 | EXPLAIN ANALYZE | Query plan plus actual rows and time |
| 15-019 | pg_stat_statements | Cumulative query statistics |
| 15-020 | Capacity | Safe load meeting the SLO with headroom |

Deck export: [`book/revision/15-performance-load-testing.tsv`](../revision/15-performance-load-testing.tsv).

## Quick reference

### Commands

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
python -m cProfile -s cumtime benchmarks/profile_report.py
uv run locust -f benchmarks/locustfile.py --headless -u 50 -r 5 -t 3m --host http://localhost:8000
k6 run benchmarks/k6.js
uv run pytest -q
```

```sql
-- RUN IN: psql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
SELECT calls, round(total_exec_time::numeric, 1) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms, rows, left(query, 60)
FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;
```

### Numbers to remember

| Rule | Value |
|---|---|
| Utilization target | ~60–70%, below the knee |
| Capacity headroom | 20–40% depending on burstiness |
| Failure case | size for N−1 instances |
| Percentiles to report | p50, p95, p99 |
| Pool math | workers × (pool + overflow) + others ≤ max_connections |
| Before/after | same data, environment, load, 3–5 runs |

### Report checklist

- [ ] Commit, environment, dataset, cache state.
- [ ] Load model and duration.
- [ ] p50/p95/p99, error rate, saturation signals.
- [ ] Median and spread across runs.
- [ ] Named bottleneck and the single change.
- [ ] Safe capacity, headroom, next limit, cost.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Locust — Docs](https://docs.locust.io/) | User scenarios and load shapes | The Python load tool | 🟢 |
| [k6 — Docs](https://grafana.com/docs/k6/latest/) | Scripting and executors | The open-model tool | 🟢 |
| [k6 — Thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/) | SLO-style pass/fail | Make tests fail honestly | 🟢 |
| [Python — `cProfile`](https://docs.python.org/3/library/profile.html) | Deterministic profiling | Find hot functions | 🟢 |
| [py-spy](https://github.com/benfred/py-spy) | Live sampling profiler | Production diagnosis | 🟡 |
| [Brendan Gregg — Flame graphs](https://www.brendangregg.com/flamegraphs.html) | Reading profiles visually | Interpret `py-spy` output | 🟡 |
| [Brendan Gregg — USE method](https://www.brendangregg.com/usemethod.html) | Resource metrics | Saturation and headroom | 🟡 |
| [PostgreSQL — `EXPLAIN`](https://www.postgresql.org/docs/current/using-explain.html) | Reading plans | The database bottleneck | 🟡 |
| [PostgreSQL — `pg_stat_statements`](https://www.postgresql.org/docs/current/pgstatstatements.html) | Query statistics | Find the expensive statement | 🟡 |
| [PostgreSQL — Index types](https://www.postgresql.org/docs/current/indexes-types.html) | B-tree, GIN, BRIN | Choosing an index | 🟡 |
| [SQLAlchemy — Pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html) | Pool sizing and lifecycle | `pool_size`, overflow, pre-ping | 🟡 |
| [Google SRE — Handling overload](https://sre.google/sre-book/handling-overload/) | Graceful degradation | What to do at the limit | 🟡 |
| [Google SRE — Load balancing](https://sre.google/sre-book/load-balancing-frontend/) | Capacity and queues | Capacity planning | 🟡 |
| [AWS — Load testing best practices](https://docs.aws.amazon.com/wellarchitected/latest/performance-efficiency-pillar/load-testing.html) | Test design | A second checklist | 🟡 |
| [Locust — Custom load shapes](https://docs.locust.io/en/stable/custom-load-shape.html) | Ramp/spike/soak | Shaped tests | 🟡 |
| [k6 — Scenarios](https://grafana.com/docs/k6/latest/using-k6/scenarios/) | Executors | Open vs closed | 🟡 |
| [Linux — `perf`](https://perfwiki.github.io/main/) | System profiling | Where Python is not enough | 🟡 |
| [Amdahl's law](https://en.wikipedia.org/wiki/Amdahl%27s_law) | Limits of partial optimization | Choose the big slice | 🟢 |
| [PostgreSQL — `pg_stat_activity`](https://www.postgresql.org/docs/current/monitoring-stats.html) | Live sessions and waits | During-test diagnosis | 🟡 |
| [Grafana — Test types](https://grafana.com/docs/k6/latest/testing-guides/test-types/) | Stress/spike/soak | Which test to run | 🟢 |

## Next

Chapter 16 scales the database itself: pool tuning and PgBouncer, primary/replica replication and lag, read/write splitting, failover, partitioning, shard-key selection, and CQRS. You will revisit the M4 ledger invariants under replicas and partition the audit table — after proving that simpler optimization is not enough.
