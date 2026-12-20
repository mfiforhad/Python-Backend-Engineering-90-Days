# 11.2 — Object Storage and Pre-signed URLs

Compare local disk and object storage, issue pre-signed uploads, and serve private objects safely.

## Part B — Object storage and pre-signed URLs

### B.1 Local disk vs object storage

| | Local disk | Object storage |
|---|---|---|
| Setup | none | bucket + credentials |
| Shared across instances | no | yes |
| Survives instance loss | no | yes |
| Scales beyond one disk | painful | effectively unlimited |
| CDN integration | manual | native |
| Best for | development, one small server | production |

A container's filesystem is ephemeral. If your upload directory is inside the container, the next deploy deletes every file. Use a **volume** for a single-server deployment, and **object storage** as soon as you run more than one instance.

### B.2 Why pre-signed URLs exist

Uploading through your API means the bytes travel `client → API → storage`:

- your process spends time and memory proxying bytes;
- a slow client occupies a worker;
- large files compete with normal API traffic.

A pre-signed URL reverses the path to `client → storage`, with your API only issuing a short-lived credential. The secret key never leaves the server; the URL contains a signature scoped to one key, one method, and one expiry.

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant S as S3
    C->>A: POST /attachments/presign {name, type, size}
    A->>A: authorize + validate + create pending row
    A-->>C: {attachment_id, upload_url, headers}
    C->>S: PUT bytes to upload_url
    S-->>C: 200 OK
    C->>A: POST /attachments/{id}/complete
    A->>S: HEAD object (size, type) + ranged read (magic)
    A-->>C: {status: ready}
```

The danger is the same as a physical claim ticket: **anyone who has the URL has the credential until it expires**. Mitigate with a short TTL, a random key, and a server-side `HEAD` plus ranged-read content check after upload.

### B.3 Issuing the URL

`app/services/storage.py` (S3 implementation):

```python
import boto3
from botocore.config import Config


class S3Storage:
    def __init__(self, settings) -> None:
        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            config=Config(signature_version="s3v4"),
        )

    def upload_url(self, key: str, content_type: str, expires: int) -> str:
        return self.client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self.bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=expires,
        )

    def download_url(self, key: str, expires: int) -> str:
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=expires,
        )

    def head(self, key: str) -> dict:
        return self.client.head_object(Bucket=self.bucket, Key=key)
```

`boto3` is synchronous. Call these methods from a route that already uses `def` (threadpool) or wrap them with `anyio.to_thread.run_sync`; a blocking network call inside `async def` stalls the event loop.

### B.4 Completing the upload

The client controls the bytes, so the server verifies **both metadata and content**
before flipping `pending → ready`. A `HEAD` request is not enough: the caller can
declare `image/png` and store an HTML document with a matching length.

```python
from datetime import UTC, datetime

import anyio
from sqlalchemy import select

from app.core.exceptions import BadRequestError, NotFoundError
from app.services.storage import has_magic, matches_magic


@router.post("/{attachment_id}/complete", response_model=AttachmentRead)
async def complete_upload(
    attachment_id: UUID,
    db: DbSession,
    storage: StorageDep,
    current_user: CurrentUser,
) -> Attachment:
    attachment = await db.scalar(
        select(Attachment)
        .where(Attachment.id == attachment_id)
        .with_for_update()
    )
    if attachment is None or attachment.owner_id != current_user.id:
        raise NotFoundError("Attachment not found")
    if attachment.status == "ready":
        return attachment
    if attachment.status == "rejected":
        raise BadRequestError(attachment.rejected_reason or "Upload was rejected")

    try:
        meta = await anyio.to_thread.run_sync(
            storage.head, attachment.storage_key
        )
        head = await storage.read_prefix(attachment.storage_key, 32)
    except Exception as exc:
        raise BadRequestError("Uploaded object was not found") from exc

    reason = None
    if meta["ContentLength"] != attachment.size_bytes:
        reason = "Uploaded object size does not match the declared size"
    elif meta.get("ContentType") != attachment.content_type:
        reason = "Uploaded object type does not match"
    elif not has_magic(attachment.content_type):
        reason = "Presigned uploads require a binary file type"
    elif not matches_magic(attachment.content_type, head):
        reason = "Uploaded object content does not match its declared type"

    if reason:
        await storage.delete(attachment.storage_key)
        attachment.status = "rejected"
        attachment.rejected_reason = reason
        attachment.validated_at = datetime.now(UTC)
        await db.commit()
        raise BadRequestError(reason)

    attachment.size_bytes = meta["ContentLength"]
    attachment.status = "ready"
    attachment.validated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(attachment)
    return attachment
