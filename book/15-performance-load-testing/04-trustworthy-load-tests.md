# 15.4 — Trustworthy Load Tests

Build realistic Locust and k6 scenarios, use valid workload models, and test stress, spike, and soak behavior.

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
            # Generate this with the same password hasher used by the API.
            # Never store a plaintext password or a dummy value such as "x".
            hashed_password=os.environ["PERF_PASSWORD_HASH"],
            display_name="Perf User",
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

**EXECUTED (2026-12-21, PostgreSQL 19.0).** 50,000 tasks were seeded into an isolated `perf_load` database in 31 s; `pg_stats`/`EXPLAIN` showed the expected plan shift at scale. The fields above match the course SQLAlchemy User model. Generate `PERF_PASSWORD_HASH` with the application's configured password hasher if this user will authenticate (the reference Task API uses bcrypt; a verified perf user was created through the app's own hasher). Tune the row count to the machine; the point is that the query plan at 50,000 rows differs from the plan at 100 rows. Use a **separate** database for load tests; never seed production. Evidence: `docs/evidence/chapter-15/performance-report.md`.

### D.3 Locust: a closed user model

```python
# FILE: benchmarks/locustfile.py
import os
import random

from locust import HttpUser, between, task


class TaskUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self) -> None:
        # Obtain a short-lived token for a dedicated, least-privilege perf user
        # using the authentication flow implemented by your Task API.
        self.client.headers["Authorization"] = f"Bearer {os.environ['PERF_TOKEN']}"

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
PERF_TOKEN=... uv run locust -f benchmarks/locustfile.py \
  --headless -u 100 -r 10 -t 3m --host http://localhost:8000
```

**EXECUTED (2026-12-21).** Set `PERF_TOKEN` to a short-lived token for a dedicated test account. Confirm the login/token flow and search route match your Task API; `/api/v1/search/tasks` is an example route, not part of the SQLAlchemy lab. **Contract note:** in the reference Task API, `POST /api/v1/tasks` requires `owner_id` (the authenticated member's UUID); posting only `{"title": ...}` returns `422 validation_error`. Send `owner_id` (or adapt to your API's contract). `-u` is concurrent users, `-r` is users spawned per second, `-t` is duration. The model is **closed**: each user waits `1–3 s` (`wait_time`) for a response before the next request. That is realistic for a human but hides coordinated omission: during a stall, the closed model generates fewer arrivals exactly when real traffic would keep arriving. Observed on the reference API: 50 users/3 m at `127.0.0.1` → 4,126 requests, 0 failures, p95 240 ms. Evidence: `docs/evidence/chapter-15/performance-report.md`.

### D.4 k6: an open arrival-rate model

```javascript
// FILE: benchmarks/k6.js
import http from "k6/http";
import { check } from "k6";

export const options = {
  scenarios: {
    arrivals: {
      executor: "constant-arrival-rate",
      rate: 100, // 100 iterations/s × 2 HTTP calls = 200 requests/s
      timeUnit: "1s",
      duration: "3m",
      preAllocatedVUs: 100,
      maxVUs: 400,
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.01"],
    checks: ["rate>0.99"],
    dropped_iterations: ["count==0"],
    "http_req_duration{expected_response:true}": ["p(95)<300"],
  },
};

const BASE = __ENV.BASE_URL || "http://localhost:8000";
const HEADERS = { Authorization: `Bearer ${__ENV.PERF_TOKEN}` };

export default function () {
  const list = http.get(`${BASE}/api/v1/tasks?limit=50`, { headers: HEADERS });
  check(list, { "list 200": (r) => r.status === 200 });

  const search = http.get(`${BASE}/api/v1/search/tasks?q=deploy`, { headers: HEADERS });
  check(search, { "search 200": (r) => r.status === 200 });
}
```

```bash
# RUN IN: Any shell
PERF_TOKEN=... k6 run benchmarks/k6.js
```

**EXECUTED (2026-12-21).** This iteration makes two HTTP requests, so `rate: 100` means a target of approximately **200 HTTP requests per second** (not 200 iterations). The open model schedules iterations independently of prior completion; if capacity is exhausted, `dropped_iterations` makes the run fail. Set `PERF_TOKEN` to a short-lived token for a dedicated test account and verify the example routes against your API (the reference Task API's create call also needs `owner_id`). `thresholds` make the test **fail** when p95, checks, errors, or dropped iterations cross the line; a load test with no threshold is a screenshot.

Observed on the reference API in a single-host Docker Desktop setup: at 100 iter/s (≈200 req/s) the run **failed** (96.43% failed, 8,340 dropped iterations, p95 24.32 s, exit 99) because the DB pool (10+20) exhausted and the shared host hit 100% CPU; at 10 iter/s the median was 143 ms but p95 was a 4.84 s environment tail (exit 99); deliberately setting `p(95)<1` exited 99, confirming thresholds fail the run. A production-grade test needs a separate generator host and a tuned pool. Evidence: `docs/evidence/chapter-15/performance-report.md`.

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
