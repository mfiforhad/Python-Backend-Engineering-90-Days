# 11.8 — Failure Drills and Practice

Diagnose failures across storage, email, integrations, webhooks, imports, and search; consolidate with exercises and references.

## Part H — Failure drills

Run these deliberately; each should degrade, not corrupt.

| Drill | Inject | Expected behaviour |
|---|---|---|
| S3 down | stop MinIO / block the endpoint | uploads fail closed with `503`; pending rows age out |
| Oversized upload | stream 2× the limit | `413`, no partial file, no row |
| File type spoof | rename an executable to `.png` | `400` from the magic-byte check |
| SMTP down | stop Mailpit / use a bad port | the request still returns; the job retries and dead-letters |
| Webhook receiver 500s | point an endpoint at a failing server | retries with backoff, then `dead`; other endpoints still deliver |
| Duplicate webhook | resend the same event id | one delivery row, one side effect |
| Replayed signature | resend an old signed request | receiver rejects with `401` |
| SSRF attempt | register `http://127.0.0.1:8000` | rejected before any call |
| Malicious CSV | title `=1+1` and a row with a null byte | export neutralized; import reports the bad row |
| Search stale | insert, update, delete, then search | results reflect the new state within the transaction |
| Reindex | `REINDEX INDEX CONCURRENTLY` | writes continue; search returns after completion |

Record what actually happened in `PROGRESS.md`; an untested failure drill is a story, not a mitigation.

---

## When to use / when not to

**Use object storage + pre-signed URLs when:**

- files are larger than a few MB, or
- you run more than one API instance, or
- you want a CDN in front of downloads.

**Keep local storage when:**

- you are learning, or
- you have a single server with a real volume and a backup.

**Send email synchronously only when:**

- it is a local lab, and you accept that a slow SMTP server is a slow API.

**Retry an external call only when:**

- the operation is idempotent or carries an idempotency key.

**Build outgoing webhooks when:**

- another system must react without polling. If a single internal consumer needs the event, a queue is simpler.

**Use PostgreSQL full-text search when:**

- you need keyword search over your own relational data and can live with stemming and basic ranking.

**Reach for Elasticsearch when:**

- you can state a requirement PostgreSQL cannot meet — facets at scale, multilingual analysis, or custom relevance — and you are ready to operate another distributed system.

**Do not:**

- retry a non-idempotent payment;
- store uploaded bytes in a hot table;
- trust `Content-Type`, the filename, or a webhook body;
- render a search snippet with `dangerouslySetInnerHTML` / `innerHTML` without escaping;
- make a bucket public.

## Production considerations — across all parts

- **Quotas and lifecycle rules.** Per-user byte quotas, a retention window for pending uploads, and S3 lifecycle rules for temp objects and old versions.
- **Virus scanning.** Asynchronous, before an object becomes downloadable by other users. Quarantine by default.
- **Provider choice.** Use a transactional email provider (SES, Postmark, Resend, Mailgun) rather than running your own MTA. Warm up sending slowly.
- **Suppression list.** Hard bounces and complaints are permanent; soft bounces retry with a cap.
- **Delivery observability.** Track send, bounce, complaint, and open rates per stream; alert on a sudden drop.
- **Webhook concurrency.** Per-endpoint limits so one slow receiver cannot exhaust workers; a global limit for safety.
- **Secret rotation.** Webhook secrets and DKIM keys rotate. Support two active secrets during a rollover.
- **Backups.** Object storage versioning and a lifecycle policy; database backups cover metadata, not bytes.
- **Search freshness.** Search is a derived view. Never make correctness depend on it.
- **Cost.** Egress and storage are the bill. Pre-signed URLs + a CDN reduce API bandwidth; email volume and complaints affect deliverability and price.

## Security notes — across all parts

- **Validate size while streaming.** Never `await file.read()` a user file without a cap.
- **Sniff magic bytes; do not trust the header.** Re-encode images and strip EXIF.
- **Randomize keys and keep buckets private.** A key is not a permission.
- **Authorize every download.** Return `404` for objects the caller does not own.
- **Serve untrusted files as attachments** with `X-Content-Type-Options: nosniff`; never from your main origin with a script-capable content type.
- **Pre-signed URLs are bearer credentials.** Short TTL, one key, one method; never log them.
- **Escape email templates.** Autoescape HTML; never interpolate untrusted data into headers.
- **Authenticate your mail domain** with SPF, DKIM, and DMARC; start at `p=none` and tighten.
- **Do not put secrets or sensitive PII in email.** A reset link is a short-lived capability, not a password.
- **Verify webhook signatures over the raw body** and reject stale timestamps. Use constant-time comparison.
- **Deduplicate webhook events** in the same transaction as the effect.
- **Block SSRF:** HTTPS only, no redirects, reject loopback/private/link-local/reserved addresses, re-check on every attempt.
- **Neutralize spreadsheet formulas** on export; escape CSV fields.
- **Reject zip bombs and decompression bombs** (image pixel caps, Excel decompressed-size caps).
- **Scope search results by authorization** in SQL, not after fetching.
- **Do not render search snippets as HTML** without a strict allowlist or client-side escaping.

## Common errors and fixes

### 1. `UploadFile` is empty or the request fails with `RuntimeError: Form data requires "python-multipart"`

**Symptom:** `POST /attachments` returns `500`, or FastAPI logs that form parsing requires a dependency.

