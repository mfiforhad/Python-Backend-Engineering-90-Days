# 10a.1 — Choose the Real-Time Transport

Compare polling, long polling, Server-Sent Events, and WebSockets; define delivery and reconnect guarantees.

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
