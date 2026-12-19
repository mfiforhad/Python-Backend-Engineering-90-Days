# 10 — Caching, Background Jobs & Messaging

> **You are here:** Stage 4 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals.md) → [07 Professional FastAPI](07-professional-fastapi.md) → [08 Auth, Authorization & Security](08-auth-authorization-security.md) → [09 Async Python & Concurrency](09-async-python-concurrency.md) → **10 Caching, Jobs & Messaging** → 10a Real-time: WebSockets & SSE
>
> **Roadmap reference:** [Part 10 — Caching, Background Jobs, and Messaging](../archive/Python-Backend-Engineering-90-Days.md#part-10-caching-background-jobs-and-messaging)
>
> **Tier:** 🟡 Professional · **Time:** 6–9 hours · **Prerequisite chapters:** `03`, `05`, `06`, `07`, `08`, `09`

## What you will build

You will keep the async Task API from Chapter 09 and add the layer that makes it survive real traffic:

```text
task-api/
├── compose.yaml                         # NEW: PostgreSQL 19 + Redis 7
├── app/
│   ├── api/
│   │   ├── deps.py                      # NEW: Redis rate-limit dependency
│   │   └── v1/
│   │       └── tasks.py                 # stats cache, cache invalidation, durable import
│   ├── core/
│   │   ├── cache.py                     # NEW: fail-open JSON cache
│   │   └── config.py                    # Redis, cache, retry, rate-limit settings
│   ├── models/
│   │   ├── job.py                       # payload, attempts, run_after, locks, finished_at
│   │   └── outbox.py                    # NEW: transactional outbox with lease + dead state
│   ├── schemas/
│   │   ├── job.py                       # attempts / max_attempts
│   │   └── task.py                      # TaskStats
│   ├── services/
│   │   ├── jobs.py                      # validated, resumable import; stats invalidation
│   │   ├── queue.py                     # NEW: enqueue/claim with SKIP LOCKED; outbox lease
│   │   └── rate_limit.py                # NEW: Redis fixed-window limiter (Exercise 6: token bucket)
│   └── worker.py                        # NEW: queue + outbox relay process
├── migrations/versions/
│   └── 91c2ab7d4e10_add_durable_queue_and_outbox.py
└── tests/
    └── test_caching_jobs.py             # NEW: cache, import invalidation, resume, dead letter, outbox lease, 429
```

Two existing paths change shape:

| Method | Path | Before | After |
|---|---|---|---|
| `GET` | `/api/v1/tasks/stats` | did not exist | cached counts by status |
| `POST` | `/api/v1/tasks/import` | in-process `BackgroundTasks` | durable `jobs` row + separate worker |

`POST /tasks/import` still returns `202 Accepted`. The difference is that the work now survives a restart, gets retried, and can be inspected after the request is gone.

By the end you will:

- Explain the difference between a cache, a job queue, and a message bus.
- Add Redis with Docker Compose and cache an endpoint with a TTL and invalidation.
- Understand cache-aside, read-through, write-through, write-behind, warming, stampedes, hot keys, and fail-open behaviour.
- Replace `BackgroundTasks` with a durable PostgreSQL queue using `FOR UPDATE SKIP LOCKED`.
- Make a retried job idempotent by committing progress with the work.
- Add exponential backoff, a visibility timeout, and a dead-letter state.
- Write an event with the business transaction using the transactional outbox pattern.
- Enforce a shared rate limit with Redis and return `429` plus `Retry-After`.
- Add a token bucket for bursty traffic.
- Compare Celery, a PostgreSQL queue, and Kafka, and choose deliberately.
- Practice with six hint-ladder exercises and a tested suite.

## Why it matters

Picture a busy restaurant with four roles:

- The **host** keeps a small board of table counts. Reading the board is instant; walking to the dining room to count every table is slow. That board is a **cache**.
- The **expediter** clips each order to a rail. Cooks take tickets from the rail. If the expediter shouted orders across the room, a dropped sentence would be lost. The rail is a **job queue**.
- The **cashier** writes a receipt and records the sale in the ledger in the same motion. If the receipt drawer jammed, the sale would still be in the ledger so it can be reprinted later. That is an **outbox**.
- The **doorman** lets people in at a steady rate so the kitchen is not overwhelmed. That is a **rate limiter**.

Chapter 09 made one worker juggle many waits. That is about *latency*. This chapter is about *durability and load*:

- A cache reduces repeated work but introduces **staleness**.
- A queue moves work out of the request but introduces **retries and duplicates**.
- An outbox makes a side effect reliable but introduces **eventual delivery**.
- A rate limiter protects the system but introduces a **new failure mode** (rejecting legitimate bursts).

> **The central rule:** any work that must survive a crash belongs in durable storage, and any consumer that can run twice must be idempotent.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Cache** | A fast copy of slower data | task counts in Redis |
| **Cache-aside** | Read cache, miss, load source, write back | `GET /tasks/stats` |
| **TTL** | Time-to-live; the cache entry expires | 30 seconds |
| **Invalidation** | Removing or updating stale entries on a write | delete stats key |
| **Read-through** | The cache library loads the source on a miss | transparent cache layer |
| **Write-through** | Write the cache and source before returning | user write updates both |
| **Write-behind** | Write the cache now, flush the source later | fast writes, delayed persistence |
| **Cache warming** | Preload hot keys before traffic arrives | load stats after deploy |
| **Refresh-ahead** | Refresh a key before it expires | background refresh |
| **Stampede** | Many misses rebuild the same value at once | cache expires under load |
| **Hot key** | One key receives most of the traffic | global stats |
| **Fail-open** | A cache failure does not fail the request | Redis down → query DB |
| **Queue** | Durable list of work to do later | `jobs` table |
| **Producer / consumer** | Writer of work / processor of work | API / worker |
| **Job** | One unit of queued work | `task_import` |
| **Worker** | Long-running process that claims and runs jobs | `python -m app.worker` |
| **`SKIP LOCKED`** | Skip rows another transaction already locked | two workers, two jobs |
| **Lease / visibility timeout** | How long a claimed job is considered owned | 300 seconds |
| **At-least-once** | Delivery can happen more than once | retry after a crash |
| **Exactly-once processing** | At-least-once delivery plus deduplication or idempotency | one row per event ID |
| **Idempotent** | Repeating the work has the same effect | resume from `processed` |
| **Retry** | Attempt again after a failure | attempt 2 of 5 |
| **Backoff** | Waiting longer between retries | 2s, 4s, 8s, … |
| **Jitter** | Random spread added to backoff | 2.0–2.5s |
| **Dead letter** | Terminal state for an unprocessable job | `status = dead` |
| **Outbox** | Table of events written in the business transaction | `outbox_events` |
| **Relay** | Process that reads the outbox and delivers events | worker loop |
| **Dual write** | Writing to two systems without one transaction | DB + email |
| **Rate limit** | Cap on requests per key per window | 10 imports/minute |
| **Fixed window** | Counter resets on a time boundary | 12:00:00–12:00:59 |
| **Sliding window** | Trailing window using timestamps | last 60 seconds |
| **Token bucket** | Refilling allowance for bursts | 10 tokens, +1/second |
| **Broker** | Delivery system between producers and consumers | Redis, SQS, Kafka |
| **Celery** | Python task framework with brokers and workers | `celery -A tasks worker` |
| **Eventual consistency** | Replicas agree later, not instantly | cache is briefly stale |

## Analogies

**A cache is a sticky note.** You copy the answer from the filing cabinet to a note on the monitor. Reading is instant; the note can be out of date. A TTL is "throw the note away after 30 seconds"; invalidation is "crumple the note the moment the filing cabinet changes."

**A durable queue is a ticket rail.** Requests do not cook. They clip a ticket and return. A worker takes one ticket at a time. `SKIP LOCKED` means two cooks do not grab the same ticket.

**The outbox is a receipt drawer reconciled with the ledger.** The sale and the receipt record are one transaction. A clerk (the relay) later hands receipts to the delivery driver. The drawer can be replayed; the ledger is the truth.

**A rate limiter is a bouncer with a clicker.** The club can hold 10 people per minute. The clicker is shared by every door (process). An in-process clicker only counts one door, which is why multi-worker apps need Redis.

**Retries are knocking again.** If nobody answers, wait a little longer before the next knock. If the door is still unanswered after five tries, leave a note and move on (dead letter).

## Before you start

You need:

- The `task-api` project at the Chapter 09 state, with PostgreSQL 19 on `localhost:5433`.
- Docker Desktop running (Redis and, if needed, PostgreSQL).
- Git Bash or WSL2 Bash for the commands in this chapter.

Check the baseline:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv run pytest -q
```

Expected:

```text
41 passed, 1 warning
```

Add the runtime pieces:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv add "redis[hiredis]>=6.0"
uv add --dev "fakeredis>=2.30"
```

Verified versions:

| Package | Verified version |
|---|---|
| Python | 3.12.14 |
| SQLAlchemy | 2.1.9 |
| FastAPI | 0.165.0 |
| asyncpg | 0.32.0 |
| redis-py | 8.2.0 |
| hiredis | 3.5.0 |
| Redis server | 7.4.11 |
| Celery (comparison lab) | 5.7.0 |
| PostgreSQL | 19 |

> **Port 6379 already in use?** A native Redis or another project may own it. Start the lab on 6380 with `REDIS_PORT=6380 docker compose up -d redis` and set `REDIS_URL=redis://localhost:6380/0` for every command in this chapter. The code does not change; only the URL does.

### Shell audit

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv run python -c "import redis, fakeredis; print('redis', redis.__version__)"
docker version --format '{{.Server.Version}}'
docker ps --format '{{.Names}} {{.Ports}}'
```

Expected shape:

```text
redis 8.2.0
29.8.2
task-api-redis-1 0.0.0.0:6379->6379/tcp
```

If you have not started Redis yet, the `docker ps` line is empty. You will start it in Part B.

## Part A — The mental model: cache, queue, and bus

### A.1 Three problems that look similar

Caching, jobs, and messaging all move data or work away from the request, but they solve different problems:

| Problem | Tool | Question it answers |
|---|---|---|
| Repeated reads are slow | cache | "Can I reuse this answer?" |
| Work is slow or unreliable | durable queue | "Can I do this later, exactly once-ish?" |
| A side effect must not be lost | outbox / broker | "Can another system learn about this reliably?" |

A typical request flows through all three:

```mermaid
flowchart LR
    Client --> API
    API -->|cache-aside| Redis[(Redis)]
    API -->|write business row + job| PG[(PostgreSQL)]
    Worker -->|claim job SKIP LOCKED| PG
    Worker -->|write outbox event| PG
    Relay -->|claim outbox event| PG
    Relay -->|deliver| Consumer[Email / webhook / report]
```

The API never does the slow work. It writes a durable row and returns. A separate process (possibly on another machine) does the work.

### A.2 Why `BackgroundTasks` is not a job queue

Chapter 09 started the import like this:

```python
background_tasks.add_task(run_import_job, job.id, ...)
return JobAccepted(...)
```

That is convenient, but it is **in-process**:

- If the process crashes after returning `202`, the work is gone.
- If the work fails, nothing retries it.
- If you run four API workers, each has its own in-memory tasks; you cannot see the whole queue.
- You cannot pause, drain, or inspect the work from outside the process.
- A deploy kills every running import.

`BackgroundTasks` is fine for a best-effort side effect (a log line, a metrics ping). It is not fine for work a user expects to finish.

### A.3 At-least-once delivery is the default

Distributed systems rarely give you "exactly once." They give you **at-least-once**:

1. A worker claims a job.
2. It finishes the work.
3. The process dies before marking the job done.
4. Another worker claims the job again.

The work runs twice. The fix is not to avoid retries; it is to make the work **idempotent**:

- Insert with a natural key that makes duplicates impossible.
- Or record progress in the same transaction as the work, so a retry resumes instead of repeating.
- Or make the side effect safe to repeat (a `PUT` to an idempotent endpoint).

This chapter uses the second option for imports and the third for outbox delivery.

Exactly-once **delivery** is generally not available across a network. What systems call exactly-once **processing** is at-least-once delivery plus a deduplication key or an idempotent consumer. Do not build a design that depends on the broker delivering a message only once.

### Checkpoint A

- [ ] You can name the three problems and the tool for each.
- [ ] You can explain why `BackgroundTasks` loses work on restart.
- [ ] You can explain why at-least-once implies idempotent consumers.

### Active recall — Part A

1. What does a cache reduce?
2. What does a queue make durable?
3. Why is `BackgroundTasks` not durable?
4. What does "at-least-once" mean?
5. What is an idempotent consumer?

### Production considerations — Part A

- Do not put slow work in the request path just because it is easy.
- Treat every queue as at-least-once unless the broker proves otherwise.
- Record the queue's health (depth, age of oldest job, dead-letter count).

### Security notes — Part A

- A queue is executable input. Validate the payload before acting.
- Do not put secrets in job payloads; store a reference instead.
- A cache can leak data across tenants if keys omit the tenant.

## Part B — Add Redis and cache the stats endpoint

### B.1 Start Redis with Compose

Create `projects/backend-journey/task-api/compose.yaml`:

```yaml
services:
  db:
    image: postgres:19
    environment:
      POSTGRES_DB: app
      POSTGRES_USER: app
      POSTGRES_PASSWORD: app
    ports:
      - "5433:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U app -d app"]
      interval: 5s
      timeout: 3s
      retries: 10

  redis:
    image: redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]
    ports:
      - "${REDIS_PORT:-6379}:6379"
    volumes:
      - redisdata:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 10

