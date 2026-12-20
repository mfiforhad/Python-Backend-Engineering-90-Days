# 09.3 — Concurrent HTTP Fan-out with HTTPX

Call multiple services concurrently with bounded fan-out, timeouts, partial-failure handling, and network-free tests.

## Part C — Fan out with HTTPX

### C.1 One slow dependency is not an emergency

A status page that calls three services sequentially pays the sum of their latencies:

```text
payments 300 ms + inventory 250 ms + shipping 200 ms = 750 ms
```

If the calls are independent, run them concurrently:

```text
max(300, 250, 200) ≈ 300 ms
```

HTTPX provides an async client with connection pooling, timeouts, and a familiar request API:

```python
import httpx


async def fetch(client: httpx.AsyncClient, url: str) -> int:
    response = await client.get(url)
    return response.status_code
```

Always configure a timeout. The default is generous, and an unbounded call can hang a worker indefinitely:

```python
client = httpx.AsyncClient(timeout=2.0)
```

### C.2 `gather` for partial results

```python
import asyncio


async def statuses(client, urls):
    return await asyncio.gather(*(client.get(url) for url in urls))
```

By default, the first exception cancels the gather and propagates. For a dashboard, one broken partner should not hide the healthy ones. The project's service catches failures per target and returns a `ServiceStatus` for each.

### C.3 Bound concurrency with a semaphore

Fan-out can overwhelm a dependency. If the API has 100 targets or 100 callers, 100 simultaneous outbound requests is a self-inflicted outage:

```python
semaphore = asyncio.Semaphore(max_concurrency)


async def guarded(target):
    async with semaphore:
        return await fetch_one(client, target)
```

The semaphore is a **backpressure** mechanism. It says: at most N calls are in flight; everyone else waits their turn.

### C.4 Timeouts and partial failure

`asyncio.wait_for()` cancels the call when the deadline passes:

```python
try:
    response = await asyncio.wait_for(client.get(target.url), timeout=timeout)
except TimeoutError:
    return ServiceStatus(name=target.name, ok=False, error="timeout", latency_ms=...)
except httpx.HTTPError as exc:
    return ServiceStatus(name=target.name, ok=False, error=str(exc), latency_ms=...)
```

A timeout is not an exception the whole dashboard should inherit. Convert it into a per-service result and keep going.

### C.5 The integration service and route

```python
# app/schemas/integration.py
from pydantic import BaseModel


class ServiceStatus(BaseModel):
    name: str
    ok: bool
    status_code: int | None = None
    latency_ms: float
    error: str | None = None
```

```python
# app/services/integrations.py
import asyncio
import time

import httpx

from app.core.config import IntegrationTarget
from app.schemas.integration import ServiceStatus


async def _fetch_one(
    client: httpx.AsyncClient,
    target: IntegrationTarget,
    timeout: float,
) -> ServiceStatus:
    started = time.perf_counter()
    try:
        response = await asyncio.wait_for(client.get(target.url), timeout=timeout)
    except TimeoutError:
        return ServiceStatus(
            name=target.name,
            ok=False,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            error="timeout",
        )
    except httpx.HTTPError as exc:
        return ServiceStatus(
            name=target.name,
            ok=False,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            error=str(exc),
        )
    return ServiceStatus(
        name=target.name,
        ok=response.is_success,
        status_code=response.status_code,
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
    )


async def fetch_statuses(
    client: httpx.AsyncClient,
    targets: list[IntegrationTarget],
    timeout: float,
    max_concurrency: int,
) -> list[ServiceStatus]:
    semaphore = asyncio.Semaphore(max_concurrency)

    async def guarded(target: IntegrationTarget) -> ServiceStatus:
        async with semaphore:
            return await _fetch_one(client, target, timeout)

    return list(await asyncio.gather(*(guarded(target) for target in targets)))
```

```python
# app/api/v1/integrations.py
from fastapi import APIRouter

from app.api.deps import CurrentUser, HttpClient, SettingsDep
from app.schemas.integration import ServiceStatus
from app.services.integrations import fetch_statuses

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get(
    "/status",
    response_model=list[ServiceStatus],
    summary="Fan out to external services concurrently",
)
async def integration_status(
    client: HttpClient,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> list[ServiceStatus]:
    return await fetch_statuses(
        client,
        settings.integration_targets,
        settings.integration_timeout_seconds,
        settings.integration_max_concurrency,
    )
```

