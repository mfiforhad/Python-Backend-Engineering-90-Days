# 10.5 — Redis Rate Limiting

Implement distributed rate limits with Redis and expose useful retry behavior to clients.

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