```

Why the lock? Two `complete` requests can arrive together. `SELECT ... FOR UPDATE`
serializes them on the attachment row; the second sees `ready` and returns the same
result instead of validating twice.

Two gaps remain, and you should say them out loud:

1. **The size is not enforceable at signing time** with a plain PUT URL. A malicious client can upload more than it declared. Enforce with a bucket policy that rejects objects above a size, a `POST` policy with `content-length-range`, or a cleanup rule. Always compare the actual object size before trusting it.
2. **`Content-Type` can lie too.** The ranged magic check catches the obvious mismatch, but it is not antivirus or a decoder. For images, run a worker that opens, re-encodes, and replaces the object; then the stored file is guaranteed to be what you think it is. A rejected object is deleted and the row is marked `rejected`; an object that never arrives is cleaned up by reconciliation.

### B.5 Serving private objects

Keep the bucket private. There are three safe ways to serve a file:

| Approach | How | Trade-off |
|---|---|---|
| API proxy | stream from storage through your route | authorization is easy; bandwidth is yours |
| Pre-signed GET | redirect to a short-lived URL | scalable; URL is a bearer credential |
| CDN + signed cookies | edge caches, signed access | best at scale; more moving parts |

Never make the bucket public and rely on an unguessable key. Keys leak through logs, referrers, and shared links.

**Reconciliation is part of the design, not an afterthought.** `app/services/reconciliation.py`
lists storage keys, deletes untracked objects older than a threshold, marks tracked
objects whose bytes vanished as `missing`, and expires old `pending` rows (deleting
their object if it exists). Run it on a schedule with a dry-run mode first; never
delete a fresh object just because the database transaction is still in flight.

```python
from datetime import UTC, datetime, timedelta

from sqlalchemy import select


async def reconcile_storage(db, storage, *, older_than_seconds=3600, dry_run=False):
    keys = set(await storage.list_keys())
    rows = (await db.scalars(select(Attachment))).all()
    known = {row.storage_key for row in rows}
    cutoff = datetime.now(UTC) - timedelta(seconds=older_than_seconds)

    orphaned = 0
    for key in sorted(keys - known):
        if await storage.modified_at(key) >= cutoff:
            continue
        orphaned += 1
        if not dry_run:
            await storage.delete(key)

    missing = expired = 0
    for row in rows:
        if row.status == "pending" and row.created_at < cutoff:
            expired += 1
            if not dry_run:
                if row.storage_key in keys:
                    await storage.delete(row.storage_key)
                row.status = "expired"
                row.rejected_reason = "Pending upload expired"
                row.validated_at = datetime.now(UTC)
            continue
        if row.storage_key in keys:
            continue
        if row.status in {"ready", "pending"}:
            missing += 1
            if not dry_run:
                row.status = "missing"
                row.rejected_reason = "Stored object is missing"
                row.validated_at = datetime.now(UTC)
    if not dry_run:
        await db.commit()
    return {"orphaned": orphaned, "missing": missing, "expired": expired}
```

Use the same age threshold for both the crash-window orphan and the abandoned
pending upload. A too-small threshold races an in-flight upload; a too-large one
wastes storage. Make it configurable per environment and alarm on the number of
objects awaiting deletion.

### B.6 MinIO for local practice

MinIO is an S3-compatible server, so the same `boto3` code works locally:

```yaml
# RUN IN: any shell (docker compose)
services:
  minio:
    image: minio/minio:latest
    command: ["server", "/data", "--console-address", ":9001"]
    environment:
      MINIO_ROOT_USER: minio
      MINIO_ROOT_PASSWORD: minio-secret
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - miniodata:/data
```

Point `S3_ENDPOINT_URL=http://localhost:9000` at it. Create the bucket once (`aws s3 mb s3://task-api-uploads --endpoint-url http://localhost:9000` or the console at `http://localhost:9001`).

### B.7 Checkpoint

- [ ] The bucket is private.
- [ ] Keys are random and scoped to the owner.
- [ ] Upload and download URLs expire quickly.
- [ ] The object size and content type are verified before `status` becomes `ready`.
- [ ] A ranged read checks magic bytes; failed validation deletes the object and marks the row `rejected`.
- [ ] A pending row and its object are expired by a scheduled reconciliation job, not left forever.

---