**Cause:** `python-multipart` is not installed, or the route declares the file with `Body` instead of `File`.

**Fix:** `uv add python-multipart`, restart the server, and declare `file: Annotated[UploadFile, File()]`. Send the body as `multipart/form-data`, not JSON.

### 2. A 10 MB file returns `200` even though the limit is 5 MB

**Symptom:** the upload succeeds and the object is larger than `MAX_UPLOAD_BYTES`.

**Cause:** the code checked `len(await file.read())` after buffering, or the limit was applied to the wrong place (for example only in the schema).

**Fix:** enforce the limit inside the streaming loop, as `LocalStorage.save` does, and raise `PayloadTooLargeError` on the chunk that crosses the boundary. Add a test that streams `limit + 1` bytes.

### 3. A `.png` is rejected even though it is a real PNG

**Symptom:** `400 File content does not match its type`.

**Cause:** the client declared `application/octet-stream`, or the magic table has the wrong prefix for that subtype (for example `image/jpg` instead of `image/jpeg`).

**Fix:** log the declared type and the first 16 bytes. Normalize the declared type against the allowlist, and correct the magic table. Remember that many browsers send `image/jpeg`.

### 4. Email goes to spam

**Symptom:** verification mail arrives in the junk folder, or not at all.

**Cause:** missing or broken SPF/DKIM/DMARC, a mismatched From domain, no unsubscribe, or a brand-new sending domain.

**Fix:** publish one SPF record that includes your provider, enable DKIM signing, start DMARC at `p=none`, inspect aggregate reports, align the From domain with the authenticated domain, add a text part, and warm up slowly.

### 5. Webhook signature always fails

**Symptom:** the receiver returns `401` for every delivery, even valid ones.

**Cause:** the receiver parsed the JSON and re-serialized it before hashing, or hashed only the body without the timestamp.

**Fix:** hash `timestamp + "." + raw_body` exactly as sent. Read the raw bytes once, verify, then parse. Check the header format and the clock skew.

### 6. A retried import creates duplicate tasks

**Symptom:** the job is retried and the row count doubles.

**Cause:** progress was committed after the inserts, or the rows have no natural key and no idempotency mechanism.

**Fix:** commit the task, the `import_rows` record, and `job.processed` together; add unique `(job_id, row_number)` and, when you have a business key, a second unique constraint/upsert. Do not rely on a checkpoint committed after the inserts. Test by killing the worker mid-import and inspecting both task count and `import_rows`.

### 7. Search returns nothing after adding an index

**Symptom:** the column exists but `@@` matches nothing.

**Cause:** the generated column was added but not populated for existing rows (it should be), or the query uses `to_tsquery` with invalid syntax, or the language configuration differs between the column and the query.

**Fix:** confirm `search_vector IS NOT NULL` for a row, run `SELECT search_vector FROM tasks LIMIT 1`, and use `websearch_to_tsquery('english', ...)` with the same configuration. Reindex after changing the expression.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — Streaming upload guard (time-box: 45 minutes)

Add a `POST /attachments` route that accepts only PDF, PNG, JPEG, and WebP, enforces a 2 MB limit while streaming, and rejects a renamed executable.

<details><summary>Hint 1 — direction</summary>
Do not call `file.read()` without a size. Iterate `file.read(64 * 1024)`, count bytes, and stop as soon as the count exceeds the limit. Keep the first 16 bytes for the magic check.
</details>

<details><summary>Hint 2 — specific approach</summary>
Read the first 16 bytes, check them with the magic table, and `seek(0)` before passing the async generator to `storage.save`; the save loop enforces the byte cap and raises `PayloadTooLargeError`. If the database commit fails, delete the saved object and re-raise.
</details>

<details><summary>Full solution</summary>

```python
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, File, Request, UploadFile

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import BadRequestError
from app.models import Attachment
from app.services.storage import matches_magic

router = APIRouter(prefix="/attachments", tags=["attachments"])

ALLOWED = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
}
MAX_BYTES = 2 * 1024 * 1024


async def chunks(file: UploadFile):
    while chunk := await file.read(64 * 1024):
        yield chunk


@router.post("", status_code=201)
async def upload(
    request: Request,
    file: Annotated[UploadFile, File()],
    db: DbSession,
    current_user: CurrentUser,
):
    if file.content_type not in ALLOWED:
        raise BadRequestError("Unsupported file type")
    head = await file.read(16)
    if not matches_magic(file.content_type, head):
        raise BadRequestError("File content does not match its type")
    await file.seek(0)

    key = f"{current_user.id}/{uuid4().hex}"
    storage = request.app.state.storage
    stored = await storage.save(chunks(file), key, MAX_BYTES)
    attachment = Attachment(
        owner_id=current_user.id,
        original_name=(file.filename or "upload")[:255],
        content_type=file.content_type,
        size_bytes=stored.size,
        storage_key=key,
        checksum_sha256=stored.checksum,
    )
    db.add(attachment)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        await storage.delete(key)
        raise
    await db.refresh(attachment)
    return attachment
```

**Expected output:** a 1.5 MB PNG returns `201`; a 3 MB file returns `413`; an `.exe` renamed `.png` returns `400` and leaves no object; a forced commit failure leaves no object.

**Common wrong turns:** reading the whole file first, checking `file.size` (it can be `None` and is not authoritative), and trusting `file.content_type` without the magic check.
</details>

