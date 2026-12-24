# Optional — Messaging Brokers: Kafka and RabbitMQ

> **You are here:** Optional → [Book index](../README.md) → **Optional · Messaging Brokers: Kafka and RabbitMQ**
>
> **Companion chapter:** [10 — Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) (section 10.5)
>
> **Tier:** 🔵 Optional · **Time:** 8–12 hours · **Prerequisite chapters:** `10`, `14`, `18`

## What you will build

A reliable event pipeline for order events: publish from the database through an outbox, consume idempotently, handle failures with retries and a dead-letter path, and compare routing on RabbitMQ with replay on Kafka. You will run both in Docker, then choose one with reasons.

By the end you will be able to:

- Explain broker vs queue vs log.
- Model exchanges/queues/acknowledgements in RabbitMQ.
- Model topics/partitions/offsets/consumer groups in Kafka.
- Guarantee at-least-once delivery and idempotent effects.
- Design ordering, backpressure, and DLQ handling.
- Choose RabbitMQ or Kafka for a stated need.

## Why it matters

Once work crosses a process boundary, delivery becomes a design problem: messages can be lost, duplicated, reordered, or replayed. Brokers give you the primitives; correctness is still your job. This chapter is the difference between "I sent a message" and "the order was charged exactly once even when the network failed".

> 🌍 **Real-world analogy:** RabbitMQ is a postal sorting office that routes each letter to the right mailbox and confirms delivery; Kafka is a durable, append-only newspaper archive you can re-read from any page.

## New terms

| Term | Meaning |
|---|---|
| **Broker** | Middleware that receives and delivers messages |
| **Queue** | Buffer of messages consumed (usually) once |
| **Topic** | Named stream of messages in Kafka |
| **Partition** | Ordered shard of a topic |
| **Offset** | Position of a message in a partition |
| **Consumer group** | Consumers sharing partitions for scale |
| **Exchange** | RabbitMQ router that binds queues by rules |
| **Ack** | Consumer confirms processing |
| **Prefetch** | Max unacked messages per consumer |
| **DLQ / DLX** | Dead-letter queue/exchange for failures |
| **Retention** | How long messages are kept |
| **Replay** | Re-reading past messages |

## Before you start

```bash
# RUN IN: Docker — RabbitMQ
docker run -d --name rabbit -p 5672:5672 -p 15672:15672 rabbitmq:3-management
# UI: http://localhost:15672 (guest/guest)
```

```bash
# RUN IN: Docker — Kafka (KRaft)
docker run -d --name kafka -p 9092:9092 apache/kafka:3.7.0
```

```bash
# RUN IN: Any shell
uv add aio-pika aiokafka
```

> ⚠️ If Docker is not running, every broker step is `NOT YET RUN`. Never claim delivery guarantees you have not exercised.

## Part A — 🔵 Queue vs log

### A.1 The distinction

```mermaid
flowchart LR
    P1[Producer] --> Q[(Queue)]
    Q --> C1[Consumer A]
    Q -. same message .-> C2[Consumer B]
    subgraph Kafka
      T[(Topic partitions)] --> G1[Group 1]
      T --> G2[Group 2]
    end
```

*Figure A.1 — a queue distributes work; a log lets multiple groups read independently and replay.*

- **RabbitMQ (queue):** route work to consumers, ack on completion, remove when done. Great for tasks and RPC-style routing.
- **Kafka (log):** append messages to partitions, retain them, let groups read at their own offsets. Great for event streams, replay, and multiple consumers.

### A.2 Checkpoint

- [ ] You can say which one you would use for background jobs vs an event archive.

## Part B — 🔵 RabbitMQ

### B.1 Exchange, queue, binding

```python
import aio_pika

async def setup(conn):
    ch = await conn.channel()
    await ch.set_qos(prefetch_count=10)
    exchange = await ch.declare_exchange("orders", aio_pika.ExchangeType.TOPIC, durable=True)
    queue = await ch.declare_queue("orders.payments", durable=True, arguments={
        "x-dead-letter-exchange": "orders.dlx",
    })
    await queue.bind(exchange, routing_key="order.created")
    return ch, queue
```

### B.2 Consume with ack

```python
async def consume(ch, queue):
    async with queue.iterator() as it:
        async for message in it:
            async with message.process(requeue=False):
                event = json.loads(message.body)
                await handle_idempotent(event)  # may raise → DLX
```

- `prefetch_count` bounds unacked work (backpressure).
- `message.process(requeue=False)` rejects to the DLX on exception.
- Ack **after** the side effect commits, not before.

### B.3 Checkpoint

- [ ] A published event reaches the consumer and is acked.
- [ ] A forced exception routes the message to the DLX.