volumes:
  pgdata:
  redisdata:
```

If you already have PostgreSQL on 5433 from earlier chapters, start only Redis:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
docker compose up -d redis
docker compose ps redis
```

Expected:

```text
NAME               IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
task-api-redis-1   redis:7-alpine   "docker-entrypoint.s…"   redis     4 seconds ago   Up 4 seconds (healthy)   0.0.0.0:6379->6379/tcp
```

Verify the server:

```bash
# RUN IN: Git Bash / WSL2 Bash
docker exec task-api-redis-1 redis-server --version
docker exec task-api-redis-1 redis-cli ping
```

Expected:

```text
Redis server v=7.4.11 sha=00000000:0 malloc=jemalloc-5.3.0 bits=64 build=4060...
PONG
```

`--appendonly yes` turns on the append-only file, so Redis can replay its data after a restart. That is useful for a lab, but a cache does not need to be durable: if you lose it, the database can rebuild it.

### B.2 Add settings

Add the new settings to `app/core/config.py`:

```python
# app/core/config.py (excerpt)
redis_url: str = "redis://localhost:6379/0"
cache_enabled: bool = True
cache_ttl_seconds: int = 30
rate_limit_enabled: bool = True
import_rate_limit_per_minute: int = 10

# Worker settings used in Parts C and D.
job_step_delay_seconds: float = 0.05
job_max_attempts: int = 5
job_retry_backoff_seconds: float = 2.0
worker_poll_interval_seconds: float = 1.0
worker_stale_after_seconds: int = 300
```

And mirror them in `.env.example`:

```text
REDIS_URL=redis://localhost:6379/0
CACHE_ENABLED=true
CACHE_TTL_SECONDS=30
RATE_LIMIT_ENABLED=true
IMPORT_RATE_LIMIT_PER_MINUTE=10
JOB_STEP_DELAY_SECONDS=0.05
JOB_MAX_ATTEMPTS=5
JOB_RETRY_BACKOFF_SECONDS=2.0
WORKER_POLL_INTERVAL_SECONDS=1.0
WORKER_STALE_AFTER_SECONDS=300
```

Why settings instead of constants? You will want to disable the cache in a test, shorten the TTL in development, and raise the rate limit for a load test without editing code. `JOB_STEP_DELAY_SECONDS` is a lab-only pause between imported rows so you can watch progress; set it to `0` in tests and production workers.

### B.3 A fail-open cache wrapper

Create `app/core/cache.py`:

```python
# app/core/cache.py
import json
import logging
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger("app.cache")


class Cache:
    """Small JSON cache with a deliberate fail-open policy."""

    def __init__(self, client: Redis) -> None:
        self._client = client

    async def get_json(self, key: str) -> Any | None:
        try:
            raw = await self._client.get(key)
        except RedisError:
            logger.warning("cache get failed", extra={"key": key}, exc_info=True)
            return None
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("cache value is not valid json", extra={"key": key})
            return None

    async def set_json(self, key: str, value: Any, ttl_seconds: int) -> None:
        try:
            await self._client.set(key, json.dumps(value), ex=ttl_seconds)
        except RedisError:
            logger.warning("cache set failed", extra={"key": key}, exc_info=True)

    async def delete(self, *keys: str) -> None:
        if not keys:
            return
        try:
            await self._client.delete(*keys)
        except RedisError:
            logger.warning("cache delete failed", extra={"keys": list(keys)}, exc_info=True)

    async def close(self) -> None:
        await self._client.aclose()
```

Three design choices matter:

1. **Fail-open.** `RedisError` is caught and logged; the request still reaches the database. A cache outage must not become an API outage.
2. **JSON at the boundary.** Redis stores strings. Encoding in one place keeps route code free of `json.loads` noise.
3. **Small surface.** `get_json`, `set_json`, `delete`, `close` are enough for this chapter. Add `increment`, `setnx`, or `eval` only when a feature needs them.

In `app/main.py`, create the client during startup and close it during shutdown:

```python
# app/main.py (lifespan excerpt)
from redis.asyncio import Redis

redis = Redis.from_url(settings.redis_url, decode_responses=True)
app.state.redis = redis
app.state.cache = Cache(redis)
...
yield
await app.state.cache.close()
```

`decode_responses=True` makes redis-py return `str` instead of `bytes`, matching the JSON wrapper.

### B.4 Cache-aside on a stats endpoint

A task list is a poor first cache: the key must include pagination, filters, and sort order. Start with a small, expensive summary instead.

Add `TaskStats` to `app/schemas/task.py`:

```python
class TaskStats(BaseModel):
    total: int
    by_status: dict[str, int]
```

Add the route to `app/api/v1/tasks.py`, **before** the `/{task_id}` route:

```python
@router.get("/stats", response_model=TaskStats, summary="Task counts by status (cached)")
async def task_stats(
    request: Request, db: DbSession, current_user: CurrentUser
) -> TaskStats:
    owner_scope = None if is_admin(current_user.role) else current_user.id
    scope = "all" if owner_scope is None else str(owner_scope)
    key = f"tasks:stats:{scope}"
    cache = request.app.state.cache

    if request.app.state.settings.cache_enabled:
        cached = await cache.get_json(key)
        if cached is not None:
            return TaskStats.model_validate(cached)

    conditions: list[ColumnElement[bool]] = [Task.deleted_at.is_(None)]
    if owner_scope is not None:
        conditions.append(Task.owner_id == owner_scope)
    rows = (
        await db.execute(
            select(Task.status, func.count()).where(*conditions).group_by(Task.status)
        )
    ).all()
    by_status = {status: count for status, count in rows}
    stats = TaskStats(total=sum(by_status.values()), by_status=by_status)

    if request.app.state.settings.cache_enabled:
        await cache.set_json(
            key,
            stats.model_dump(),
            ttl_seconds=request.app.state.settings.cache_ttl_seconds,
        )
    return stats
```

Route order matters. FastAPI matches in declaration order. If `/{task_id}` comes first, `/stats` is parsed as a UUID and returns `422`.

Why include the user in the key? An administrator sees every task; a member sees only their own. A shared key would show an admin's totals to a member. Cache keys are part of authorization.

### B.5 Invalidate on every write

A TTL alone is not enough for a dashboard: users expect their own write to appear immediately. Add a small helper:

```python
async def _invalidate_stats(request: Request, *owner_ids: UUID | None) -> None:
    if not request.app.state.settings.cache_enabled:
        return
    keys = ["tasks:stats:all"]
    keys.extend(f"tasks:stats:{owner_id}" for owner_id in owner_ids if owner_id is not None)
    await request.app.state.cache.delete(*keys)
```

Call it after the database commit in create, bulk create, update, and delete. The admin `all` key is invalidated on every write because any user's task changes the global totals.

Imports are different: the request only enqueues work. It does not create tasks, so invalidating at enqueue time would only cache the old count again. The worker invalidates the stats keys **when the import finishes** (C.5). Until then, the dashboard shows the last completed state, which is the honest meaning of an asynchronous import.

Two subtleties:

- **Delete after commit, not before.** If you delete first and the commit fails, you only cause a miss. If you update the cache first and the commit fails, you serve data that never existed. Deleting is the safe default.
- **A race still exists.** A reader can miss, query the old value, and write it back after a writer deletes. For a 30-second stats board this is acceptable. If it is not, use a version key or short-lived locks (see Production considerations). The same rule applies to asynchronous writes: either invalidate from the worker or accept bounded staleness.

### B.6 Run it

Start the API. The stats cache needs no schema change; `alembic upgrade head` is a no-op if the Chapter 09 migration is already applied:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

The cache is empty, so the first request computes:

```text
GET /api/v1/tasks/stats
{"total":0,"by_status":{}}
```

Check the TTL in Redis:

```bash
# RUN IN: Git Bash / WSL2 Bash
docker exec task-api-redis-1 redis-cli TTL tasks:stats:all
```

If you are signed in as a member rather than an admin, replace `all` with your user ID: `tasks:stats:<your-user-id>`. Expected:

```text
29
```

Now create a task and ask again:

```text
POST /api/v1/tasks
{"owner_id":"<uuid>","title":"Cache me"}

GET /api/v1/tasks/stats
{"total":1,"by_status":{"todo":1}}
```

The write deleted the key, so the second request recomputed. If you had skipped invalidation, the board could show `0` for up to 30 seconds.

### B.7 Expected output

```text
$ curl -s .../tasks/stats
{"total":0,"by_status":{}}

$ docker exec task-api-redis-1 redis-cli TTL tasks:stats:all
29

$ curl -s -X POST .../tasks -d '{"owner_id":"...","title":"Cache me"}'
201 Created

$ curl -s .../tasks/stats
{"total":1,"by_status":{"todo":1}}
```

### B.8 Other caching patterns

Cache-aside is the default because it keeps the cache out of the write path and fails open. The other patterns trade a different cost:

| Pattern | Flow | Trade-off | Use when |
|---|---|---|---|
| **Cache-aside** | Read cache; on miss load source and write back | A miss costs a source read; stale until TTL | General reads, summaries, dashboards |
| **Read-through** | A cache library loads the source on a miss | Less route code; less control over the query | You already have a cache abstraction |
| **Write-through** | Write cache and source before returning | Slower writes; simpler consistency | Reads must see a write immediately |
| **Write-behind** | Write cache now, flush source asynchronously | Fast writes; data loss if the cache dies | Metrics, counters, tolerant data |
| **Cache warming** | Preload hot keys after a deploy | Extra startup work; keys can still go cold | Stable hot keys, expensive first reads |
| **Refresh-ahead** | Refresh a key before it expires | Background work; complexity | Very hot keys with a predictable TTL |

Two rules keep these patterns honest:

- **The source of truth never moves into the cache.** Write-behind is only safe for data you can rebuild or lose.
- **Every pattern still needs invalidation or a TTL.** A write-through cache can be correct for one key and stale for a joined summary.

This chapter keeps cache-aside for stats. If you add a per-task read cache in Exercise 1, use delete-after-commit invalidation: it is the easiest pattern to reason about.

### Checkpoint B

- [ ] `docker compose ps redis` shows healthy.
- [ ] The first stats request returns `200`.
- [ ] `TTL tasks:stats:all` is positive.
- [ ] Creating a task invalidates the key and the next stats response is fresh.
- [ ] A completed import invalidates the key through the worker.
- [ ] Stopping Redis leaves the API working (slower, with warnings).

### Active recall — Part B

1. What does cache-aside do on a miss?
2. Why is `decode_responses=True` useful?
3. Why does the cache fail open?
4. Why is the user or tenant part of the cache key?
5. Why delete the key instead of updating it after a write?

### Production considerations — Part B

- **Stampede:** when a hot key expires, many requests rebuild it at once. Add a short lock (`SET key value NX EX 5`) or serve stale data while one worker refreshes.
- **Hot keys:** a global stats key concentrates load on one Redis shard. Split by tenant or cache a coarser value.
- **Consistency:** a TTL bounds staleness; invalidation reduces it. Do not promise strong consistency from a cache.
- **Eviction:** set `maxmemory` and `maxmemory-policy allkeys-lru` so a cache cannot exhaust the host.
- **Observability:** count hits, misses, and errors. A cache that is always missing is just overhead.

### Security notes — Part B

- Never cache secrets, tokens, or full user records.
- Include the tenant or user in every key; a shared key is a data leak.
- Treat cached JSON as untrusted on read: validate it with the Pydantic model.
- Use a Redis password and TLS when Redis is not on a private network.

## Part C — A durable job queue with `SKIP LOCKED`

### C.1 Extend the job table

The Chapter 07 `jobs` table recorded status but had no payload or claim columns. Add them in `app/models/job.py`:

```python
payload: Mapped[dict | None] = mapped_column(JSON)
attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
max_attempts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
run_after: Mapped[datetime] = mapped_column(
    DateTime(timezone=True), server_default=func.now(), nullable=False
)
locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
locked_by: Mapped[str | None] = mapped_column(String(100))
finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

Add a claim index:

```python
__table_args__ = (
    Index("ix_jobs_claim", "status", "run_after", "created_at"),
)
```

Create the migration:

```python
# migrations/versions/91c2ab7d4e10_add_durable_queue_and_outbox.py (upgrade excerpt)
op.add_column("jobs", sa.Column("payload", sa.JSON(), nullable=True))
op.add_column("jobs", sa.Column("attempts", sa.Integer(), server_default="0", nullable=False))
op.add_column("jobs", sa.Column("max_attempts", sa.Integer(), server_default="5", nullable=False))
op.add_column(
    "jobs",
    sa.Column(
        "run_after",
        sa.DateTime(timezone=True),
        server_default=sa.text("now()"),
        nullable=False,
    ),
)
op.add_column("jobs", sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True))
op.add_column("jobs", sa.Column("locked_by", sa.String(length=100), nullable=True))
op.add_column("jobs", sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True))
op.create_index("ix_jobs_claim", "jobs", ["status", "run_after", "created_at"])
```

What each column buys you:

| Column | Purpose |
|---|---|
| `payload` | Everything the worker needs, without joining the request |
| `attempts` / `max_attempts` | Retry budget |
| `run_after` | Delayed retry and scheduling |
| `locked_at` / `locked_by` | Who owns the job and when the lease started |
| `finished_at` | Terminal timestamp for reports |
| `ix_jobs_claim` | Makes "next due job" cheap |

Run it:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run alembic upgrade head
uv run alembic downgrade -1
uv run alembic upgrade head
uv run alembic current
```

Expected:

```text
91c2ab7d4e10 (head)
```

### C.2 Enqueue instead of spawn

Replace the `BackgroundTasks` call in `POST /tasks/import` with an enqueue:

```python
# app/api/v1/tasks.py (import route excerpt)
from app.services.queue import enqueue_job

job = await enqueue_job(
    db,
    kind="task_import",
    owner_id=owner_id,
    payload={"titles": payload.titles},
    total=len(payload.titles),
    max_attempts=settings.job_max_attempts,
)
return JobAccepted(
    job_id=job.id,
    status="queued",
    status_url=f"/api/v1/jobs/{job.id}",
)
```

The request now does one `INSERT` and returns. No task creation happens inside the request, so a slow import cannot hold a connection or a worker.

### C.3 Claim with `FOR UPDATE SKIP LOCKED`

Create `app/services/queue.py`:

```python
# app/services/queue.py (claim excerpt)
async def claim_job(db: AsyncSession, worker_id: str) -> Job | None:
    stmt = (
        select(Job)
        .where(Job.status == "queued", Job.run_after <= func.now())
        .order_by(Job.run_after, Job.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        return None
    job.status = "running"
    job.locked_by = worker_id
    job.locked_at = now()
    job.attempts += 1
    await db.commit()
    await db.refresh(job)
    return job
```

Why not `SELECT ... LIMIT 1` and then `UPDATE`?

- Two workers can select the same row, then both mark it running. The job runs twice concurrently.
- `FOR UPDATE` takes a row lock, so the second worker waits. Waiting is wasted time.
- `SKIP LOCKED` tells the second worker to ignore the locked row and take the next one.

```mermaid
sequenceDiagram
    participant W1 as Worker 1
    participant W2 as Worker 2
    participant DB as jobs table
    W1->>DB: SELECT ... FOR UPDATE SKIP LOCKED
    DB-->>W1: row A (locked)
    W2->>DB: SELECT ... FOR UPDATE SKIP LOCKED
    DB-->>W2: row B (A skipped)
    W1->>DB: COMMIT (A running)
    W2->>DB: COMMIT (B running)
```

The lock lives only until the transaction commits. The durable ownership record is `status = running`, `locked_by`, and `locked_at`.

### C.4 The worker loop

Create `app/worker.py`. The important parts:

```python
# app/worker.py (excerpt)
async def run_one_job(session_factory, settings, worker_id, cache=None) -> bool:
    async with session_factory() as db:
        job = await claim_job(db, worker_id)
        if job is None:
            return False
        job_id = job.id

    try:
        async with session_factory() as db:
            claimed = await db.get(Job, job_id)
            if claimed is None:
                return False
            result = await execute_job(claimed.kind)(claimed, db, settings, cache)
        async with session_factory() as db:
            await complete_job(db, job_id, result)
    except Exception as exc:
        async with session_factory() as db:
            await fail_job(db, job_id, exc, settings)
    return True
```

`execute_job` is a small allowlist. A kind that is not in the table is a bug or an attack, so it raises instead of guessing:

```python
# app/services/jobs.py (excerpt)
def execute_job(kind: str):
    if kind == "task_import":
        return run_import_job
    raise ValueError(f"unknown job kind: {kind}")
```

The `cache` argument is the worker's own Redis cache. Parts B and C use it to invalidate the stats keys after an import finishes.

Each step opens its own short session:

1. Claim and commit the lock.
2. Run the work in a session that is not holding the claim transaction.
3. Mark success or failure in a third transaction.

If the process dies during step 2, the row stays `running` with an old `locked_at`. On startup, `recover_stale_jobs` resets rows older than `WORKER_STALE_AFTER_SECONDS` back to `queued`:

```python
# app/services/queue.py (excerpt)
async def recover_stale_jobs(db: AsyncSession, stale_after_seconds: int) -> int:
    cutoff = now() - timedelta(seconds=stale_after_seconds)
    result = await db.execute(
        update(Job)
        .where(Job.status == "running", Job.locked_at < cutoff)
        .values(status="queued", locked_by=None, locked_at=None, run_after=func.now())
    )
    await db.commit()
    return cast(CursorResult, result).rowcount or 0
```

`cast` comes from `typing`; `CursorResult` comes from `sqlalchemy.engine`. It tells the type checker what async SQLAlchemy returns for `UPDATE`.

The lease is a guess. If a job legitimately takes longer than the stale threshold, a second worker can claim it while the first is still running. Set the threshold above your slowest job, or renew the lease with a heartbeat.

Run the worker:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv run python -m app.worker --once
uv run python -m app.worker
```

`--once` drains the current queue and exits, which is useful in tests and cron. Without it, the worker polls forever.

### C.5 Commit progress with the work

An import creates many tasks. If task 7 fails, you do not want to recreate tasks 1–6 on retry. Put the progress counter in the same transaction as each created task:

```python
# app/services/jobs.py (core loop)
payload = job.payload or {}
titles = list(payload.get("titles", []))
if len(titles) != job.total:
    raise ValueError("job payload does not match the recorded total")
if job.owner_id is None:
    raise ValueError("import job has no owner")

skipped = job.processed
for index in range(skipped, len(titles)):
    db.add(Task(owner_id=job.owner_id, title=titles[index]))
    job.processed = index + 1
    await db.commit()
    await asyncio.sleep(settings.job_step_delay_seconds)

if cache is not None:
    await invalidate_task_stats(cache, job.owner_id)
return {"created": len(titles) - skipped, "skipped": skipped}
```

`invalidate_task_stats` is the cache-level helper from `app/core/cache.py`; the request routes in B.5 use `_invalidate_stats` for the same keys. The validation is what turns a malformed row into a retry and then a dead letter instead of a silent partial import. Two rows change in one commit: the new task and `jobs.processed`. There is no window where the task exists but the counter does not. A retry starts at `job.processed` and skips the work that already happened.

This is why the job result includes `skipped`. It makes the guarantee visible:

```text
{"created":1,"skipped":2}
```

The transaction is the unit of progress. If you instead committed all tasks at the end, a failure would roll everything back and a retry would start over (safe but wasteful). If you committed the task and updated the counter in a second transaction, a crash between them would duplicate work (unsafe). One transaction per item gives you resumability.

### C.6 Retries, backoff, and dead letter

When a job raises, `fail_job` decides the next state:

```python
# app/worker.py (excerpt)
job.error = str(exc)[:2000]
job.locked_at = None
job.locked_by = None
if job.attempts >= job.max_attempts:
    job.status = "dead"
    job.finished_at = now()
else:
    delay = backoff_seconds(settings.job_retry_backoff_seconds, job.attempts)
    job.status = "queued"
    job.run_after = now() + timedelta(seconds=delay)
```

```python
# app/services/queue.py (excerpt)
MAX_BACKOFF_SECONDS = 300

def backoff_seconds(base: float, attempts: int) -> float:
    return min(MAX_BACKOFF_SECONDS, base * (2 ** max(0, attempts - 1)))
