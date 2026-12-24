# 10.7 — Failure Drills and Practice

Diagnose dependency and worker failures, choose patterns appropriately, and consolidate learning with exercises and references.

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

Deck export: [`book/revision/10-caching-jobs-messaging.tsv`](../revision/10-caching-jobs-messaging.tsv), cards `10-001` to `10-025`.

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