### Exercise 2 — Pre-signed upload + completion (time-box: 50 minutes)

Add `POST /attachments/presign` and `POST /attachments/{id}/complete`. The complete step must `HEAD` the object, read the first bytes with a ranged GET, verify the size, type, and magic bytes, and only then set `status = ready`.

<details><summary>Hint 1 — direction</summary>
Create a `pending` row before signing. Sign a `put_object` URL for that key. On completion, call `head_object` for size/type and a ranged `get_object` for the first 32 bytes.
</details>

<details><summary>Hint 2 — specific approach</summary>
Call `boto3` from `anyio.to_thread.run_sync` because it is synchronous. If `head_object` raises `ClientError` with a `404`, the client never uploaded; return `409` or leave the pending row for reconciliation. Use `get_object(..., Range="bytes=0-31")` for the magic check; metadata alone is not content validation.
</details>

<details><summary>Full solution</summary>

```python
from datetime import UTC, datetime
from uuid import UUID, uuid4

import anyio
from fastapi import Request

from app.api.deps import CurrentUser, DbSession, SettingsDep
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Attachment
from app.schemas.attachment import AttachmentRead, PresignRequest, PresignedUpload
from app.services.storage import matches_magic


@router.post("/presign", response_model=PresignedUpload)
async def presign_upload(
    payload: PresignRequest,
    request: Request,
    db: DbSession,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> PresignedUpload:
    if payload.content_type not in settings.allowed_upload_types:
        raise BadRequestError("Unsupported file type")
    if payload.size_bytes > settings.max_upload_bytes:
        raise BadRequestError("File is too large")

    key = f"{current_user.id}/{uuid4().hex}"
    attachment = Attachment(
        owner_id=current_user.id,
        original_name=payload.filename[:255],
        content_type=payload.content_type,
        size_bytes=payload.size_bytes,
        storage_key=key,
        checksum_sha256="",
        status="pending",
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)

    storage = request.app.state.storage
    url = await anyio.to_thread.run_sync(
        storage.upload_url, key, payload.content_type, settings.presign_expiry_seconds
    )
    return PresignedUpload(
        attachment_id=attachment.id,
        upload_url=url,
        expires_in=settings.presign_expiry_seconds,
    )


@router.post("/{attachment_id}/complete", response_model=AttachmentRead)
async def complete(
    attachment_id: UUID,
    request: Request,
    db: DbSession,
    current_user: CurrentUser,
) -> Attachment:
    attachment = await db.get(Attachment, attachment_id)
    if attachment is None or attachment.owner_id != current_user.id:
        raise NotFoundError("Attachment not found")
    if attachment.status == "ready":
        return attachment
    if attachment.status == "rejected":
        raise BadRequestError(attachment.rejected_reason or "Upload was rejected")

    storage = request.app.state.storage
    try:
        meta = await anyio.to_thread.run_sync(storage.head, attachment.storage_key)
        prefix = await storage.read_prefix(attachment.storage_key, 32)
    except Exception as exc:  # narrow to botocore ClientError in real code
        raise BadRequestError("Upload was not found") from exc

    reason = None
    if meta["ContentLength"] != attachment.size_bytes:
        reason = "Uploaded object size does not match the declared size"
    elif meta.get("ContentType") != attachment.content_type:
        reason = "Uploaded object type does not match"
    elif not matches_magic(attachment.content_type, prefix):
        reason = "Uploaded object content does not match its declared type"
    if reason:
        await storage.delete(attachment.storage_key)
        attachment.status = "rejected"
        attachment.rejected_reason = reason
        await db.commit()
        raise BadRequestError(reason)

    attachment.status = "ready"
    attachment.validated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(attachment)
    return attachment
```

**Expected output:** the client PUTs to the returned URL, calls `complete`, and receives `{"status": "ready"}`. A missing object returns `400`; a mismatched length or magic prefix returns `400`, deletes the object, and marks the row `rejected`.

**Common wrong turns:** trusting the pre-signed URL's declared size, marking `ready` after only a `HEAD`, deleting the object but leaving the row `pending`, and leaving the secret key in client code (it belongs only on the server).
</details>

### Exercise 3 — Verify a webhook signature with replay protection (time-box: 45 minutes)

Write a receiver that verifies `t=<ts>,v1=<hex>` over the raw body, rejects requests older than five minutes, and deduplicates by `X-Webhook-Id`.

<details><summary>Hint 1 — direction</summary>
Read `await request.body()` exactly once before parsing JSON. Parse the header into a dict, check the timestamp skew, then compute the HMAC over `f"{t}.".encode() + body`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `hmac.compare_digest`. Store the event id with a unique constraint and rely on the database to reject a duplicate; translate the integrity error into a `200` acknowledgment.
</details>

<details><summary>Full solution</summary>

