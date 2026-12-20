# 11.5 — Webhooks and Delivery

Sign outgoing webhooks, deliver with leases/retries/dead letters, defend against SSRF, and verify inbound webhooks.

## Part E — Outgoing webhooks (Project M5)

### E.1 Inbound vs outgoing

Most chapters talk about **receiving** webhooks. This project builds the **sender**: another company subscribes to your events, and you call their HTTPS endpoint.

That flips the security model. Your server now makes requests to URLs supplied by users. That is an SSRF risk, and your signature is the receiver's only proof that the call really came from you.

### E.2 Tables

`app/models/webhook.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WebhookEndpoint(Base):
    __tablename__ = "webhook_endpoints"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    secret_ciphertext: Mapped[str] = mapped_column(String(1000), nullable=False)
    previous_secret_ciphertext: Mapped[str | None] = mapped_column(String(1000))
    previous_secret_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class WebhookDelivery(Base):
    __tablename__ = "webhook_deliveries"
    __table_args__ = (
        UniqueConstraint("endpoint_id", "event_id", name="uq_webhook_event"),
        Index(
            "ix_webhook_due",
            "status",
            "next_attempt_at",
            "lease_expires_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    endpoint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("webhook_endpoints.id", ondelete="CASCADE"),
        nullable=False,
    )
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    claim_token: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    response_status: Mapped[int | None] = mapped_column(Integer)
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dead_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
```

The unique constraint prevents duplicate **delivery rows**: the same logical event cannot create two deliveries for one endpoint, no matter how many times the fan-out worker runs. It is not an exactly-once HTTP guarantee. Delivery is at-least-once, and a lease that expires after a send but before the result is committed can produce a duplicate request. Receivers must deduplicate on the event id.

Secrets are encrypted at rest with a Fernet key derived from `SECRET_KEY` (or a dedicated `WEBHOOK_SECRET_ENCRYPTION_KEY`). The API returns a new secret once on create/rotation and never in list responses. Rotation keeps the previous ciphertext until `previous_secret_expires_at`; during the grace window outgoing signatures include both `v1` values so a receiver that has not yet rotated still verifies.

### E.3 Signing

Sign the timestamp **and** the body. The timestamp prevents replay; the body prevents tampering:

```python
import hashlib
import hmac
import time


def sign(secret: str, timestamp: int, body: bytes) -> str:
    base = f"{timestamp}.".encode() + body
    return hmac.new(secret.encode(), base, hashlib.sha256).hexdigest()


def verify(
    secret: str, header: str, body: bytes, tolerance: int = 300
) -> bool:
    parts: dict[str, list[str]] = {}
    for item in header.split(","):
        key, _, value = item.strip().partition("=")
        if key and value:
            parts.setdefault(key, []).append(value)
    try:
        timestamp = int(parts["t"][0])
    except (KeyError, IndexError, ValueError):
        return False
    if abs(time.time() - timestamp) > tolerance:
        return False
    expected = sign(secret, timestamp, body)
    return any(
        hmac.compare_digest(expected, candidate)
        for candidate in parts.get("v1", [])
    )
```

Send it as `X-Webhook-Signature: t=1700000000,v1=<hex>`. During rotation, send
`t=...,v1=<new>,v1=<old>` and accept **any** `v1` that verifies, so a receiver can
rotate without downtime. The receiver must verify the **raw** bytes before parsing
JSON; re-serializing changes whitespace and breaks the hash. Use
`hmac.compare_digest`, not `==`, to avoid a timing side channel.

Sign exactly the bytes you will send. If `payload` can contain UUIDs or datetimes, use a JSON encoder that serializes them deterministically (or store the already-serialized body), otherwise the signing and sending paths can produce different bytes.

### E.4 Delivering with leases, retries, and a dead letter

Do not hold a database lock while calling somebody else's server. A slow receiver
would block a row, a connection, and every worker waiting on that lock. Split the
work into three phases:

1. **Claim** due rows in a short transaction with `SKIP LOCKED`, assign a random
   `claim_token`, and set `status = processing` plus `lease_expires_at`.
2. **Send** outside any transaction. The lease is the only thing stopping another
   worker for the lease duration.
3. **Record** the result with a conditional update on `(id, claim_token,
   status = processing)`. A stale worker whose lease expired cannot overwrite the
   newer claim.

