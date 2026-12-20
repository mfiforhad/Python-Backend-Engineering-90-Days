# 16.2 — Connection Pooling and PgBouncer

Size application pools, reason about total connections, and understand transaction pooling and prepared statements.

## Part B — 🟡 Connections: the pool and PgBouncer

### B.1 Connection lifecycle

A database connection is expensive: TCP, TLS, authentication, and a PostgreSQL backend process with memory. The API should **borrow** connections for a request and return them promptly, not create one per query or hold one while calling a payment provider.

```python
# FILE: app/db/session.py (shape)
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

engine = create_async_engine(
    settings.async_database_url,
    pool_size=8,
    max_overflow=8,
    pool_timeout=5,
    pool_pre_ping=True,
    pool_recycle=1800,
)
Session = async_sessionmaker(engine, expire_on_commit=False)
```

- **`pool_size`**: persistent connections per process.
- **`max_overflow`**: temporary extras above the pool.
- **`pool_timeout`**: how long a request waits before failing; a short timeout turns a hang into a fast `503`.
- **`pool_pre_ping`**: checks liveness on checkout (costs a round trip; use with unreliable networks or failover).
- **`pool_recycle`**: recycles connections after a platform/proxy idle timeout.

A session is a **unit of work**, not a global. Create it per request, close it in a dependency, and never share it across `await` boundaries between concurrent requests.

### B.2 Pool math

```text
API workers × (pool_size + max_overflow)
+ job workers × pool_size
+ admin/backup/migration reserve
≤ max_connections
```

Example for `max_connections=100`:

```text
4 × (8 + 8) = 64
2 × 4       = 8
reserve      20
total        92
```

If you set `max_overflow=100`, the limit is not solved; it is moved into PostgreSQL's error. Exhaustion looks like:

```text
sqlalchemy.exc.TimeoutError: QueuePool limit of size 8 overflow 8 reached
FATAL: sorry, too many clients already
```

Both are symptoms. Check for a leaked session, a slow query holding a connection, or genuinely too much concurrency.

### B.3 PgBouncer

PgBouncer sits between many app connections and few PostgreSQL connections. In **transaction mode**, a server connection is returned after each transaction, so a thousand idle clients can share twenty server connections.

```ini
; FILE: deploy/pgbouncer/pgbouncer.ini
[databases]
app = host=db port=5432 dbname=app

[pgbouncer]
listen_addr = 0.0.0.0
listen_port = 6432
auth_type = scram-sha-256
auth_file = /etc/pgbouncer/userlist.txt
pool_mode = transaction
max_client_conn = 1000
default_pool_size = 20
min_pool_size = 5
reserve_pool_size = 5
server_idle_timeout = 60
```

```text
; FILE: deploy/pgbouncer/userlist.txt (local only; never commit real passwords)
"app" "SCRAM-SHA-256$4096:...$..."
```

The app points at PgBouncer:

```text
DATABASE_URL=postgresql+asyncpg://app:...@pgbouncer:6432/app
```

```yaml
# FILE: compose.prod.yaml (addition)
  pgbouncer:
    image: edoburu/pgbouncer:latest
    environment:
      DB_HOST: db
      DB_USER: app
      DB_PASSWORD: ${POSTGRES_PASSWORD}
      POOL_MODE: transaction
      MAX_CLIENT_CONN: "1000"
      DEFAULT_POOL_SIZE: "20"
    depends_on:
      db:
        condition: service_healthy
    expose: ["6432"]
```

**NOT YET RUN** (no Docker daemon). The image tag is an example; pin a version and read its environment-variable contract.

### B.4 The prepared-statement trap

Transaction pooling breaks session state. The classic failure with asyncpg is prepared statements: asyncpg caches statements on a connection, but the client is no longer pinned to one server connection between transactions.

Symptom:

```text
asyncpg.exceptions.InvalidSQLStatementNameError: prepared statement "__asyncpg_stmt_1__" does not exist
```

Fixes, in order of preference:

1. Disable the client-side statement cache for pooled connections:

```python
engine = create_async_engine(
    settings.async_db_url,
    connect_args={"statement_cache_size": 0},
)
```

2. Use a PgBouncer version and configuration that supports protocol-level prepared statements, if your exact combination is validated.
3. Use **session pooling** for the specific service that needs session state (lower multiplexing).
4. Avoid transaction pooling for features that rely on session state.

Also incompatible or risky in transaction mode: `SET` that must persist, session-level advisory locks (`pg_advisory_lock` instead of `pg_advisory_xact_lock`), `LISTEN`/`NOTIFY` across transactions, temporary tables used later, and server-side cursors held across transactions.

### B.5 Where PgBouncer helps, and where it does not

- **Helps**: many short-lived app connections, serverless bursts, multi-worker apps, database `max_connections` pressure.
- **Does not help**: a single slow query holding a connection for 30 seconds; pool exhaustion from a leak; too few actual database resources.
- **Placement**: in front of the primary for writes, and in front of replicas separately; do not mix read and write connections behind one pool without a reason.

### B.6 Checkpoint

- [ ] Pool size is computed and fits under `max_connections`.
- [ ] The app handles pool timeout as a fast failure.
- [ ] PgBouncer mode is chosen deliberately.
- [ ] Prepared statements are configured for the pooler, and it is tested.

---