## Part C — 🔵 Kafka

### C.1 Topic and partitions

```bash
# RUN IN: Docker (inside kafka container)
kafka-topics.sh --create --topic orders --partitions 6 --replication-factor 1 \
  --bootstrap-server localhost:9092
```

### C.2 Produce with a key

```python
from aiokafka import AIOKafkaProducer

async def produce(producer, order_id, event):
    await producer.send_and_wait(
        "orders",
        key=str(order_id).encode(),          # same key → same partition → order
        value=json.dumps(event).encode(),
    )
```

### C.3 Consume with a group

```python
from aiokafka import AIOKafkaConsumer

consumer = AIOKafkaConsumer(
    "orders", bootstrap_servers="localhost:9092",
    group_id="payments", enable_auto_commit=False,
)
await consumer.start()
async for msg in consumer:
    event = json.loads(msg.value)
    await handle_idempotent(event)
    await consumer.commit()
```

- Key by an aggregate id to preserve per-entity order.
- Commit offsets **after** processing.
- Multiple groups read independently; retention allows replay.

### C.4 Checkpoint

- [ ] Same-key messages land in one partition in order.
- [ ] Two consumer groups both receive the stream.

## Part D — 🔵 Reliability

### D.1 Delivery semantics

| Guarantee | Reality |
|---|---|
| At-most-once | May lose messages |
| At-least-once | May duplicate (the practical default) |
| Exactly-once | Broker-specific; still needs idempotent effects |

Assume at-least-once. Make effects idempotent with a dedupe key (`order_id`, `provider_event_id`).

### D.2 Outbox + idempotent consumer

```mermaid
sequenceDiagram
    participant API
    participant DB as Postgres
    participant Relay
    participant Broker
    participant Consumer
    API->>DB: write change + outbox (one tx)
    Relay->>DB: claim unpublished (SKIP LOCKED)
    Relay->>Broker: publish
    Relay->>DB: mark published
    Broker->>Consumer: deliver (maybe twice)
    Consumer->>Consumer: dedupe by event id
```

*Figure D.2 — the outbox closes the dual-write gap; the consumer closes the duplicate gap.*

### D.3 Ordering, backpressure, DLQ

- Order per key, not globally.
- Bound prefetch/partition concurrency; slow down producers when queues grow.
- Send poison messages to a DLQ; alert; replay after a fix.
- Add tracing so one `trace_id` spans producer → broker → consumer.

### D.4 Checkpoint

- [ ] A duplicated delivery produces one effect.
- [ ] A poison message is isolated and replayable.

## When to use / when not to

**RabbitMQ when:** task distribution, complex routing, per-message ack, modest throughput.

**Kafka when:** high-throughput event streams, replay, multiple independent consumers, log retention.

**Neither when:** a database queue with `SKIP LOCKED` already meets the need (simplest tool first).

## Production considerations

- Persist and replicate; never rely on in-memory brokers.
- Monitor consumer lag, queue depth, DLQ size, and rebalances.
- Size partitions for throughput and parallelism, not by guess.
- Set retention deliberately; storage grows with replay.
- Plan for rebalances and graceful shutdown (drain in-flight work).

## Security notes

- Enable TLS and authentication (SASL) in production.
- Restrict topic/queue permissions per service.
- Do not put secrets or full PII in message bodies.
- Validate message schemas; reject unknown fields.

## Common errors

**1. Lost messages on restart** — auto-commit before processing, or non-durable queues. Commit after processing; declare durable.
**2. Duplicate effects** — no dedupe. Add an idempotent consumer keyed by event id.
**3. Reordering** — random partition keys or multiple consumers per key. Key by aggregate id.
**4. Poison message blocks the queue** — no DLQ. Add a DLX/DLQ and a max-delivery policy.
**5. Consumer lag grows** — too few partitions or slow handler. Scale consumers/partitions; profile the handler.

## Practice

### Exercise 1 — RabbitMQ round trip (30 min)
**Problem:** Publish `order.created` and consume it with an ack. Acceptance: the consumer logs and acks.
<details><summary>Hint 1</summary> Declare a durable exchange and queue.</details>
<details><summary>Hint 2</summary> Set `prefetch_count` and use `message.process`.</details>
<details><summary>Full solution</summary> Use B.1–B.2. Expected: one consumption and ack. Common wrong turn: acking before the handler commits.
</details>

### Exercise 2 — DLX on failure (30 min)
**Problem:** Route a failing message to a dead-letter queue. Acceptance: the DLQ receives it.
<details><summary>Hint 1</summary> Declare a DLX and bind a DLQ.</details>
<details><summary>Hint 2</summary> Reject with `requeue=False`.</details>
<details><summary>Full solution</summary> Set `x-dead-letter-exchange`; raise in the handler; `message.process(requeue=False)` routes to the DLX. Expected: one message in the DLQ. Common wrong turn: `requeue=True` forever, causing a hot loop.
</details>

