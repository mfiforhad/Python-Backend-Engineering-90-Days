# 10a.4 — Server-Sent Events

Build authenticated SSE streams with replay, reconnect handling, and proxy-safe delivery.

## Part D — Server-Sent Events

### D.1 A stream is a response that does not end

SSE is a `text/event-stream` response made of frames:

```text
id: 42
event: message
data: {"type":"message","room_id":"...","message":{...}}

```

A blank line ends the frame. `id` is the cursor. Think of it as a bookmark in a book: the reader says “I stopped at page 42” and the server continues from 43. On reconnect, the browser sends `Last-Event-ID: 42`; the server should send events after 42, not including 42. The browser reconnects by default; if you want to control the delay, send a `retry:` field.

The lab uses SSE for one-way room events and replay. It does not use `sse-starlette`; FastAPI/Starlette’s `StreamingResponse` is enough.

### D.2 Authenticate, subscribe, replay, then stream

The order matters:

1. Resolve the token and membership before returning the response.
2. Subscribe to Redis.
3. Page replay history from PostgreSQL.
4. Send replay events.
5. Forward live Pub/Sub events, skipping any `seq` already sent.
6. Refresh presence on a timer and send a keepalive on idle.

Authenticate and check membership in a short-lived database session, then close it before streaming. Holding one database connection for every open SSE stream is a quota bug.

Subscribing before replay closes a race: if a message arrives between “read history” and “subscribe”, a subscribe-after-replay design loses it. If the message is both in replay and in the Pub/Sub buffer, the `last_sent` check drops the duplicate. The replay loop fetches bounded batches until it catches up, so a client that missed more than `CHAT_REPLAY_LIMIT` rows does not silently skip the rest.

```python
# app/api/v1/chat.py
async def _event_stream(...):
    pubsub = await realtime.subscribe(room_id)
    await realtime.touch_presence(room_id, user_id, connection_id)
    await _publish_presence(realtime, room_id)
    last_sent = last_seq
    last_presence_touch = time.monotonic()

    cursor = last_seq
    while True:
        async with factory() as replay_db:
            replay = await list_messages(
                replay_db, room_id, after_seq=cursor, limit=settings.chat_replay_limit
            )
        if not replay:
            break
        for message in replay:
            yield _sse_event("message", message_event(message), event_id=message.seq)
            last_sent = max(last_sent, message.seq)
        cursor = replay[-1].seq
        now = time.monotonic()
        if now - last_presence_touch >= settings.chat_presence_heartbeat_seconds:
            await realtime.touch_presence(room_id, user_id, connection_id)
            last_presence_touch = now
        if len(replay) < settings.chat_replay_limit:
            break

    while True:
        if await request.is_disconnected():
            break
        now = time.monotonic()
        if now - last_presence_touch >= settings.chat_presence_heartbeat_seconds:
            await realtime.touch_presence(room_id, user_id, connection_id)
            last_presence_touch = now
        raw = await pubsub.get_message(
            ignore_subscribe_messages=True,
            timeout=settings.chat_sse_keepalive_seconds,
        )
        if raw is None:
            yield ": keepalive\n\n"
            continue
        event = json.loads(raw["data"])
        if event["type"] == "message":
            seq = event["message"]["seq"]
            if seq <= last_sent:
                continue
            last_sent = seq
            yield _sse_event("message", event, event_id=seq)
        else:
            yield _sse_event(event["type"], event)
```

The endpoint itself authenticates before returning the streaming response:

```python
# app/api/v1/chat.py
async with factory() as db:
    user = await authenticate_access_token(token, db, settings)
    await require_room_member(db, room_id, user.id)
```

The session closes before the generator starts. If the token is missing, the client gets a normal `401` problem response, not a stream that closes mysteriously.

### D.3 Try SSE with curl

Use the same `TOKEN` and `ROOM` from Part B:

```bash
# RUN IN: Git Bash / WSL2 Bash
curl -N \
  "http://127.0.0.1:8010/api/v1/chat/rooms/$ROOM/events?token=$TOKEN" \
  -H "Last-Event-ID: 0"
```

The `-N` disables curl buffering. Expected shape:

```text
id: 1
event: message
data: {"type":"message","room_id":"...","message":{...}}

id: 2
event: message
data: {"type":"message","room_id":"...","message":{...}}
```

Post another message from a second shell and it appears without a new HTTP request. Press `Ctrl+C` to close the stream.

A reconnect with `Last-Event-ID: 1` should replay only sequence 2 and later. That is the whole point of the cursor.

### D.4 Proxy buffering and compression

SSE fails in a very specific way behind a proxy: everything arrives at once when the stream ends. Causes:

- Nginx `proxy_buffering on`.
- A CDN or compression layer buffering `text/event-stream`.
- A framework response that collects chunks before sending.
- `curl` without `-N`.

The lab sets:

```python
# app/api/v1/chat.py
headers={
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}
```

`X-Accel-Buffering: no` is an Nginx hint. Other proxies need their own configuration. Keep the keepalive interval shorter than the proxy idle timeout.

### D.5 WebSocket or SSE for this project?

| Need | Pick |
|---|---|
| Chat with typing and read receipts | WebSocket |
| Notifications and progress | SSE |
| Browser must reconnect with no library | SSE |
| Mobile client sends frequent frames | WebSocket |
| Server-only live feed | SSE |
| Binary messages | WebSocket |

The lab exposes both because the durable history is shared. A client can use SSE to watch a room and HTTP POST to send; it can switch to WebSocket for the active conversation without changing the data model.

### Checkpoint D

- [ ] A missing SSE token returns `401`.
- [ ] `Last-Event-ID: n` replays only `seq > n`.
- [ ] A live message arrives while the stream is open.
- [ ] A keepalive keeps the connection from timing out.
- [ ] Proxy buffering is disabled or documented.

### Active recall — Part D

1. What does an SSE `id` field mean?
2. Why does the server replay after, not at, `Last-Event-ID`?
3. Why subscribe before replay?
4. What happens if a proxy buffers the stream?
5. When would you choose SSE over a WebSocket?

### Production considerations — Part D

- Cap each replay query and decide what to do with extreme gaps. This lab loops until caught up; a production feed may instead send a `replay_too_large` event and make the client page. Do not hold a database session open for the lifetime of a stream; authenticate with a short-lived session, then release it.
- A keepalive comment does not update the last event id; that is fine. It only proves the connection is alive.
- Use one HTTP/2 connection per SSE stream; browsers have connection limits per origin.
- Close the Redis subscription and remove presence in `finally`; a disconnected stream must not leave resources behind.

### Security notes — Part D

- A query token is especially visible for SSE because the URL is long-lived and may be copied.
- Do not allow arbitrary `Last-Event-ID` to bypass membership; the stream already checks membership.
- Treat event data as JSON, not HTML. Escape on render.
- Do not stream internal error details or stack traces to the browser.
