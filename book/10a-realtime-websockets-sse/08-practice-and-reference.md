# 10a.8 — Practice and Reference

Consolidate design choices, troubleshooting, exercises, recall, flashcards, and resources.

## When to use / when not to

Use WebSockets when:

- Users send and receive frequently in the same session.
- You need binary frames or a custom protocol.
- You can handle reconnect, heartbeat, and backpressure.

Use SSE when:

- The server pushes updates and the client rarely sends.
- You want browser-native reconnection and a simple HTTP path.
- You need progress, notifications, or a live feed.

Use polling when:

- Updates are infrequent.
- The cost of a stale view is low.
- You want the simplest possible client.

Do not use a WebSocket just to receive server events. Do not use SSE for a chat where the client sends every keystroke. Do not put a durable queue’s job on Pub/Sub.

## Production considerations — across all parts

- **Durability:** persist before publish. Reconnect with a cursor.
- **Idempotency:** unique `(room_id, client_message_id)` and a clear duplicate response.
- **Ordering:** one immutable `seq`; do not compute it in application code.
- **Presence:** connection-scoped members, heartbeat, TTL, and cleanup.
- **Fan-out:** one channel per room; measure subscribers per process.
- **Backpressure:** bounded queues; drop or disconnect slow clients.
- **Reconnect:** `Last-Event-ID`, replay in bounded batches, no gaps, no duplicates.
- **Proxies:** WebSocket upgrade, SSE buffering off, idle timeouts above heartbeat.
- **Observability:** connection count, publish latency, subscriber count, error rate, reconnect rate.
- **Migrations:** add tables in an expand phase; the new code is backward compatible with old clients.
- **Rate limits:** room creation and message posting per user.
- **Retention:** history grows; archive or delete deliberately.

## Security notes — across all parts

- **Authorization is per room.** Check membership when a WebSocket or SSE stream starts and before every HTTP read or write; the WebSocket handler also rechecks before each message insert.
- **Leaving a room is not a remote kill switch.** An already-open SSE stream was authorized when it started. If revocation must take effect immediately, close the user’s streams explicitly (for example with a control event) or re-check membership on a schedule. Do not claim that `leave` alone tears down every live connection unless you built that path.
- **Query tokens leak.** Use a short-lived ticket or HttpOnly cookie where possible; redact URLs in logs.
- **Origin checks.** For browser WebSockets, validate `Origin`; do not rely on CORS.
- **Content limits.** Enforce length and encoding before persistence and fan-out.
- **Output encoding.** Message text is data. Escape it when rendering; never inject HTML.
- **Rate limiting.** A live connection can send faster than the database can write. Limit per user and per room.
- **Log hygiene.** No tokens, no full message bodies, no personal data at INFO.
- **Resource limits.** Cap connections per user and room; disconnect slow consumers.
- **Error messages.** Do not reveal whether a room exists to a non-member if that is sensitive; `403` is usually enough.
- **Retention and privacy.** Chat history may contain personal data. Define retention and export rules.

## Common errors and fixes

### 1. PostgreSQL container exits on first start

Symptom:

```text
there appears to be PostgreSQL data in /var/lib/postgresql/data (unused mount/volume)
```

Cause: the PostgreSQL 18+ image expects a mount at `/var/lib/postgresql` and stores data under a version-specific subdirectory. The old `/var/lib/postgresql/data` mount is not the supported layout.

Fix: mount `pgdata:/var/lib/postgresql` as in the lab Compose file. For a disposable lab volume, `docker compose down -v` then `docker compose up -d db`; never do that to production data.

### 2. WebSocket handshake returns `403` or closes immediately

Symptom: the browser reports a failed handshake, or the socket closes with `4401`/`4403`.

Cause: the token is missing, expired, or the user is not a member. A browser WebSocket cannot set an `Authorization` header, so a normal `HTTPBearer` dependency is the wrong tool.

Fix: pass a short-lived token in the query string for the lab, or issue a single-use ticket. Check membership before `accept()`, then accept before closing if you want the browser to receive your application close code. Document the close codes.

### 3. SSE returns `200` but nothing arrives

Cause: a proxy, compression layer, or framework is buffering the response; or the server is waiting on a message that was never published.