```python
import random
import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import WebhookDelivery, WebhookEndpoint
from app.services.webhook_delivery import sign

MAX_BACKOFF = 3600


async def claim_due(
    db: AsyncSession, settings, *, limit: int = 20
) -> list[tuple[uuid.UUID, uuid.UUID]]:
    now = datetime.now(UTC)
    due = or_(
        and_(
            WebhookDelivery.status == "pending",
            WebhookDelivery.next_attempt_at <= now,
        ),
        and_(
            WebhookDelivery.status == "processing",
            WebhookDelivery.lease_expires_at.is_not(None),
            WebhookDelivery.lease_expires_at < now,
        ),
    )
    rows = (
        await db.scalars(
            select(WebhookDelivery)
            .where(due)
            .order_by(WebhookDelivery.next_attempt_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).all()
    claims = []
    for row in rows:
        token = uuid.uuid4()
        row.status = "processing"
        row.claim_token = token
        row.lease_expires_at = now + timedelta(seconds=settings.webhook_lease_seconds)
        row.last_attempt_at = now
        row.attempts += 1
        claims.append((row.id, token))
    await db.commit()
    return claims


async def send_claim(
    session_factory: async_sessionmaker[AsyncSession],
    delivery_id: uuid.UUID,
    token: uuid.UUID,
    client: httpx.AsyncClient,
    settings,
) -> None:
    async with session_factory() as db:
        row = await db.scalar(
            select(WebhookDelivery).where(
                WebhookDelivery.id == delivery_id,
                WebhookDelivery.status == "processing",
                WebhookDelivery.claim_token == token,
            )
        )
        if row is None:
            return
        endpoint = await db.get(WebhookEndpoint, row.endpoint_id)
        body = canonical_json(
            {"id": str(row.event_id), "type": row.event_type, "data": row.payload}
        )
        if endpoint is None or not endpoint.active:
            await db.rollback()
            await record_result(session_factory, delivery_id, token, settings,
                                success=False, dead=True, error="inactive endpoint")
            return
        url = endpoint.url
        event_type = row.event_type
        secrets = [decrypt_secret(settings, endpoint.secret_ciphertext)]
        if endpoint.previous_secret_ciphertext and endpoint.previous_secret_expires_at:
            if endpoint.previous_secret_expires_at > datetime.now(UTC):
                secrets.append(
                    decrypt_secret(settings, endpoint.previous_secret_ciphertext)
                )
        await db.rollback()

    timestamp = int(datetime.now(UTC).timestamp())
    try:
        assert_safe_url(url, resolve=True)
        response = await client.post(
            url,
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Webhook-Signature": ",".join(
                    [f"t={timestamp}"]
                    + [f"v1={sign(value, timestamp, body)}" for value in secrets]
                ),
                "X-Webhook-Event": event_type,
                "X-Webhook-Delivery": str(delivery_id),
            },
            timeout=httpx.Timeout(settings.webhook_timeout_seconds),
            follow_redirects=False,
        )
    except Exception as exc:  # network failures are retried
        await record_result(session_factory, delivery_id, token, settings,
                            success=False, error=str(exc))
        return

    permanent = (
        400 <= response.status_code < 500
        and response.status_code not in {408, 429}
    )
    await record_result(
        session_factory,
        delivery_id,
        token,
        settings,
        success=response.is_success,
        status_code=response.status_code,
        retry_after=response.headers.get("Retry-After"),
        error=None if response.is_success else f"HTTP {response.status_code}",
        dead=permanent,
    )


async def record_result(
    session_factory,
    delivery_id,
    token,
    settings,
    *,
    success: bool,
    status_code: int | None = None,
    retry_after: str | None = None,
    error: str | None = None,
    dead: bool = False,
) -> None:
    async with session_factory() as db:
        row = await db.scalar(
            select(WebhookDelivery).where(
                WebhookDelivery.id == delivery_id,
                WebhookDelivery.status == "processing",
                WebhookDelivery.claim_token == token,
            )
        )
        if row is None:  # stale lease: another worker owns it now
            return
        row.claim_token = None
        row.lease_expires_at = None
        row.response_status = status_code
        if success:
            row.status = "delivered"
            row.delivered_at = datetime.now(UTC)
            row.last_error = None
        elif dead or row.attempts >= settings.webhook_max_attempts:
            row.status = "dead"
            row.dead_at = datetime.now(UTC)
            row.last_error = (error or "delivery failed")[:1000]
        else:
            row.status = "pending"
            delay: float | None = None
            if retry_after:
                try:
                    delay = min(MAX_BACKOFF, max(0.1, float(retry_after)))
                except ValueError:
                    pass  # HTTP-date parsing omitted here; use parsedate_to_datetime
            if delay is None:
                delay = min(
                    MAX_BACKOFF,
                    settings.webhook_backoff_seconds * 2 ** (row.attempts - 1),
                )
                delay *= random.uniform(0.8, 1.2)
            row.next_attempt_at = datetime.now(UTC) + timedelta(seconds=delay)
            row.last_error = (error or "delivery failed")[:1000]
        await db.commit()
```

The worker loops `claim_due` and `send_claim`. A crash after the send but before
`record_result` leaves the row `processing`; when the lease expires it is claimed
again and the request may be delivered twice. That is the honest contract:
**at-least-once, receiver deduplicates by event id**. The unique `(endpoint_id,
event_id)` row prevents duplicate fan-out, not duplicate HTTP.

