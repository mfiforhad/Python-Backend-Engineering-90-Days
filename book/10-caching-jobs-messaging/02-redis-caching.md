# 10.2 — Redis Caching

Add Redis, cache a read endpoint, choose a failure policy, and invalidate cached data after writes.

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