Fix: use `curl -N`, set `X-Accel-Buffering: no`, disable proxy buffering for `text/event-stream`, and verify a message is posted through the same Redis instance. Check `REDIS_URL` on both API processes.

### 4. Reconnect replays the last message twice

Cause: the query uses `seq >= last_id` instead of `seq > last_id`, or the live stream does not skip a message already replayed.

Fix: replay strictly greater than the last id, and track `last_sent` while forwarding live events. The client should update its cursor from the SSE `id` field.

### 5. Reconnect misses a message

Cause: the client did not send `Last-Event-ID`; the server read history before subscribing; or the replay batch was truncated without telling the client.

Fix: send the last id, subscribe before replay, deduplicate by `seq`, and page replay in bounded batches. If you also cap total replay, send a `replay_too_large` event with a continue cursor instead of silently truncating.

### 6. The same message appears twice in history

Cause: the client retries with a new `client_message_id`, or the table has no unique constraint, or the application inserts before checking and does not handle `IntegrityError`.

Fix: use a stable client id per logical message and `UNIQUE(room_id, client_message_id)`. Handle the conflict by returning the existing row.

### 7. Presence stays online after a crash

Cause: the presence member has no TTL, or the heartbeat never refreshes the score, or the key has no expiry.

Fix: score by timestamp, prune on read/write, expire the key, and test a stopped heartbeat. Presence is eventually consistent by design.

### 8. Redis connection count grows forever

Cause: disconnected sockets and SSE streams did not unsubscribe or close their Pub/Sub object; or each request creates a client without closing it.

Fix: cleanup in `finally`, cancel tasks, and monitor Redis `CLIENT LIST`. In production, batch subscriptions per process.

### 9. Fan-out works on one instance but not another

Cause: the instances point at different Redis databases, or one process has no subscriber for the room, or a proxy routes the WebSocket to an instance that is not subscribed.

Fix: compare `REDIS_URL`, check `PUBSUB CHANNELS`/`PUBSUB NUMSUB`, and test with one socket and one HTTP publish as in Part E.

### 10. `RuntimeError: Cannot call "send" once a close message has been sent`

Cause: a sender task or heartbeat tries to write after the client disconnected.

Fix: check `websocket.client_state`, cancel tasks in `finally`, and treat `WebSocketDisconnect`/`RuntimeError` during send as a normal close.

## Practice

Attempt each exercise for the time-box before opening a hint.

### Exercise 1 — Add a `before_seq` history page (time-box: 20 minutes)

Add `before_seq` to the history endpoint so a client can page backwards through older messages.

Acceptance: `before_seq` is optional; results are ordered ascending; `next_before_seq` is the smallest returned seq or `null`; tests cover an empty result.

<details><summary>Hint 1 — direction</summary> Query `seq < before_seq`, order by `seq DESC`, limit, then reverse in Python for the response. </details>
<details><summary>Hint 2 — specific approach</summary> Keep `after_seq` and `before_seq` mutually exclusive. Add `next_before_seq: int | None` to the history response schema, and a small service function instead of putting the query in the route. </details>
<details><summary>Full solution</summary>

```python
# app/services/chat.py
async def list_messages_before(
    db: AsyncSession, room_id: UUID, *, before_seq: int, limit: int
) -> list[ChatMessage]:
    rows = await db.scalars(
        select(ChatMessage)
        .where(ChatMessage.room_id == room_id, ChatMessage.seq < before_seq)
        .order_by(ChatMessage.seq.desc())
        .limit(limit)
    )
    return list(reversed(list(rows)))
```

In the route, reject both cursors at once with `BadRequestError`. Return `next_before_seq = items[0].seq if items else None`. Test with messages 1–5: `before_seq=4&limit=2` returns 2,3 and `next_before_seq=2`; `before_seq=1` returns an empty list.
</details>

### Exercise 2 — Add typing indicators (time-box: 25 minutes)

Broadcast `{"type":"typing","user_id":"..."}` when a member sends `{"type":"typing"}`, without storing it in PostgreSQL.

Acceptance: typing events are rate-limited per connection; they are not in history; they stop on disconnect.

