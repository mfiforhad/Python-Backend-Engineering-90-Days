# 10a.5 — Presence and Cross-Process Fan-out

Track multiple connections and distribute live events across API instances with Redis Pub/Sub.

## Part E — Presence and fan-out

### E.1 Presence is not “last message time”

Presence needs its own signal. A user can be connected and silent. A crashed process cannot send a goodbye. Think of presence as a sign-in sheet: each connection writes its name and the time it last checked in; the reader ignores names older than the TTL. The lab uses a Redis sorted set per room:

- Member: `user_id:connection_id`.
- Score: last heartbeat timestamp.
- Read/write: prune scores older than the TTL.
- Key expiry: a little longer than the TTL.

```python
# app/services/realtime.py
async def touch_presence(self, room_id: UUID, user_id: UUID, connection_id: str) -> None:
    now = time.time()
    cutoff = now - self._presence_ttl
    key = presence_key(room_id)
    member = f"{user_id}:{connection_id}"
    pipe = self._client.pipeline()
    pipe.zadd(key, {member: now})
    pipe.zremrangebyscore(key, "-inf", cutoff)
    pipe.expire(key, self._presence_ttl * 2)
    await pipe.execute()
```

Why the connection id? If the set member were only `user_id`, closing one of two tabs would remove the user even though the other tab is still online. With `user_id:connection_id`, closing one tab removes one member; the reader deduplicates the remaining user ids.

Why the TTL? A process that dies cannot run cleanup. The heartbeat stops, the score ages out, and the next reader prunes it. Presence is eventually accurate, not transactionally exact. That is the right trade-off for an online indicator.

Default settings:

| Setting | Default | Meaning |
|---|---|---|
| `CHAT_PRESENCE_TTL_SECONDS` | `30` | A connection is online for this long after its last touch |
| `CHAT_PRESENCE_HEARTBEAT_SECONDS` | `10` | Refresh interval |
| `CHAT_SSE_KEEPALIVE_SECONDS` | `15` | Pub/Sub wait before a keepalive |
| `CHAT_REPLAY_LIMIT` | `500` | Maximum messages in one replay batch |

### E.2 One channel per room, one subscriber per connection

Every WebSocket and SSE connection subscribes to `chat:room:{room_id}`. A message insert publishes one event to that channel. Every API instance has subscribers; each subscriber forwards to its own client.

```text
instance A: socket 1, socket 2  ── subscribe ──┐
instance B: socket 3            ── subscribe ──┼── chat:room:uuid
                                                │
publisher (any instance) ── PUBLISH ────────────┘
```

No sticky sessions are required for correctness. A socket on instance A and a publish on instance B still meet at Redis. History is always in PostgreSQL, so a reconnect can go to any instance.

The cost is one Redis subscription per live connection in this lab. That is fine for learning and small rooms; it is not a plan for 100,000 sockets. Production options:

- One subscription per process per room, fanned out to local connections.
- A dedicated fan-out service or Redis Cluster sharding.
- Kafka/NATS for durable streams when “fire and forget” is not acceptable.

### E.3 Run two instances

Start a second API process against the same PostgreSQL and Redis:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run uvicorn app.main:app --port 8011
```

Open a WebSocket on 8010, then POST a message through 8011. The socket on 8010 receives it. The lab smoke test produced:

```text
ws presence: {"type":"presence","room_id":"...","users":["61b23f95-..."]}
http post status: 201
ws fanout: {"type":"message","room_id":"...","message":{"seq":1,"content":"from instance B",...}}
presence after close: {"room_id":"...","users":[]}
sse status: 200
sse replay: {"type":"message","message":{"seq":1,...}}
sse live post status: 201
sse live: {"type":"message","message":{"seq":2,...}}
history: {"items":[...],"next_after_seq":2}
```

That output proves four things at once: cross-instance fan-out, presence cleanup, SSE replay, and live SSE delivery.

### E.4 Pub/Sub is not a queue

Redis Pub/Sub:

- Delivers to current subscribers only.
- Drops messages if a subscriber is disconnected.
- Has no acknowledgement.
- Has no replay.

That is acceptable because PostgreSQL is the durable log. The live event is a latency optimisation. If you need “every event processed exactly once” for billing or audit, use an outbox and an idempotent consumer, as in Chapter 10. Do not build that guarantee on Pub/Sub alone.

### Checkpoint E

- [ ] Presence has one entry per user, not per tab.
- [ ] Closing one tab keeps the user online if another tab remains.
- [ ] A dead connection expires after the TTL.
- [ ] A message published by one instance reaches a socket on another.
- [ ] Reconnecting a client can recover from history.

### Active recall — Part E

1. Why is a connection id part of the presence member?
2. What makes a crashed client disappear from presence?
3. Why is no sticky session required for correctness?
4. What does Redis Pub/Sub not promise?
5. How does a client recover a message it missed while offline?
