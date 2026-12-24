# P3 — Real-Time Chat

**Series:** P (multi-chapter, portfolio-grade)
**Chapters:** `10a` (lab), with `05`–`10` as prerequisites
**Estimated time:** 8–12 hours
**Prerequisite:** the `task-api` project through Chapter 10, including JWT auth and Redis.

## 1. Problem statement

Build a small real-time chat backend that works across more than one API process. Members join rooms, exchange messages, see who is online, reconnect without losing history, and receive updates through WebSockets or Server-Sent Events (SSE).

The interesting part is not the chat box. It is the delivery contract:

- A message must be persisted before anyone is told it exists.
- A retry must not create a duplicate message.
- Two API instances must fan out the same event.
- A reconnecting client must be able to catch up from durable history.
- A non-member must not read or post, even if they guess a room id.

Real-world analogue: the notification and chat layer behind a support tool, a multiplayer game lobby, or a collaborative dashboard.

## 2. Requirements

Functional:

- Authenticated users create rooms, join rooms, leave rooms, and list joined rooms.
- A room creator is a member automatically.
- Members read history with a cursor (`after_seq`) and post messages over HTTP as a fallback.
- WebSocket clients send `{"type":"message","client_message_id":"...","content":"..."}` and receive room events.
- SSE clients receive one-way events and can replay from `Last-Event-ID`.
- Presence lists distinct online users, even when one user has two tabs open.
- Messages are idempotent per `(room_id, client_message_id)`.
- Every room read, write, WebSocket, and SSE stream checks membership.
- Heartbeats keep presence fresh and proxies from closing idle connections.
- Clients can recover after a dropped connection by reading history or replaying SSE.

Non-functional:

- PostgreSQL 19 is the source of truth; Redis 7 is used for Pub/Sub and presence.
- FastAPI 0.165, SQLAlchemy 2.1 async, Alembic, Uvicorn.
- Four API processes must be able to serve the same room without sticky sessions.
- Message history is ordered and cursor-stable.
- RFC 9457 problem details on HTTP endpoints.
- Pydantic validation and a 4,000-character message cap.
- Structured logs include request id, room id, and outcome; never log tokens or full message bodies by default.

## 3. Architecture

```text
Browser A ──WS/SSE──┐
                    ├── FastAPI instance 1 ──publish──┐
Browser B ──WS/SSE──┘                               │
                                                     ├── Redis Pub/Sub
Browser C ──WS/SSE──┐                               │
                    ├── FastAPI instance 2 ──publish──┘
Browser D ──WS/SSE──┘

All instances ──persist──> PostgreSQL (rooms, members, messages)
                       └─> history replay and catch-up
```

The database is the durable log. Redis Pub/Sub is the fast path between live connections. A subscriber that misses a publish recovers from PostgreSQL; a publish is never the only copy of a message.

Caption: messages are committed to PostgreSQL, then fanned out through Redis to every API instance.

## 4. Database and API design

Tables:

| Table | Key columns | Invariant |
|---|---|---|
| `chat_rooms` | `id`, `name`, `created_by`, `created_at` | A room has one creator |
| `chat_room_members` | `(room_id, user_id)`, `joined_at` | Composite primary key prevents duplicate membership |
| `chat_messages` | `id`, `room_id`, `sender_id`, `client_message_id`, `seq`, `content`, `created_at` | `UNIQUE(room_id, client_message_id)`; `seq` is the cursor |

Indexes:

- `(room_id, seq)` for history and replay.
- `seq` unique for total ordering.
- `sender_id` for moderation and audit queries.
- Foreign keys use `ON DELETE CASCADE` where child rows have no meaning without the parent.

The global identity `seq` gives every message a total order. Gaps are allowed; clients treat `seq` as opaque. A per-room sequence is an extension exercise and needs a locked counter or a transactional allocation strategy.