```

With `JOB_RETRY_BACKOFF_SECONDS=2`, the delays are 2, 4, 8, 16, 32, … capped at 300 seconds. The cap prevents a long outage from scheduling a retry hours later.

Two production refinements:

- **Jitter:** add `random.uniform(0, 1)` seconds so thousands of jobs do not retry at the same instant.
- **Error classes:** retry timeouts, connection errors, and `503`s. Do not retry a validation error; send it straight to `dead`.

A dead job is not deleted. It is evidence. Query it, fix the data or code, then requeue manually:

```sql
-- RUN IN: psql
UPDATE jobs
SET status = 'queued',
    attempts = 0,
    run_after = now(),
    locked_at = NULL,
    locked_by = NULL,
    finished_at = NULL,
    error = NULL
WHERE id = '<job-id>';
```

Keep `processed` so the retry resumes. If you want a full replay, reset `processed = 0` **and** remove the tasks the previous run created, or you will duplicate them.

### C.7 Run it

Queue an import:

```bash
# RUN IN: Git Bash / WSL2 Bash
curl -s -X POST http://127.0.0.1:8000/api/v1/tasks/import \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"owner_id":"<uuid>","titles":["Durable A","Durable B","Durable C"]}'
```

Expected:

```json
{"job_id":"9ea4f4ba-...","status":"queued","status_url":"/api/v1/jobs/9ea4f4ba-..."}
```

Before the worker runs, the job stays queued. That is the point: the request is done, the work is durable.

Drain it:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run python -m app.worker --once
```

Expected log shape:

```text
{"level": "INFO", "logger": "app.worker", "message": "outbox delivered", ...}
{"level": "INFO", "logger": "app.worker", "message": "worker drained", ..., "processed": 1}
```

Check the job:

```json
{
  "id": "9ea4f4ba-...",
  "status": "succeeded",
  "total": 3,
  "processed": 3,
  "attempts": 1,
  "max_attempts": 5,
  "result": {"created": 3, "skipped": 0}
}
```

Force a dead letter by inserting a job whose payload does not match `total`:

```sql
-- RUN IN: psql
INSERT INTO jobs (id, owner_id, kind, status, payload, total, processed, attempts, max_attempts, run_after)
VALUES (gen_random_uuid(), '<uuid>', 'task_import', 'queued', '{"titles":["Only one"]}', 2, 0, 0, 2, now());
```

Run the worker twice (the second run after the backoff):

```text
{"level": "WARNING", "logger": "app.worker", "message": "job will retry", "attempt": 1, "delay": 2.0}
{"level": "ERROR", "logger": "app.worker", "message": "job moved to dead letter", ...}
```

```text
 status | attempts | max_attempts |                  error
--------+----------+--------------+-----------------------------------------
 dead   |        2 |            2 | job payload does not match the recorded total
```

### Checkpoint C

- [ ] `POST /tasks/import` writes a `queued` row and returns `202`.
- [ ] No task is created until the worker runs.
- [ ] Two workers can run without claiming the same job.
- [ ] A crashed job is recovered after the stale threshold.
- [ ] A job that keeps failing ends in `dead`, not `running`.
- [ ] A resumed job reports `created` and `skipped`.

### Active recall — Part C

1. What does `SKIP LOCKED` prevent?
2. Why commit the claim before doing the work?
3. What is a visibility timeout?
4. Why is `processed` updated in the same transaction as each task?
5. What is the difference between `queued`, `running`, `succeeded`, and `dead`?
6. Why cap the backoff?
7. Why add jitter?
8. Why is a dead job kept instead of deleted?

### Production considerations — Part C

- **Throughput:** workers are independent; add more processes to drain faster.
- **Isolation:** run workers separately from the API so a CPU-heavy job does not starve requests.
- **Polling:** a 1-second poll is fine at low volume. At high volume, use `LISTEN/NOTIFY` or a broker to wake workers.
- **Metrics:** queue depth, age of the oldest due job, retries, dead letters, and job duration.
- **Shutdown:** finish the current item, stop claiming, then exit. Do not kill a worker mid-transaction.
- **Retention:** archive `succeeded` and `dead` rows after a retention window.

### Security notes — Part C

- Validate `kind` against an allowlist; never `eval` a payload.
- Validate payload size before enqueueing; a huge JSON blob is a denial-of-service vector.
- Do not put passwords, tokens, or personal data in `payload`; store an ID and fetch the record.
- Restrict who can requeue dead jobs; that is an operational privilege.

## Part D — The transactional outbox

### D.1 The dual-write problem

After an import succeeds, you want to tell another system (email, webhook, analytics). The naive version writes twice:

```python
await db.commit()          # task rows
await send_email(...)      # another system
```

If the email call fails, the database is already committed but the email is lost. If you send first and the commit fails, the email describes work that never happened. Two systems, no shared transaction.

The outbox pattern fixes this with one rule: **write the event in the same transaction as the business change.** A separate relay delivers it later.

### D.2 The outbox table

Create `app/models/outbox.py`:

```python
# app/models/outbox.py
class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (
        Index(
            "ix_outbox_claim",
            "processed_at",
            "dead_at",
            "available_at",
            "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    topic: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(String(100))
    dead_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

The same migration as Part C creates the table and `ix_outbox_claim`. The index includes `dead_at`, because a dead event must not be claimed again.

### D.3 Write the event with the success state

In `complete_job`, the job status and the event are one commit:

```python
job.status = "succeeded"
job.result = result
job.finished_at = now()
job.locked_at = None
job.locked_by = None
db.add(
    OutboxEvent(
        topic="task.import.completed",
        payload={
            "job_id": str(job.id),
            "owner_id": str(job.owner_id) if job.owner_id else None,
            "created": result["created"],
        },
    )
)
await db.commit()
```

There is no intermediate state where the job is succeeded but the event is missing, or the event exists but the job failed.

### D.4 Relay with `SKIP LOCKED` and a lease

The relay uses `SKIP LOCKED`, but that is not enough on its own: the claim commits before delivery, so the row would be claimable again while the first relay is still working. The outbox needs the same ownership record as the job queue. A lease is `locked_at` plus `locked_by`; a stale lease can be reclaimed:

```python
# app/services/queue.py (excerpt)
async def claim_outbox(db, worker_id, stale_after_seconds):
    claimed_at = now()
    cutoff = claimed_at - timedelta(seconds=stale_after_seconds)
    stmt = (
        select(OutboxEvent)
        .where(
            OutboxEvent.processed_at.is_(None),
            OutboxEvent.dead_at.is_(None),
            OutboxEvent.available_at <= func.now(),
            or_(OutboxEvent.locked_at.is_(None), OutboxEvent.locked_at < cutoff),
        )
        .order_by(OutboxEvent.available_at, OutboxEvent.created_at)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    event = (await db.execute(stmt)).scalar_one_or_none()
    if event is None:
        return None
    event.locked_at = claimed_at
    event.locked_by = worker_id
    event.attempts += 1
    await db.commit()
    await db.refresh(event)
    return event
```

`or_` comes from SQLAlchemy; `now()` and `timedelta` are the same helpers the job claim uses. `SKIP LOCKED` stops two relays from taking the same row at the same instant. The lease stops a second relay from taking it **after** the first claim commits. On startup, `recover_stale_outbox` clears locks older than `WORKER_STALE_AFTER_SECONDS`; the claim filter also accepts a stale lock, so a crash does not strand the event.

Delivery is intentionally boring in this lab:

```python
# app/worker.py (excerpt)
async def deliver_event(event: OutboxEvent) -> None:
    if event.topic == "task.import.completed":
        logger.info(
            "outbox delivered",
            extra={"topic": event.topic, "event_id": str(event.id), "payload": event.payload},
        )
        return
    raise ValueError(f"unknown outbox topic: {event.topic}")
```

The success and failure paths mirror jobs. Success clears the lease and records delivery:

```python
event.processed_at = now()
event.locked_at = None
event.locked_by = None
event.last_error = None
```

Failure either backs off or moves to a terminal dead state:

```python
event.last_error = str(exc)[:2000]
event.locked_at = None
event.locked_by = None
if event.attempts >= event.max_attempts:
    event.dead_at = now()
else:
    event.available_at = now() + timedelta(
        seconds=backoff_seconds(settings.job_retry_backoff_seconds, event.attempts)
    )
```

`dead_at` is what makes `drain()` terminate. Without it, a permanently failing event stays due forever and the relay claims it in a tight loop.

The four outbox states are:

| State | Meaning | Next |
|---|---|---|
| pending | Not delivered, not dead, no live lease | delivering |
| delivering | Leased by a relay | delivered / pending / dead |
| delivered | `processed_at` set | none |
| dead | `dead_at` set after the retry budget | manual requeue |

In a real system `deliver_event` sends an email, posts a webhook, or publishes to a broker. The consumer must be idempotent: the relay may send the event, crash before setting `processed_at`, and send it again. Use the event `id` as an idempotency key at the consumer.

### D.5 Verify

After a successful import, query the table:

```sql
-- RUN IN: psql
SELECT topic, attempts, processed_at IS NOT NULL AS delivered, dead_at, payload
FROM outbox_events
ORDER BY created_at DESC
LIMIT 1;
```

Expected:

```text
         topic         | attempts | delivered | dead_at |                       payload
-----------------------+----------+-----------+---------+------------------------------------------------------
 task.import.completed |        1 | t         |         | {"job_id": "...", "owner_id": "...", "created": 3}
```

To force a dead event, insert an unknown topic and run the worker twice, waiting out the backoff between runs (or set `JOB_RETRY_BACKOFF_SECONDS=0`):

```sql
-- RUN IN: psql
INSERT INTO outbox_events (id, topic, payload, attempts, max_attempts, available_at)
VALUES (gen_random_uuid(), 'unknown.topic', '{}', 0, 2, now());
```

```text
 topic         | attempts | dead_at
---------------+----------+----------------------------
 unknown.topic |        2 | 2026-12-08 10:15:00.123+00
```

The second run must finish; it must not spin on the dead row.

### Checkpoint D

- [ ] The outbox row and the succeeded job commit together.
- [ ] The relay claims with `SKIP LOCKED` and holds a lease.
- [ ] A delivery failure retries and eventually sets `dead_at`; `drain()` terminates.
- [ ] The consumer can handle the same event twice.

### Active recall — Part D

1. What problem does the outbox solve?
2. Why must the event be in the same transaction as the business row?
3. What does the relay do?
4. Why must the consumer be idempotent?
5. What happens if the relay crashes after delivery but before `processed_at`?

## Part E — Rate limiting with Redis (M6)

### E.1 Why an in-process limiter is not enough

Chapter 08 used `InMemoryRateLimiter`. It is a dictionary in one Python process. With four Uvicorn workers, a limit of 10 becomes 40: each process counts only its own requests. After a restart, the counts vanish.

A shared limiter needs shared state. Redis is a good fit, but `INCR` and `EXPIRE` are separate commands: the pair is **not** atomic. If the process dies after `INCR` and before `EXPIRE`, the counter can remain without a TTL. Use one Lua script so increment and expiry happen as one Redis operation.

### E.2 Fixed window with `INCR`

Create `app/services/rate_limit.py`:

```python
class RedisRateLimiter:
    def __init__(
        self,
        client: Redis,
        *,
        failure_mode: Literal["open", "closed"],
        fallback: Limiter | None = None,
    ) -> None:
        self._client = client
        self._failure_mode = failure_mode
        self._fallback = fallback or InMemoryRateLimiter()

    async def hit(self, key: str, limit: int, window_seconds: int) -> int | None:
        redis_key = f"rl:{key}:{window_seconds}"
        try:
            # One atomic Redis script prevents a counter being stranded
            # without a TTL if the process dies between INCR and EXPIRE.
            count = await self._client.eval(
                "local count = redis.call('INCR', KEYS[1]); "
                "if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end; "
                "return count",
                1, redis_key, window_seconds,
            )
            if count <= limit:
                return None
            ttl = await self._client.ttl(redis_key)
            return max(1, ttl)
        except RedisError:
            logger.warning("redis rate limiter unavailable; applying configured local fallback", exc_info=True)
            # A process-local fallback is not globally shared. Fail-closed
            # routes (login, checkout, refunds) must return 503 instead.
            if self._failure_mode == "closed":
                raise ServiceUnavailableError("Shared rate limiter unavailable")
            return await self._fallback.hit(key, limit, window_seconds)
```

The Lua script increments the counter and sets its TTL on the first hit in one atomic Redis execution. It also repairs a legacy counter with no TTL (`TTL == -1`), which could have been left by an older non-atomic implementation. Every later hit increments it. When the count exceeds the limit, the caller gets the seconds until the key expires.

This is a **fixed window**. It allows a burst at the boundary: 10 requests at 12:00:59 and 10 more at 12:01:00. That is often acceptable. A sliding-window sorted set (Exercise 5) or a token bucket (Exercise 6, M6) smooths it out.

### E.3 Wire it as a dependency

Add to `app/api/deps.py`:

```python
async def enforce_import_rate_limit(
    request: Request, current_user: CurrentUser, settings: SettingsDep
) -> None:
    if not settings.rate_limit_enabled:
        return
    limiter = request.app.state.rate_limiter
    retry_after = await limiter.hit(
        f"import:{current_user.id}",
        settings.import_rate_limit_per_minute,
        window_seconds=60,
    )
    if retry_after is not None:
        raise TooManyRequestsError(
            "Import rate limit exceeded. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

ImportRateLimit = Annotated[None, Depends(enforce_import_rate_limit)]
```

Use it on the import route:

```python
async def import_tasks(
    payload: TaskImport,
    db: DbSession,
    settings: SettingsDep,
    current_user: CurrentUser,
    rate_limit: ImportRateLimit,
) -> JobAccepted:
```

`TooManyRequestsError` already exists from Chapter 08; the RFC 9457 handler turns it into a `429` with a problem body.

In `app/main.py`, create the limiter during startup:

```python
app.state.rate_limiter = RedisRateLimiter(
    redis,
    failure_mode="closed",  # choose "open" only for explicitly low-risk endpoints
    fallback=login_limiter,
)
```

### E.4 Why `Retry-After` matters

A `429` without `Retry-After` forces clients to guess. A `429` with `Retry-After: 42` lets a well-behaved client wait exactly long enough. The value comes from Redis's remaining TTL.

If the client ignores it, the limiter still protects the system. If the client is a retry storm, jittered backoff on the client side is the next line of defense.

### E.5 Verify

With `IMPORT_RATE_LIMIT_PER_MINUTE=10`:

```text
POST /api/v1/tasks/import   202
POST /api/v1/tasks/import   202
...
POST /api/v1/tasks/import   202   (10th)
POST /api/v1/tasks/import   429
```

```http
HTTP/1.1 429 Too Many Requests
content-type: application/problem+json
retry-after: 2
```

```json
{
  "type": "https://task-api.example/problems/rate_limited",
  "title": "Too many requests",
  "status": 429,
  "detail": "Import rate limit exceeded. Try again later."
}
```

The exact retry value depends on when in the window you hit the limit.

### E.6 Token bucket (M6)

A fixed window counts requests; a token bucket tracks **capacity**. The bucket holds at most `burst` tokens and refills at `rate` tokens per second. A request costs one token. If the bucket is empty, the request waits until enough tokens refill:

```text
tokens = min(burst, tokens + elapsed_seconds * rate)
if tokens >= cost:
    tokens -= cost
    allow
else:
    retry_after = (cost - tokens) / rate
    reject
```

This allows a short burst up to `burst` while enforcing the long-run rate. For a limit of 10 per minute, use `burst=10` and `rate=10/60` tokens per second.

The read-modify-write must be atomic, so the implementation belongs in a Lua script. Exercise 6 builds it. The fixed-window limiter above is still a good default for abuse control; the token bucket is better when legitimate traffic is bursty.

### Checkpoint E

- [ ] Two app processes share one limit.
- [ ] The 11th request in a minute returns `429`.
- [ ] The response includes `Retry-After`.
- [ ] Redis outage follows the endpoint policy: local fallback only for explicitly fail-open low-risk routes; fail-closed routes return 503.
- [ ] `RATE_LIMIT_ENABLED=false` disables the check for local tests.

### Active recall — Part E

1. Why does an in-process limiter multiply with workers?
2. What makes `INCR` a good fit for a counter?
3. What is the fixed-window boundary problem?
4. Why include `Retry-After`?
5. Which endpoints may fail open to a per-process fallback, and which must fail closed?
6. What key would you use to limit by IP instead of user?

### Production considerations — Part E

- **Key choice:** user, IP, API key, or tenant. A user key is fairer behind a NAT; an IP key is cheaper.
- **Limits:** protect expensive endpoints (import, login, search) more tightly than reads.
- **Storage:** Redis memory grows with distinct keys; set a TTL on every counter.
- **Atomicity:** run `INCR` and first-hit `EXPIRE` in one Lua script; separate commands can strand a counter without TTL if the process crashes.
- **Failure policy:** process-local fallback is not a shared/global limit. Explicitly fail open only for low-risk endpoints; fail closed with `503` for login, checkout, refund, and other abuse-sensitive routes when Redis is unavailable. Do not describe local fallback as preserving the distributed limit.
- **Client contract:** return `429` and `Retry-After`; document the limit per endpoint.

### Security notes — Part E

- Do not trust `X-Forwarded-For` unless a trusted proxy sets it.
- Rate-limit login by both IP and account; one is not enough.
- A limiter is not an authorization check; check ownership separately.
- An attacker can rotate keys (many IPs). Pair rate limiting with account lockout and monitoring.

## Part F — Celery, brokers, and choosing the right tool

### F.1 Celery in five lines

Celery is the most common Python task framework. A minimal app fits in a file:

```python
# projects/backend-journey/task-api/labs/celery-lab/tasks.py
from celery import Celery

app = Celery(
    "celery-lab",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
)


@app.task
def add(a: int, b: int) -> int:
    return a + b
```

Start a worker:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api/labs/celery-lab
uv run --no-project --with "celery[redis]" celery -A tasks worker --pool=solo --loglevel=info
```

Wait for `ready.` (on a cold start this took about 20 seconds in the verified run), then submit from another terminal:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api/labs/celery-lab
uv run --no-project --with "celery[redis]" python -c "from tasks import add; r = add.delay(20, 22); print('task id', r.id); print('result', r.get(timeout=20))"
```

Expected:

```text
task id 989a1723-eeae-4227-8e08-1eee31c36b5a
result 42
```

The ID changes every run. The result lands in Redis database 1 (the backend), so you can read it after the worker restarts.

Three things to notice:

- **Broker vs backend.** The broker (`db 0`) carries messages; the backend (`db 1`) stores results. They are different concerns.
- **`--pool=solo` on Windows.** Celery's default prefork pool relies on `fork`, which Windows does not have. `solo` runs tasks in one process, which is fine for a lab and not for CPU parallelism.
- **Workers are separate processes.** Celery does not use your FastAPI lifespan, your DI, or your request context. You pass IDs, not ORM objects.
- **Scheduling is a separate process.** Celery Beat publishes periodic tasks on a schedule; it is not the worker. The `run_after` column covers delayed retries, but cron-like schedules need Beat (or a cron job that calls `.delay`).

Save the code above as `projects/backend-journey/task-api/labs/celery-lab/tasks.py` in your own workspace.

### F.2 Celery vs a PostgreSQL queue

| Dimension | PostgreSQL queue (this chapter) | Celery + Redis |
|---|---|---|
| Extra infrastructure | none; uses your database | Redis or RabbitMQ |
| Transactional enqueue | yes, same transaction | no; a separate publish |
| Scheduling | `run_after` column | beat scheduler |
| Retries | your code | built-in policies |
| Result storage | your `jobs` table | result backend |
| Throughput | thousands/min on one DB | higher with a broker |
| Ops burden | vacuum, index, row locks | broker, workers, monitoring |
| Best for | durable business work near the data | fan-out, scheduled tasks, many queues |

The PostgreSQL queue wins when the job must be **atomic with the data** (an import, a report, a payment state change). Celery wins when you need **many producers, routing, schedules, or CPU fan-out** and can accept a non-transactional publish.

A common architecture uses both: the API writes an outbox row in the transaction; a relay publishes to Celery; Celery workers do the heavy fan-out. The outbox closes the dual-write gap between PostgreSQL and the broker.

### F.2b Lighter alternatives

Celery is not the only Python option, and it is not always the right size:

| Tool | Model | Nice when | Cost |
|---|---|---|---|
| **RQ** | Redis-backed simple queue | You want a small API and already run Redis | No transactional enqueue; Redis durability settings matter |
| **Dramatiq** | Redis/RabbitMQ broker, actor model | You want retries and middleware with less config | Another broker to operate |
| **Arq** | asyncio + Redis | Your app is fully async and small | Smaller ecosystem; Redis persistence matters |
| **Huey** | SQLite/Redis/file queue | A single host or a tiny deployment | Limited scale-out |
| **Cloud queue** (SQS, Cloud Tasks) | Managed broker | You do not want to run Redis/RabbitMQ | Vendor coupling, per-message cost |
| **Temporal** | Durable workflow engine | Long-running, multi-step workflows with compensation | Operational complexity |

The decision rule is the same as F.2: if the work must commit atomically with your data, keep the job row in PostgreSQL. If the work is independent and you need routing or schedules, a dedicated worker framework pays for its broker. Do not adopt Temporal to run a 3-row import.

### F.3 When Kafka is the right answer

Kafka is a durable, partitioned **log**, not a task queue. It shines when:

- Multiple independent consumers need the same event stream.
- You need replay (reprocess the last day of events).
- Ordering per key matters at high volume.
- You are building event sourcing or stream processing.

It is a poor first choice for "send one email" or "generate one report." It adds partitions, consumer groups, retention, and operational work. Start with a database queue or a simple broker; move to Kafka when replay and fan-out are real requirements.

### Checkpoint F

- [ ] You can explain broker vs backend.
- [ ] You can explain why Celery workers do not share FastAPI dependencies.
- [ ] You can explain what Celery Beat does and why it is a separate process.
- [ ] You can name one lighter alternative to Celery and its trade-off.
- [ ] You can name one case where the PostgreSQL queue is better.
- [ ] You can name one case where Kafka is justified.

### Active recall — Part F

1. What is the difference between a broker and a result backend?
2. Why does Celery use `--pool=solo` on Windows?
3. Why can Celery not make the enqueue transactional with your database?
4. When is a PostgreSQL queue the better choice?
5. When is Kafka justified?

## Part G — Failure drills

A demo works while every dependency is up. A production system is defined by what it does when a dependency is down or a message arrives twice. For each drill: predict the failure, break the dependency, observe, then prove recovery. The lab services are local, so you can stop them with `docker compose stop redis` and `docker compose stop db` (or `docker compose stop` to stop both), then start them again.

### G.1 Redis is unavailable

**Scenario:** Redis is stopped while the API is running.

<details><summary>What to inspect and prove</summary>

- **Cache:** the wrapper should fail open (query PostgreSQL) or fail closed, but with a bounded timeout. It must not hang the request. Decide which behavior you want and write it down.
- **Rate limiter:** decide deliberately. Fail open risks abuse; fail closed risks an outage. The lab should return a clear `503`/`429`, not an unhandled traceback.
- **Queue and outbox:** unaffected, because they live in PostgreSQL.
- **Recovery:** start Redis and confirm cache invalidation and `429` behavior return without restarting the API.

Prove it: stop Redis, call `GET /api/v1/tasks/stats` twice, record the latency and database query count, and assert the response is not a `500`.

</details>

### G.2 PostgreSQL is unavailable

**Scenario:** The database is stopped while a worker is claiming jobs.

<details><summary>What to inspect and prove</summary>

- The API should return a problem-details `503` with a request id, not leak the DSN or a raw driver traceback.
- The worker should back off with jitter instead of spinning at 100% CPU, and it must not mark jobs dead merely because the database was down.
- No acknowledged work is lost: an enqueued job is still there after restart.
- Cache reads may still succeed; writes must fail cleanly.

Prove it: stop `db`, send a write, observe the error and the retry; start `db`, confirm the queued job runs and its effect is applied once.

</details>

### G.3 A worker crashes during an external payment request

**Scenario:** The worker has sent `POST /charge` to the provider and is killed before it records the result.

<details><summary>What to inspect and prove</summary>

- The provider may have charged the customer even though the worker never saw the response. The request must carry a client-generated idempotency key.
- On retry, query the provider by that key (or use its idempotent charge endpoint) before charging again.
- Write the local payment attempt before the call (status `pending`/`authorized`) and update it after, with a unique `(provider, provider_ref)`.
- A crash must leave a reclaimable claim (lease expiry), not a `running` row forever.

Prove it: use a fake provider that counts charge calls; kill the worker mid-call, restart, and assert exactly one captured charge and one recorded payment.

</details>

### G.4 A payment webhook arrives twice

**Scenario:** The provider retries the same event because the first `200` was lost.

<details><summary>What to inspect and prove</summary>

- Deduplicate by the provider's event id, not by payload equality.
- Record the event id in a unique `processed_events` row (or a unique column) in the same transaction that applies the effect.
- Return `200` on a duplicate so the provider stops retrying; do not return `500` for an event you already processed.
- Verify the signature before trusting any field.

Prove it: post the same signed payload twice; assert one state change and two `200` responses.

</details>

### G.5 Two workers process the same business operation

**Scenario:** Two workers claim the same logical job, or a user double-submits a checkout.

<details><summary>What to inspect and prove</summary>

- `SKIP LOCKED` stops two workers from claiming the same row, but a lease can expire while the first worker is still alive. Use a heartbeat or a lease longer than the work.
- Add a business idempotency key (order id, import key, provider event id) with a unique constraint.
- Make effects idempotent: `INSERT ... ON CONFLICT DO NOTHING`, a conditional `UPDATE`, or a state-machine transition that only moves forward.
- Do not promise exactly-once delivery. Promise at-least-once delivery with idempotent effects.

Prove it: run two workers against one enqueued job and assert one effect by counting rows, not logs.

</details>

### G.6 An event was delivered but the acknowledgment was lost

**Scenario:** The consumer applied the event, then crashed before acknowledging it.

<details><summary>What to inspect and prove</summary>

- The broker will redeliver (at-least-once), so the consumer must deduplicate.
- Commit the effect and the dedupe marker in one database transaction, then acknowledge. Acknowledging first loses the effect on a crash; committing first causes a duplicate that the marker absorbs.
- Keep the dedupe window longer than the broker's maximum redelivery time.

Prove it: apply an event, drop the ack, redeliver; assert the effect count is one.

</details>

### G.7 A job is stuck in `running`

**Scenario:** The worker died after claiming a job; the row still says `running`.

<details><summary>What to inspect and prove</summary>

- Reclaim by lease expiry (`locked_at + lease < now()`) with `FOR UPDATE SKIP LOCKED`.
- Increment `attempts` on each claim and stop at `max_attempts`, then move the job to dead letter with a reason.
- Alert on the age of the oldest `running` job; a silent stuck queue is worse than a loud failure.

Prove it: claim a job, kill the worker, wait past the lease, start another worker; assert the job is reclaimed once and eventually completes or dead-letters.

</details>

### Active recall — Part G

1. If Redis is down, which operations should degrade and which must still work?
2. Why is `running` alone an unsafe job state after a worker crash?
3. Where must the dedupe marker be written relative to the effect and the ack?
4. Why does `SKIP LOCKED` not make a long-running job safe on its own?
5. What is the difference between at-least-once delivery and exactly-once effects?

## When to use / when not to

| Need | Use | Do not use |
|---|---|---|
| Repeated expensive read | cache with a TTL | a cache for one-off reads |
| User expects work to finish | durable queue | `BackgroundTasks` |
| Work must be atomic with a DB write | outbox + relay | direct publish in the request |
| Shared abuse limit across workers | Redis limiter | an in-process dictionary |
| Scheduled / routed fan-out | Celery | hand-rolled cron for everything |
| Replayable event stream for many consumers | Kafka | Kafka for a single email job |

## Production considerations — across all parts

- **Redis is infrastructure.** Use a managed instance or a persistent volume; set `maxmemory`; monitor memory, evictions, and latency.
- **Queue dashboards.** Track depth, oldest due job, retry rate, dead letters, and delivery lag. Alert on age, not only count.
- **Workers are deployments.** Version them with the API; a worker running old code against a new schema is an outage.
- **Idempotency everywhere.** Network retries, user double-clicks, and queue redelivery all produce duplicates.
- **Backpressure.** Bound queue growth; reject or shed load before the database melts.
- **Graceful shutdown.** Stop claiming, finish the current item, release the lease, exit.
- **Timeouts.** Every external call (SMTP, webhook, broker) needs a timeout shorter than the job lease.
- **Retention.** Archive completed jobs and outbox events; do not let the queue table grow forever.

## Security notes — across all parts

- **Cache keys are authorization.** Scope by user or tenant; never share a key across principals.
- **No secrets in queues or caches.** Store references, not tokens or passwords.
- **Validate payloads.** A job payload is untrusted input from another process.
- **Redis access.** Use a password, TLS, and a private network; disable dangerous commands where possible.
- **Rate-limit keys.** Do not let a client choose an arbitrary key that bypasses the limit.
- **Outbox payloads.** Assume another service will read them; do not leak PII.
- **Dead letters.** They may contain error text with sensitive details; restrict access.

## Common errors and fixes

### 1. `redis.exceptions.ConnectionError: Error 10061 connecting to localhost:6379`

**Symptom:** the first cache or rate-limit call logs a warning and the API continues.

**Cause:** Redis is not running, or another process owns 6379.

**Fix:** `docker compose up -d redis`; if the port is taken, use `REDIS_PORT=6380` and set `REDIS_URL=redis://localhost:6380/0`.

### 2. `redis.exceptions.ResponseError: NOAUTH Authentication required`

**Symptom:** every cache operation fails.

**Cause:** Redis requires a password but `REDIS_URL` has none.

**Fix:** include it in the URL (`redis://:password@host:6379/0`) or configure the client with `password=`.

### 3. The import stays `queued` forever

**Symptom:** `POST /tasks/import` returns `202`, but no tasks appear.

**Cause:** no worker is running.

**Fix:** start `uv run python -m app.worker` (or run `--once`). Check `docker ps` for the database and `SELECT count(*) FROM jobs WHERE status='queued'`.

### 4. The job is stuck in `running`

**Symptom:** a job never succeeds or retries.

**Cause:** the worker crashed after claiming; `locked_at` is old.

**Fix:** wait for `WORKER_STALE_AFTER_SECONDS`, restart the worker, or lower the threshold in development.

### 5. `psycopg.errors.LockNotAvailable` / `could not serialize access`

**Symptom:** a claim or write fails under concurrency.

**Cause:** a conflicting lock or a serializable isolation conflict.

**Fix:** keep the claim transaction short; do not do work while holding `FOR UPDATE`; retry serialization failures.

### 6. `FOR UPDATE cannot be used with ...`

**Symptom:** the claim query errors.

**Cause:** `FOR UPDATE` on a query with `GROUP BY`, `DISTINCT`, or aggregates.

**Fix:** lock a simple row selection (`SELECT id FROM jobs ... FOR UPDATE SKIP LOCKED`) and then update.

### 7. Duplicate tasks after a retry

**Symptom:** an import creates the same title twice.

**Cause:** the work and `processed` were committed separately, or the job payload was replayed from the start.

**Fix:** commit each task and `job.processed` together; resume from `job.processed`.

### 8. `429` on the first request

**Symptom:** the limiter rejects immediately.

**Cause:** a stale key from a previous run or a limit of `0`.

**Fix:** `redis-cli DEL rl:import:<uuid>:60`; check `IMPORT_RATE_LIMIT_PER_MINUTE`.

### 9. Celery worker never becomes ready

**Symptom:** the task times out, then the worker logs `ready.` much later.

**Cause:** cold start and the `mingle` step; on Windows the `solo` pool.

**Fix:** wait ~20 seconds, keep the worker terminal open, and submit after `ready.`.

### 10. Outbox event is stuck pending

**Symptom:** `processed_at` is null, attempts stays at 0, and the relay is idle.

**Cause:** the relay process is not running, or the event is still leased by a worker that crashed and the stale window has not passed.

**Fix:** run `uv run python -m app.worker`; wait `WORKER_STALE_AFTER_SECONDS`, or restart the worker so `recover_stale_outbox` clears the old lease.

### 11. `--once` never exits on a failing outbox event

**Symptom:** the worker keeps claiming the same event and `drain()` never returns.

**Cause:** the failure path backs off but never sets a terminal state, so the row stays due forever.

**Fix:** after `attempts >= max_attempts`, set `dead_at = now()`; exclude `dead_at IS NOT NULL` in `claim_outbox` and clear the lease on both success and failure.

### 12. `celery: command not found`

**Symptom:** the worker does not start.

**Cause:** Celery is not installed in the active environment.

**Fix:** use the chapter command with `uv run --no-project --with "celery[redis]"`, or add Celery to a dedicated project.

## Practice

Attempt each exercise for the time-box **before** opening a hint. The full solutions are intentionally complete; compare your approach, not just the code.

### Exercise 1 — Cache one task (time-box: 20 minutes)

Add `GET /api/v1/tasks/{task_id}` caching with key `task:{id}`, a 60-second TTL, and invalidation on update and delete. Acceptance: the first read hits the database, the second read is served from Redis, and an update makes the next read fresh.

<details><summary>Hint 1 — direction</summary>
The route receives `TaskDep`, which already authorizes the task. Cache the `TaskRead` JSON, not the ORM object. Invalidate in the update and delete handlers using `task.id`.
</details>

<details><summary>Hint 2 — specific approach</summary>
In `get_task`, add `request: Request`. Build `key = f"task:{task.id}"`. Try `cache.get_json`; if present, return `TaskRead.model_validate(cached)`. Otherwise return the task and `set_json` with `TaskRead.model_validate(task).model_dump(mode="json")`. Call `await cache.delete(f"task:{task.id}")` after commit in update/delete.
</details>

<details><summary>Full solution</summary>

```python
@router.get("/{task_id}", response_model=TaskRead, summary="Get one task")
async def get_task(request: Request, task: TaskDep) -> TaskRead:
    cache = request.app.state.cache
    if not request.app.state.settings.cache_enabled:
        return TaskRead.model_validate(task)

    key = f"task:{task.id}"
    cached = await cache.get_json(key)
    if cached is not None:
        return TaskRead.model_validate(cached)

    payload = TaskRead.model_validate(task)
    await cache.set_json(
        key,
        payload.model_dump(mode="json"),
        ttl_seconds=request.app.state.settings.cache_ttl_seconds,
    )
    return payload
```

In `update_task` and `delete_task`, after `await db.commit()`:

```python
if request.app.state.settings.cache_enabled:
    await request.app.state.cache.delete(f"task:{task.id}")
```

Verify with two GETs, then a PATCH, then a GET. Use `redis-cli TTL task:<id>` to see the entry. Common wrong turns: caching the ORM object (not JSON-serializable), forgetting to invalidate on soft delete, or caching before authorization (a member could read another user's task).
</details>

### Exercise 2 — Make the import idempotent per title (time-box: 25 minutes)

The current resume logic is safe if only this worker writes. Add a natural key so two different jobs with the same title do not create duplicates for the same owner. Acceptance: submitting the same import twice creates each title once, while a different owner still gets their own copy.

<details><summary>Hint 1 — direction</summary>
Add a unique constraint on `(owner_id, title)` or a new `import_key` column. Then use an upsert (`INSERT ... ON CONFLICT DO NOTHING`) or check before insert.
</details>

<details><summary>Hint 2 — specific approach</summary>
A `(owner_id, title)` unique index is too strict for a real task app (users may want duplicate titles). Add `import_key` (nullable, unique per owner) and set it to `f"{job.id}:{index}"`. On retry, the same key conflicts and the insert is skipped safely.
</details>

<details><summary>Full solution</summary>

Migration:

```python
op.add_column("tasks", sa.Column("import_key", sa.String(length=100), nullable=True))
op.create_index(
    "uq_tasks_owner_import_key",
    "tasks",
    ["owner_id", "import_key"],
    unique=True,
)
```

Model:

```python
import_key: Mapped[str | None] = mapped_column(String(100))
```

Worker:

```python
from sqlalchemy.dialects.postgresql import insert

for index in range(job.processed, len(titles)):
    stmt = (
        insert(Task)
        .values(
            owner_id=job.owner_id,
            title=titles[index],
            import_key=f"{job.id}:{index}",
        )
        .on_conflict_do_nothing(index_elements=["owner_id", "import_key"])
    )
    await db.execute(stmt)
    job.processed = index + 1
    await db.commit()
```

`ON CONFLICT DO NOTHING` makes the insert idempotent even if the progress counter is lost. This is the belt-and-braces version: progress for speed, a natural key for correctness.
</details>

### Exercise 3 — Add jitter and a per-job timeout (time-box: 20 minutes)

Modify the backoff to `min(300, base * 2**(attempts-1)) * random.uniform(0.8, 1.2)`. Add `asyncio.wait_for` around a job execution so a hung job fails and retries. Acceptance: two failing jobs do not share the same `run_after`, and a job that sleeps forever is cancelled.

<details><summary>Hint 1 — direction</summary>
Jitter belongs in `backoff_seconds`. The timeout belongs around `execute_job(...)`, not around the whole worker loop.
</details>

<details><summary>Hint 2 — specific approach</summary>
Add `import random` and a `job_timeout_seconds` setting. Wrap `await execute_job(...)(...)` in `asyncio.wait_for(..., timeout=settings.job_timeout_seconds)`. Catch `TimeoutError` in the worker's `except` block and let `fail_job` retry it.
</details>

<details><summary>Full solution</summary>

```python
def backoff_seconds(base: float, attempts: int) -> float:
    delay = min(MAX_BACKOFF_SECONDS, base * (2 ** max(0, attempts - 1)))
    return delay * random.uniform(0.8, 1.2)
```

```python
result = await asyncio.wait_for(
    execute_job(claimed.kind)(claimed, db, settings),
    timeout=settings.job_timeout_seconds,
)
```

Add `job_timeout_seconds: float = 120.0` to settings and `.env.example`. Common wrong turn: wrapping the claim or the commit in the timeout; the claim should be fast, and the commit must not be cancelled halfway.
</details>

### Exercise 4 — Consume the outbox into an audit log (time-box: 25 minutes)

Instead of logging, write each delivered `task.import.completed` event into `audit_logs` with `action="task.import.completed"`. Make it idempotent with the event ID. Acceptance: one event produces one audit row, and replaying the same event does not duplicate it.

<details><summary>Hint 1 — direction</summary>
The audit model already exists. Add a uniqueness guard keyed by the outbox event ID, or check before insert.
</details>

<details><summary>Hint 2 — specific approach</summary>
Add a nullable `source_event_id` unique column to `audit_logs`, or use a dedicated `processed_events` table. In `deliver_event`, open a session, insert the audit row, and let a unique conflict mean "already delivered".
</details>

<details><summary>Full solution</summary>

```python
async def deliver_event(event: OutboxEvent, session_factory) -> None:
    if event.topic != "task.import.completed":
        raise ValueError(f"unknown outbox topic: {event.topic}")
    async with session_factory() as db:
        stmt = (
            insert(AuditLog)
            .values(
                action="task.import.completed",
                outcome="success",
                detail=event.payload,
                source_event_id=event.id,
            )
            .on_conflict_do_nothing(index_elements=["source_event_id"])
        )
        await db.execute(stmt)
        await db.commit()
```

Add `source_event_id` as a unique UUID column and pass the session factory into the relay. The event can be delivered twice; the unique constraint makes the second insert a no-op.
</details>

### Exercise 5 — Sliding-window limiter (time-box: 30 minutes)

Replace the fixed-window counter with a sorted-set sliding window. Acceptance: at most `limit` requests in any trailing 60 seconds, including across a minute boundary.

<details><summary>Hint 1 — direction</summary>
Use `ZREMRANGEBYSCORE` to drop old timestamps, `ZCARD` to count, and `ZADD` to record the current request. Wrap them in one Lua script for atomicity.
</details>

<details><summary>Hint 2 — specific approach</summary>
Score with the current millisecond timestamp. Use a unique member (`f"{now}:{uuid4()}"`). Set `PEXPIRE` to the window. Return the count and the oldest score so the caller can compute `Retry-After`.
</details>

<details><summary>Full solution</summary>

```lua
-- KEYS[1] = limiter key
-- ARGV[1] = now_ms, ARGV[2] = window_ms, ARGV[3] = limit, ARGV[4] = member
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
redis.call("ZREMRANGEBYSCORE", KEYS[1], 0, now - window)
local count = redis.call("ZCARD", KEYS[1])
if count >= limit then
  local oldest = redis.call("ZRANGE", KEYS[1], 0, 0, "WITHSCORES")
  local retry = math.ceil(((tonumber(oldest[2]) + window) - now) / 1000)
  return {0, math.max(1, retry)}
end
redis.call("ZADD", KEYS[1], now, ARGV[4])
redis.call("PEXPIRE", KEYS[1], window)
return {1, 0}
```

```python
async def hit(self, key: str, limit: int, window_seconds: int) -> int | None:
    now_ms = int(time.time() * 1000)
    allowed, value = await self._client.eval(
        SLIDING_WINDOW_LUA,
        1,
        f"rl:{key}:{window_seconds}",
        now_ms,
        window_seconds * 1000,
        limit,
        f"{now_ms}:{uuid4()}",
    )
    return None if allowed == 1 else max(1, int(value))
```

A Lua script runs atomically on one Redis server, so concurrent callers cannot overshoot. If you use Redis Cluster, the key must live in one slot; hash tags can help. Common wrong turn: using `ZCARD` and `ZADD` in two round trips without Lua; two requests can both see `count == limit - 1`.
</details>

### Exercise 6 — Token bucket (M6) (time-box: 30 minutes)

Replace the fixed window with a token bucket. Use `burst=10`, `rate=10/60` tokens per second, and one token per request. Acceptance: a burst of 10 requests succeeds, the 11th returns `429`, and after about 6 seconds one more request succeeds.

<details><summary>Hint 1 — direction</summary>
Store two values per key: `tokens` and the timestamp of the last refill. On every request, refill by `elapsed * rate`, cap at `burst`, then subtract the cost. The read, refill, and write must be one Lua script.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use a Redis hash at `rl:tb:{key}`. Pass `now_ms`, `burst`, `rate_per_second`, `cost`, and a TTL to the script. Return `{1, 0}` when allowed and `{0, retry_after_seconds}` when empty. Set a TTL so idle buckets do not leak memory. Integrate the result with the existing `RateLimitResult` and `Retry-After` handler.
</details>

<details><summary>Full solution</summary>

```lua
-- KEYS[1] = bucket key
-- ARGV[1] = now_ms, ARGV[2] = burst, ARGV[3] = rate_per_second
-- ARGV[4] = cost, ARGV[5] = ttl_ms
local now = tonumber(ARGV[1])
local burst = tonumber(ARGV[2])
local rate = tonumber(ARGV[3])
local cost = tonumber(ARGV[4])
local ttl = tonumber(ARGV[5])

local data = redis.call("HMGET", KEYS[1], "tokens", "ts")
local tokens = tonumber(data[1])
local ts = tonumber(data[2])
if tokens == nil or ts == nil then
  tokens = burst
  ts = now
end

local elapsed = math.max(0, (now - ts) / 1000)
tokens = math.min(burst, tokens + elapsed * rate)

if tokens >= cost then
  tokens = tokens - cost
  redis.call("HSET", KEYS[1], "tokens", tokens, "ts", now)
  redis.call("PEXPIRE", KEYS[1], ttl)
  return {1, 0}
end

local retry = math.ceil((cost - tokens) / rate)
redis.call("HSET", KEYS[1], "tokens", tokens, "ts", now)
redis.call("PEXPIRE", KEYS[1], ttl)
return {0, math.max(1, retry)}
```

```python
async def hit_token_bucket(
    self,
    key: str,
    *,
    burst: int,
    rate_per_second: float,
    cost: int = 1,
) -> int | None:
    now_ms = int(time.time() * 1000)
    ttl_ms = max(60_000, int((burst / rate_per_second) * 2000))
    allowed, retry = await self._client.eval(
        TOKEN_BUCKET_LUA,
        1,
        f"rl:tb:{key}",
        now_ms,
        burst,
        rate_per_second,
        cost,
        ttl_ms,
    )
    return None if int(allowed) == 1 else max(1, int(retry))
```

For 10 requests per minute, call `hit_token_bucket(f"import:{user.id}", burst=10, rate_per_second=10/60)`. The bucket allows the full burst immediately, then refills one token every 6 seconds. That is a better fit for bursty clients than the fixed window, which can allow 20 requests around a boundary.

Two failure modes to name in review:

- **Two round trips.** If you read and write the bucket outside Lua, two requests can both see the last token. Keep the refill and decrement atomic.
- **App clocks.** Passing `now_ms` from Python means clock skew across app hosts changes the refill. On one host this is fine; across hosts, read `TIME` inside the script or use Redis as the clock source.
</details>

## Active recall

Per-part recall stays compressed (5–8 questions per part, following the Chapter 09 waiver). This cumulative set is organized by concept: 5 caching, 5 queues, 3 outbox, 2 rate limiting, 1 tool choice.

**Caching (5)**

1. What does cache-aside do on a miss?
2. Why is the cache key part of authorization?
3. What is a cache stampede, and what is one mitigation?
4. Why invalidate after commit, and why not at enqueue time for an import?
5. Name one alternative to cache-aside and its trade-off.

**Queues (5)**

6. Why does `SKIP LOCKED` beat waiting on a row lock?
7. What does a visibility timeout (lease) protect against?
8. Why commit the job claim before running the work?
9. Why does progress go in the same transaction as the work?
10. What does at-least-once mean for consumers?

**Outbox (3)**

11. What is the dual-write problem?
12. How does the outbox solve it, and what stops a permanently failing event?
13. Why must the outbox consumer be idempotent?

**Rate limiting (2)**

14. Why does an in-process limiter fail with multiple workers?
15. What is the fixed-window boundary problem, and how does a token bucket differ?

**Tool choice (1)**

16. PostgreSQL queue, Celery, or Kafka: what is the deciding rule?

## Spaced repetition

| Day | Review |
|---|---|
| 1 | Cache-aside and TTL; re-run the stats cache exercise |
| 3 | Explain `SKIP LOCKED` with two workers; review the claim query |
| 7 | Rebuild the import worker from memory; add backoff rules |
| 14 | Explain the outbox without notes; trace one event to delivery |
| 30 | Load-test the limiter; explain fixed vs sliding windows vs token bucket |
| Day 60 | Design a multi-tenant queue with fair scheduling; review dead letters |

## Flashcards

Deck export: [`book/revision/10-caching-jobs-messaging.tsv`](revision/10-caching-jobs-messaging.tsv), cards `10-001` to `10-025`.

| ID | Front | Back |
|---|---|---|
| 10-001 | Cache | Fast copy of slower data that may be stale |
| 10-002 | Cache-aside | Read cache, on miss load source and write back |
| 10-003 | TTL | Seconds until a cache entry expires |
| 10-004 | Invalidation | Removing stale entries after a write |
| 10-005 | Stampede | Many misses rebuilding one hot key at once |
| 10-006 | Fail-open | Cache failure falls back to the source |
| 10-007 | Durable queue | Persisted work that survives a restart |
| 10-008 | `SKIP LOCKED` | Claim a row without waiting for locked rows |
| 10-009 | Visibility timeout | Time before a claimed job may be reclaimed |
| 10-010 | At-least-once | Work may run more than once |
| 10-011 | Idempotent | Repeating the work is safe |
| 10-012 | Backoff | Increasing delay between retries |
| 10-013 | Jitter | Random spread on retry delays |
| 10-014 | Dead letter | Terminal state for unprocessable work |
| 10-015 | Outbox | Events written in the business transaction |
| 10-016 | Relay | Process that delivers outbox events |
| 10-017 | Dual write | Two systems written without one transaction |
| 10-018 | Fixed window | Counter that resets on a time boundary |
| 10-019 | Sliding window | Trailing window based on timestamps |
| 10-020 | Celery broker | Queue that carries task messages |
| 10-021 | Read-through | Cache library loads the source on a miss |
| 10-022 | Write-through | Write cache and source before returning |
| 10-023 | Exactly-once processing | At-least-once delivery plus deduplication or an idempotent consumer |
| 10-024 | Outbox dead letter | Event with `dead_at` set after its retry budget; never claimed again |
| 10-025 | Token bucket | Burst capacity refilled at a fixed rate; one token per request |

## Quick reference

### Commands

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
docker compose up -d redis
docker exec task-api-redis-1 redis-cli ping
uv run alembic upgrade head
uv run pytest -q
uv run ruff check app tests
uv run mypy app tests
uv run uvicorn app.main:app --reload --port 8000
uv run python -m app.worker
uv run python -m app.worker --once
```

### File map

| File | Responsibility |
|---|---|
| `app/core/cache.py` | Fail-open JSON cache and stats invalidation helper |
| `app/services/queue.py` | Enqueue, claim, stale recovery, leased outbox claim |
| `app/services/jobs.py` | Validated, resumable import work with cache invalidation |
| `app/worker.py` | Job loop, retries, dead letter, outbox lease and relay |
| `app/models/outbox.py` | Outbox table with lease and dead columns |
| `app/services/rate_limit.py` | Redis fixed-window limiter |
| `app/api/deps.py` | Rate-limit dependency |
| `app/api/v1/tasks.py` | Stats cache, invalidation, durable import |
| `migrations/versions/91c2ab7d4e10_...` | Queue and outbox schema |
| `tests/test_caching_jobs.py` | Cache, import invalidation, resume, dead letter, outbox lease, 429 |

### Job states

| State | Meaning | Next |
|---|---|---|
| `queued` | Waiting, `run_after` may be in the future | `running` |
| `running` | Claimed by a worker | `succeeded` / `queued` / `dead` |
| `succeeded` | Work finished | none |
| `dead` | Retry budget exhausted | manual requeue |

### Outbox states

| State | Columns | Next |
|---|---|---|
| pending | `processed_at` null, `dead_at` null, no live lease | delivering |
| delivering | `locked_at` / `locked_by` set | delivered / pending / dead |
| delivered | `processed_at` set | none |
| dead | `dead_at` set | manual requeue |

### New environment settings

| Setting | Default | Purpose |
|---|---|---|
| `REDIS_URL` | `redis://localhost:6379/0` | Cache and limiter |
| `CACHE_ENABLED` | `true` | Disable the cache in tests |
| `CACHE_TTL_SECONDS` | `30` | Stats TTL |
| `RATE_LIMIT_ENABLED` | `true` | Disable the limiter locally |
| `IMPORT_RATE_LIMIT_PER_MINUTE` | `10` | Imports per user per minute |
| `JOB_STEP_DELAY_SECONDS` | `0.05` | Lab pause between imported rows; `0` in tests |
| `JOB_MAX_ATTEMPTS` | `5` | Retry budget |
| `JOB_RETRY_BACKOFF_SECONDS` | `2.0` | Base delay |
| `WORKER_POLL_INTERVAL_SECONDS` | `1.0` | Idle poll |
| `WORKER_STALE_AFTER_SECONDS` | `300` | Lease before recovery |

### Decision checklist

- [ ] Does the read repeat often enough to cache?
- [ ] Is the key scoped by user or tenant?
- [ ] Is a short stale window acceptable?
- [ ] Does the work need to survive a restart?
- [ ] Is the work idempotent or resumable?
- [ ] Is there a retry budget and a dead-letter path?
- [ ] Is the side effect written in the same transaction?
- [ ] Is the rate limit shared across processes?
- [ ] Do you need Celery's routing or schedules, or is PostgreSQL enough?

## What just happened

You added the production layer around the Task API:

- Redis caches the stats endpoint; a write invalidates the keys; a Redis outage degrades to the database instead of failing the request.
- `POST /tasks/import` now writes a durable `jobs` row and returns `202`; a separate worker claims work with `SKIP LOCKED`.
- The worker validates the payload, commits each task and its progress together, so a retry resumes instead of duplicating, and invalidates stats when the import finishes.
- Failures retry with capped exponential backoff and end in a `dead` state after the budget.
- The success transaction writes an `outbox_events` row; a relay claims it with a lease, delivers it, and marks it processed. A permanently failing event ends `dead` instead of spinning.
- The import route is limited per user in Redis and returns `429` with `Retry-After`; Exercise 6 replaces the fixed window with a token bucket.
- A tiny Celery lab shows the alternative: a broker, a worker, a result backend, beat scheduling, and the same at-least-once contract.

The important shift is not the Redis command or the SQL keyword. It is deciding **where work must be durable**, **what may be repeated**, and **what the user is allowed to do while the system catches up**.

## Next

Chapter 10a adds real-time delivery: WebSockets, Server-Sent Events, presence, and fan-out through Redis Pub/Sub. The same queue and outbox ideas apply: a message that must not be lost is persisted first, then pushed to connected clients.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Redis — data types](https://redis.io/docs/latest/develop/data-types/) | Strings, hashes, sorted sets, TTL | The primitives behind the cache and limiter | 🟢 |
| [Redis — Python client](https://redis.io/docs/latest/develop/clients/redis-py/) | `Redis`, pipelines, async usage | The client used here | 🟢 |
| [Redis — `INCR` pattern](https://redis.io/docs/latest/commands/incr/) | Rate limiting with `INCR`/`EXPIRE` | The fixed-window pattern | 🟢 |
| [Redis — `EVAL`](https://redis.io/docs/latest/commands/eval/) | Atomic server-side scripts | The sliding-window and token-bucket exercises | 🟡 |
| [PostgreSQL — `SELECT` locking](https://www.postgresql.org/docs/current/sql-select.html#SQL-FOR-UPDATE-SHARE) | `FOR UPDATE`, `SKIP LOCKED` | The queue claim | 🟡 |
| [PostgreSQL — explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html) | Row locks and deadlocks | Why claims do not collide | 🟡 |
| [microservices.io — transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html) | The pattern and its trade-offs | The outbox design | 🟡 |
| [Celery — first steps](https://docs.celeryq.dev/en/stable/getting-started/first-steps-with-celery.html) | App, worker, task | The comparison lab | 🟢 |
| [Celery — Redis broker](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html) | Broker and backend setup | The lab configuration | 🟢 |
| [Celery — periodic tasks](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html) | Beat scheduler | Scheduled work beyond `run_after` | 🟡 |
| [AWS SQS — visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html) | Lease semantics in a managed queue | Compare with `locked_at` | 🟡 |
| [Kafka — introduction](https://kafka.apache.org/documentation/#gettingStarted) | Logs, partitions, consumer groups | When a log beats a queue | 🟡 |
| [FastAPI — dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) | Dependency injection | The rate-limit dependency | 🟢 |
| [Google SRE — handling overload](https://sre.google/sre-book/handling-overload/) | Load shedding and retries | Why limits and backoff matter | 🟡 |

> **Live verification (2026-12-08):** Docker Redis 7.4.11 returned `PONG`; the stats key had `TTL 29` and a second read hit it; `POST /tasks/import` returned `202`, and the worker invalidated the stats key, finished the job `succeeded` with `{"created":3,"skipped":0}`, and delivered the outbox event (`processed_at` set, `attempts=1`); an unknown-topic outbox event retried, ended `dead` with `dead_at` set and the lease cleared, and `drain()` terminated; a malformed job retried once and ended `dead` with `attempts=2`; the import limit returned `429` with `Retry-After: 24` (window-dependent); the sliding-window script allowed 10 and rejected the 11th with a 60-second retry; the token-bucket script allowed a burst of 10, rejected the 11th with a 6-second retry, and allowed one after 6.2 seconds; the Celery lab returned `42`. `uv run pytest -q`: `49 passed, 1 warning`; ruff, mypy, and `alembic check` clean.