<details><summary>Hint 1 — direction</summary> Typing is presence-like, not message-like. Publish an ephemeral event to the same room channel. </details>
<details><summary>Hint 2 — specific approach</summary> Store a `last_typing_at` in memory per connection; ignore more than one event every two seconds. Do not call `insert_message`. </details>
<details><summary>Full solution</summary>

In the WebSocket loop, add a branch before `message`:

```python
# app/api/v1/chat.py
if message_type == "typing":
    now = time.monotonic()
    if now - last_typing_at >= 2.0:
        last_typing_at = now
        await realtime.publish_event(
            room_id,
            {
                "type": "typing",
                "room_id": str(room_id),
                "user_id": str(user_id),
            },
        )
    continue
```

Initialize `last_typing_at = 0.0` before the loop. The event carries `user_id`; the client already has display names from presence or room membership, so the lab does not need another database read here. Do not add a database row. Test that a typing event arrives on a second socket and that history remains empty. In production, expire typing state on the client after a few seconds; a typist who closes the tab should not appear to type forever.
</details>

### Exercise 3 — Prove multi-tab presence (time-box: 20 minutes)

Add a test that opens two WebSockets for the same user, asserts one user in presence, closes one, asserts the user is still present, then closes the second and asserts empty.

Acceptance: the test fails if presence stores only `user_id` instead of `user_id:connection_id`.

<details><summary>Hint 1 — direction</summary> Use two context managers in one test; call the presence endpoint after each close. </details>
<details><summary>Hint 2 — specific approach</summary> Poll for the eventually-consistent empty state instead of asserting immediately after close. </details>
<details><summary>Full solution</summary>

```python
# tests/test_realtime.py
def test_presence_survives_one_of_two_tabs(client: TestClient) -> None:
    room_id = _create_room(client)
    token = _access_token(client)
    url = f"/api/v1/chat/rooms/{room_id}/ws?token={token}"

    with client.websocket_connect(url) as first:
        _receive_type(first, "presence")
        with client.websocket_connect(url) as second:
            _receive_type(second, "presence")
            users = client.get(f"/api/v1/chat/rooms/{room_id}/presence").json()["users"]
            assert len(users) == 1
        for _ in range(100):
            users = client.get(f"/api/v1/chat/rooms/{room_id}/presence").json()["users"]
            if len(users) == 1:
                break
            time.sleep(0.05)
        assert len(users) == 1

    for _ in range(100):
        users = client.get(f"/api/v1/chat/rooms/{room_id}/presence").json()["users"]
        if users == []:
            break
        time.sleep(0.05)
    assert users == []
```
</details>

### Exercise 4 — Rate-limit chat posts (time-box: 30 minutes)

Limit each user to ten messages per minute across HTTP and WebSocket, returning a problem-details `429` on HTTP and an `error` event on WS.

Acceptance: the eleventh message in a minute is rejected; the limiter is shared across processes; tests reset the limiter.

<details><summary>Hint 1 — direction</summary> Reuse `RedisRateLimiter` from Chapter 10. The key should include the user id, not the room id. </details>
<details><summary>Hint 2 — specific approach</summary> Add a dependency for HTTP. For WebSocket, call `limiter.hit(...)` before insert and send a typed error. </details>
<details><summary>Full solution</summary>

```python
# app/api/deps.py
async def enforce_chat_rate_limit(request: Request, current_user: CurrentUser) -> None:
    if not request.app.state.settings.rate_limit_enabled:
        return
    retry_after = await request.app.state.rate_limiter.hit(
        f"chat:user:{current_user.id}", 10, window_seconds=60
    )
    if retry_after is not None:
        raise TooManyRequestsError(
            "Chat rate limit exceeded. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

ChatRateLimit = Annotated[None, Depends(enforce_chat_rate_limit)]
```

Use `dependencies=[Depends(enforce_chat_rate_limit)]` on the HTTP POST. In the WebSocket, call the same limiter before `insert_message` and send `{"type":"error","code":"rate_limited","retry_after":...}`. Do not count pings or presence heartbeats.
</details>

### Exercise 5 — Add read receipts (time-box: 40 minutes)

Add `last_read_seq` to `chat_room_members`, an endpoint `POST /rooms/{id}/read` with `{"seq": n}`, and a `read` event.

