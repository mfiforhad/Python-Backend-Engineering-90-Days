# 10a.3 — WebSockets

Authenticate WebSocket handshakes, handle concurrent send/receive tasks, and publish only committed messages.

## Part C — WebSockets

### C.1 The handshake is an authenticated HTTP request

A browser WebSocket API cannot set an `Authorization` header. This is the practical reason the lab accepts `?token=...`. It is a compromise, not a recommendation:

- The URL can appear in access logs, proxy logs, screenshots, and browser history.
- Use a short-lived, single-use ticket in production, or an HttpOnly session cookie, or a WebSocket subprotocol that carries a ticket.
- Keep the access token TTL short and redact query strings in logs.

The route resolves the token with the same helper as HTTP:

```python
# app/api/deps.py
async def authenticate_access_token(token: str | None, db: AsyncSession, settings: Settings) -> User:
    if not token:
        raise UnauthorizedError("Missing access token", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = decode_token(token, settings, ACCESS_TOKEN)
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError(
            "Invalid or expired access token", headers={"WWW-Authenticate": "Bearer"}
        ) from exc
    ...
```

The WebSocket handler cannot use normal HTTP exception middleware after the upgrade. It closes with an application code instead:

```python
# app/api/v1/chat.py
async def _reject_websocket(websocket: WebSocket, code: int, reason: str) -> None:
    # Close codes only reach a browser after the handshake is accepted.
    await websocket.accept()
    await websocket.close(code=code, reason=reason)
```

The handler calls it from each authentication or membership exception:

```python
# app/api/v1/chat.py (inside chat_websocket)
except UnauthorizedError as exc:
    await _reject_websocket(websocket, 4401, exc.detail)
    return
except ForbiddenError as exc:
    await _reject_websocket(websocket, 4403, exc.detail)
    return
except NotFoundError as exc:
    await _reject_websocket(websocket, 4404, exc.detail)
    return
```

Why accept before close? An ASGI server turns a close before `accept()` into an HTTP `403` handshake failure. The browser then reports a failed connection, not your `4401`/`4403` code. Accepting first lets the application close code reach the client. The trade-off is one briefly accepted connection for an unauthorized caller.

The codes are local conventions in the `4000–4999` range. Document them for clients. A browser should not retry a `4403`; it should show “you are not a member”.

### C.2 Three concurrent jobs

A WebSocket handler does three things at once:

1. **Read** client frames.
2. **Send** events from the room’s Redis subscription.
3. **Refresh** presence on a timer.

Think of the handler as a receptionist doing three jobs: answering the phone (receiving frames), listening to the intercom (Redis events), and checking the clock (presence). The lab uses two `asyncio` tasks and the main receive loop:

```python
# app/api/v1/chat.py
async def sender() -> None:
    while True:
        raw = await pubsub.get_message(
            ignore_subscribe_messages=True,
            timeout=settings.chat_sse_keepalive_seconds,
        )
        if raw is None:
            await websocket.send_json({"type": "heartbeat"})
            continue
        await websocket.send_text(raw["data"])

async def heartbeat() -> None:
    while True:
        await asyncio.sleep(settings.chat_presence_heartbeat_seconds)
        await realtime.touch_presence(room_id, user_id, connection_id)

sender_task = asyncio.create_task(sender())
heartbeat_task = asyncio.create_task(heartbeat())
```

The main loop reads JSON:

```python
# app/api/v1/chat.py
while True:
    data = await websocket.receive_json()
    if data.get("type") == "ping":
        await realtime.touch_presence(room_id, user_id, connection_id)
        await websocket.send_json({"type": "pong"})
        continue
    if data.get("type") != "message":
        await websocket.send_json({"type": "error", "code": "unsupported_type"})
        continue
    payload = ChatMessageCreate.model_validate(data)
    ...
```

The cleanup is as important as the happy path:

```python
# app/api/v1/chat.py
finally:
    sender_task.cancel()
    heartbeat_task.cancel()
    await asyncio.gather(sender_task, heartbeat_task, return_exceptions=True)
    await pubsub.unsubscribe()
    await pubsub.aclose()
    await realtime.leave_presence(room_id, user_id, connection_id)
    await _publish_presence(realtime, room_id)
```

Without the cancellation, a disconnected client leaves a Pub/Sub subscriber and a heartbeat task behind. Under churn, that is a memory leak and a Redis connection leak.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI
    participant D as PostgreSQL
    participant R as Redis
    participant P as Peer sockets
    C->>A: WS handshake + token
    A->>A: auth + membership
    A-->>C: accept + ready
    A-->>C: presence event
    C->>A: message frame
    A->>D: INSERT ... ON unique client id
    D-->>A: seq
    A->>R: PUBLISH chat:room:id
    R-->>A: local subscriber
    R-->>P: peer subscribers
    A-->>C: message event
