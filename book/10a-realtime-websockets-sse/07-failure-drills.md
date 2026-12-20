# 10a.7 — Failure Drills

Diagnose disconnects, restarts, Redis outages, dropped events, duplicate sends, and stale presence.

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
