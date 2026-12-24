# 15 — Performance & Load Testing

> **Prerequisite path:** [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [12 Testing & Code Quality](../12-testing-code-quality/README.md) → [13 Deployment & DevOps](../13-deployment-devops/README.md) → [14 Observability](../14-observability/README.md) → **15 Performance & Load Testing**
>
> **Roadmap reference:** [Part 15 — Performance and Load Testing](../../archive/Python-Backend-Engineering-90-Days.md#part-15-performance-and-load-testing)
>
> **Tier:** 🟡 Professional · **Time:** 12–16 hours · **Prerequisite chapters:** `04`, `09`, `10`, `12`, `13`, `14`

## What you will build

Chapter 14 made the system observable. This chapter makes it **measurable**:

1. **A performance model** — latency, throughput, concurrency, and Little's law, with the percentiles that actually describe users.
2. **A profiling workflow** — `cProfile` for deterministic code, `py-spy` for a live process, and the discipline to optimize the measured bottleneck instead of a guessed one.
3. **A database bottleneck hunt** — `pg_stat_statements`, `EXPLAIN (ANALYZE, BUFFERS)`, N+1 detection, index and pool correctness.
4. **Load tests you can trust** — Locust and k6 scenarios with realistic data, think time, an open model where it matters, and thresholds tied to an SLO.
5. **Stress, spike, and soak tests** — find the breaking point, the recovery, and the leak.
6. **Capacity planning** — headroom, saturation signals, a scale recommendation, and a cost per request.
7. **A before/after report** — the same test, the same data, the same environment, with a defensible conclusion.

```text
task-api/
├── benchmarks/
│   ├── profile_report.py              # NEW: cProfile entry point
│   ├── locustfile.py                  # NEW: user journeys
│   ├── k6.js                          # NEW: open-model thresholds
│   └── seed_perf.py                   # NEW: realistic dataset
├── docs/
│   ├── performance/
│   │   ├── baseline.md                # NEW: baseline results + method
│   │   ├── after.md                   # NEW: optimization results
│   │   └── capacity.md                # NEW: headroom + scale plan
│   └── runbooks/high-latency.md       # from Chapter 14
└── tests/
    └── test_pool_settings.py          # NEW: pool math guard
```

By the end you will:

- Explain why a p50 of 40 ms can coexist with a p99 of 4 seconds.
- Use Little's law to convert between concurrency, throughput, and latency.
- Profile a function and a running process, and read where the time went.
- Find the slow query and prove a fix with `EXPLAIN`, not intuition.
- Write a load test with a real journey, realistic data, and an explicit pass/fail threshold.
- Distinguish a closed user model from an open arrival-rate model, and know why it changes the result.
- Run a soak test that finds a leak a one-minute test hides.
- Produce a capacity recommendation with headroom and a cost estimate.

## Why it matters

A highway is not judged by how fast one car can drive. It is judged by **how many cars arrive per minute**, **how long the typical trip takes**, and **what happens when a lane closes at rush hour**.

- **Latency** is trip time. **Throughput** is cars per minute. **Concurrency** is how many cars are on the road at once.
- **p95** is "one in twenty drivers had a trip this bad or worse". The **average** is a car nobody is driving.
- **Saturation** is the on-ramp meter: once the road is near capacity, a tiny extra car creates a long queue. Systems behave the same way — latency does not rise linearly, it knees upward near 100% utilization.
- **A load test** is a traffic simulation. If you simulate one car at a time (a closed model), you never discover what happens when thousands arrive whether or not the previous request finished (an open model, like real traffic).
- **Profiling** is the traffic camera: it shows the actual congestion point, not the one the news guessed.

The expensive mistakes this chapter prevents:

1. Optimizing a route that is 2% of traffic because it "feels slow".
2. Declaring victory from an average while the p99 doubled.
3. Load-testing from the same laptop that runs the server, so the generator is the bottleneck.
4. Testing with 100 rows, so the query plan in production (millions of rows) never appears.
5. Raising the connection pool until PostgreSQL refuses connections, turning a latency problem into an outage.
6. Running a one-minute test, missing the memory leak that appears at minute 40.
7. Comparing "before" and "after" on different data, machines, or cache states.

Performance work is a **measurement discipline**, not a bag of tricks. The tricks are cheap; the discipline is what makes them safe.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Latency** | Time for one request | 180 ms |
| **Throughput** | Requests completed per unit time | 320 rps |
| **Concurrency** | Requests in flight at one moment | 40 |
| **Little's law** | `concurrency = throughput × latency` | 40 = 200 × 0.2 |
| **Percentile** | The value below which N% of requests fall | p95 = 300 ms |
| **Tail latency** | The slow end of the distribution | p99, p999 |
| **Saturation** | How close a resource is to its limit | pool 98% used |
| **Headroom** | Spare capacity kept for peaks | run at 60–70% |
| **Open model** | Requests arrive at a fixed rate regardless of responses | k6 arrival rate |
| **Closed model** | A fixed number of users, each waiting for a response | Locust users |
| **Think time** | Pause between a user's requests | 1–3 s |
| **Coordinated omission** | Under-measuring latency during pauses in a closed test | hidden tail |
| **Ramp** | Gradually increasing load | 5 users/s |
| **Stress test** | Push beyond expected capacity to find the break | find the knee |
| **Spike test** | Sudden jump in load, then normal | 10× for 30 s |
| **Soak test** | Sustained load for a long time | 2 hours |
| **Benchmark** | A repeatable measurement of a specific operation | 10k inserts/s |
| **Profile** | Where the time/CPU/memory actually went | function-level |
| **`cProfile`** | Deterministic function profiler | call counts + time |
| **`py-spy`** | Sampling profiler for a live process | flame graph |
| **Flame graph** | Stack samples drawn as nested bars | width = time |
| **N+1 query** | One query per row instead of one for the set | 100 tasks → 101 queries |
| **`EXPLAIN`** | The query plan | seq scan vs index scan |
| **`EXPLAIN ANALYZE`** | The plan plus real execution | actual rows/time |
| **`pg_stat_statements`** | Cumulative query statistics | top total time |
| **Connection pool** | Reusable database connections | `pool_size=10` |
| **Pool exhaustion** | All connections checked out; requests wait | `QueuePool limit` |
| **PgBouncer** | An external connection pooler | transaction pooling |
| **Amdahl's law** | The non-optimized part limits total gain | speed up 30% → cap |
| **Capacity** | Safe load for a given SLO | 500 rps at p95 SLO |
| **Cost per request** | Infrastructure cost ÷ requests | $0.0004/request |
| **p-hacking** | Finding a flattering result by trying until it appears | rerun until p95 dips |
| **Warm cache** | Cache populated before measurement | declare the state |

## Before you start

Use the `task-api` project from Chapters 05–14. The app is async (Chapter 09), has caching and jobs (Chapter 10), search (Chapter 11), tests (Chapter 12), deployment (Chapter 13), and metrics (Chapter 14).

Environment during authoring: Windows, Python 3.13.7, uv 0.12.7. Docker 29.8.2 was installed but **not running**, and Locust/k6/Prometheus were not executed, so every container, load, and database measurement below is labeled **NOT YET RUN**. The `cProfile` output **was captured** and is shown as real output.

> **Execution status (2026-12-21):** the load labs were later executed with Docker Desktop running on PostgreSQL 19 and the reference Task API: a 50,000-row seed, a Locust 50-user/3 m closed-model run (4,126 requests, 0 failures, p95 240 ms), k6 open-model runs (the ≈200 req/s SLO run **failed** on host/pool capacity; a deliberate threshold break exited 99), and database measurements. Locust ran from an isolated temp venv and k6 v2.4.0 ran from the `grafana/k6` container. Full results and limitations: `docs/evidence/chapter-15/performance-report.md`. Authoring notes below are retained as history.

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv --version
uv run python --version
uv run pytest -q -m "not e2e"
```

Install the load tools. Locust is Python and portable; k6 is a single binary (install per the official instructions if it is not present).

```bash
# RUN IN: Any shell
uv add --dev locust
k6 version
```

**EXECUTED (2026-12-21)** for `k6 version` → v2.4.0, run from the `grafana/k6` container (Locust 2.48.0 ran from an isolated temp venv). If you cannot install k6, do the Locust exercises only and keep the k6 script as a review artefact; do not claim a k6 result you did not produce.

Start the stack and create a realistic dataset **before** measuring anything:

```bash
# RUN IN: Any shell
docker compose up -d db redis
uv run alembic upgrade head
uv run python benchmarks/seed_perf.py
```

**EXECUTED (2026-12-21).** A performance result on an empty database is a story about indexes on zero rows; this run used 50,000 seeded tasks in an isolated `perf_load` database (see `docs/evidence/chapter-15/performance-report.md`).

---


## Learning path

This is a Professional chapter. Its prerequisites are Chapters 04, 09, 10, 12, 13, and 14. The Core route provides 04, 09, 12, 13, and 14; complete Chapter 10 as well before starting this chapter. Chapter 11 adds optional integration/search workload context. Read these lessons in order.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [Performance model](01-performance-model.md) | Understand latency, throughput, concurrency, percentiles, utilization, and Amdahl's law. |
| 2 | [Profile before you optimize](02-profile-before-you-optimize.md) | Use deterministic and live profiling to locate real bottlenecks before changing code. |
| 3 | [Database bottlenecks](03-database-bottlenecks.md) | Diagnose query plans, N+1 behavior, connection pools, and cache correctness. |
| 4 | [Trustworthy load tests](04-trustworthy-load-tests.md) | Build realistic Locust and k6 scenarios, use valid workload models, and test stress, spike, and soak behavior. |
| 5 | [Capacity planning and reporting](05-capacity-planning-and-reporting.md) | Turn measured results into capacity, saturation, cost, and before/after recommendations. |
| 6 | [Practice and reference](06-practice-and-reference.md) | Consolidate decision guidance, troubleshooting, exercises, recall, flashcards, and resources. |

## Chapter outcome

You will diagnose bottlenecks with evidence, design trustworthy load tests, and write a capacity recommendation based on repeatable measurements.

## Next

Continue to [Chapter 16 — Database Scaling and High Availability](../16-database-scaling-ha/README.md).

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
