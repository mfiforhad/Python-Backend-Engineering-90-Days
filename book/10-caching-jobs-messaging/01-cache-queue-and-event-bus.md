# 10.1 — Cache, Queue, and Event Bus

> **You are here:** Stage 4 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → **10 Caching, Jobs & Messaging** → 10a Real-time: WebSockets & SSE
>
> **Roadmap reference:** [Part 10 — Caching, Background Jobs, and Messaging](../../archive/Python-Backend-Engineering-90-Days.md#part-10-caching-background-jobs-and-messaging)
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
