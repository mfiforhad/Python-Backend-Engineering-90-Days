# 10a.2 — Schema, Membership, and Message History

Model rooms, membership, durable message history, authorization, and idempotent inserts.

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