```

Caption: one message is committed before it is published; Redis carries the live notification to every instance.

### C.3 Validate before you persist

The WebSocket wrapper accepts only two frame types: `message` and `ping`. Anything else gets an error event but keeps the connection open:

```python
# app/api/v1/chat.py
try:
    payload = ChatMessageCreate.model_validate(data)
except ValidationError as exc:
    await websocket.send_json(
        {
            "type": "error",
            "code": "invalid_message",
            "detail": "content and client_message_id are required.",
            "errors": exc.errors(include_url=False),
        }
    )
    continue
```

The HTTP schema is reused, so content and id limits cannot drift. `ChatMessageCreate` trims content, rejects blank content, and caps it at 4,000 characters.

A successful client flow looks like this:

```text
client -> {"type":"message","client_message_id":"local-1","content":"hello"}
server -> {"type":"ready","room_id":"...","connection_id":"..."}
server -> {"type":"presence","room_id":"...","users":["..."]}
server -> {"type":"message","message":{...}}  # to every member in the room
client -> {"type":"ping"}
server -> {"type":"pong"}
```

The server sends `ready` after the Redis subscription and presence write, then publishes the `presence` event. The exact shapes are in the P3 spec and the route. Treat them as a protocol: version it if you change it. A mobile client from last month will still connect.

### C.4 Publish after commit

The WebSocket path inserts, then publishes:

```python
# app/api/v1/chat.py
async with factory() as db:
    await require_room_member(db, room_id, user_id)
    message, created = await insert_message(
        db, room_id=room_id, sender_id=user_id, payload=payload
    )

if created:
    if not await publish_message(realtime, message):
        await websocket.send_json(
            {
                "type": "error",
                "code": "fanout_unavailable",
                "detail": "Message saved, but live delivery is unavailable. Reconnect and read history.",
            }
        )
else:
    await websocket.send_json(
        {
            "type": "ack",
            "client_message_id": message.client_message_id,
            "message_id": str(message.id),
            "seq": message.seq,
            "duplicate": True,
        }
    )
```

The membership check runs again before the write, so a user who has left cannot keep posting through an old socket; the handler sends an error and closes with `4403`. A Redis outage does not lose the message; it loses live delivery. The client can reconnect and read history. That is the correct failure mode for a chat system. If the product requires stronger delivery, add an outbox relay or a durable queue, but do not pretend Pub/Sub is durable.

### C.5 Try a WebSocket

Start the server, log in, and create a room as in Part B. Then run a small client:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run python - <<'PY'
import asyncio
import json

import websockets

TOKEN = "PASTE_ACCESS_TOKEN"
ROOM = "PASTE_ROOM_ID"
URL = f"ws://127.0.0.1:8010/api/v1/chat/rooms/{ROOM}/ws?token={TOKEN}"


async def main() -> None:
    async with websockets.connect(URL) as ws:
        print("connected")
        print(await ws.recv())  # ready: {"type":"ready",...}
        await ws.send(
            json.dumps(
                {"type": "message", "client_message_id": "ws-1", "content": "hello socket"}
            )
        )
        while True:
            event = json.loads(await ws.recv())
            if event["type"] == "message":
                print(event["type"], event["message"]["content"])
                break


asyncio.run(main())
PY
```

Expected shape:

```text
connected
{"type":"ready","room_id":"...","connection_id":"..."}
message hello socket
```

The loop skips `presence` and `heartbeat` events until the message arrives. Heartbeats are normal; they stop idle proxies from closing the socket.

### Checkpoint C

- [ ] A missing token closes the socket with `4401`.
- [ ] A non-member closes with `4403`.
- [ ] A message is in the database after it is received.
- [ ] A duplicate client id returns an `ack`, not a second event.
- [ ] Closing the socket removes presence and the Pub/Sub subscriber.

### Active recall — Part C

1. Which three jobs run concurrently in the WebSocket handler?
2. Why can a browser WebSocket not send the normal `Authorization` header?
3. Why does the handler close with a code instead of raising `HTTPException`?
4. What does the handler do with an invalid message frame?
5. Why are both the sender and heartbeat tasks cancelled on disconnect?

### Production considerations — Part C

- Every live socket consumes a file descriptor, a task, and a Redis subscription. Measure before promising a room size.
- A slow client can make a naive send loop buffer without bound. Backpressure is a voicemail box: if the listener never picks up, the queue grows until you cap it or hang up. Use a bounded queue and disconnect a client that falls too far behind.
- WebSocket connections need load-balancer idle timeouts larger than your heartbeat interval.
- Add connection limits per user and per room to blunt abuse.

### Security notes — Part C

- Check `Origin` for browser clients. A token alone does not prove the request came from your page.
- Do not accept arbitrary JSON and pass it to a renderer; validate and escape.
- Do not log full message bodies at INFO. Log ids, lengths, room ids, and outcomes.
- Query tokens leak. Prefer a short-lived ticket or cookie in production, and redact query strings.