The client is a lifespan-owned resource:

```python
# app/api/deps.py
def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]
```

The targets and limits are settings, so tests and deployments can change them without touching code:

```python
integration_timeout_seconds: float = 2.0
integration_max_concurrency: int = 5
integration_targets: list[IntegrationTarget] = Field(
    default_factory=lambda: [
        IntegrationTarget(name="payments", url="https://example.test/payments/health"),
        IntegrationTarget(name="inventory", url="https://example.test/inventory/health"),
        IntegrationTarget(name="shipping", url="https://example.test/shipping/health"),
    ]
)
```

### C.6 Test fan-out without the network

A real test must not depend on a partner service. `httpx.MockTransport` runs the client against a Python handler:

```python
# tests/test_async.py
def test_integration_fan_out_runs_concurrently() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.15)
        return httpx.Response(200, json={"ok": True})

    async def scenario() -> tuple[float, list]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as mock:
            started = time.perf_counter()
            statuses = await fetch_statuses(
                mock,
                Settings().integration_targets,
                timeout=2.0,
                max_concurrency=5,
            )
            return time.perf_counter() - started, statuses

    elapsed, statuses = asyncio.run(scenario())
    assert [item.name for item in statuses] == ["payments", "inventory", "shipping"]
    assert all(item.ok for item in statuses)
    assert elapsed < 0.35, f"expected a concurrent fan-out, took {elapsed:.3f}s"
```

The timing assertion is deliberately loose. A CI runner is noisy; the test is checking the order of magnitude, not a benchmark. Three sequential 0.15-second calls would take about 0.45 seconds.

The timeout test overrides the settings dependency and makes one handler slower than the deadline:

```python
def test_integration_timeout_becomes_a_partial_failure(client: TestClient) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/payments"):
            await asyncio.sleep(0.2)
        return httpx.Response(200, json={"ok": True})

    fast_settings = app.state.settings.model_copy(
        update={"integration_timeout_seconds": 0.05}
    )
    mock = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    app.dependency_overrides[get_http_client] = lambda: mock
    app.dependency_overrides[get_app_settings] = lambda: fast_settings
    try:
        response = client.get("/api/v1/integrations/status")
    finally:
        app.dependency_overrides.pop(get_http_client, None)
        app.dependency_overrides.pop(get_app_settings, None)

    by_name = {item["name"]: item for item in response.json()}
    assert by_name["payments"]["ok"] is False
    assert by_name["payments"]["error"] == "timeout"
    assert by_name["inventory"]["ok"] is True
```

### Checkpoint C

- The endpoint returns one result per target.
- Three 0.15-second calls finish in well under 0.35 seconds.
- A slow target becomes `ok: false`, `error: "timeout"`; the rest still succeed.
- Tests do not touch the real network.
- The HTTPX client is created once in lifespan and closed on shutdown.

### Active recall — Part C

1. Why is `await` inside a comprehension of `client.get()` calls concurrent?
2. What does a semaphore protect?
3. Why catch `TimeoutError` per target instead of letting it fail the endpoint?
4. Why does `MockTransport` make a concurrency test deterministic?
5. What happens to in-flight requests when the client disconnects?

### Production considerations — Part C

- Set connect, read, write, and pool timeouts separately; one timeout for everything is usually wrong.
- Add retries only for idempotent calls, with jitter and a cap. A retry storm is worse than a failure.
- Use a circuit breaker for a dependency that is failing consistently.
- Reuse one `AsyncClient`; creating a client per request loses pooling and adds TLS handshakes.
- Bound total fan-out per request and globally. A semaphore per request is not a global limit.

### Security notes — Part C

- Validate outbound URLs. User-controlled URLs create SSRF risk (Chapter 08).
- Do not forward the caller's `Authorization` header to third parties.
- Treat external response bodies as untrusted input; validate and cap size.
- Log the target name and status, not secrets or full response bodies.