Acceptance: `last_read_seq` never decreases; the sender and room members can see the receipt; authorization still applies.

<details><summary>Hint 1 — direction</summary> This is a member-scoped cursor, not a message. Update with a conditional `UPDATE ... WHERE last_read_seq < :seq`. </details>
<details><summary>Hint 2 — specific approach</summary> Add the column in a migration, update the member row, publish an ephemeral event, and add a test for out-of-order receipts. </details>
<details><summary>Full solution</summary>

Migration:

```python
# migrations/versions/<new-revision>_add_read_receipts.py
op.add_column(
    "chat_room_members",
    sa.Column("last_read_seq", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
)
```

Service:

```python
# app/services/chat.py
async def mark_read(db: AsyncSession, room_id: UUID, user_id: UUID, seq: int) -> int:
    await require_room_member(db, room_id, user_id)
    await db.execute(
        update(ChatRoomMember)
        .where(
            ChatRoomMember.room_id == room_id,
            ChatRoomMember.user_id == user_id,
            ChatRoomMember.last_read_seq < seq,
        )
        .values(last_read_seq=seq)
    )
    await db.commit()
    member = await db.get(ChatRoomMember, (room_id, user_id))
    return member.last_read_seq
```

Route: validate `seq >= 0`, call `mark_read`, publish `{"type":"read","user_id":...,"seq":...}`. Test that an older `seq` does not move the cursor backwards and a non-member gets `403`.
</details>

### Exercise 6 — Reconnect without duplicates (time-box: 30 minutes)

Write an SSE test that reads one event, reconnects with `Last-Event-ID`, receives the next event, and asserts no duplicate.

Acceptance: the first stream sees seq 1; the second stream with `Last-Event-ID: 1` sees seq 2 only.

<details><summary>Hint 1 — direction</summary> The existing `test_sse_replays_history_and_requires_token` already opens a stream; use a second request with the last id. </details>
<details><summary>Hint 2 — specific approach</summary> Break after the first `data:` line, exit the stream, post a second message, then open a new stream with the captured id. </details>
<details><summary>Full solution</summary>

```python
# tests/test_realtime.py
import json


def test_sse_reconnect_uses_last_event_id(client: TestClient) -> None:
    room_id = _create_room(client)
    token = _access_token(client)
    for index in range(2):
        client.post(
            f"/api/v1/chat/rooms/{room_id}/messages",
            json={"client_message_id": f"r-{index}", "content": f"message {index}"},
        )

    with client.stream(
        "GET",
        f"/api/v1/chat/rooms/{room_id}/events?token={token}",
        headers={"Last-Event-ID": "1"},
    ) as response:
        assert response.status_code == 200
        data = None
        for line in response.iter_lines():
            if line.startswith("data: "):
                data = json.loads(line.removeprefix("data: "))
                break

    assert data["message"]["seq"] == 2
    assert data["message"]["content"] == "message 1"
```

If the test hangs, the server is waiting for a live event instead of replaying. Check that `last_seq` is parsed from the header and the replay query uses `seq > last_seq`.
</details>

## Active recall

Cumulative set, organized by concept: 5 transport, 5 persistence, 3 implementation, 2 scenarios, 1 explanation.

**Transport (5)**

1. Why is polling inefficient for a chat room?
2. What direction does SSE carry data, and what browser API consumes it?
3. What does the WebSocket handshake upgrade?
4. When is SSE a better choice than a WebSocket?
5. What does `Last-Event-ID` let a client do after a reconnect?

**Persistence (5)**

6. Why must the message be committed before it is published?
7. How does `UNIQUE(room_id, client_message_id)` prevent duplicate messages?
8. Why is an immutable `seq` a better cursor than `OFFSET`?
9. What happens to a live event if Redis Pub/Sub drops it?
10. Why subscribe to Redis before replaying history?

**Implementation (3)**

11. Which three jobs run concurrently in the WebSocket handler?
12. Why does presence use `user_id:connection_id` instead of only `user_id`?
13. Why are heartbeat and TTL both needed for presence?

**Scenarios (2)**

14. A user on instance A sees messages only from instance A. What do you check?
15. A reconnecting client sees a duplicate or a gap. What do you check first?

**Explain it to a child (1)**

