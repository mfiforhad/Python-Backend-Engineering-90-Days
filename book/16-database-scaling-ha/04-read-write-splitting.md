# 16.4 — Read/Write Splitting

Route reads and writes deliberately while preserving read-your-writes and staleness guarantees.

## Part D — 🟡 Read/write splitting in the app

### D.1 Two engines, explicit dependencies

Do not auto-route every `SELECT` by inspecting SQL. Route **explicitly** at the endpoint level:

```python
# FILE: app/db/session.py (addition)
write_engine = create_async_engine(settings.async_database_url, ...)
read_engine = create_async_engine(settings.async_replica_url, ...)

WriteSession = async_sessionmaker(write_engine, expire_on_commit=False)
ReadSession = async_sessionmaker(read_engine, expire_on_commit=False)
```

```python
# FILE: app/api/deps.py (shape)
async def get_db() -> AsyncIterator[AsyncSession]:
    async with WriteSession() as session:
        yield session


async def get_read_db() -> AsyncIterator[AsyncSession]:
    if not settings.replica_enabled:
        async with WriteSession() as session:
            yield session
        return
    async with ReadSession() as session:
        yield session
```

Then a read endpoint declares its intent:

```python
@router.get("/tasks")
async def list_tasks(db: Annotated[AsyncSession, Depends(get_read_db)]):
    ...
```

If no replica is configured, the read dependency falls back to the primary. That makes the feature deployable before the replica exists and removable if it causes trouble.

### D.2 Read-your-writes

```python
# FILE: app/api/v1/tasks.py (shape)
@router.post("/tasks", status_code=201)
async def create_task(
    payload: TaskCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    response: Response,
) -> TaskRead:
    task = await create_task(db, payload)
    response.headers["X-DB-Write"] = "primary"
    return task
```

Strategies, from simple to precise:

1. **Sticky reads after a write** for a short window (for example 2 seconds) using a cookie or server-side session. Simple; can exceed the staleness budget under lag.
2. **Route the specific follow-up read to the primary** (the client requests “fresh”). Predictable; the client must cooperate.
3. **LSN token**: return the write's WAL position, and have the replica wait until `pg_last_wal_replay_lsn() >= token` (with a timeout). Precise; more moving parts.
4. **Version column on the row**: a replica that lacks the requested version returns not-found/retry, or the read goes to the primary.

For this course, implement (1) plus an explicit `?fresh=true` escape hatch, and document the budget. The point is that the behavior is **chosen and tested**, not accidental.

### D.3 Replica rules

- **No writes, no migrations, no DDL** on a replica.
- **No `SELECT FOR UPDATE`** or `SERIALIZABLE` writes; a replica is read-only.
- **A replica can lag or be temporarily unavailable**: fall back to the primary or fail closed by policy.
- **A replica can be promoted**: connection strings and roles change; clients must retry.
- **Sequences may be ahead** after failover; do not assume a gap-free audit ID means a lost row.

### D.4 Checkpoint

- [ ] Reads and writes use explicit dependencies.
- [ ] The app falls back cleanly when no replica exists.
- [ ] Read-your-writes has a stated strategy and a test.
- [ ] Replica staleness is bounded by product decision.

---
