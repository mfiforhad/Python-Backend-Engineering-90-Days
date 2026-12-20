# 10a — Real-time: WebSockets & SSE

> **You are here:** Stage 4 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → **10a Real-time: WebSockets & SSE** → 11 Files, Email, Integrations & Search
>
> **Roadmap reference:** [Part 10 — Caching, Background Jobs, and Messaging](../archive/Python-Backend-Engineering-90-Days.md#part-10-caching-background-jobs-and-messaging)
>
> **Tier:** 🟡 Professional · **Time:** 7–10 hours · **Prerequisite chapters:** `01`, `05`, `06`, `07`, `08`, `09`, `10`

## What you will build

You will add a real-time chat room to the async Task API and connect it to the P3 project. A message is saved in PostgreSQL first, then fanned out through Redis Pub/Sub to every API process. Browsers can use a WebSocket for chat or Server-Sent Events (SSE) for a one-way feed that can replay missed messages.

```text
task-api/
├── app/
│   ├── api/v1/
│   │   ├── chat.py                     # NEW: rooms, history, WS, SSE, presence
│   │   └── router.py                   # mount the chat router
│   ├── models/
│   │   └── chat.py                     # NEW: rooms, members, messages, seq
│   ├── schemas/
│   │   └── chat.py                     # NEW: request/response contracts
│   ├── services/
│   │   ├── chat.py                     # NEW: membership, history, idempotent insert
│   │   └── realtime.py                 # NEW: Pub/Sub + presence
│   ├── core/config.py                  # presence and replay settings
│   └── main.py                         # app.state.realtime, version 1.4.0
├── migrations/versions/
│   └── 13d5815978dc_add_realtime_chat.py
└── tests/
    └── test_realtime.py                # NEW: REST, WS, SSE, presence, fan-out
```

Routes added:

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/chat/rooms` | Create a room |
| `GET` | `/api/v1/chat/rooms` | List rooms the caller joined |
| `POST` | `/api/v1/chat/rooms/{room_id}/join` | Join idempotently |
| `POST` | `/api/v1/chat/rooms/{room_id}/leave` | Leave |
| `GET` | `/api/v1/chat/rooms/{room_id}/messages` | History after a `seq` cursor |
| `POST` | `/api/v1/chat/rooms/{room_id}/messages` | Post over HTTP |
| `GET` | `/api/v1/chat/rooms/{room_id}/presence` | Online users |
| `WS` | `/api/v1/chat/rooms/{room_id}/ws?token=...` | Bidirectional chat |
| `GET` | `/api/v1/chat/rooms/{room_id}/events?token=...` | SSE with replay |

By the end you will:

- Explain polling, long polling, SSE, and WebSockets, and choose deliberately.
- Persist a message before telling any client it exists.
- Make message sends idempotent with a client id and a database constraint.
- Authenticate a WebSocket and an SSE stream without pretending they are normal `fetch` requests.
- Fan out one message across two API processes with Redis Pub/Sub.
- Track presence with a connection id, a heartbeat, and a TTL.
- Replay only missed messages with `Last-Event-ID`.
- Recognise the failure modes: duplicate messages, gaps, stuck presence, slow clients, and proxy buffering.

## Why it matters

Imagine a classroom.

- **Polling** is a student asking the teacher “Any news?” every thirty seconds. It works, but most answers are “no”, and the student is always a little late.
- **SSE** is a bulletin board by the door. The teacher pins one-way announcements; students read them as they appear. If a student steps out, the board keeps the last event id so they can catch up.
- **WebSockets** are a phone call. Both sides can talk at any time, which is ideal for chat and collaboration.
- **Redis Pub/Sub** is the loudspeaker between classrooms. One teacher speaks into it; every room with a speaker hears the announcement.
- **PostgreSQL** is the notebook. If the speaker crackles or a student was out of the room, the notebook still has the message.

That last point is the central rule of this chapter:

> **Persist first, push second.** A live event is a notification about durable state, never the only copy of it.

A chat feature that loses a message when Redis restarts is not a chat feature. A chat feature that shows the same message twice after a retry is not finished either. The database constraint and the reconnect path are not extras; they are what make the happy path trustworthy.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Polling** | Asking the server repeatedly for changes | `GET /messages` every 2s |
| **Long polling** | Holding a request open until there is news | request waits up to 30s |
| **WebSocket** | A long-lived, two-way connection | chat, cursors, games |
| **Handshake / upgrade** | The HTTP request that becomes a WebSocket | `Upgrade: websocket` |
| **Frame** | One WebSocket message unit | a JSON chat message |
| **SSE** | Server-Sent Events; one-way HTTP stream | notifications, feeds |
| **`text/event-stream`** | The SSE content type | `Content-Type: text/event-stream` |
| **Event id** | A resumable cursor attached to an SSE event | `id: 42` |
| **`Last-Event-ID`** | Browser header sent on SSE reconnect | replay after seq 42 |
| **Fan-out** | Delivering one event to many connections | one room, 100 browsers |
| **Pub/Sub** | Publish/subscribe messaging through a broker | Redis channel per room |
| **Channel** | A named Pub/Sub topic | `chat:room:{uuid}` |
| **Subscriber** | A process or connection listening on a channel | one per live socket |
| **Presence** | Who is currently connected | online user list |
| **Heartbeat** | A small periodic signal that says “still here” | every 10s |
| **Keepalive** | A comment or small event that stops idle timeouts | SSE `: keepalive` |
| **Backpressure** | What happens when a consumer is slower than the producer | slow client buffer |
| **Connection id** | A unique id for one socket or SSE stream | two tabs are two ids |
| **Replay** | Re-sending durable events after a cursor | history after `seq` |
| **Durable log** | Ordered, persisted history | `chat_messages` |
| **Sticky session** | Routing a client to the same server | not required here |
| **Query token** | A token in the URL query string | `?token=...` |
| **TTL** | “Time to live”; seconds before a cache key or presence member expires | presence `30s` |
| **Sorted set** | Redis collection where each member has a numeric score | heartbeat timestamp |
| **Identity column** | Database-generated, ordered integer value | `seq` |
| **CORS** | Browser rule for cross-origin HTTP requests; it does not protect WebSockets | `Origin` header |
| **Origin** | Scheme, host, and port of the page that opened the connection | `https://app.example` |
| **HttpOnly cookie** | Cookie JavaScript cannot read | safer session token |

## Before you start

Use the same `task-api` project from Chapters 05–10.

The commands are written for Git Bash or WSL2 Bash because the login snippets rely on POSIX variables and line continuation. PowerShell external-executable execution was blocked in the authoring environment, so PowerShell variants are not presented as verified (waiver D16). If you use PowerShell, translate the variables (`$env:TOKEN`) and use `curl.exe`; the Git Bash/WSL2 path is the one verified for this chapter.

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv --version
uv run python --version
uv run alembic current
```

Expected shape:

```text
Python 3.12.14
91c2ab7d4e10 (head)
```

That is the Chapter 10 head. After the chapter migration is applied, the current revision becomes `13d5815978dc`. The chat schema uses identity columns and constraints that PostgreSQL 16 also supports; the lab baseline remains PostgreSQL 19.

The versions used for this chapter:

| Tool | Version |
|---|---|
| Python | 3.12.14 |
| FastAPI | 0.165.0 |
| Starlette (via FastAPI) | current dependency |
| SQLAlchemy | 2.1.9 |
| Alembic | 1.20.1 |
| redis-py | 8.2.0 |
| Redis | 7.4.11 (Docker) |
| PostgreSQL | 19.0 |
| Uvicorn | 0.54.0 |
| pytest | 9.2.0 |
| websockets | 17.4 |
| httpx | 0.29.0 |

Start the lab services:

```bash
# RUN IN: Git Bash / WSL2 Bash
docker compose up -d db redis
docker compose ps
```

Expected: both `db` and `redis` are `Up ... (healthy)`; PostgreSQL is published on host port `5433`, Redis on `6379`. If Redis is already using 6379, run `REDIS_PORT=6380 docker compose up -d redis` and set `REDIS_URL=redis://localhost:6380/0` for the lab.

> **PostgreSQL 18+ volume note.** The Compose file mounts the volume at `/var/lib/postgresql`, not `/var/lib/postgresql/data`. The 18+ images use major-version-specific directories under `/var/lib/postgresql`; the old mount path can make the container exit with “there appears to be PostgreSQL data in /var/lib/postgresql/data (unused mount/volume)”. The lab file uses the supported mount. If an old lab volume is in the way, `docker compose down -v` deletes only the lab database — do not run that against a database you care about.

Apply the chapter migration:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run alembic upgrade head
uv run alembic check
```

Expected tail:

```text
Running upgrade 91c2ab7d4e10 -> 13d5815978dc, add realtime chat
No new upgrade operations detected.
```

The WebSocket test client is already available through `uvicorn[standard]`:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run python -c "import websockets, httpx; print(websockets.__version__, httpx.__version__)"
```

Expected:

```text
17.4 0.29.0
```

## Part A — Choose the transport

### A.1 Four ways to learn about a change

A browser needs to know that a task changed, a message arrived, or a job finished. The options differ in who can talk and how much infrastructure they need.

| Approach | Direction | Latency | Browser API | Reconnect | Cost |
|---|---|---|---|---|---|
| Polling | client → server | interval | `fetch` | automatic by next request | wasted requests |
| Long polling | client → server, held | low | `fetch` | request ends/retries | held connections |
| SSE | server → client | low | `EventSource` | built-in with `Last-Event-ID` | one HTTP stream |
| WebSocket | both ways | low | `WebSocket` | you implement it | stateful connection |

Polling is still a good default for a dashboard that refreshes every minute. Long polling is a useful compatibility fallback, but it wastes a request per client per cycle. SSE is excellent for notifications, progress, and feeds because it is just HTTP. WebSockets are the right tool when both sides need to send independently: chat, collaborative editing, multiplayer state, and cursor tracking.

### A.2 SSE or WebSocket?

Use SSE when:

- The server has most or all of the news.
- You want automatic browser reconnection.
- You need to pass through ordinary HTTP infrastructure.
- You only need text events.

Use WebSockets when:

- The client sends frequent messages too.
- You need binary frames.
- You can own reconnect, heartbeat, and backpressure.
- You accept a stateful connection and different proxy rules.

A chat product can legitimately use both: SSE for notifications and WebSockets for the active conversation. This chapter builds both so you can see the trade-off in code, not just in a table.

### A.3 The delivery contract

For every message the system promises:

1. Validate the sender and the room membership.
2. Insert the message with a unique client id.
3. Commit and obtain a monotonic `seq`.
4. Publish a notification to Redis.
5. Let each instance deliver to its local sockets.
6. On reconnect, read history after the last `seq`.

Steps 1–3 are the durable part. Steps 4–5 are best effort. Step 6 is the recovery path. If you reverse steps 3 and 4, a subscriber can receive an id that is not in the database yet, then reconnect and fail to find it. If you skip the uniqueness rule in step 2, a retry can create two messages.

```mermaid
flowchart LR
    A[Client sends message] --> B[FastAPI: auth + membership]
    B --> C[PostgreSQL: INSERT + unique client id]
    C --> D[Commit: seq assigned]
    D --> E[Redis: PUBLISH chat:room:id]
    E --> F[Instance 1 sockets]
    E --> G[Instance 2 sockets]
    C --> H[History: reconnect after seq]
```

Caption: PostgreSQL is the source of truth; Redis only carries live notifications.

### Checkpoint A

- [ ] You can name the transport you would use for a one-way progress feed.
- [ ] You can explain why “publish then save” is a bug.
- [ ] You can explain what `Last-Event-ID` is for.

### Active recall — Part A

1. Why is polling inefficient for chat?
2. Which direction does SSE carry data?
3. What does the WebSocket handshake upgrade?
4. When is SSE a better choice than a WebSocket?
5. What does `Last-Event-ID` let a client do?

### Production considerations — Part A

- Mobile networks drop long-lived connections. Reconnect is normal, not exceptional.
- Proxies and load balancers need WebSocket upgrade support and sensible idle timeouts.
- SSE is HTTP; compression and buffering can turn a live stream into a batch delivery.
- A single process can hold many sockets, but each socket consumes memory and a file descriptor.

### Security notes — Part A

- A WebSocket handshake is not a normal CORS request. Do not assume the browser’s same-origin policy protects it. Check `Origin` for browser clients.
- SSE has the same authentication problem as any GET request; a token in the query string can leak through logs and screenshots.
- Treat every message body as untrusted text and every room id as an authorization input.

## Part B — Schema, membership, and history

### B.1 The three tables

The schema is deliberately small:

```python
# app/models/chat.py
class ChatRoom(Base):
    __tablename__ = "chat_rooms"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ChatRoomMember(Base):
    __tablename__ = "chat_room_members"

    room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_rooms.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        UniqueConstraint("room_id", "client_message_id", name="uq_chat_messages_room_client"),
        Index("ix_chat_messages_room_seq", "room_id", "seq"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_rooms.id", ondelete="CASCADE"), nullable=False
    )
    sender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    client_message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    seq: Mapped[int] = mapped_column(BigInteger, Identity(), nullable=False, unique=True, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

`seq` is a PostgreSQL identity column. It gives every message a total order and a cursor for replay. Gaps are allowed: message 7 may follow message 5 if message 6 was rolled back. Clients should treat `seq` as opaque, not as “the number of messages in the room”.

The composite primary key on `chat_room_members` prevents duplicates. The unique constraint on `(room_id, client_message_id)` is the idempotency rule: a retry with the same client id cannot create a second row.

### B.2 Generate and inspect the migration

The migration in this lab is provided as `13d5815978dc_add_realtime_chat.py`, with `down_revision = "91c2ab7d4e10"`.

Do not run `alembic revision --autogenerate` while following this repository: the migration already exists, so autogenerate would either create an empty revision or a second one on top of the lab head. Read the provided file instead. If you are recreating the migration in a fresh project that has the models and no chat migration, run:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run alembic revision --autogenerate -m "add realtime chat"
```

Alembic assigns a random revision id, so your filename and `down_revision` will differ; use your generated id in the commands below. Expected shape:

```text
Detected added table 'chat_rooms'
Detected added table 'chat_messages'
Detected added table 'chat_room_members'
Generating .../migrations/versions/<generated-id>_add_realtime_chat.py ... done
```

Read the generated file before applying it. Alembic is a tool, not a reviewer. The important pieces are:

```python
# migrations/versions/13d5815978dc_add_realtime_chat.py
op.create_table(
    "chat_messages",
    sa.Column("id", sa.UUID(), nullable=False),
    sa.Column("room_id", sa.UUID(), nullable=False),
    sa.Column("sender_id", sa.UUID(), nullable=False),
    sa.Column("client_message_id", sa.String(length=64), nullable=False),
    sa.Column("seq", sa.BigInteger(), sa.Identity(always=False), nullable=False),
    sa.Column("content", sa.Text(), nullable=False),
    sa.Column(
        "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    ),
    sa.ForeignKeyConstraint(["room_id"], ["chat_rooms.id"], ondelete="CASCADE"),
    sa.ForeignKeyConstraint(["sender_id"], ["users.id"], ondelete="CASCADE"),
    sa.PrimaryKeyConstraint("id"),
    sa.UniqueConstraint("room_id", "client_message_id", name="uq_chat_messages_room_client"),
)
```

Apply and verify:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run alembic upgrade head
uv run alembic check
```

Expected:

```text
No new upgrade operations detected.
```

A round trip is part of the verification:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run alembic downgrade -1
uv run alembic upgrade head
uv run alembic current
```

Expected last line:

```text
13d5815978dc (head)
```

### B.3 Membership is authorization

The service layer keeps the rules in one place:

```python
# app/services/chat.py
async def require_room_member(db: AsyncSession, room_id: UUID, user_id: UUID) -> ChatRoom:
    room = await get_room(db, room_id)
    if not await is_member(db, room_id, user_id):
        raise ForbiddenError("Join the room before reading or posting messages")
    return room
```

Every HTTP route, WebSocket handshake, and SSE start calls this helper. Admins are not special here: chat membership is object-level authorization, not a role check. If the product needs an admin moderation path, add an explicit policy and tests; do not infer it from “admin can do anything”.

The create path adds the creator as a member in the same transaction:

```python
# app/services/chat.py
async def create_room(db: AsyncSession, name: str, creator_id: UUID) -> ChatRoom:
    room = ChatRoom(name=name, created_by=creator_id)
    db.add(room)
    await db.flush()
    db.add(ChatRoomMember(room_id=room.id, user_id=creator_id))
    await db.commit()
    await db.refresh(room)
    return room
```

### B.4 Idempotent inserts and the duplicate race

The unique constraint is only useful if the application handles the expected failure:

```python
# app/services/chat.py
async def insert_message(
    db: AsyncSession, *, room_id: UUID, sender_id: UUID, payload: ChatMessageCreate
) -> tuple[ChatMessage, bool]:
    message = ChatMessage(
        room_id=room_id,
        sender_id=sender_id,
        client_message_id=payload.client_message_id,
        content=payload.content,
    )
    db.add(message)
    try:
        await db.commit()
        await db.refresh(message)
        return message, True
    except IntegrityError:
        await db.rollback()
        existing = await db.scalar(
            select(ChatMessage).where(
                ChatMessage.room_id == room_id,
                ChatMessage.client_message_id == payload.client_message_id,
            )
        )
        if existing is None:
            raise
        return existing, False
```

Two clients can send the same `client_message_id` at the same time. One insert wins; the other hits the unique constraint. The loser rolls back and returns the winning row with `created = False`. The caller must not publish the duplicate again. On a WebSocket, the loser gets an `ack` with `duplicate: true` rather than a second event.

This is optimistic concurrency control. The database is the arbiter; the application does not need a lock around “check then insert”. Think of `client_message_id` as a coat-check ticket: handing in the same ticket twice returns the same coat, not a second coat.

### B.5 HTTP routes and history

The HTTP path is useful for tests, server-rendered clients, and browsers that cannot open a WebSocket. It uses the same `insert_message` function and the same publish path:

```python
# app/api/v1/chat.py
@router.post("/rooms/{room_id}/messages", response_model=ChatMessageRead, status_code=201)
async def post_chat_message(...):
    await require_room_member(db, room_id, current_user.id)
    message, created = await insert_message(
        db, room_id=room_id, sender_id=current_user.id, payload=payload
    )
    if created:
        delivered = await publish_message(request.app.state.realtime, message)
        if not delivered:
            response.headers["X-Realtime-Delivery"] = "unavailable"
    else:
        response.status_code = 200
    return ChatMessageRead.model_validate(message)
```

A failed publish does not fail the write. The `X-Realtime-Delivery: unavailable` header tells an HTTP client that the row is durable but live delivery is down, so the client should reconnect and catch up.

History is keyset pagination, not offset pagination:

```python
# app/api/v1/chat.py
@router.get("/rooms/{room_id}/messages")
async def chat_history(..., after_seq: int = 0, limit: int = 50):
    await require_room_member(db, room_id, current_user.id)
    messages = await list_messages(db, room_id, after_seq=after_seq, limit=limit)
    next_after_seq = messages[-1].seq if messages else after_seq
    return ChatHistoryPage(items=..., next_after_seq=next_after_seq)
```

`OFFSET` is wrong for a live feed: new rows arrive while the client pages, so page 2 can repeat or skip rows. A cursor on immutable `seq` is stable.

Try the HTTP path with the live server:

```bash
# RUN IN: Git Bash / WSL2 Bash
uv run uvicorn app.main:app --port 8010 --reload
```

In another shell, log in with a verified account from Chapter 08 (replace the email and password with your own):

```bash
# RUN IN: Git Bash / WSL2 Bash
EMAIL="you@example.com"
PASSWORD="your-password"
TOKEN=$(curl -s -X POST http://127.0.0.1:8010/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}" \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
```

If the account is not verified, use the verification flow from Chapter 08 first. The admin-only `POST /api/v1/users` route is useful when you control the admin account, but it is not a public registration shortcut.

Create a room and send a message:

```bash
# RUN IN: Git Bash / WSL2 Bash
ROOM=$(curl -s -X POST http://127.0.0.1:8010/api/v1/chat/rooms \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"general"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['id'])")

curl -s -X POST "http://127.0.0.1:8010/api/v1/chat/rooms/$ROOM/messages" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"client_message_id":"curl-1","content":"hello from curl"}'
```

Expected shape:

```json
{"id":"...","room_id":"...","sender_id":"...","client_message_id":"curl-1","seq":1,"content":"hello from curl","created_at":"..."}
```

Repeat the same request. The status is `200` instead of `201`, the `id` is the same, and the history still has one row.

### Checkpoint B

- [ ] The migration round-trips.
- [ ] The creator is a member.
- [ ] A non-member cannot read history.
- [ ] The same client id returns one row.
- [ ] History uses `after_seq`, not `offset`.

### Active recall — Part B

1. Why does `seq` need to be ordered and immutable?
2. What makes two inserts with the same client id safe?
3. What does `insert_message` return when the row already exists?
4. Why does the creator and membership insert share a transaction?
5. Why is offset pagination unsafe for a live feed?

### Production considerations — Part B

- `seq` is global in this lab. A per-room sequence needs a deliberate allocation strategy; do not compute `max(seq) + 1` in application code under concurrency.
- A unique constraint is not a retry policy. Decide what the client should do with a duplicate: acknowledge, ignore, or compare payloads.
- History can grow without bound. Add retention, archival, or a pagination cap before production.
- A room with no members is not automatically deleted; decide whether deletion is soft, scheduled, or manual.

### Security notes — Part B

- Check membership before returning history and before inserting. A `room_id` is not a capability.
- Cap content length in Pydantic and at the database layer if other writers exist.
- Do not put secrets or sensitive tokens in message content. Chat history is often exported, indexed, and retained longer than expected.
- A client-provided id is not a security boundary; it is an idempotency key. Do not trust it for authorization.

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

## Part F — The P3 project

The full project spec is [P3 — Real-Time Chat](projects/P3-realtime-chat.md). The chapter lab is the reference implementation path; the spec defines the acceptance tests, rubric, security requirements, and extension challenges.

Minimum milestones:

| Milestone | Deliverable |
|---|---|
| M3.1 | Schema, rooms, membership, history, idempotent HTTP post |
| M3.2 | Authenticated WebSocket with fan-out and validation |
| M3.3 | SSE replay with `Last-Event-ID` and keepalive |
| M3.4 | Multi-tab presence and cross-instance fan-out |
| M3.5 | Tests, security notes, deployment notes, load evidence |

Do not publish a reference solution before the spec and acceptance tests are frozen. The `book/projects/solutions/` folder is a promise, not a shortcut.

## Part G — Failure drills

Realtime failures look different because the connection is long-lived and the client holds state. For each drill: break the server or the network, then prove the client recovers without losing or duplicating a message. PostgreSQL is the durable log; delivery is best effort.

### G.1 A WebSocket disconnects mid-conversation

**Scenario:** The network drops one socket while other members keep chatting.

<details><summary>What to inspect and prove</summary>

- The server should unregister presence on disconnect (best effort), with the TTL as the backstop.
- The client reconnects with its last `seq` and the server replays `seq > last_seq`.
- A message posted while the client was offline must arrive once after reconnect.

Prove it: close the socket, post a message, reconnect with the cursor, and assert one delivery.

</details>

### G.2 The API process restarts while clients are connected

**Scenario:** One instance is restarted or redeployed.

<details><summary>What to inspect and prove</summary>

- Every socket on that instance dies. In-memory presence and per-connection state vanish.
- Durable history in PostgreSQL and expiring presence keys keep correctness; another instance keeps serving.
- Clients must reconnect with backoff and resume from their cursor, not assume the old connection is alive.

Prove it: restart one instance, confirm clients reconnect to the other, and assert no duplicate history.

</details>

### G.3 Redis is unavailable

**Scenario:** Redis Pub/Sub and presence are down while PostgreSQL is healthy.

<details><summary>What to inspect and prove</summary>

- Cross-instance live fan-out stops. That is a latency failure, not a data-loss failure, because history is durable.
- A client that reconnects with `Last-Event-ID` still gets missed messages from history.
- Presence becomes advisory; keys may expire or fail. Do not block message persistence on presence.
- Decide and document rate-limiter behavior (fail open or fail closed).

Prove it: stop Redis, post a message over HTTP, confirm it persists, reconnect a client, and confirm replay delivers it.

</details>

### G.4 A live event is dropped after delivery

**Scenario:** Pub/Sub drops an event for a subscriber that is briefly detached.

<details><summary>What to inspect and prove</summary>

- Redis Pub/Sub has no replay. The client must detect a gap in `seq` and fetch history.
- Subscribe before replay so a message committed during replay is not lost.
- Treat a missing `seq` as a signal to resync, not as normal.

Prove it: publish while the subscriber is detached, reattach, and assert the gap is filled from history.

</details>

### G.5 A reconnect duplicates a message

**Scenario:** The client reconnects with a cursor it already consumed.

<details><summary>What to inspect and prove</summary>

- Replay must be strictly `seq > last_seq` (and `Last-Event-ID` must be exclusive).
- The client should also dedupe by message id or `seq` as a safety net.
- A cursor set to the id of a message that was already rendered must not render it twice.

Prove it: reconnect twice with the same cursor and assert no duplicate in the rendered history.

</details>

### G.6 One user has two connections

**Scenario:** The same user opens two tabs, then closes one.

<details><summary>What to inspect and prove</summary>

- Presence is keyed by `user_id:connection_id`, so closing one tab keeps the user online.
- Closing the last tab removes the user after the TTL window.
- A stale key from a crashed tab expires.

Prove it: two sockets, close one, assert presence still shows one user; close the second, assert empty after the TTL.

</details>

### G.7 A client sends the same message twice

**Scenario:** The client retries after a timeout, but the first post succeeded.

<details><summary>What to inspect and prove</summary>

- `UNIQUE(room_id, client_message_id)` makes the second insert a no-op, and the server returns the existing row.
- The server must not decrement anything or publish a second `message` event.
- HTTP and WebSocket paths share the same idempotency rule.

Prove it: send the same `client_message_id` twice and assert one row and one event.

</details>

### Active recall — Part G

1. What is durable in this design when Redis is down, and what is lost?
2. Why must a client reconnect with a cursor instead of replaying everything?
3. What does an API restart do to presence, and which mechanism recovers it?
4. Why is `seq > last_seq` the right replay condition?
5. How does the server deduplicate a repeated client message id?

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

Deck export: [`book/revision/10a-realtime-websockets-sse.tsv`](revision/10a-realtime-websockets-sse.tsv), cards `10a-001` to `10a-020`.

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