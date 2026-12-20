# 10.6 — Celery, Brokers, and Tool Selection

Compare Celery, PostgreSQL queues, lighter alternatives, and Kafka against workload requirements.

## Part F — Celery, brokers, and choosing the right tool

### F.1 Celery in five lines

Celery is the most common Python task framework. A minimal app fits in a file:

```python
# projects/backend-journey/task-api/labs/celery-lab/tasks.py
from celery import Celery

app = Celery(
    "celery-lab",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
)


@app.task
def add(a: int, b: int) -> int:
    return a + b
```

Start a worker:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api/labs/celery-lab
uv run --no-project --with "celery[redis]" celery -A tasks worker --pool=solo --loglevel=info
```

Wait for `ready.` (on a cold start this took about 20 seconds in the verified run), then submit from another terminal:

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api/labs/celery-lab
uv run --no-project --with "celery[redis]" python -c "from tasks import add; r = add.delay(20, 22); print('task id', r.id); print('result', r.get(timeout=20))"
```

Expected:

```text
task id 989a1723-eeae-4227-8e08-1eee31c36b5a
result 42
```

The ID changes every run. The result lands in Redis database 1 (the backend), so you can read it after the worker restarts.

Three things to notice:

- **Broker vs backend.** The broker (`db 0`) carries messages; the backend (`db 1`) stores results. They are different concerns.
- **`--pool=solo` on Windows.** Celery's default prefork pool relies on `fork`, which Windows does not have. `solo` runs tasks in one process, which is fine for a lab and not for CPU parallelism.
- **Workers are separate processes.** Celery does not use your FastAPI lifespan, your DI, or your request context. You pass IDs, not ORM objects.
- **Scheduling is a separate process.** Celery Beat publishes periodic tasks on a schedule; it is not the worker. The `run_after` column covers delayed retries, but cron-like schedules need Beat (or a cron job that calls `.delay`).

Save the code above as `projects/backend-journey/task-api/labs/celery-lab/tasks.py` in your own workspace.

### F.2 Celery vs a PostgreSQL queue

| Dimension | PostgreSQL queue (this chapter) | Celery + Redis |
|---|---|---|
| Extra infrastructure | none; uses your database | Redis or RabbitMQ |
| Transactional enqueue | yes, same transaction | no; a separate publish |
| Scheduling | `run_after` column | beat scheduler |
| Retries | your code | built-in policies |
| Result storage | your `jobs` table | result backend |
| Throughput | thousands/min on one DB | higher with a broker |
| Ops burden | vacuum, index, row locks | broker, workers, monitoring |
| Best for | durable business work near the data | fan-out, scheduled tasks, many queues |

The PostgreSQL queue wins when the job must be **atomic with the data** (an import, a report, a payment state change). Celery wins when you need **many producers, routing, schedules, or CPU fan-out** and can accept a non-transactional publish.

A common architecture uses both: the API writes an outbox row in the transaction; a relay publishes to Celery; Celery workers do the heavy fan-out. The outbox closes the dual-write gap between PostgreSQL and the broker.

### F.2b Lighter alternatives

Celery is not the only Python option, and it is not always the right size:

| Tool | Model | Nice when | Cost |
|---|---|---|---|
| **RQ** | Redis-backed simple queue | You want a small API and already run Redis | No transactional enqueue; Redis durability settings matter |
| **Dramatiq** | Redis/RabbitMQ broker, actor model | You want retries and middleware with less config | Another broker to operate |
| **Arq** | asyncio + Redis | Your app is fully async and small | Smaller ecosystem; Redis persistence matters |
| **Huey** | SQLite/Redis/file queue | A single host or a tiny deployment | Limited scale-out |
| **Cloud queue** (SQS, Cloud Tasks) | Managed broker | You do not want to run Redis/RabbitMQ | Vendor coupling, per-message cost |
| **Temporal** | Durable workflow engine | Long-running, multi-step workflows with compensation | Operational complexity |

The decision rule is the same as F.2: if the work must commit atomically with your data, keep the job row in PostgreSQL. If the work is independent and you need routing or schedules, a dedicated worker framework pays for its broker. Do not adopt Temporal to run a 3-row import.

### F.3 When Kafka is the right answer

Kafka is a durable, partitioned **log**, not a task queue. It shines when:

- Multiple independent consumers need the same event stream.
- You need replay (reprocess the last day of events).
- Ordering per key matters at high volume.
- You are building event sourcing or stream processing.

It is a poor first choice for "send one email" or "generate one report." It adds partitions, consumer groups, retention, and operational work. Start with a database queue or a simple broker; move to Kafka when replay and fan-out are real requirements.

### Checkpoint F

- [ ] You can explain broker vs backend.
- [ ] You can explain why Celery workers do not share FastAPI dependencies.
- [ ] You can explain what Celery Beat does and why it is a separate process.
- [ ] You can name one lighter alternative to Celery and its trade-off.
- [ ] You can name one case where the PostgreSQL queue is better.
- [ ] You can name one case where Kafka is justified.

### Active recall — Part F

1. What is the difference between a broker and a result backend?
2. Why does Celery use `--pool=solo` on Windows?
3. Why can Celery not make the enqueue transactional with your database?
4. When is a PostgreSQL queue the better choice?
5. When is Kafka justified?