```python
import hashlib
import hmac
import json
import time

from fastapi import APIRouter, Request

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def verify(secret: str, header: str, body: bytes, tolerance: int = 300) -> bool:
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
    expected = hmac.new(
        secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256
    ).hexdigest()
    return any(
        hmac.compare_digest(expected, candidate)
        for candidate in parts.get("v1", [])
    )


@router.post("/inbound/payments")
async def receive_payment_webhook(request: Request, db: DbSession):
    raw = await request.body()
    header = request.headers.get("X-Webhook-Signature", "")
    if not verify(request.app.state.settings.payment_webhook_secret, header, raw):
        raise UnauthorizedError("Invalid webhook signature")

    event = json.loads(raw)
    event_id = request.headers.get("X-Webhook-Id") or event["id"]

    # Same transaction: insert the dedupe key and apply the effect.
    try:
        async with db.begin():
            db.add(ProcessedWebhook(event_id=event_id, provider="payments"))
            await apply_payment_event(db, event)
    except IntegrityError:
        return {"received": True, "duplicate": True}

    return {"received": True}
```

Test with a tampered body (expect `401`), an old timestamp (expect `401`), and the same event twice (expect one effect).

**Common wrong turns:** verifying `json.dumps(json.loads(raw))` instead of `raw`, comparing with `==`, and applying the effect before inserting the dedupe key.
</details>

### Exercise 4 — Leased webhook delivery with retries (time-box: 60 minutes)

Deliver each event at least once per endpoint, claim work with short transactions,
recover expired leases, retry `5xx`/timeouts with backoff, and dead-letter after
the cap.

<details><summary>Hint 1 — direction</summary>
Use a `webhook_deliveries` row with a unique `(endpoint_id, event_id)`. Claim due
rows with `FOR UPDATE SKIP LOCKED`, set `status = processing`, a random
`claim_token`, and `lease_expires_at`, then commit before any HTTP call.
</details>

<details><summary>Hint 2 — specific approach</summary>
Send outside the transaction. Record the result with a conditional update on
`(id, claim_token, status = processing)` so a stale worker cannot overwrite a
newer claim. On failure increment `attempts` at claim time and set
`next_attempt_at = now + min(3600, base * 2 ** (attempts - 1)) * jitter`; honour
`Retry-After` when present. At the cap, set `status = dead` and `dead_at`.
Reclaim `processing` rows whose lease has expired.
</details>

<details><summary>Full solution</summary>

```python
import random
import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt_secret
from app.models import WebhookDelivery, WebhookEndpoint
from app.services.webhook_delivery import canonical_json, sign


async def deliver_due(db: AsyncSession, client: httpx.AsyncClient, settings, limit=20):
    now = datetime.now(UTC)
    due = or_(
        and_(WebhookDelivery.status == "pending",
             WebhookDelivery.next_attempt_at <= now),
        and_(WebhookDelivery.status == "processing",
             WebhookDelivery.lease_expires_at.is_not(None),
             WebhookDelivery.lease_expires_at < now),
    )
    rows = (await db.scalars(
        select(WebhookDelivery).where(due)
        .order_by(WebhookDelivery.next_attempt_at)
        .limit(limit).with_for_update(skip_locked=True)
    )).all()
    claims = []
    for row in rows:
        token = uuid.uuid4()
        row.status = "processing"
        row.claim_token = token
        row.lease_expires_at = now + timedelta(seconds=settings.webhook_lease_seconds)
        row.attempts += 1
        claims.append((row.id, token))
    await db.commit()

    delivered = 0
    for delivery_id, token in claims:
        async with db.begin():
            row = await db.scalar(
                select(WebhookDelivery).where(
                    WebhookDelivery.id == delivery_id,
                    WebhookDelivery.status == "processing",
                    WebhookDelivery.claim_token == token,
                )
            )
            if row is None:
                continue
            endpoint = await db.get(WebhookEndpoint, row.endpoint_id)
            if endpoint is None or not endpoint.active:
                row.status = "dead"
                row.dead_at = now
                row.claim_token = None
                row.lease_expires_at = None
                continue
            url, event_type, event_id = endpoint.url, row.event_type, row.event_id
            body = canonical_json(
                {"id": str(event_id), "type": event_type, "data": row.payload}
            )
            secrets = [decrypt_secret(settings, endpoint.secret_ciphertext)]
            if endpoint.previous_secret_ciphertext and endpoint.previous_secret_expires_at:
                if endpoint.previous_secret_expires_at > datetime.now(UTC):
                    secrets.append(
                        decrypt_secret(settings, endpoint.previous_secret_ciphertext)
                    )
        # The transaction is closed here; no database lock during HTTP.
        timestamp = int(datetime.now(UTC).timestamp())
        try:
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
                },
                timeout=settings.webhook_timeout_seconds,
                follow_redirects=False,
            )
            success = response.is_success
            status_code = response.status_code
            retry_after = response.headers.get("Retry-After")
            error = None if success else f"HTTP {status_code}"
        except httpx.HTTPError as exc:
            success, status_code, retry_after = False, None, None
            error = type(exc).__name__

        async with db.begin():
            row = await db.scalar(
                select(WebhookDelivery).where(
                    WebhookDelivery.id == delivery_id,
                    WebhookDelivery.status == "processing",
                    WebhookDelivery.claim_token == token,
                )
            )
            if row is None:
                continue  # stale lease; somebody else owns it now
            row.claim_token = None
            row.lease_expires_at = None
            row.response_status = status_code
            if success:
                row.status = "delivered"
                row.delivered_at = datetime.now(UTC)
                row.last_error = None
                delivered += 1
            elif (
                row.attempts >= settings.webhook_max_attempts
                or (
                    status_code is not None
                    and 400 <= status_code < 500
                    and status_code not in {408, 429}
                )
            ):
                row.status = "dead"
                row.dead_at = datetime.now(UTC)
                row.last_error = (error or "delivery failed")[:1000]
            else:
                row.status = "pending"
                if retry_after and retry_after.isdigit():
                    delay = min(3600, max(1, int(retry_after)))
                else:
                    delay = min(3600, 2 ** (row.attempts - 1))
                    delay *= random.uniform(0.8, 1.2)
                row.next_attempt_at = datetime.now(UTC) + timedelta(seconds=delay)
                row.last_error = (error or "delivery failed")[:1000]
    return delivered
```