### Exercise 3 — Kafka ordering (35 min)
**Problem:** Produce 100 events for 5 orders and show per-order order is preserved. Acceptance: same key → same partition.
<details><summary>Hint 1</summary> Use `key=str(order_id)`.</details>
<details><summary>Hint 2</summary> Read each partition's sequence.</details>
<details><summary>Full solution</summary> Produce with the key; consume and assert per-key offsets increase. Expected: per-order order preserved. Common wrong turn: no key, so events spread and reorder.
</details>

### Exercise 4 — Idempotent consumer (35 min)
**Problem:** Deliver the same event twice and prove one effect. Acceptance: dedupe table has one row.
<details><summary>Hint 1</summary> Insert `(consumer, event_id)` with a unique constraint.</details>
<details><summary>Hint 2</summary> On conflict, skip the effect.</details>
<details><summary>Full solution</summary> See Part D.2; catch `IntegrityError` and return. Expected: one charge/row. Common wrong turn: a `SELECT` check without a unique constraint — a race slips through.
</details>

### Exercise 5 — Choose with evidence (25 min)
**Problem:** Write a one-page decision between RabbitMQ and Kafka for the order pipeline. Acceptance: it names throughput, replay, and routing needs.
<details><summary>Hint 1</summary> Do you need replay and multiple long-lived consumers?</details>
<details><summary>Hint 2</summary> Do you need per-message routing and acks?</details>
<details><summary>Full solution</summary> For orders with audit replay and several consumers, Kafka; for task distribution and routing, RabbitMQ; if a DB queue suffices, use none. Expected: a trade-off table. Common wrong turn: choosing Kafka "because scale" without a measured need.
</details>

## Active recall

1. Broker vs queue vs log?
2. When RabbitMQ over Kafka?
3. When Kafka over RabbitMQ?
4. What is a partition, and why does the key matter?
5. What is a consumer group?
6. What does an offset commit mean?
7. What does an ack mean in RabbitMQ?
8. What is prefetch, and why bound it?
9. What is a DLX/DLQ?
10. Why is at-least-once the practical default?
11. How do you get exactly-once effects?
12. What does the outbox pattern solve?
13. What is consumer lag?
14. How do you preserve ordering?
15. How do you apply backpressure?
16. What must be monitored in production?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Broker | Middleware that delivers messages |
| 2 | Queue | Work distributed to consumers |
| 3 | Topic | Named Kafka stream |
| 4 | Partition | Ordered shard of a topic |
| 5 | Offset | Position in a partition |
| 6 | Consumer group | Consumers sharing partitions |
| 7 | Exchange | RabbitMQ router |
| 8 | Binding | Rule linking exchange to queue |
| 9 | Ack | Consumer confirms processing |
| 10 | Prefetch | Unacked message limit |
| 11 | DLX | Dead-letter exchange |
| 12 | Retention | How long messages persist |
| 13 | Replay | Re-read past messages |
| 14 | At-least-once | Duplicates possible, loss not |
| 15 | Idempotent consumer | Dedupe by event id |
| 16 | Outbox | Atomic DB + event write |
| 17 | Consumer lag | Unprocessed backlog |
| 18 | Partition key | Preserves per-key order |
| 19 | Rebalance | Consumers reassigned partitions |
| 20 | Simplest first | DB queue before a broker |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Publish and consume on RabbitMQ. |
| 3 | Add a DLQ and force a failure. |
| 7 | Produce and consume on Kafka with a key. |
| 14 | Prove idempotency on duplicate delivery. |
| 30 | Measure lag under load. |
| 60 | Revisit the broker choice with numbers. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [RabbitMQ Docs](https://www.rabbitmq.com/docs) | Routing and acks | Medium |
| [Kafka Docs](https://kafka.apache.org/documentation/) | Logs, groups, offsets | Hard |
| [microservices.io](https://microservices.io/patterns/) | Outbox, saga | Medium |

## Quick reference

| Need | RabbitMQ | Kafka |
|---|---|---|
| Distribute tasks | Queue + ack | Consumer group |
| Route by rule | Topic exchange | Not native |
| Replay | Limited | Retention + offsets |
| Order per key | Single queue | Partition key |
| Backpressure | Prefetch | Pause/limit concurrency |
| Failure | DLX/DLQ | Retry topic + DLQ |
| Multiple readers | Fanout exchange | Multiple groups |

## Next

Return to the [book index](../README.md), or continue to [Cloud and Terraform](cloud-terraform-and-iac.md).
