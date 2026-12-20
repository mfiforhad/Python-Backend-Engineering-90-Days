# 13.6 — Graceful Shutdown, Readiness, and Releases

Drain requests and jobs safely, define meaningful readiness checks, use feature flags, and choose release strategies.

## Part F — 🟡 Graceful shutdown, readiness, and safe releases

### F.1 What happens on deploy

When a platform replaces a container it sends `SIGTERM`, waits for a grace period, then sends `SIGKILL`. If your process ignores `SIGTERM`, in-flight requests are cut off; if readiness never flips, traffic keeps arriving during shutdown.

The sequence you want:

1. Load balancer removes the instance from rotation (**pre-stop**).
2. The process receives `SIGTERM`.
3. Uvicorn stops accepting new connections.
4. In-flight requests finish (within the timeout).
5. The worker stops claiming new jobs and finishes the current one.
6. The process exits `0`; after the grace period, `SIGKILL` is a bug.

### F.2 Uvicorn and the worker

Uvicorn handles `SIGTERM` and waits for active requests up to its shutdown timeout:

```bash
# RUN IN: Any shell (inside the container)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --timeout-graceful-shutdown 20
```

The worker loop (Chapter 10) checks a stop flag between jobs:

```python
# FILE: app/worker.py (shape already in the lab)
stop = asyncio.Event()

# signal handler sets stop, then the loop finishes the current job and exits
```

Rules:

- **Grace period > request timeout.** If a request may take 20 seconds, allow 30.
- **The worker's grace is longer** than the API's, because a job may be mid-payment.
- **Do not kill a worker mid-external-call.** Finish or let the lease expire and leave the job retryable.
- **On Windows**, `SIGTERM` semantics differ; test graceful shutdown in WSL2/Linux, which is what production runs.

### F.3 Readiness checks that actually protect

Two endpoints with different jobs:

| Check | Question | Failure action |
|---|---|---|
| **Liveness** | Is the process alive and not deadlocked? | restart container |
| **Readiness** | Can this instance serve traffic now? | remove from load balancer |

Do **not** put the database in the liveness check. A brief database blip would restart every healthy container at once — a restart storm on top of an outage. Liveness should be shallow; readiness may check dependencies.

The lab's `/api/v1/health` checks the database, so use it for **readiness** and smoke tests, and add a shallow `/livez` if your platform distinguishes them:

```python
# FILE: app/api/v1/health.py (addition)
@router.get("/livez", include_in_schema=False)
async def livez() -> dict[str, str]:
    return {"status": "ok"}
```

### F.4 Feature flags

Ship code dark, turn it on deliberately:

```python
# FILE: app/core/config.py (addition)
export_v2_enabled: bool = False
```

```python
# FILE: app/api/v1/tasks.py (usage)
if settings.export_v2_enabled:
    return export_v2(...)
return export_v1(...)
```

Flag rules:

- **Default off** for risky work; opt in per environment.
- **Kill switch first**: the flag must be able to turn the feature off without a deploy.
- **One owner and an expiry date.** A flag that lives forever is a second code path nobody tests.
- **Never a security boundary.** Authorization is enforced in code, not by whether a flag is on.

### F.5 Rolling vs blue-green vs canary

| Strategy | How | Strength | Cost |
|---|---|---|---|
| **Rolling** | Replace instances a few at a time behind a load balancer | simple, no double capacity | mixed versions during rollout |
| **Blue-green** | Run two full stacks; switch the proxy | instant switch and rollback | double capacity; DB must be compatible |
| **Canary** | Send a small share of traffic to the new version | limits blast radius | needs traffic splitting and good metrics |

All three depend on Chapter 12's tests, the expand/contract rule, and readiness. A blue-green switch with an incompatible schema is just a faster way to take everything down.

### F.6 Rollback

Rollback is a deploy of the **previous image tag**, not `git revert` on the server. Keep:

- the last known-good image **digest**,
- the previous configuration and secrets,
- a tested rollback command,
- a note on whether the migration is reversible. If it is not, roll forward with a fix.

Practice the rollback before you need it. An untested rollback is a hope.

### F.7 Checkpoint

- [ ] `SIGTERM` finishes in-flight work within the grace period.
- [ ] Liveness is shallow; readiness reflects the ability to serve.
- [ ] Feature flags default off and can be killed without a deploy.
- [ ] You can name the rollback image and command.

---