**Expected output:** a failing `5xx` endpoint moves from `pending` to `dead` after
the configured attempts, while a `404` is dead immediately; a successful attempt
sets `delivered_at`; two workers cannot hold the same unexpired lease; after expiry
another worker can reclaim the row and a stale result is discarded; a crash after
send can produce a duplicate HTTP request, so the receiver deduplicates on event id.

**Common wrong turns:** sending while holding the row lock, committing the result
without checking the claim token, incrementing attempts only after a successful
send, retrying without jitter, and claiming exactly-once delivery from a unique
row constraint.
</details>

### Exercise 5 — CSV import with an error report (time-box: 60 minutes)

Accept a CSV with `title,description,status`, create valid tasks in a job, and
expose the per-row errors.

<details><summary>Hint 1 — direction</summary>
Validate the header before creating the job. In the worker, use one
`csv.reader(lines)` over the complete file iterator, validate the title length and
status enum, and collect `{row, error}` entries.
</details>

<details><summary>Hint 2 — specific approach</summary>
Commit the task or error row, the `import_rows` record, and `job.processed` in one
transaction. The unique `(job_id, row_number)` constraint makes the checkpoint
safe; derive cumulative counts and the error report from `import_rows`, not from a
per-run list.
</details>

<details><summary>Full solution</summary>

```python
import csv
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ImportRow, Job, Task

STATUSES = {"todo", "in_progress", "done"}
HEADER = ["title", "description", "status"]


async def run_csv_import(job: Job, db: AsyncSession, lines) -> dict:
    reader = csv.reader(lines)
    header = [value.strip().lower() for value in next(reader, [])]
    if header != HEADER:
        raise ValueError("header must be exactly: title,description,status")

    start = job.processed
    for row_number, values in enumerate(reader, start=2):
        if row_number - 1 <= job.processed:
            continue  # already committed by an earlier run
        values = list(values)
        error = None
        if len(values) != 3:
            error = f"expected 3 columns, got {len(values)}"
        else:
            title = values[0].strip()
            description = values[1].strip() or None
            status = (values[2].strip() or "todo").lower()
            if not title or len(title) > 200:
                error = "title must be 1–200 characters"
            elif status not in STATUSES:
                error = f"unknown status: {status!r}"

        if error:
            db.add(ImportRow(job_id=job.id, row_number=row_number,
                             status="error", error=error))
        else:
            task = Task(owner_id=job.owner_id, title=title,
                        description=description, status=status)
            db.add(task)
            await db.flush()
            db.add(ImportRow(job_id=job.id, row_number=row_number,
                             status="created", task_id=task.id))
        job.processed = row_number - 1
        await db.commit()

    rows = (await db.execute(
        select(ImportRow.status, func.count()).where(ImportRow.job_id == job.id)
        .group_by(ImportRow.status)
    )).all()
    counts = dict(rows)
    return {"created": counts.get("created", 0),
            "error_count": counts.get("error", 0),
            "skipped": start}
```

**Expected output:** a valid file reports `created: N`; a file with bad rows
reports the row numbers and still creates the good rows; a re-run resumes; a
quoted newline is one row; errors written before a crash remain in the report.

**Common wrong turns:** `csv.reader([line])` per physical line, committing after
every row without the row record, reporting only the first error, and resetting
counters on retry.
</details>

### Exercise 6 — Ranked search with a typo fallback (time-box: 45 minutes)

Add `GET /search/tasks?q=...` that returns ranked hits with a snippet, and falls back to a trigram match when full-text search returns nothing.

<details><summary>Hint 1 — direction</summary>
Build the `tsquery` with `websearch_to_tsquery`, order by `ts_rank_cd`, and return `ts_headline`. If the result is empty, order by `similarity` using the `%` operator.
</details>

<details><summary>Hint 2 — specific approach</summary>
Scope by owner in SQL. Limit the result. Escape `<mark>` on the client, or use a client-side renderer that does not interpret HTML.
</details>

<details><summary>Full solution</summary>

```python
from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession
from app.models import Task

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/tasks")
async def search_tasks(
    db: DbSession,
    current_user: CurrentUser,
    q: str = Query(min_length=1, max_length=200),
) -> list[dict]:
    tsquery = func.websearch_to_tsquery("english", q)
    rank = func.ts_rank_cd(Task.search_vector, tsquery)
    snippet = func.ts_headline(
        "english",
        func.coalesce(Task.description, Task.title),
        tsquery,
        "StartSel=<mark>, StopSel=</mark>",
    )
    stmt = (
        select(Task, rank, snippet)
        .where(
            Task.deleted_at.is_(None),
            Task.owner_id == current_user.id,
            Task.search_vector.op("@@")(tsquery),
        )
        .order_by(rank.desc(), Task.created_at.desc())
        .limit(20)
    )
    rows = (await db.execute(stmt)).all()
    if not rows:
        fallback = (
            select(Task)
            .where(
                Task.deleted_at.is_(None),
                Task.owner_id == current_user.id,
                Task.title.op("%")(q),
            )
            .order_by(func.similarity(Task.title, q).desc())
            .limit(20)
        )
        rows = [(task, None, None) for task in (await db.scalars(fallback)).all()]

    return [
        {
            "id": task.id,
            "title": task.title,
            "status": task.status,
            "rank": float(score) if score is not None else None,
            "snippet": fragment,
        }
        for task, score, fragment in rows
    ]
```

