# 14.4 — Health, Readiness, and Synthetic Checks

Separate liveness from readiness and add synthetic checks that verify user-visible behavior.

## Part D — 🟢 Health, readiness, and synthetic checks

Chapter 13 separated liveness from readiness. Observability adds the outside view.

| Check | Runs from | Question | On failure |
|---|---|---|---|
| `/livez` | orchestrator | process alive? | restart |
| `/readyz` | load balancer | can serve traffic? | remove instance |
| `/api/v1/health` | deploy/smoke | API + DB reachable? | fail deploy |
| Synthetic | outside the network | can a user complete a journey? | page |

```python
# FILE: app/api/v1/health.py (addition)
@router.get("/livez", include_in_schema=False)
async def livez() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz", include_in_schema=False)
async def readyz(db: DbSession) -> dict[str, str]:
    await db.execute(text("SELECT 1"))
    return {"status": "ready"}
```

`/readyz` touches the database; `/livez` does not. A readiness failure removes the instance from rotation; it does not restart it.

A synthetic check is a tiny script (or a hosted monitor) that logs in and reads one record every minute:

```bash
# RUN IN: Any shell
curl -fsS https://api.example.com/api/v1/health
```

**NOT YET RUN** against a real deployment. A health endpoint that only checks "the process is up" cannot catch a broken login flow, a full disk that has not yet failed writes, or a DNS change that makes SMTP unreachable. Synthetic checks catch what internal checks cannot see: the path a user actually takes.

Health endpoints are also a security surface: they must not leak versions, stack traces, or configuration. Return `{"status":"ok"}` publicly; keep detail in logs.

### D.1 Checkpoint

- [ ] Liveness is shallow; readiness checks dependencies.
- [ ] One synthetic journey runs from outside the network.
- [ ] Health responses leak no internals.

---
