# 19.6 — Rate Limiting at Scale

Choose algorithms and distributed enforcement strategies for multi-instance systems.

## Part F — 🟡 Rate limiting at scale

### F.1 Algorithms

| Algorithm | Behavior | Trade-off |
|---|---|---|
| **Fixed window** | Count per fixed interval | Burst at boundaries |
| **Sliding window log** | Exact timestamps | Memory heavy |
| **Sliding window counter** | Weighted blend of windows | Good balance |
| **Token bucket** | Tokens refill over time | Allows controlled bursts |
| **Leaky bucket** | Constant drain | Smooths traffic, adds latency |

### F.2 Distributed limiting

Rate limits must be **global** across instances, so the counter lives in a shared store (Redis) and is updated atomically. Chapter 10 built fixed-window and token-bucket limiters with Lua for atomicity.

- **Key by dimension**: IP, user, API key, tenant, endpoint. One dimension alone is gameable.
- **Return `429` with `Retry-After`** and a machine-readable error (RFC 9457, Chapter 07).
- **Decide behaviour on dependency failure**: fail-open (allow, risk overload) or fail-closed (deny, risk outage) per endpoint. Document it.
- **Use the gateway/CDN** for coarse limits and the app for business limits.

```lua
-- Token bucket sketch (conceptual, atomic in Redis)
-- KEYS[1] = bucket key
-- ARGV: capacity, refill_per_sec, now_ms, cost
local tokens = tonumber(redis.call("HGET", KEYS[1], "tokens") or ARGV[1])
local last = tonumber(redis.call("HGET", KEYS[1], "ts") or ARGV[3])
local elapsed = math.max(0, (tonumber(ARGV[3]) - last) / 1000)
tokens = math.min(tonumber(ARGV[1]), tokens + elapsed * tonumber(ARGV[2]))
if tokens < tonumber(ARGV[4]) then return 0 end
tokens = tokens - tonumber(ARGV[4])
redis.call("HSET", KEYS[1], "tokens", tokens, "ts", ARGV[3])
redis.call("PEXPIRE", KEYS[1], 60000)
return 1
```

### F.3 Checkpoint

- [ ] Limits are global and atomic across instances.
- [ ] You limit by more than one dimension.
- [ ] `429` responses include `Retry-After`.
- [ ] Fail-open/closed is a documented per-endpoint decision.

---