16. Explain “persist first, push second” using a classroom notebook and a loudspeaker.

## Spaced repetition

| Day | Review |
|---|---|
| 1 | Re-run the WebSocket and SSE smoke tests; explain the close codes |
| 3 | Rebuild the idempotent insert from memory; explain the duplicate race |
| 7 | Draw the two-instance fan-out diagram; trace one message to both sockets |
| 14 | Explain presence multi-tab and stale-client expiry without notes |
| 30 | Add reconnect replay to a new client; measure a 100-subscriber room |
| 60 | Compare Redis Pub/Sub, PostgreSQL `LISTEN`/`NOTIFY`, and Kafka for chat |

## Flashcards

Deck export: [`book/revision/10a-realtime-websockets-sse.tsv`](../revision/10a-realtime-websockets-sse.tsv), cards `10a-001` to `10a-020`.

| ID | Front | Back |
|---|---|---|
| 10a-001 | WebSocket | Long-lived, bidirectional connection |
| 10a-002 | WebSocket handshake | HTTP request that upgrades to the WebSocket protocol |
| 10a-003 | SSE | Server-Sent Events; a one-way HTTP stream |
| 10a-004 | `text/event-stream` | The content type for SSE |
| 10a-005 | `Last-Event-ID` | Browser header used to resume an SSE stream |
| 10a-006 | Polling | Repeated requests for changes at an interval |
| 10a-007 | Long polling | A request held open until news is available |
| 10a-008 | Fan-out | Delivering one event to many live connections |
| 10a-009 | Redis Pub/Sub | Fire-and-forget publish/subscribe messaging |
| 10a-010 | Channel | Named Pub/Sub destination, such as `chat:room:id` |
| 10a-011 | Presence | Who is connected to a room right now |
| 10a-012 | Heartbeat | Periodic signal that keeps presence fresh |
| 10a-013 | Keepalive | Comment or small event that stops idle timeouts |
| 10a-014 | Backpressure | Overload when consumers are slower than producers |
| 10a-015 | Connection id | Unique id for one socket or SSE stream |
| 10a-016 | Replay | Sending durable events after a cursor |
| 10a-017 | Durable log | Persisted ordered history, such as `chat_messages` |
| 10a-018 | Query token | Token in the URL, used when headers are unavailable |
| 10a-019 | Sticky session | Routing a client to the same server; not required here |
| 10a-020 | Idempotent message | Retrying the same client id creates one row and one event |

## Quick reference

### Commands

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
docker compose up -d db redis
uv run alembic upgrade head
uv run alembic check
uv run pytest tests/test_realtime.py -q
uv run pytest -q
uv run ruff check app tests
uv run mypy app tests
uv run uvicorn app.main:app --port 8010
uv run uvicorn app.main:app --port 8011
```

### File map

| File | Responsibility |
|---|---|
| `app/models/chat.py` | Rooms, members, messages, identity sequence |
| `app/schemas/chat.py` | Create/read contracts and presence |
| `app/services/chat.py` | Membership, history, idempotent insert, event shape |
| `app/services/realtime.py` | Pub/Sub publish/subscribe, presence zset |
| `app/api/v1/chat.py` | REST, WebSocket, SSE, presence routes |
| `app/api/v1/router.py` | Mount the chat router |
| `app/main.py` | `app.state.realtime`, version 1.4.0 |
| `migrations/versions/13d5815978dc_...` | Chat schema |
| `tests/test_realtime.py` | REST, WS, SSE, presence, fan-out |

### WebSocket frames

| Type | Direction | Meaning |
|---|---|---|
| `ready` | server → client | Connection accepted; includes room and connection id |
| `message` | client → server | Persist and fan out a chat message |
| `message` | server → client | A durable message event |
| `ping` / `pong` | both | Liveness |
| `presence` | server → client | Current user ids |
| `ack` | server → client | Duplicate client id acknowledged |
| `error` | server → client | Validation, rate limit, or fan-out error |
| `heartbeat` | server → client | Idle keepalive |

### SSE frame

```text
id: 42
event: message
data: {"type":"message","room_id":"...","message":{...}}