**Expected output:** `deploy` finds a task titled “Deploy the API”; `deplyo` finds it through the fallback once the trigram threshold is lowered to `0.2` (the default `0.3` is too strict for that typo); another user's tasks never appear.

**Common wrong turns:** filtering by owner after the limit, using `to_tsquery` on raw input (a syntax error becomes a `500`), and returning the snippet as trusted HTML.
</details>

## Active recall

Answer before opening the details.

<details><summary>1. What are magic bytes, and why check them?</summary>
The first bytes of a file identify its real format. Checking them rejects a renamed executable or a file whose declared `Content-Type` is wrong; the header is a hint, the bytes are evidence.
</details>

<details><summary>2. Why is a pre-signed URL dangerous?</summary>
It is a bearer credential: anyone holding it can perform the scoped operation until it expires. Use a short TTL, a random single-object key, and verify the object after upload.
</details>

<details><summary>3. Why keep file bytes out of PostgreSQL?</summary>
Large blobs bloat the database, slow backups and replication, compete with transactional I/O, and cannot be served by a CDN. Store metadata in PostgreSQL and bytes in object storage.
</details>

<details><summary>4. What does SPF authenticate?</summary>
The sending IP: it lists servers allowed to send mail for a domain. It does not sign the message; DKIM does.
</details>

<details><summary>5. What does DMARC add?</summary>
A policy (none/quarantine/reject) for receivers when SPF and DKIM fail, plus a reporting address, and a requirement that the authenticated domain aligns with the From domain.
</details>

<details><summary>6. Which HTTP methods are safe to retry?</summary>
Idempotent ones: `GET`, `PUT`, `DELETE`, and `POST` only when it carries an idempotency key or the endpoint is idempotent. Retrying a plain `POST` charge can double-charge.
</details>

<details><summary>7. What problem does a circuit breaker solve that a retry does not?</summary>
A retry handles a transient blip. A breaker stops calling a dependency that is persistently failing, failing fast and allowing it to recover instead of amplifying load.
</details>

<details><summary>8. Why sign a webhook over the timestamp and the raw body?</summary>
The body stops tampering; the timestamp stops replay. Hashing the raw bytes avoids a mismatch caused by re-serializing JSON.
</details>

<details><summary>9. What is SSRF?</summary>
Server-Side Request Forgery: an attacker makes your server call an internal or privileged address. Outgoing webhooks are a classic vector; block private/loopback/link-local ranges and re-check DNS.
</details>

<details><summary>10. Why deduplicate webhook events with a unique constraint?</summary>
Providers retry, so the same event arrives more than once. A database constraint makes duplication impossible even under concurrent delivery, and the effect can be applied in the same transaction.
</details>

<details><summary>11. What is a `tsvector`?</summary>
PostgreSQL's normalized, indexed representation of a document: lexemes, positions, and weights. A GIN index over it makes full-text matching fast.
</details>

<details><summary>12. Why prefer `websearch_to_tsquery` over `to_tsquery` for user input?</summary>
It accepts natural search syntax (quoted phrases, `OR`, `-`) and does not raise on stray operators, so arbitrary input cannot cause a `500`.
</details>

<details><summary>13. What does `pg_trgm` add?</summary>
Three-character n-gram similarity, enabling typo-tolerant matching and accelerating `ILIKE '%term%'` with a GIN/GiST index.
</details>

<details><summary>14. When should you move from PostgreSQL FTS to Elasticsearch?</summary>
When you can name a requirement PostgreSQL cannot meet: large-scale faceting, rich multilingual analysis, custom relevance, or hundreds of millions of documents — and you can operate another distributed system.
</details>

<details><summary>15. How do you prevent CSV formula injection?</summary>
Neutralize cells beginning with `=`, `+`, `-`, or `@` (for example prefix with `'`) and escape fields per RFC 4180 when exporting user-controlled data.
</details>

