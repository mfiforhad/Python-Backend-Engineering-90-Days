# 15 — Performance & Load Testing

> **You are here:** Stage 5 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → [13 Deployment & DevOps](13-deployment-devops/README.md) → [14 Observability](14-observability/README.md) → **15 Performance & Load Testing** → 16 Database Scaling & HA
>
> **Roadmap reference:** [Part 15 — Performance and Load Testing](../archive/Python-Backend-Engineering-90-Days.md#part-15-performance-and-load-testing)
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

**NOT YET RUN** for `k6 version` (not installed here). If you cannot install k6, do the Locust exercises only and keep the k6 script as a review artefact; do not claim a k6 result you did not produce.

Start the stack and create a realistic dataset **before** measuring anything:

```bash
# RUN IN: Any shell
docker compose up -d db redis
uv run alembic upgrade head
uv run python benchmarks/seed_perf.py
```

**NOT YET RUN.** A performance result on an empty database is a story about indexes on zero rows.

---

## Part A — 🟡 The performance model

### A.1 Latency, throughput, concurrency

Three numbers describe a system's speed, and they are related:

```text
concurrency ≈ throughput × latency
```

This is **Little's law**. If the API handles 200 requests per second and each takes 0.2 seconds, about 40 requests are in flight at any moment. Rearranged, it answers capacity questions:

- Need 500 rps at 200 ms? You need about 100 concurrent requests.
- Your async workers can hold 50 in flight at 200 ms? That is about 250 rps, before queueing.

Little's law ignores queueing, so it is a **lower bound** and a sanity check, not a capacity plan on its own.

### A.2 Percentiles, not averages

| Metric | Question | Why it matters |
|---|---|---|
| p50 | What does a typical user see? | the middle of the experience |
| p95 | What does one in twenty see? | a good engineering target |
| p99 | What does the unlucky tail see? | support tickets, retries, cascades |
| max | What is the worst case? | dominated by outliers; do not alert on it alone |
| average | A number that hides both ends | easy to compute, easy to mislead |

An average is dangerously seductive: 950 fast requests and 50 requests waiting 5 seconds average to 250 ms, which sounds fine and is not. Report the distribution.

### A.3 The utilization knee

Latency does not rise linearly with load. As a resource approaches capacity, queues form and latency knees upward:

```mermaid
flowchart LR
    A[0–50% utilization\nlatency flat] --> B[50–80%\nlatency rises gently]
    B --> C[80–95%\nqueueing dominates]
    C --> D[near 100%\nlatency explodes]
```

*Caption: keep production below the knee (often 60–70%); the exact point is workload-specific.*

Headroom exists because traffic is bursty and failures remove capacity. A single instance at 95% utilization has no room for a deploy, a retry storm, or a lost replica.

### A.4 Where the time goes: Amdahl's law

If a request spends 60% in the database, speeding up the Python code by 2× changes total time from 100 to 70 units — a 30% improvement, not 50%. Optimize the largest measured slice first, then re-measure. Chasing a 2% slice because it is easy is how teams spend a week for noise.

### A.5 Checkpoint

- [ ] You can use Little's law to convert concurrency, throughput, and latency.
- [ ] You report p50/p95/p99, not the mean.
- [ ] You have a target utilization with headroom.
- [ ] You can name the largest measured slice before optimizing.

---

## Part B — 🟡 Profile before you optimize

### B.1 `cProfile` for deterministic code

`cProfile` records every function call. Use it on a benchmark or a single slow operation, not on a live server (the overhead distorts timing).

```python
# FILE: benchmarks/profile_report.py
import hashlib


def checksum(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def build_report(rows: list[dict]) -> str:
    lines = []
    for row in rows:
        lines.append(f"{row['id']},{checksum(row['title'])}")
    return "\n".join(lines)


if __name__ == "__main__":
    rows = [{"id": i, "title": f"task-{i}"} for i in range(20000)]
    print(len(build_report(rows)))
```

```bash
# RUN IN: Any shell
python -m cProfile -s cumtime benchmarks/profile_report.py
```

**EXPECTED (real output, captured):**

```text
1408889
         100933 function calls (100921 primitive calls) in 0.218 seconds

   Ordered by: cumulative time

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
      2/1    0.000    0.000    0.218    0.218 {built-in method builtins.exec}
        1    0.014    0.014    0.218    0.218 profile_report.py:1(<module>)
        1    0.025    0.025    0.103    0.103 profile_report.py:8(build_report)
        3/1    0.000    0.000    0.101    0.101 <frozen importlib._bootstrap>:1349(_find_and_load)
       ...
    20000    0.024    0.000    0.072    0.000 profile_report.py:4(checksum)
```

Read it correctly:

- **`tottime`** is time in the function itself (excluding children).
- **`cumtime`** includes children, so the top cumulative lines are often the entry point.
- **Imports are included**; a profile of a script measures `import hashlib` too. Profile a function after imports for a cleaner picture.
- **Call counts** reveal an N+1-shaped problem: 20,000 `checksum` calls for 20,000 rows is expected here; 20,000 database calls would not be.

### B.2 `py-spy` for a live process

`cProfile` cannot attach to production. `py-spy` samples stacks without changing the process:

```bash
# RUN IN: WSL2 (Bash) / Linux host
py-spy top --pid <PID>
py-spy record -o profile.svg --pid <PID> --duration 30
py-spy dump --pid <PID>
```

**NOT YET RUN** (not installed here). It needs permission to inspect the process; in containers, grant the capability deliberately and keep the tool out of the public image.

Interpretation: a flame graph is **not** a call graph. Bar width is the share of samples; the widest frame on the hot path is the place to look. If the widest frame is `socket.recv`, you are waiting on I/O, not burning CPU — a different fix.

### B.3 Time versus memory

- **CPU-bound**: profiling shows a hot function; fix the algorithm, use a better library, or parallelize. The GIL and free-threading matter here (Chapter 09).
- **I/O-bound**: the process waits; profile shows `select`/`recv`; fix with connection reuse, batching, concurrency limits, and timeouts, not micro-optimizations.
- **Memory**: `tracemalloc`, `memory_profiler`, or the platform's RSS metric; look for unbounded caches, growing lists, and request bodies retained by closures.

### B.4 Measure, change one thing, measure again

A credible performance change:

1. Records the baseline with a fixed dataset and command.
2. Makes **one** change.
3. Re-runs the **same** test.
4. Reports the delta with variance (run 3–5 times; report median and spread).
5. Keeps the change only if it is outside the noise and does not trade a tail for a mean.

### B.5 Checkpoint

- [ ] You can read `tottime` vs `cumtime`.
- [ ] You know when to use `py-spy` instead of `cProfile`.
- [ ] You classify the bottleneck as CPU, I/O, or memory before choosing a fix.
- [ ] Your benchmark is repeatable and reports variance.

---

## Part C — 🟡 The database bottleneck

### C.1 Start with the query, not the ORM

Enable the extension and find the expensive statements. `pg_stat_statements` needs `shared_preload_libraries` to be configured **before** the server starts; check your image/parameters first.

```sql
-- RUN IN: psql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

SELECT
  calls,
  round(total_exec_time::numeric, 1) AS total_ms,
  round(mean_exec_time::numeric, 2) AS mean_ms,
  rows,
  left(query, 80) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 10;
```

**NOT YET RUN** (no database daemon here). `total_exec_time` is the modern column (PostgreSQL 13+); older guides say `total_time`. Read **total** time to find what dominates, and **mean** time to find what is individually slow. A query called 2 million times at 1 ms can matter more than one 800 ms report.

### C.2 `EXPLAIN (ANALYZE, BUFFERS)`

```sql
-- RUN IN: psql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title, status
FROM tasks
WHERE owner_id = '...' AND status = 'todo'
ORDER BY created_at DESC
LIMIT 50;
```

Look for:

- **Seq Scan** on a large table where a filter should be selective.
- **Rows** estimates wildly different from **actual rows** (stale statistics).
- **Nested Loop** with a high loop count (a hidden N+1).
- **Buffers: shared read** high (cache misses), **hit** high but still slow (CPU/row volume).
- **Sort** spilling to disk (`Sort Method: external merge`).

The composite index `(owner_id, status, created_at)` can serve the filter and the order; a single-column index on `owner_id` may still sort. Prove it with the plan, not by adding every possible index.

### C.3 N+1 in the ORM

```python
# BAD: one query for tasks, then one per task for the owner
tasks = (await db.scalars(select(Task))).all()
for task in tasks:
    print(task.owner.email)
```

```python
# GOOD: eager-load the relationship
tasks = (
    await db.scalars(select(Task).options(selectinload(Task.owner)))
).all()
```

Chapter 05 measured the eager-loading change (6 → 2 queries). The symptom in production is familiar: p50 looks fine, p95 climbs with row count, and the database shows thousands of identical small queries.

### C.4 Connection pools

```python
# FILE: app/db/session.py (shape)
engine = create_async_engine(
    settings.async_database_url,
    pool_size=10,
    max_overflow=20,
    pool_timeout=5,
    pool_pre_ping=True,
)
```

Pool math:

```text
api_workers × (pool_size + max_overflow) + worker_processes × pool + admin_headroom
≤ postgres max_connections
```

If four API workers each open 30 connections, that is 120 before the job worker connects. PostgreSQL's default `max_connections` is 100; you will exhaust it and see `remaining connection slots are reserved` or `FATAL: sorry, too many clients already`. The pool is not a performance dial you turn up until latency improves; it is a contract with the database.

Warnings:

- **`pool_pre_ping`** costs a round trip if it pings every checkout; use it for unreliable networks, not blindly at high volume.
- **Pool wait** is a symptom: export `checkedout`/wait time and alert on it.
- **Async pools are per process.** `uvicorn --workers 4` means four pools.
- **PgBouncer** (Chapter 16) lets many app connections share few database connections; it changes the math.

### C.5 Caching is a performance feature with a correctness price

Chapter 10's cache-aside reduces repeated work, but:

- **Measure the hit ratio**; a cache that misses does extra work.
- **Warm vs cold** changes results; declare the state in the report.
- **Invalidation bugs** trade performance for wrong answers.
- **Stampedes** at expiry can create a worse spike than no cache.

### C.6 Checkpoint

- [ ] You found the top statements by total time.
- [ ] You read a plan with actual rows and buffers.
- [ ] You can spot an N+1 from query counts.
- [ ] Pool size is computed from worker count and `max_connections`.
- [ ] Cache state is part of the test method.

---

## Part D — 🟡 Load tests you can trust

### D.1 A trustworthy test needs five things

1. **A realistic journey** — login, list, create, search; not one GET hammered in isolation.
2. **Realistic data** — millions of rows, realistic distributions, not 100 rows.
3. **A clean, isolated environment** — not your laptop running the generator, the server, and the database.
4. **A stated load model** — users (closed) or arrivals per second (open), with think time.
5. **Thresholds tied to an SLO** — p95 < 300 ms and error rate < 1%, or the test fails.

### D.2 Seed a realistic dataset

```python
# FILE: benchmarks/seed_perf.py
import asyncio
import os
from uuid import uuid4

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import Task, User


async def main() -> None:
    engine = create_async_engine(os.environ["DATABASE_URL"])
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async with sessions() as db:
        user = User(
            email=f"perf-{uuid4().hex}@example.com",
            hashed_password="x",
            display_name="Perf User",
            is_verified=True,
            is_active=True,
            role="member",
        )
        db.add(user)
        await db.flush()
        batch: list[Task] = []
        for i in range(50_000):
            batch.append(
                Task(
                    owner_id=user.id,
                    title=f"Perf task {i}",
                    description="seed row for load tests",
                    status="todo",
                )
            )
            if len(batch) == 1000:
                db.add_all(batch)
                await db.flush()
                batch.clear()
        await db.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
```

**NOT YET RUN.** Tune the row count to the machine; the point is that the query plan at 50,000 rows differs from the plan at 100 rows. Use a **separate** database for load tests; never seed production.

### D.3 Locust: a closed user model

```python
# FILE: benchmarks/locustfile.py
import os
import random

from locust import HttpUser, between, task


class TaskUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self) -> None:
        response = self.client.post(
            "/api/v1/auth/login",
            json={
                "email": os.environ["PERF_EMAIL"],
                "password": os.environ["PERF_PASSWORD"],
            },
        )
        response.raise_for_status()
        token = response.json()["access_token"]
        self.client.headers["Authorization"] = f"Bearer {token}"

    @task(5)
    def list_tasks(self) -> None:
        self.client.get("/api/v1/tasks?limit=50")

    @task(2)
    def search(self) -> None:
        term = random.choice(["deploy", "invoice", "report", "task"])
        self.client.get(f"/api/v1/search/tasks?q={term}")

    @task(1)
    def create_task(self) -> None:
        self.client.post(
            "/api/v1/tasks",
            json={"title": f"load-{random.randint(1, 10**9)}"},
        )
```

```bash
# RUN IN: Any shell
PERF_EMAIL=perf@example.com PERF_PASSWORD=... \
  uv run locust -f benchmarks/locustfile.py \
  --headless -u 100 -r 10 -t 3m --host http://localhost:8000
```

**NOT YET RUN.** `-u` is concurrent users, `-r` is users spawned per second, `-t` is duration. The model is **closed**: each user waits `1–3 s` (`wait_time`) for a response before the next request. That is realistic for a human but hides coordinated omission: during a stall, the closed model generates fewer arrivals exactly when real traffic would keep arriving.

### D.4 k6: an open arrival-rate model

```javascript
// FILE: benchmarks/k6.js
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  scenarios: {
    arrivals: {
      executor: "constant-arrival-rate",
      rate: 200,
      timeUnit: "1s",
      duration: "3m",
      preAllocatedVUs: 100,
      maxVUs: 400,
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.01"],
    "http_req_duration{expected_response:true}": ["p(95)<300"],
  },
};

const BASE = __ENV.BASE_URL || "http://localhost:8000";

export default function () {
  const list = http.get(`${BASE}/api/v1/tasks?limit=50`);
  check(list, { "list 200": (r) => r.status === 200 });

  const search = http.get(`${BASE}/api/v1/search/tasks?q=deploy`);
  check(search, { "search 200": (r) => r.status === 200 });

  sleep(1);
}
```

```bash
# RUN IN: Any shell
k6 run benchmarks/k6.js
```

**NOT YET RUN.** The open model sends **200 requests per second regardless of whether the last one finished**, which is how a queue and the true tail appear. `thresholds` make the test **fail** when p95 or errors cross the line; a load test with no threshold is a screenshot.

### D.5 Stress, spike, and soak

| Test | Shape | Question | Pass signal |
|---|---|---|---|
| **Baseline** | steady expected load | what is normal? | SLO met, no errors |
| **Stress** | ramp up until failure | where is the knee? | graceful errors, no data loss |
| **Spike** | sudden 10× for 30 s | can it absorb a burst? | recovery within N seconds |
| **Soak** | expected load for 2–8 h | does it leak or degrade? | flat memory, stable p95 |

A stress test's goal is **not** to pass at the breaking point; it is to learn where and how it breaks, and whether it recovers. A spike tests autoscaling and queueing. A soak catches the leak that a three-minute test cannot: memory, file descriptors, connection leaks, log growth, cache growth.

### D.6 Test hygiene

- **Do not load-test production** without explicit permission and a plan; you can page the on-call or cost money.
- **Run the generator on a different machine** from the server, or at least monitor its CPU. A saturated generator reports the generator's limits.
- **Pin versions and data.** A different dataset invalidates a comparison.
- **Record cache state, seed, and commit SHA** in the report.
- **Repeat runs.** One run is an anecdote; report median and spread over 3–5.
- **Watch the database** during the test, not only the API.

### D.7 Checkpoint

- [ ] The journey, data, and environment are realistic and documented.
- [ ] You can explain closed vs open models and why an open one matters.
- [ ] Thresholds fail the test, not decorate the output.
- [ ] Stress, spike, and soak have distinct goals.

---

## Part E — 🟡 Capacity planning and the report

### E.1 From result to recommendation

Capacity is not "the max rps we saw". It is:

```text
safe capacity = load that meets the SLO with headroom for peaks and failure
```

If the knee is at 600 rps and you want 30% headroom, run at ~420 rps. If one of three instances can fail, size for N−1. If traffic doubles on Black Friday, that is a separate plan.

### E.2 Saturation signals to watch

| Resource | Signal | Bad sign |
|---|---|---|
| API CPU | utilization | > 70% sustained |
| API memory | RSS | climbing during a soak |
| Event loop | lag | p99 rising with no CPU |
| DB pool | checked out / wait | near 100%, wait > 0 |
| PostgreSQL | CPU, disk, locks | high CPU or lock waits |
| Redis | ops, memory, latency | evictions, slow commands |
| Queue | age of oldest pending job | beyond the SLO |
| Network | bandwidth | near link capacity |

### E.3 The before/after report

Write it even for yourself. A template:

```markdown
# FILE: docs/performance/baseline.md
# Performance baseline

- Commit: <sha>
- Date / machine / CPU / RAM / region:
- Dataset: 50,000 tasks, 1,000 users, cache warm
- Load model: k6 constant-arrival-rate 200 rps, 3 minutes, 3 runs

## Results (median of 3)
| Metric | Value |
|---|---|
| Throughput | 198 rps |
| p50 | 42 ms |
| p95 | 410 ms |
| p99 | 980 ms |
| 5xx rate | 0.4% |
| DB pool max checked out | 10 / 10 |
| Oldest job age | 3 s |

## Bottleneck
Pool exhaustion and a missing composite index on (owner_id, status, created_at).

## Change
- Added the composite index (migration ...).
- Raised pool from 10 to 20 per worker with max_connections headroom.

## After (median of 3)
| Metric | Before | After | Delta |
|---|---|---|---|
| p95 | 410 ms | 180 ms | −56% |
| p99 | 980 ms | 340 ms | −65% |
| 5xx | 0.4% | 0.0% | fixed |
| Throughput | 198 rps | 200 rps | capped by test |

## Conclusion
At 200 rps the SLO is met with headroom. The next limit is database CPU at ~400 rps; see capacity.md.
```

The **test is capped at 200 rps**, so a throughput "improvement" would be an artefact; the real gain is latency and errors at a fixed arrival rate. This is exactly the kind of honesty a percentage without context destroys.

### E.4 Cost per request

```text
monthly cost = instances + database + cache + bandwidth + observability
cost per request = monthly cost / monthly requests
```

Use it to answer "is this optimization worth it?" A 30% latency win that doubles infrastructure cost may be a bad trade for an internal admin route and a good one for checkout. Optimize what users and the business value.

### E.5 Project P4 milestone (begins here)

P4 is the scalable multi-tenant SaaS backend. In this chapter, complete its performance milestone:

- [ ] Seed a multi-tenant dataset (at least two tenants, 50k+ rows total).
- [ ] Record a baseline with an SLO and a 3-run median.
- [ ] Identify the top bottleneck with a plan, a profile, or a metric.
- [ ] Make one targeted change and re-measure identically.
- [ ] Write `baseline.md`, `after.md`, and `capacity.md`.
- [ ] State the safe capacity, headroom, and scaling trigger.

Chapters 16 and 20 extend P4 with pooling, replicas, and the full capstone.

### E.6 Checkpoint

- [ ] A capacity number includes headroom and an SLO.
- [ ] Before/after uses identical data, environment, and load.
- [ ] The report names the bottleneck and the next limit.
- [ ] Cost per request is at least estimated.

---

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

**Expected output:** a summary with request counts, failures, and percentiles; `locust-baseline_stats.csv` for the report. **NOT YET RUN** (no stack here).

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

**Expected output:** a threshold table with ✓/✗ and a non-zero exit when p95 exceeds the limit. **NOT YET RUN** (k6 not installed).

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

Deck export: [`book/revision/15-performance-load-testing.tsv`](revision/15-performance-load-testing.tsv).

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