An inactive endpoint or an undecryptable secret is terminal: set `dead` without
sending. Retry `5xx`, `408`, `429`, timeouts, and connection errors; treat other
`4xx` responses as permanent and dead-letter them immediately. Honour
`Retry-After` in seconds or HTTP-date form when present; otherwise use capped
exponential backoff with jitter. Replay resets
the row to `pending`, clears the claim/lease fields, and is an explicit operator
action.

### E.5 Protecting against SSRF

A user-supplied URL can point at your own infrastructure:

```text
http://127.0.0.1:8000/admin
http://169.254.169.254/latest/meta-data/iam/security-credentials/
http://[::1]:5432
http://10.0.0.5/internal
```

Validate before storing **and** before every attempt (DNS can change):

```python
import functools
import ipaddress
import socket

import anyio
import httpx


def is_public_ip(value: str) -> bool:
    address = ipaddress.ip_address(value)
    return not (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_reserved
        or address.is_multicast
        or address.is_unspecified
    )


async def assert_public_https(url: str) -> None:
    parsed = httpx.URL(url)
    if parsed.scheme != "https" or not parsed.host:
        raise ValueError("webhook URL must use https")
    resolver = functools.partial(
        socket.getaddrinfo, parsed.host, 443, type=socket.SOCK_STREAM
    )
    infos = await anyio.to_thread.run_sync(resolver)
    addresses = {info[4][0] for info in infos}
    if not addresses or any(not is_public_ip(address) for address in addresses):
        raise ValueError("webhook URL resolves to a non-public address")
```

Also disable redirects (`follow_redirects=False`). If you allow them, you must re-run the check on every hop. Resolving an IP and then letting the HTTP client resolve it again leaves a DNS-rebinding window; the strongest fix is to connect to the validated IP and set the `Host` header/SNI yourself, or force outbound traffic through an egress proxy/firewall that denies private ranges. The URL check in the application is a useful layer, not a proof: document the residual DNS-rebinding risk and choose an egress control for your deployment. For most products, HTTPS-only + no redirects + a block on private ranges + egress filtering is a reasonable baseline.

Do the check before every attempt, not only at endpoint creation, because DNS can change after registration. Endpoint creation still validates the scheme and rejects obvious literals so a bad URL fails fast.

### E.6 Receiving webhooks

The inbound side uses the same signature idea, but the secret belongs to the provider. For example, Stripe signs `t=<timestamp>.<raw body>` with `HMAC-SHA256` and requires the raw body. Two rules:

1. **Verify before parsing or acting.** A forged payment event must not reach business logic.
2. **Deduplicate by the provider's event id** in the same transaction that applies the effect, so a retry cannot double-apply.

Respond `2xx` quickly and do the slow work asynchronously; providers treat timeouts as failures and retry.

### E.7 Project M5 specification

**Problem statement.** Let a tenant register an HTTPS endpoint and receive signed events (`task.created`, `task.completed`) with at-least-once delivery, retries, and a dead letter.

**Functional requirements.**

- Create/list endpoints; show the secret once, encrypt it at rest, and support rotation with a grace window.
- Fan out each event to every active endpoint once per endpoint (unique delivery row).
- Sign with HMAC-SHA256 over `timestamp.body`; include event id and timestamp headers.
- Deliver at-least-once. Retry `5xx`, `429`, timeouts, and connection errors with exponential backoff + jitter; honour `Retry-After`.
- Move to `dead` after a configurable attempt cap; expose a replay endpoint for the owner.
- Claim work with `SKIP LOCKED`, commit the claim, send outside the transaction, and record the result with a claim token.
- Recover expired leases so a worker crash does not strand a delivery.
- Record status code, attempt count, and the last error.

**Non-functional requirements.**

- A slow receiver must not slow other receivers (per-endpoint concurrency limit).
- Delivery must survive an API restart, including a crash between claim and result.
- No request to a private, loopback, or link-local address; document DNS-rebinding residual risk and use egress controls in production.
- Replay a delivery only on explicit operator action, and re-sign it with the current timestamp.
- Receivers can deduplicate on the event id because duplicate HTTP attempts are possible.

**Acceptance tests.**

1. A registered endpoint receives one signed POST per event.
2. A tampered body fails verification.
3. A replayed old signature is rejected outside the tolerance.
4. A `500` response schedules a retry with a later `next_attempt_at`.
5. After the attempt cap, `status = dead` and `dead_at` is set.
6. Two workers cannot claim the same unexpired lease; after a lease expires another worker can reclaim it, and a stale result cannot overwrite the new claim.
7. A URL resolving to `127.0.0.1` is rejected before any request.
8. The endpoint secret is ciphertext at rest and is never returned by list/detail; rotation returns a new secret once.

---