Routes:

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/chat/rooms` | Create a room |
| GET | `/api/v1/chat/rooms` | List rooms the caller joined |
| POST | `/api/v1/chat/rooms/{room_id}/join` | Join a room idempotently |
| POST | `/api/v1/chat/rooms/{room_id}/leave` | Leave a room |
| GET | `/api/v1/chat/rooms/{room_id}/messages` | Read history after `after_seq` |
| POST | `/api/v1/chat/rooms/{room_id}/messages` | Post over HTTP; idempotent |
| GET | `/api/v1/chat/rooms/{room_id}/presence` | List online users |
| WS | `/api/v1/chat/rooms/{room_id}/ws?token=...` | Bidirectional live chat |
| GET | `/api/v1/chat/rooms/{room_id}/events?token=...` | SSE with `Last-Event-ID` replay |

WebSocket event shapes:

```json
{"type":"ready","room_id":"...","connection_id":"..."}
{"type":"message","room_id":"...","message":{"id":"...","seq":42,"sender_id":"...","content":"hi"}}
{"type":"presence","room_id":"...","users":["user-id"]}
{"type":"heartbeat"}
{"type":"pong"}
{"type":"ack","client_message_id":"local-1","duplicate":true}
{"type":"error","code":"invalid_message","detail":"..."}
```

SSE frames:

```text
id: 42
event: message
data: {"type":"message","room_id":"...","message":{...}}

```

Presence is a Redis sorted set per room. The member is `user_id:connection_id`, scored by refresh time. Expired members are pruned on read and write; closing one tab removes only that connection.

## 5. Milestones and acceptance tests

### M3.1 — Schema, rooms, and history

- [ ] Migration is reversible and `alembic check` is clean.
- [ ] Creator is a member automatically.
- [ ] Duplicate join is idempotent.
- [ ] A non-member gets `403` on history and message reads.
- [ ] History uses `after_seq` and returns `next_after_seq`.
- [ ] Posting the same `client_message_id` twice returns the original message.

### M3.2 — WebSocket send and receive

- [ ] Missing/invalid token closes with `4401`.
- [ ] Non-member closes with `4403`; missing room closes with `4404`.
- [ ] A valid message is saved before fan-out.
- [ ] Two sockets in one room both receive the event.
- [ ] Duplicate `client_message_id` returns an `ack` and does not publish twice.
- [ ] Invalid JSON or invalid content returns an `error` event without dropping the connection.

### M3.3 — SSE and replay

- [ ] Missing token returns `401` before the stream starts.
- [ ] `Last-Event-ID` replays only messages with a larger `seq`.
- [ ] Live messages use the SSE `id` field.
- [ ] Keepalive comments or heartbeat events prevent proxy timeouts.
- [ ] A client that reconnects with the last id does not duplicate messages.
- [ ] Subscribe-before-replay prevents a message gap at connect time.

### M3.4 — Presence and fan-out

- [ ] Presence lists distinct users, not one row per tab.
- [ ] Closing one of two tabs keeps the user online.
- [ ] Closing the last tab removes the user.
- [ ] Presence expires when heartbeats stop.
- [ ] A message published by one API process reaches subscribers on another.
- [ ] A Redis outage does not lose persisted messages; clients can catch up from history.

### M3.5 — Security, operations, and tests

- [ ] Object-level authorization tests cover history, post, WS, SSE, and presence.
- [ ] Tokens are absent from logs; query-token risk is documented.
- [ ] Message size and room membership are enforced on every path.
- [ ] `/health` still passes; OpenAPI lists the new routes.
- [ ] Multiple-connection and reconnect tests pass.
- [ ] Load test records messages/second and fan-out latency at the chosen room size.

## 6. Testing, security, deployment, performance

Testing:

- REST integration tests for membership, idempotency, sequence, and pagination.
- WebSocket tests for auth, fan-out, duplicate client ids, and disconnect cleanup.
- SSE tests for replay and auth; a live test for new events.
- A two-instance test with one Redis and one PostgreSQL. Subscribe on instance A, publish through instance B.
- Property-style test: for any accepted message, history contains exactly one row and every subscriber receives one event.

Security:

- Prefer a short-lived, single-use WebSocket/SSE ticket or an HttpOnly cookie over a long-lived access token in a query string. If query tokens are used, they leak through logs, proxies, and screenshots; keep the TTL short and redact URLs.
- Check membership on connect and on every HTTP call; do not trust `room_id` from the client.
- Cap content length before the database and before fan-out.
- Treat message content as untrusted text. Escape on render; never inject HTML.
- Rate-limit room creation and message posting per user.
- Do not log message bodies at INFO; log ids, lengths, room ids, and outcomes.
- Validate `Last-Event-ID`; reject negative or malformed values.

Deployment:

- Run API instances behind a proxy with WebSocket upgrade support and long read timeouts.
- Disable proxy buffering for `text/event-stream` (`X-Accel-Buffering: no`).
- Use TLS; mix of `ws://` and `https://` fails.
- Redis Pub/Sub is fire-and-forget. Do not use it as a message queue. PostgreSQL history is the recovery path.
- Restarting Redis drops live delivery, not history. Clients should reconnect with the last id.
- Use one Redis connection per live subscriber in the lab. In production, batch subscriptions per process or use a dedicated fan-out service when connection counts grow.
- Health checks must not open a stream.