```

### New environment settings

| Setting | Default | Purpose |
|---|---|---|
| `CHAT_PRESENCE_TTL_SECONDS` | `30` | Presence expiry after the last heartbeat |
| `CHAT_PRESENCE_HEARTBEAT_SECONDS` | `10` | Presence refresh interval |
| `CHAT_SSE_KEEPALIVE_SECONDS` | `15` | Pub/Sub wait before a keepalive |
| `CHAT_REPLAY_LIMIT` | `500` | Maximum rows per replay query |

### Decision checklist

- [ ] Is the update one-way or two-way?
- [ ] Does the client need browser-native reconnect?
- [ ] Is the message persisted before it is published?
- [ ] Is the client id unique per logical message?
- [ ] Does history use an immutable cursor?
- [ ] Does presence expire without a goodbye?
- [ ] Does every room path check membership?
- [ ] Are proxy buffering and idle timeouts configured?
- [ ] Is Pub/Sub treated as best effort, not a queue?
- [ ] Is there a reconnect test with no gaps and no duplicates?

## What just happened

You added a real-time layer without making Redis the source of truth:

- `chat_rooms`, `chat_room_members`, and `chat_messages` persist rooms, membership, and ordered history.
- `UNIQUE(room_id, client_message_id)` makes retries safe; `insert_message` returns the existing row on a duplicate.
- `POST /chat/rooms/{id}/messages` and the WebSocket path share the same insert and publish logic.
- Each WebSocket has a receiver, a Redis sender, and a presence heartbeat; cleanup cancels both tasks and removes presence.
- SSE authenticates before streaming, subscribes before replay, sends only messages after `Last-Event-ID`, and keeps the stream alive.
- Presence uses `user_id:connection_id` in a Redis sorted set with a heartbeat and TTL, so two tabs and a crashed process behave differently but correctly.
- Two API instances fan out through one Redis channel; a client that misses a publish recovers from PostgreSQL history.
- The exercise set adds backward history, typing indicators, multi-tab presence tests, rate limiting, read receipts, and reconnect testing.

The durable rule is simple enough to remember under pressure: **write it down before you announce it**.

## Next

Chapter 11 adds files, email integrations, and search: pre-signed uploads, safe email links, webhook verification, bulk import/export, and PostgreSQL full-text search. The chat lab’s membership and idempotency patterns will reappear when uploads and webhook deliveries need the same “persist first, side effect second” discipline.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [MDN — WebSockets API](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API) | Browser WebSocket API and lifecycle | The client side of the lab | 🟢 |
| [MDN — Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events) | `EventSource`, event fields, reconnect | The SSE client contract | 🟢 |
| [HTML Standard — Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html) | The exact wire format and parsing rules | Debugging frame-level behavior | 🟡 |
| [FastAPI — WebSockets](https://fastapi.tiangolo.com/advanced/websockets/) | FastAPI WebSocket routes and dependencies | The route shape used here | 🟢 |
| [Starlette — WebSockets](https://starlette.dev/websockets/) | `WebSocket`, accept/close, disconnect handling | The framework underneath FastAPI | 🟢 |
| [Starlette — Responses](https://starlette.dev/responses/) | `StreamingResponse` | How SSE is returned | 🟢 |
| [Redis — `SUBSCRIBE`](https://redis.io/docs/latest/commands/subscribe/) | Pub/Sub subscription semantics | Presence and fan-out | 🟢 |
| [Redis — `PUBLISH`](https://redis.io/docs/latest/commands/publish/) | Publish semantics and subscriber delivery | The fire-and-forget contract | 🟢 |
| [redis-py — Pub/Sub](https://redis.io/docs/latest/develop/use-cases/pub-sub/redis-py/) | Async Pub/Sub with redis-py | The exact client API | 🟡 |
| [PostgreSQL — identity columns](https://www.postgresql.org/docs/current/ddl-identity-columns.html) | `GENERATED ... AS IDENTITY` | Why `seq` is not hand-computed | 🟢 |
| [RFC 9457 — Problem Details](https://www.rfc-editor.org/rfc/rfc9457) | Standard HTTP error shape | The HTTP errors in the lab | 🟡 |
| [websockets — client](https://websockets.readthedocs.io/en/stable/) | Async WebSocket client | The terminal smoke test | 🟢 |