<details><summary>16. Explain HTTP uploads to a child <span aria-hidden="true">🧸</span></summary>
You hand a parcel to a clerk. The clerk checks the size and what is inside, gives it a random ticket number, and puts it in the storeroom. The lobby stays clean, and anyone with the right ticket can pick it up — so tickets must expire.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Re-run the upload lab; explain magic bytes and pre-signed URLs aloud. |
| **Day 3** | Verify a webhook signature; send a tampered body and an old timestamp. |
| **Day 7** | Add SPF/DKIM/DMARC notes to your email runbook; send through Mailpit. |
| **Day 14** | Implement the M2 import error report and the CSV-injection guard. |
| **Day 30** | Add ranked search to the P2 product catalog; read one `EXPLAIN` plan. |
| **Day 60** | Design a webhook delivery service on paper: schema, retries, SSRF, dead letter. Then write the acceptance tests. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 11-001 | Multipart/form-data | HTTP body format for files plus form fields |
| 11-002 | Magic bytes | First bytes that reveal a file's real type |
| 11-003 | Content sniffing | Checking bytes rather than trusting `Content-Type` |
| 11-004 | Object storage | Service that stores blobs by key (S3, GCS, MinIO) |
| 11-005 | Pre-signed URL | Short-lived signed URL granting scoped access to one object |
| 11-006 | `Content-Disposition` | Header that says display inline or download as attachment |
| 11-007 | Decompression bomb | Small file that expands to huge memory or disk |
| 11-008 | EXIF | Metadata in photos such as GPS and camera model |
| 11-009 | SPF | DNS record listing IPs allowed to send mail for a domain |
| 11-010 | DKIM | Cryptographic signature that mail is authentic and unmodified |
| 11-011 | DMARC | Policy and reporting when SPF/DKIM fail, plus alignment |
| 11-012 | Alignment | Authenticated domain matches the From domain |
| 11-013 | Hard bounce | Permanent delivery failure; suppress the address |
| 11-014 | Circuit breaker | Stops calls to a failing dependency until it recovers |
| 11-015 | Bulkhead | Isolates resources per dependency |
| 11-016 | HMAC | Keyed hash proving integrity and authenticity |
| 11-017 | Replay attack | Resending a valid old request; stopped by timestamps and dedupe |
| 11-018 | SSRF | Forcing your server to call internal or privileged addresses |
| 11-019 | `tsvector` | PostgreSQL normalized document with lexemes and weights |
| 11-020 | `pg_trgm` | Trigram extension for fuzzy matching and `ILIKE` indexes |

Deck export: [`book/revision/11-files-email-integrations-search.tsv`](../revision/11-files-email-integrations-search.tsv).

## Quick reference

