# 10a — Real-time: WebSockets & SSE

> **You are here:** Stage 4 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment/README.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → **10a Real-time: WebSockets & SSE** → 11 Files, Email, Integrations & Search
>
> **Roadmap reference:** [Part 10 — Caching, Background Jobs, and Messaging](../../archive/Python-Backend-Engineering-90-Days.md#part-10-caching-background-jobs-and-messaging)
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


## Learning path

This is a Professional extension. Complete Chapters 05–10 first; the Core route does not require this chapter. Read the lessons in order.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [Choose the real-time transport](01-choose-the-real-time-transport.md) | Compare polling, long polling, Server-Sent Events, and WebSockets; define delivery and reconnect guarantees. |
| 2 | [Schema, membership, and message history](02-schema-membership-and-message-history.md) | Model rooms, membership, durable message history, authorization, and idempotent inserts. |
| 3 | [WebSockets](03-websockets.md) | Authenticate WebSocket handshakes, handle concurrent send/receive tasks, and publish only committed messages. |
| 4 | [Server-Sent Events](04-server-sent-events.md) | Build authenticated SSE streams with replay, reconnect handling, and proxy-safe delivery. |
| 5 | [Presence and cross-process fan-out](05-presence-and-cross-process-fanout.md) | Track multiple connections and distribute live events across API instances with Redis Pub/Sub. |
| 6 | [Project P3 — Real-time chat](06-project-p3-realtime-chat.md) | Apply the chapter patterns to the P3 chat project and its acceptance criteria. |
| 7 | [Failure drills](07-failure-drills.md) | Diagnose disconnects, restarts, Redis outages, dropped events, duplicate sends, and stale presence. |
| 8 | [Practice and reference](08-practice-and-reference.md) | Consolidate design choices, troubleshooting, exercises, recall, flashcards, and resources. |

## Chapter outcome

You will build a real-time chat path that persists messages before publishing them, supports authenticated WebSocket and SSE clients, fans out across API instances, and recovers missed events from PostgreSQL.

## Next

Continue to [Chapter 11 — Files, Email, Integrations, and Search](../11-files-email-integrations-search/README.md).

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