Performance:

- Target: history `p95 < 100 ms` for 50 messages; live fan-out `p95 < 150 ms` inside one region.
- Bound replay batches (for example 500); the client continues with the last id.
- Avoid unbounded presence sets: prune by score and set a key expiry.
- Test 1,000 idle sockets per instance before promising a room size.
- Watch Redis CPU, connection count, and slow subscribers; drop slow clients rather than buffering forever.

## 7. Rubric

| Criterion | Points |
|---|---|
| Schema, sequence, and idempotency | 20 |
| Object-level authorization on every path | 15 |
| WebSocket lifecycle and validation | 15 |
| SSE replay and gap-free connect | 15 |
| Presence and multi-tab correctness | 10 |
| Redis fan-out across instances | 10 |
| Tests and failure/reconnect behavior | 10 |
| Security and operations notes | 5 |

Extension challenges:

- Per-room sequence allocation without gaps.
- Typing indicators and read receipts, with privacy controls.
- Message editing and soft deletion with audit history.
- Attachments through pre-signed URLs, scanning before publish.
- Moderation queue and room-level rate limits.
- Compare Redis Pub/Sub with PostgreSQL `LISTEN`/`NOTIFY` and Kafka.
- Horizontal fan-out benchmark: 10, 100, 1,000 subscribers.

## 8. Practice

1. Design `chat_messages` so the same `client_message_id` cannot create two rows in one room. Explain the race and the database constraint that closes it.
2. Make history cursor-stable while messages arrive continuously. Why is `OFFSET` wrong here?
3. Design presence for multi-tab users and crashed clients. What expires the entry?
4. Trace an SSE reconnect. Where can a gap appear, and why does subscribing before replay help?
5. Write the authorization matrix for creator, member, non-member, and admin.
6. Implement a per-user message rate limit and return `429` with `Retry-After`.
7. Add a `client_message_id` retry test that asserts one row and one event.
8. Load-test one room with 100 subscribers. Record fan-out p95 and the first bottleneck.

## 9. Chapter links

- [Chapter 01 — Web fundamentals](../01-web-fundamentals/README.md) (SSE and WebSocket overview)
- [Chapter 05 — Python, SQLAlchemy, Alembic](../05-python-sqlalchemy-alembic/README.md)
- [Chapter 06 — FastAPI fundamentals](../06-fastapi-fundamentals/README.md)
- [Chapter 07 — Professional FastAPI](../07-professional-fastapi/README.md)
- [Chapter 08 — Auth, authorization, security](../08-auth-authorization-security/README.md)
- [Chapter 09 — Async Python and concurrency](../09-async-python-concurrency/README.md)
- [Chapter 10 — Caching, jobs, and messaging](../10-caching-jobs-messaging/README.md)
- [Chapter 10a — Real-time: WebSockets and SSE](../10a-realtime-websockets-sse.md)
- Chapter 11 — Files, email, integrations, and search (planned)
- Chapter 14 — Observability (planned)

Reference solutions remain behind the publish gate: spec and acceptance tests first, attempt window, frozen tests, then `book/projects/solutions/`.