### Commands

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
docker compose up -d db redis mailpit
uv run alembic upgrade head
uv run alembic check
uv run pytest tests/test_uploads.py tests/test_webhooks.py tests/test_search.py -q
uv run pytest -q
uv run ruff check app tests
uv run mypy app tests
uv run uvicorn app.main:app --port 8012
```

### File map

| File | Responsibility |
|---|---|
| `app/models/attachment.py` | File metadata, key, checksum, status |
| `app/models/webhook.py` | Endpoints and delivery attempts |
| `app/models/task.py` | Generated `search_vector` |
| `app/services/storage.py` | Local and S3 storage, magic bytes |
| `app/services/webhook_delivery.py` | Sign, verify, retry, dead-letter |
| `app/services/search.py` | Full-text and trigram queries |
| `app/api/v1/attachments.py` | Upload, presign, complete, download |
| `app/api/v1/webhooks.py` | Endpoint CRUD and inbound receiver |
| `app/api/v1/search.py` | Ranked search endpoint |
| `migrations/versions/4f2a9c7e1b55_...` | Tables, generated column, indexes |
| `tests/test_uploads.py` | Size, type, authz, cleanup |
| `tests/test_webhooks.py` | Signature, replay, dedupe, retries |
| `tests/test_search.py` | Ranking, scoping, typo fallback |

### Storage decision

| Requirement | Choose |
|---|---|
| one server, small files, lab | local disk + volume |
| multiple instances, large files, CDN | S3-compatible object storage |
| no API bandwidth for uploads | pre-signed PUT |
| private downloads at scale | pre-signed GET or CDN signed cookies |

### Webhook headers

```text
X-Webhook-Id: <event uuid>
X-Webhook-Timestamp: 1700000000
X-Webhook-Signature: t=1700000000,v1=<hex hmac>
```

### New environment settings

| Setting | Default | Purpose |
|---|---|---|
| `STORAGE_BACKEND` | `local` | `local` or `s3` |
| `STORAGE_DIR` | `./var/uploads` | Local storage root |
| `MAX_UPLOAD_BYTES` | `5242880` | Streaming upload cap (5 MB) |
| `ALLOWED_UPLOAD_TYPES` | `image/png,image/jpeg,application/pdf` | Type allowlist |
| `PRESIGN_EXPIRY_SECONDS` | `300` | Upload/download URL lifetime |
| `S3_BUCKET` | — | Bucket name |
| `S3_ENDPOINT_URL` | — | MinIO or AWS endpoint |
| `S3_REGION` | — | Signing region |
| `SMTP_HOST` / `SMTP_PORT` | — / `1025` | Mail server |
| `SMTP_USE_TLS` | `false` | STARTTLS |
| `SMTP_USER` / `SMTP_PASSWORD` | — | Provider credentials |
| `WEBHOOK_TIMEOUT_SECONDS` | `5` | Per-attempt timeout |
| `WEBHOOK_MAX_ATTEMPTS` | `8` | Dead-letter threshold |
| `IMPORT_MAX_ROWS` | `50000` | Import row cap |

### Decision checklist

- [ ] Is the size capped while streaming?
- [ ] Are the bytes sniffed, not just the header?
- [ ] Is the storage key random and owner-scoped?
- [ ] Is the bucket private, with a short-lived signed URL?
- [ ] Does email send from a worker with a text part and escaped HTML?
- [ ] Are SPF, DKIM, and DMARC published and monitored?
- [ ] Is the external call retried only when idempotent?
- [ ] Does the webhook signature cover the timestamp and the raw body?
- [ ] Is the event id deduplicated in the same transaction as the effect?
- [ ] Is the webhook URL HTTPS-only and free of private IPs?
- [ ] Does the CSV import resume and report per-row errors?
- [ ] Does search use a GIN index and scope by owner?

## What just happened

You added four integrations without letting any of them own your correctness:

- Uploads stream through a size guard, are sniffed for their real type, and store metadata in PostgreSQL while bytes live in local or object storage.
- Pre-signed URLs move the bytes off your API; completion verifies the object before `status = ready`.
- Email moved out of the request path into the worker, renders autoescaped templates, and relies on SPF, DKIM, and DMARC for delivery.
- Third-party calls use timeouts, narrow retries, jitter, and a per-dependency breaker; fallbacks never fake a write.
- Outgoing webhooks sign `timestamp.body`, deduplicate with a unique constraint, retry with backoff, and dead-letter; URLs are HTTPS-only and SSRF-checked.
- Bulk import streams, validates, resumes, and reports row errors; export neutralizes spreadsheet formulas.
- Search is a derived view over PostgreSQL: a generated `tsvector`, a GIN index, ranked queries, and a trigram fallback, with a documented path to Elasticsearch.

The rule to carry forward: **your database is the record, and every external system is a cache, a courier, or a copy.**

## Next

Chapter 12 turns this code into something you can change safely: pytest depth, test databases, `testcontainers`, Hypothesis, Schemathesis, Playwright, CI checks, and a code-review practice lab. The uploads, webhooks, and search code added here is ideal material — each has a failure mode worth a test.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [FastAPI — Request Files](https://fastapi.tiangolo.com/tutorial/request-files/) | `UploadFile`, `File`, multipart | The upload route shape | 🟢 |
| [Starlette — Requests](https://starlette.dev/requests/) | Form parsing and file uploads | What FastAPI wraps | 🟢 |
| [MDN — MIME types](https://developer.mozilla.org/en-US/docs/Web/HTTP/MIME_Types) | Media types and `multipart/form-data` | Why labels are not evidence | 🟢 |
| [OWASP — File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) | Upload threats and controls | The security checklist for Part A | 🟡 |
| [AWS — Pre-signed URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html) | Signing, expiry, and scope | The direct-upload design | 🟡 |
| [boto3 — Pre-signed URLs](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/s3-presigned-urls.html) | The client API used here | Working code for Part B | 🟢 |
| [AWS — S3 security best practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html) | Private buckets, encryption, policies | Production defaults | 🟡 |
| [Pillow — `MAX_IMAGE_PIXELS`](https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.MAX_IMAGE_PIXELS) | Decompression-bomb protection | Safe image processing | 🟡 |
| [RFC 7489 — DMARC](https://www.rfc-editor.org/rfc/rfc7489) | The DMARC specification | Policy and alignment details | 🟡 |
| [RFC 7208 — SPF](https://www.rfc-editor.org/rfc/rfc7208) | The SPF specification | Why one record matters | 🟡 |
| [RFC 6376 — DKIM](https://www.rfc-editor.org/rfc/rfc6376) | The DKIM specification | Signing and canonicalization | 🟡 |
| [Gmail — Email sender guidelines](https://support.google.com/a/answer/81126) | Real receiver requirements | The practical deliverability bar | 🟢 |
| [Jinja2 — Templates](https://jinja.palletsprojects.com/) | Template syntax and autoescaping | The email templates | 🟢 |
| [HTTPX — Timeouts](https://www.python-httpx.org/advanced/timeouts/) | Timeout configuration | Part D | 🟢 |
| [Tenacity — Retries](https://tenacity.readthedocs.io/) | Backoff and retry policies | A library alternative | 🟢 |
| [OWASP — SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) | SSRF vectors and defenses | The webhook URL checks | 🟡 |
| [Standard Webhooks](https://www.standardwebhooks.com/) | A signing convention for webhooks | Interoperable signatures | 🟡 |
| [Stripe — Webhook signatures](https://docs.stripe.com/webhooks/signatures) | Timestamp + raw-body HMAC | A production reference | 🟡 |
| [GitHub — Validating webhook deliveries](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries) | HMAC verification example | Another real contract | 🟢 |
| [OWASP — CSV Injection](https://owasp.org/www-community/attacks/CSV_Injection) | Formula injection | The export guard | 🟢 |
| [openpyxl — Read-only mode](https://openpyxl.readthedocs.io/en/stable/optimized.html) | Large workbook handling | The Excel import option | 🟡 |
| [PostgreSQL — Full-text search](https://www.postgresql.org/docs/current/textsearch.html) | `tsvector`, `tsquery`, ranking | The core of Part G | 🟢 |
| [PostgreSQL — Text search controls](https://www.postgresql.org/docs/current/textsearch-controls.html) | Parsing, ranking, headlines | `ts_headline` and ranking | 🟡 |
| [PostgreSQL — `pg_trgm`](https://www.postgresql.org/docs/current/pgtrgm.html) | Trigram matching | Typo fallback and indexes | 🟡 |
| [PostgreSQL — GIN indexes](https://www.postgresql.org/docs/current/gin.html) | GIN internals and tuning | Why the search index is fast | 🟡 |
| [Elasticsearch — Reference](https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html) | Search engine architecture | The next step, if justified | 🟡 |
| [Mailpit](https://mailpit.axllent.org/) | Local SMTP catcher | Testing email safely | 🟢 |
