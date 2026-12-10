# 11 — Files, Email, Integrations & Search

> **You are here:** Stage 4 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals.md) → [07 Professional FastAPI](07-professional-fastapi.md) → [08 Auth, Authorization & Security](08-auth-authorization-security.md) → [09 Async Python & Concurrency](09-async-python-concurrency.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → **11 Files, Email, Integrations & Search** → 12 Testing & Code Quality
>
> **Roadmap reference:** [Part 11 — Files, Email, Integrations, and Search](../Python-Backend-Engineering-90-Days.md#part-11-files-email-integrations-and-search)
>
> **Tier:** 🟡 Professional · **Time:** 10–14 hours · **Prerequisite chapters:** `01`, `04`, `05`, `06`, `07`, `08`, `09`, `10`

## What you will build

You will extend the async Task API with the four kinds of work that touch the outside world:

1. **Files** — a validated upload endpoint, a local/S3 storage abstraction, and a pre-signed upload flow for large files.
2. **Email** — templated transactional email through SMTP, plus the DNS records (SPF, DKIM, DMARC) that decide whether it reaches an inbox.
3. **Integrations** — safe calls to third-party APIs, an outgoing webhook delivery service (Project **M5**), and a bulk CSV import/export service (Project **M2**).
4. **Search** — PostgreSQL full-text search with ranking and a trigram fallback, and a clear rule for when Elasticsearch is worth its cost.

```text
task-api/
├── app/
│   ├── api/v1/
│   │   ├── attachments.py              # NEW: upload, complete, download
│   │   ├── search.py                   # NEW: ranked task search
│   │   ├── webhooks.py                 # NEW: endpoint CRUD + inbound receiver
│   │   └── router.py                   # mount the new routers
│   ├── core/
│   │   ├── email.py                    # upgrade: templates + multipart
│   │   └── config.py                   # storage, upload, webhook, mail settings
│   ├── models/
│   │   ├── attachment.py               # NEW: file metadata, never bytes
│   │   ├── webhook.py                  # NEW: endpoints + deliveries
│   │   └── task.py                     # add generated search_vector
│   ├── schemas/
│   │   ├── attachment.py               # NEW: upload/read contracts
│   │   ├── search.py                   # NEW: hit + snippet
│   │   └── webhook.py                  # NEW: endpoint + delivery contracts
│   ├── services/
│   │   ├── storage.py                  # NEW: LocalStorage / S3Storage
│   │   ├── webhook_delivery.py         # NEW: sign, retry, dead-letter
│   │   └── search.py                   # NEW: query building + ranking
│   ├── templates/email/                # NEW: Jinja2 text + HTML bodies
│   └── main.py                         # app.state.storage, version 1.5.0
├── migrations/versions/
│   └── 4f2a9c7e1b55_files_webhooks_search.py
└── tests/
    ├── test_uploads.py                 # NEW
    ├── test_webhooks.py                # NEW
    └── test_search.py                  # NEW
```

Routes added:

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/attachments` | Upload a small file through the API |
| `POST` | `/api/v1/attachments/presign` | Get a pre-signed PUT URL |
| `POST` | `/api/v1/attachments/{id}/complete` | Verify a direct upload and mark it ready |
| `GET` | `/api/v1/attachments/{id}` | Download or redirect to a signed URL |
| `POST` | `/api/v1/webhooks/endpoints` | Register an outgoing webhook |
| `POST` | `/api/v1/webhooks/inbound/{provider}` | Receive and verify a provider callback |
| `GET` | `/api/v1/search/tasks` | Ranked full-text search with a snippet |

By the end you will:

- Enforce a size limit **while streaming**, not after loading a file into memory.
- Distrust both the filename and the declared `Content-Type`.
- Keep bytes out of PostgreSQL; keep metadata in it.
- Explain why a pre-signed URL is a bearer credential and how to limit the damage.
- Send multipart email from a worker, with escaped templates and real DNS authentication.
- Call a flaky third party without hanging your event loop or retrying a charge twice.
- Sign an outgoing webhook so a receiver can reject a forged or replayed request.
- Import a large CSV with per-row errors and an idempotent retry.
- Search with `tsvector`, rank with `ts_rank_cd`, tolerate typos with `pg_trgm`, and justify the jump to Elasticsearch.

## Why it matters

Think of a hotel concierge.

- **File upload** is accepting luggage. You weigh it, look inside, tag it, and put it in the luggage room — not the lobby.
- **Object storage** is that luggage room. It is shared by every desk and survives a fire at the front desk.
- **Pre-signed URL** is a claim ticket with an expiry time. Whoever holds it can collect **one** bag, **once**.
- **Email** is the postal service. You can write the letter, but SPF, DKIM, and DMARC are the stamps and return address that stop it going to the junk pile.
- **A third-party API** is phoning a restaurant for a guest. You set a time limit, call back if the line is busy, and stop calling after it fails repeatedly.
- **A webhook** is the restaurant calling **you** back. You must check that the caller is really the restaurant before you act.
- **Full-text search** is the concierge's index card box: fast to look things up, useless as the legal record of the booking.

Every one of these features has the same shape:

> **Accept untrusted input, verify it cheaply, store durable state, then do the slow thing asynchronously.**

A file that is stored before it is validated is a liability. An email that blocks the request is an outage. A webhook that acts before it verifies the signature is an invitation. A search index treated as the source of truth becomes a second, lying database.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Multipart/form-data** | The HTTP body format for sending files plus fields | `<input type="file">` |
| **`UploadFile`** | FastAPI's streamed file object | `await file.read(64 * 1024)` |
| **Magic bytes** | The first bytes of a file that identify its real type | PNG starts `89 50 4E 47` |
| **MIME type** | A label such as `image/png` | declared in `Content-Type` |
| **Content sniffing** | Deciding the type from bytes instead of the label | rejecting `.exe` renamed `.png` |
| **Object storage** | A service that stores blobs by key | S3, GCS, Azure Blob, MinIO |
| **Bucket** | A namespace for objects | `task-api-uploads` |
| **Object key** | The path-like name of a blob | `owner/id/uuid` |
| **Pre-signed URL** | A time-limited URL signed with secret credentials | PUT or GET for one key |
| **`Content-Disposition`** | Tells the browser to display or download | `attachment; filename=...` |
| **EXIF** | Metadata embedded in photos | GPS, camera model |
| **Decompression bomb** | A small file that expands to huge memory | a 10 KB image that is 50000×50000 |
| **SPF** | DNS record listing servers allowed to send your mail | `v=spf1 include:... -all` |
| **DKIM** | A cryptographic signature on outgoing mail | `selector._domainkey` record |
| **DMARC** | Policy telling receivers what to do when SPF/DKIM fail | `p=quarantine` |
| **Alignment** | Whether the authenticated domain matches the From domain | `adkim=s; aspf=s` |
| **Bounce** | A delivery failure report | hard bounce: mailbox gone |
| **Circuit breaker** | Stops calling a failing dependency for a cool-down | open / half-open / closed |
| **Bulkhead** | Isolates resources so one dependency cannot exhaust all | per-dependency pool |
| **Webhook** | An HTTP callback from a provider to your server | payment succeeded |
| **HMAC** | Keyed hash used to prove a message was not changed | `hmac.new(secret, body, sha256)` |
| **Replay attack** | Resending a valid old request | reusing a signed webhook |
| **Idempotency key** | A value that makes repeated work safe | event id or import hash |
| **Dead letter** | Terminal storage for work that kept failing | `dead_at` set |
| **SSRF** | Tricking your server into calling an internal address | `http://169.254.169.254/` |
| **Inverted index** | Maps each term to the documents containing it | GIN on `tsvector` |
| **`tsvector`** | PostgreSQL's normalized document representation | stems + positions |
| **`tsquery`** | PostgreSQL's search expression | `websearch_to_tsquery` |
| **Trigram** | Three-character slice used for fuzzy matching | `pg_trgm` |
| **Rank** | A relevance score for a hit | `ts_rank_cd` |
| **`ts_headline`** | Builds a highlighted snippet | `<mark>word</mark>` |
| **Reindex** | Rebuilding search data after a definition change | `REINDEX INDEX` |

## Before you start

Use the same `task-api` project from Chapters 05–10a.

Commands are written for **Git Bash / WSL2 Bash**. PowerShell external-executable execution was blocked in the authoring environment (waiver D16); translate environment variables (`$env:NAME`) and use `curl.exe` if you work there. Docker is used for PostgreSQL, Redis, and Mailpit; MinIO is optional.

```bash
# RUN IN: Git Bash / WSL2 Bash
cd projects/backend-journey/task-api
uv --version
uv run python --version
uv run alembic current
docker compose up -d db redis
docker compose ps
```

Expected shape:

```text
Python 3.12.14
13d5815978dc (head)
NAME                IMAGE                STATUS
task-api-db-1       postgres:19          Up (healthy)
task-api-redis-1    redis:7-alpine       Up (healthy)
```

That is the Chapter 10a head. After this chapter's migration, `alembic current` reports `4f2a9c7e1b55`.

Add the new dependencies. `boto3` is only needed for the S3 path; `jinja2` only for HTML email; `python-multipart` is required by `UploadFile`.

```bash
# RUN IN: Git Bash / WSL2 Bash
uv add python-multipart jinja2 boto3
uv sync
uv run python -c "import multipart, jinja2, boto3; print('ok')"
```

Expected:

```text
ok
```

Versions used in this chapter:

| Tool | Version |
|---|---|
| Python | 3.12.14 |
| FastAPI | 0.165.0 |
| SQLAlchemy | 2.1.9 |
| Alembic | 1.20.1 |
| PostgreSQL | 19.0 |
| Redis | 7.4 |
| Mailpit | current |
| boto3 | current |
| Jinja2 | current |

> **Version note:** the lab targets PostgreSQL 19. The generated column, GIN indexes, and `pg_trgm` features used here also work on PostgreSQL 15+; the course baseline remains 19.

---

## Part A — Uploads that survive the real world

### A.1 Why uploads are dangerous

A file upload is the moment a user hands you bytes and asks you to trust them. Everything about the request is attacker-controlled:

- the **filename** (`../../etc/passwd`, `report.pdf.exe`, a 300-character name);
- the **declared content type** (`image/png` in the header, an executable in the body);
- the **size** (an endless stream that fills the disk);
- the **content** (a polyglot file, a zip bomb, an SVG containing JavaScript, malware).

The safe default is a pipeline, in this order:

```mermaid
flowchart LR
    A[Receive stream] --> B[Cap bytes]
    B --> C[Sniff magic bytes]
    C --> D[Generate random key]
    D --> E[Store outside web root]
    E --> F[Write metadata row]
    F --> G[Serve with safe headers]
```

Notice that **metadata goes to PostgreSQL and bytes go to storage**. A `bytea` column is fine for a 20 KB avatar and wrong for a 200 MB video: it bloats the database, slows backups, and competes with transactional traffic.

### A.2 The metadata model

`app/models/attachment.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Attachment(Base):
    __tablename__ = "attachments"
    __table_args__ = (
        Index("ix_attachments_owner_created", "owner_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    task_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="SET NULL"),
        index=True,
    )
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ready", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

Two deliberate choices:

1. `original_name` is **display data**, never a path. It is shown back to the user and sanitized again at download time.
2. `status` separates `pending` (pre-signed URL issued, bytes not confirmed) from `ready` (verified). A pending row that is never completed is garbage-collected later.

### A.3 A storage abstraction

The route should not know whether bytes live on disk or in S3. Define a narrow interface in `app/services/storage.py`:

```python
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class StoredObject:
    key: str
    size: int
    checksum: str
    head: bytes


class Storage(Protocol):
    async def save(
        self, upload: AsyncIterator[bytes], key: str, max_bytes: int
    ) -> StoredObject: ...

    async def open(self, key: str) -> AsyncIterator[bytes]: ...

    async def iter_lines(self, key: str) -> AsyncIterator[str]: ...

    async def delete(self, key: str) -> None: ...

    def download_url(self, key: str, expires_in: int) -> str: ...

    def path_for(self, key: str) -> Path: ...
```

`head` is the first few bytes, used for magic-byte validation. The local implementation writes to a temporary file and renames it at the end, so a failed upload never leaves a half-written object at the real key:

```python
import codecs
import hashlib
import os
from collections.abc import AsyncIterator
from pathlib import Path

import anyio

from app.core.exceptions import PayloadTooLargeError
from app.services.storage import StoredObject


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    async def save(
        self, upload: AsyncIterator[bytes], key: str, max_bytes: int
    ) -> StoredObject:
        target = self.root / key
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".part")
        digest = hashlib.sha256()
        size = 0
        head = b""
        try:
            with tmp.open("wb") as out:
                async for chunk in upload:
                    if not head:
                        head = chunk[:16]
                    size += len(chunk)
                    if size > max_bytes:
                        raise PayloadTooLargeError(
                            f"File exceeds {max_bytes} bytes"
                        )
                    digest.update(chunk)
                    await anyio.to_thread.run_sync(out.write, chunk)
            os.replace(tmp, target)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
        return StoredObject(
            key=key, size=size, checksum=digest.hexdigest(), head=head
        )

    async def open(self, key: str) -> AsyncIterator[bytes]:
        path = self.root / key
        with path.open("rb") as handle:
            while chunk := await anyio.to_thread.run_sync(handle.read, 64 * 1024):
                yield chunk

    async def iter_lines(self, key: str) -> AsyncIterator[str]:
        decoder = codecs.getincrementaldecoder("utf-8-sig")()
        buffer = ""
        async for chunk in self.open(key):
            buffer += decoder.decode(chunk)
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                yield line.rstrip("\r")
        buffer += decoder.decode(b"", final=True)
        if buffer:
            yield buffer.rstrip("\r")

    async def delete(self, key: str) -> None:
        (self.root / key).unlink(missing_ok=True)

    def path_for(self, key: str) -> Path:
        return self.root / key

    def download_url(self, key: str, expires_in: int) -> str:
        return f"/api/v1/attachments/by-key/{key}"
```

> **Why `anyio.to_thread`?** Disk writes and reads are blocking. Calling them directly inside `async def` freezes the event loop for every other request. `anyio` ships with Starlette, so you do not add a dependency.

### A.4 Magic bytes

The declared content type is a hint, not a fact. Check the first bytes against an allowlist:

```python
MAGIC = {
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "application/pdf": (b"%PDF-",),
    "image/webp": (b"RIFF",),  # also check bytes 8:12 == b"WEBP"
}


def matches_magic(content_type: str, head: bytes) -> bool:
    prefixes = MAGIC.get(content_type)
    if prefixes is None:
        return False
    if not any(head.startswith(prefix) for prefix in prefixes):
        return False
    if content_type == "image/webp":
        return head[8:12] == b"WEBP"
    return True
```

This rejects an `.exe` renamed `avatar.png`, but it is not antivirus. A polyglot can still be both a valid image and a valid HTML file. Defense in depth means:

- serve untrusted files with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`;
- never render user content on your main origin;
- scan high-risk uploads asynchronously (ClamAV or a provider);
- re-encode images with Pillow, which also strips EXIF.

### A.5 The upload route

`app/api/v1/attachments.py`:

```python
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Request, UploadFile

from app.api.deps import CurrentUser, DbSession, SettingsDep
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Attachment, Task
from app.schemas.attachment import AttachmentRead
from app.services.storage import matches_magic

router = APIRouter(prefix="/attachments", tags=["attachments"])


@router.post("", response_model=AttachmentRead, status_code=201)
async def upload_attachment(
    request: Request,
    file: Annotated[UploadFile, File()],
    db: DbSession,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> Attachment:
    if file.content_type not in settings.allowed_upload_types:
        raise BadRequestError("Unsupported file type")
    if not file.filename:
        raise BadRequestError("Filename is required")

    key = f"{current_user.id}/{uuid4().hex}"
    storage = request.app.state.storage
    stored = await storage.save(
        iterate_upload(file), key, settings.max_upload_bytes
    )
    if not matches_magic(file.content_type, stored.head):
        await storage.delete(key)
        raise BadRequestError("File content does not match its type")

    attachment = Attachment(
        owner_id=current_user.id,
        original_name=file.filename[:255],
        content_type=file.content_type,
        size_bytes=stored.size,
        storage_key=stored.key,
        checksum_sha256=stored.checksum,
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return attachment


async def iterate_upload(file: UploadFile):
    while chunk := await file.read(64 * 1024):
        yield chunk
```

The size limit and the type check are enforced **before** the metadata row exists. If anything fails, there is nothing to clean up in the database.

### A.6 Download and authorization

Download is an authorization problem before it is a file problem. The rule is the same as `get_task_or_404` from Chapter 06: return `404` for another user's object rather than `403`, so an attacker cannot confirm that an id exists.

```python
from fastapi.responses import FileResponse, RedirectResponse


@router.get("/{attachment_id}")
async def download_attachment(
    request: Request,
    attachment_id: UUID,
    db: DbSession,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> FileResponse | RedirectResponse:
    attachment = await db.get(Attachment, attachment_id)
    if attachment is None or attachment.status != "ready":
        raise NotFoundError("Attachment not found")
    if attachment.owner_id != current_user.id and current_user.role != "admin":
        raise NotFoundError("Attachment not found")

    if settings.storage_backend == "s3":
        return RedirectResponse(
            request.app.state.storage.download_url(
                attachment.storage_key, settings.presign_expiry_seconds
            ),
            status_code=302,
        )

    return FileResponse(
        request.app.state.storage.path_for(attachment.storage_key),
        media_type=attachment.content_type,
        filename=safe_download_name(attachment.original_name),
        content_disposition_type="attachment",
        headers={"X-Content-Type-Options": "nosniff"},
    )
```

`safe_download_name` strips path separators and control characters, and caps the length. Never put the raw `original_name` into a header.

### A.7 Expected output

```bash
# RUN IN: Git Bash / WSL2 Bash
TOKEN="paste-access-token"
printf 'hello upload' > /tmp/note.txt
curl -sS -X POST http://localhost:8000/api/v1/attachments \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/tmp/note.txt;type=text/plain"
```

Expected shape:

```json
{
  "id": "f4b0c5a1-...",
  "original_name": "note.txt",
  "content_type": "text/plain",
  "size_bytes": 12,
  "status": "ready"
}
```

Try an oversized file and confirm a `413`; try an executable renamed `.png` and confirm a `400` with a problem-details body.

### A.8 Checkpoint

- [ ] The size limit is enforced while reading, not after `await file.read()`.
- [ ] The storage key is generated, not derived from the filename.
- [ ] Magic bytes are checked.
- [ ] Failed uploads leave neither a database row nor a partial file.
- [ ] Download requires authentication and object-level authorization.
- [ ] Responses carry `X-Content-Type-Options: nosniff`.

---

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
    A->>S: HEAD object (size, type)
    A-->>C: {status: ready}
```

The danger is the same as a physical claim ticket: **anyone who has the URL has the credential until it expires**. Mitigate with a short TTL, a random key, and a server-side `HEAD` check after upload.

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

The client controls the bytes, so the server verifies before flipping `pending → ready`:

```python
import anyio

from app.core.exceptions import BadRequestError, NotFoundError


@router.post("/{attachment_id}/complete", response_model=AttachmentRead)
async def complete_upload(
    request: Request,
    attachment_id: UUID,
    db: DbSession,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> Attachment:
    attachment = await db.get(Attachment, attachment_id)
    if attachment is None or attachment.owner_id != current_user.id:
        raise NotFoundError("Attachment not found")
    if attachment.status != "pending":
        return attachment

    storage = request.app.state.storage
    meta = await anyio.to_thread.run_sync(storage.head, attachment.storage_key)
    if meta["ContentLength"] > settings.max_upload_bytes:
        await storage.delete(attachment.storage_key)
        raise BadRequestError("Uploaded object exceeds the size limit")
    if meta.get("ContentType") != attachment.content_type:
        raise BadRequestError("Uploaded object type does not match")

    attachment.size_bytes = meta["ContentLength"]
    attachment.status = "ready"
    await db.commit()
    await db.refresh(attachment)
    return attachment
```

Two gaps remain, and you should say them out loud:

1. **The size is not enforceable at signing time** with a plain PUT URL. A malicious client can upload more than it declared. Enforce with a bucket policy that rejects objects above a size, a `POST` policy with `content-length-range`, or a cleanup rule. Always `HEAD` before trusting.
2. **`Content-Type` can lie too.** For images, run a worker that opens, re-encodes, and replaces the object; then the stored file is guaranteed to be what you think it is.

### B.5 Serving private objects

Keep the bucket private. There are three safe ways to serve a file:

| Approach | How | Trade-off |
|---|---|---|
| API proxy | stream from storage through your route | authorization is easy; bandwidth is yours |
| Pre-signed GET | redirect to a short-lived URL | scalable; URL is a bearer credential |
| CDN + signed cookies | edge caches, signed access | best at scale; more moving parts |

Never make the bucket public and rely on an unguessable key. Keys leak through logs, referrers, and shared links.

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
- [ ] The object is `HEAD`-verified before `status` becomes `ready`.
- [ ] A pending row that is never completed has a cleanup path.

---

## Part C — Email that lands in the inbox

### C.1 Transactional email is a job, not a request

Chapter 08 sent verification mail from the request handler (inside `run_in_threadpool`). That is acceptable for a local lab and wrong for production: an SMTP server that takes eight seconds turns a 100 ms registration into an eight-second one, and a timeout after commit leaves the user registered but unverified with no retry.

The production shape is:

```text
request → commit user + outbox event → 202/201
worker → render template → send → record result
```

Chapter 10's outbox already gives you the durable event. Add an `email.send` handler to the worker.

### C.2 Templates with autoescaping

`app/templates/email/verify.txt` and `verify.html`:

```jinja
{# app/templates/email/verify.html #}
<p>Hello {{ display_name }},</p>
<p>Confirm your email address:</p>
<p><a href="{{ link }}">Verify email</a></p>
<p>This link expires in {{ minutes }} minutes.</p>
```

```python
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

templates = Environment(
    loader=FileSystemLoader(Path(__file__).parent.parent / "templates" / "email"),
    autoescape=select_autoescape(["html", "xml"]),
)
```

`autoescape=True` matters: a display name of `<script>alert(1)</script>` must render as text, not HTML. Never build HTML with f-strings.

### C.3 Multipart send

```python
import smtplib
from email.message import EmailMessage

from app.core.config import Settings


def send_email(
    settings: Settings,
    *,
    to: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
) -> None:
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text_body)
    if html_body is not None:
        message.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_user and settings.smtp_password:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
```

Always send **both** a text and an HTML part. Some clients and many spam filters prefer text; a text-only fallback also makes the message readable when images or CSS are blocked.

Never put a password, a full session token, or sensitive PII in an email. Send a short-lived, single-use link.

### C.4 SPF, DKIM, and DMARC

Authentication is about proving that the server sending mail for `@yourdomain` is allowed to do so.

| Record | Question it answers | Example |
|---|---|---|
| **SPF** | Which IPs may send as this domain? | `v=spf1 include:amazonses.com -all` |
| **DKIM** | Was this message signed by the domain, and unchanged? | `selector._domainkey` public key |
| **DMARC** | What should the receiver do when SPF/DKIM fail, and where to report? | `v=DMARC1; p=quarantine; rua=mailto:dmarc@example.com` |

A minimal DNS setup for `taskapi.example`:

```dns
; SPF — one record per domain, never two
taskapi.example.             TXT  "v=spf1 include:_spf.provider.example -all"

; DKIM — selector and key are issued by the provider
mail2026._domainkey.taskapi.example.  CNAME  mail2026.dkim.provider.example.

; DMARC — start at p=none, read reports, then tighten
_dmarc.taskapi.example.      TXT  "v=DMARC1; p=none; rua=mailto:dmarc@example.com; adkim=s; aspf=s; pct=100"
```

How to roll out DMARC without losing mail:

1. Start at `p=none` and collect aggregate reports for two to four weeks.
2. Fix legitimate senders that fail alignment.
3. Move to `p=quarantine`, then `p=reject`.
4. Keep `rua` and add `ruf` only if you will process forensic reports.

**Alignment** is the subtle part. DMARC passes only if the domain that passed SPF or DKIM matches the `From:` domain (or a subdomain, depending on `adkim`/`aspf`). A provider that sends from its own domain on your behalf will fail alignment even with a valid SPF record.

Use a dedicated subdomain such as `mail.example.com` for transactional mail so a marketing mistake cannot damage the root domain's reputation. Add one-click unsubscribe for any bulk or marketing mail; transactional mail still needs a preference center and a suppression list.

### C.5 Bounces and complaints

Providers report delivery problems through webhooks. Treat them as first-class events:

- **Hard bounce** (mailbox does not exist): suppress the address immediately.
- **Soft bounce** (mailbox full, temporary): retry with backoff, then suppress after repeated failures.
- **Complaint**: suppress and investigate; repeated complaints get your domain blocked.
- **Unsubscribe**: persist it; never rely on the client.

Store a `email_suppressions` table keyed by lowercased address with a reason and timestamp, and check it before every send.

### C.6 Local verification with Mailpit

```bash
# RUN IN: Git Bash / WSL2 Bash
docker compose up -d mailpit
# compose maps 1025 (SMTP) and 8025 (web UI)
open http://localhost:8025   # or paste the URL into a browser
```

Mailpit accepts every message and never delivers it. That is exactly what you want in tests: assert on the message, not on the internet.

### C.7 Checkpoint

- [ ] Registration does not block on SMTP.
- [ ] Templates autoescape user data.
- [ ] Both text and HTML parts are present.
- [ ] SPF has a single record and ends in `-all` (or `~all` while testing).
- [ ] DKIM signs outgoing mail.
- [ ] DMARC starts at `p=none` and has a reporting address.
- [ ] Bounces and complaints feed a suppression list.

---

## Part D — Third-party APIs that fail gracefully

### D.1 Every call needs a budget

An external call without a timeout is a slow-motion outage. Set a total deadline and a connect deadline, and keep them short enough that a normal request still fits inside your own SLA:

```python
import httpx

timeout = httpx.Timeout(5.0, connect=2.0)
client = httpx.AsyncClient(timeout=timeout, limits=httpx.Limits(max_connections=20))
```

The Chapter 09 fan-out already does this with `asyncio.wait_for` and a semaphore. Reuse that pattern instead of inventing a second one.

### D.2 Retries only where they are safe

| Call | Safe to retry? |
|---|---|
| `GET` | yes |
| `PUT` / `DELETE` | yes (idempotent by definition) |
| `POST` with an idempotency key | yes, if the provider honours the key |
| `POST` without a key (for example a charge) | **no** |

Retry on connection errors, timeouts, `429`, and `5xx`. Do **not** retry `400`, `401`, `403`, `404`, or `422`; the request is wrong and will stay wrong. Honour `Retry-After` on `429`.

Backoff should be exponential with jitter, so a hundred clients do not retry in lockstep:

```python
import asyncio
import random


async def retry_delay(attempt: int, base: float = 0.5, cap: float = 8.0) -> None:
    delay = min(cap, base * (2 ** attempt))
    await asyncio.sleep(delay * random.uniform(0.5, 1.0))
```

### D.3 Circuit breaker

Retries handle a blip. A circuit breaker handles a dependency that is down for minutes:

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: failure threshold reached
    Open --> HalfOpen: cool-down elapsed
    HalfOpen --> Closed: probe succeeds
    HalfOpen --> Open: probe fails
```

- **Closed:** calls pass; count failures.
- **Open:** fail fast without calling; return a cached or degraded result.
- **Half-open:** allow one or two probes; close on success.

Implement it with a Redis counter and a timestamp, or use a small library. Keep the state **per dependency**, not global: email being down should not stop webhook delivery.

### D.4 Bulkheads and fallbacks

A bulkhead gives each dependency its own connection pool and concurrency limit, so one slow service cannot exhaust every worker. A fallback is a deliberate, business-approved answer when the dependency is unavailable:

- exchange rates: last known cached rate, marked stale;
- shipping estimate: "calculated at checkout";
- recommendation widget: empty list.

A fallback must never pretend a **write** succeeded. If a payment provider is down, fail the request; do not silently queue a charge that may never happen.

### D.5 What to record

Log one structured line per external call: dependency name, method, URL **without secrets**, status, latency, attempt, and the request id from Chapter 07. Emit a metric for latency and error rate. You cannot debug a dependency you cannot see.

### D.6 Checkpoint

- [ ] Connect and read timeouts are set.
- [ ] Only idempotent calls are retried.
- [ ] `Retry-After` is honoured.
- [ ] Backoff has jitter and a cap.
- [ ] A breaker isolates each dependency.
- [ ] Fallbacks never fake a successful write.

---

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
    secret: Mapped[str] = mapped_column(String(64), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class WebhookDelivery(Base):
    __tablename__ = "webhook_deliveries"
    __table_args__ = (
        UniqueConstraint("endpoint_id", "event_id", name="uq_webhook_event"),
        Index("ix_webhook_due", "status", "next_attempt_at"),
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

The unique constraint is the idempotency guarantee: the same logical event cannot create two deliveries for one endpoint, no matter how many times the fan-out worker runs.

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
    try:
        parts = dict(part.split("=", 1) for part in header.split(","))
        timestamp = int(parts["t"])
        received = parts["v1"]
    except (KeyError, ValueError):
        return False
    if abs(time.time() - timestamp) > tolerance:
        return False
    expected = sign(secret, timestamp, body)
    return hmac.compare_digest(expected, received)
```

Send it as `X-Webhook-Signature: t=1700000000,v1=<hex>`. The receiver must verify the **raw** bytes before parsing JSON; re-serializing changes whitespace and breaks the hash. Use `hmac.compare_digest`, not `==`, to avoid a timing side channel.

Sign exactly the bytes you will send. If `payload` can contain UUIDs or datetimes, use a JSON encoder that serializes them deterministically (or store the already-serialized body), otherwise the signing and sending paths can produce different bytes.

### E.4 Delivering with retries and a dead letter

```python
import asyncio
import random
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import WebhookDelivery, WebhookEndpoint
from app.services.webhook_delivery import sign


async def deliver_due(
    db: AsyncSession, client: httpx.AsyncClient, *, limit: int = 20
) -> int:
    now = datetime.now(UTC)
    due = (
        await db.execute(
            select(WebhookDelivery)
            .where(
                WebhookDelivery.status == "pending",
                WebhookDelivery.next_attempt_at <= now,
            )
            .order_by(WebhookDelivery.next_attempt_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    sent = 0
    for delivery in due:
        endpoint = await db.get(WebhookEndpoint, delivery.endpoint_id)
        if endpoint is None or not endpoint.active:
            delivery.status = "dead"
            delivery.dead_at = now
            continue

        body = json_canonical(delivery.payload)
        timestamp = int(now.timestamp())
        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Id": str(delivery.event_id),
            "X-Webhook-Timestamp": str(timestamp),
            "X-Webhook-Signature": f"t={timestamp},v1={sign(endpoint.secret, timestamp, body)}",
        }
        delivery.attempts += 1
        try:
            response = await client.post(
                endpoint.url, content=body, headers=headers, follow_redirects=False
            )
            delivery.response_status = response.status_code
            if 200 <= response.status_code < 300:
                delivery.status = "delivered"
                delivery.delivered_at = now
                sent += 1
                continue
            delivery.last_error = f"HTTP {response.status_code}"
        except httpx.HTTPError as exc:
            delivery.last_error = type(exc).__name__

        if delivery.attempts >= 8:
            delivery.status = "dead"
            delivery.dead_at = now
        else:
            backoff = min(3600, 2 ** delivery.attempts)
            jitter = random.uniform(0, backoff * 0.2)
            delivery.next_attempt_at = now + timedelta(seconds=backoff + jitter)

    await db.commit()
    return sent


def json_canonical(payload: dict) -> bytes:
    import json

    return json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
```

The worker calls `deliver_due` on a loop or on a schedule. Because rows are claimed with `SKIP LOCKED`, two workers never send the same delivery at the same moment.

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

Also disable redirects (`follow_redirects=False`). If you allow them, you must re-run the check on every hop. Resolving an IP and then letting the HTTP client resolve it again leaves a DNS-rebinding window; the strongest fix is to connect to the validated IP and set the `Host` header/SNI yourself. For most products, HTTPS-only + no redirects + a block on private ranges is a reasonable baseline, documented as such.

### E.6 Receiving webhooks

The inbound side uses the same signature idea, but the secret belongs to the provider. For example, Stripe signs `t=<timestamp>.<raw body>` with `HMAC-SHA256` and requires the raw body. Two rules:

1. **Verify before parsing or acting.** A forged payment event must not reach business logic.
2. **Deduplicate by the provider's event id** in the same transaction that applies the effect, so a retry cannot double-apply.

Respond `2xx` quickly and do the slow work asynchronously; providers treat timeouts as failures and retry.

### E.7 Project M5 specification

**Problem statement.** Let a tenant register an HTTPS endpoint and receive signed events (`task.created`, `task.completed`) with at-least-once delivery, retries, and a dead letter.

**Functional requirements.**

- Create/list/disable endpoints; the secret is shown once and stored encrypted or in a secrets manager.
- Fan out each event to every active endpoint exactly once per endpoint (unique constraint).
- Sign with HMAC-SHA256 over `timestamp.body`; include event id and timestamp headers.
- Retry `5xx`, `429`, timeouts, and connection errors with exponential backoff + jitter; honour `Retry-After`.
- Move to `dead` after a configurable attempt cap; expose a replay endpoint for an admin.
- Deliver in a worker with `SKIP LOCKED`, never in the request path.
- Record status code, latency, attempt count, and the last error.

**Non-functional requirements.**

- A slow receiver must not slow other receivers (per-endpoint concurrency limit).
- Delivery must survive an API restart.
- No request to a private, loopback, or link-local address.
- Replay a delivery only on explicit admin action, and re-sign it with the current timestamp.

**Acceptance tests.**

1. A registered endpoint receives one signed POST per event.
2. A tampered body fails verification.
3. A replayed old signature is rejected outside the tolerance.
4. A `500` response schedules a retry with a later `next_attempt_at`.
5. After the attempt cap, `status = dead` and `dead_at` is set.
6. Two workers do not double-send one delivery.
7. A URL resolving to `127.0.0.1` is rejected before any request.

---

## Part F — Bulk import and export (Project M2)

### F.1 The shape of a safe bulk import

A 50 MB CSV cannot be parsed in a request. The flow is:

```mermaid
flowchart LR
    A[POST /imports multipart] --> B[Store file, validate header]
    B --> C[Create job, return 202]
    C --> D[Worker streams rows]
    D --> E[Validate each row]
    E --> F[Insert valid rows in batches]
    E --> G[Collect row errors]
    F --> H[Progress + stats]
    G --> I[Error report CSV]
```

Chapter 07 added a JSON import of a title list, and Chapter 10 made imports resumable by committing each task with `job.processed`. This chapter adds a file-based import: an uploaded CSV or Excel file, per-row validation, and a downloadable error report. It is a new `POST /imports` resource; the Chapter 07 endpoint can stay for small JSON batches or be retired once clients move.

### F.2 Upload validation

Check before you enqueue:

- **size** (while streaming, same as Part A);
- **encoding** (`utf-8-sig` tolerates Excel's BOM);
- **header** exactly once, with required columns;
- **row cap** (reject a 2-million-row file you cannot finish);
- **null bytes** and binary junk.

```python
REQUIRED = {"title", "status"}


def validate_header(line: str) -> list[str]:
    columns = next(csv.reader([line]))
    cleaned = [column.strip().lower() for column in columns]
    missing = REQUIRED - set(cleaned)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    if len(cleaned) != len(set(cleaned)):
        raise ValueError("duplicate column names")
    return cleaned
```

### F.3 The worker

Stream, validate, insert in batches, and keep progress durable:

```python
import csv
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.models import Job, Task

STATUSES = {"todo", "in_progress", "done"}
MAX_ERRORS = 1000


async def run_csv_import(
    job: Job, db: AsyncSession, storage, attachment
) -> dict:
    errors: list[dict] = []
    created = 0
    processed = job.processed

    async for line in storage.iter_lines(attachment.storage_key):
        processed += 1
        if processed <= job.processed:
            continue
        try:
            row = next(csv.reader([line]))
            title = row[0].strip()
            status = row[1].strip() if len(row) > 1 else "todo"
            if not title or len(title) > 200:
                raise ValueError("title must be 1–200 characters")
            if status not in STATUSES:
                raise ValueError(f"unknown status: {status!r}")
            db.add(Task(owner_id=job.owner_id, title=title, status=status))
            created += 1
        except (ValueError, IndexError) as exc:
            if len(errors) < MAX_ERRORS:
                errors.append({"row": processed, "error": str(exc)})

        job.processed = processed
        if processed % 100 == 0:
            await db.commit()

    await db.commit()
    return {
        "created": created,
        "errors": errors,
        "error_count": len(errors),
        "finished_at": datetime.now(UTC).isoformat(),
    }
```

The reopen-and-skip loop (`processed <= job.processed`) is what makes a retry resumable. Committing every 100 rows is a trade-off: faster than one commit per row, but a crash replays up to 99 rows. Use the unique constraint from Chapter 10 or a natural key to make that replay harmless.

The code above parses one line at a time, which is fine for the lab but breaks on a quoted field that contains a newline. In production, feed the whole line iterator to a single `csv.reader(lines)` (or use `csv.DictReader`) so quoting is handled correctly, and still commit `job.processed` with the batch.

### F.4 Idempotent retries

Uploads get retried by users and clients. Two mechanisms:

1. **Content hash:** store `sha256(file)` on the job and return the existing job for the same owner and hash within a window. A double-click cannot create two imports.
2. **Row identity:** if the import has a meaningful key (SKU, email), enforce a unique constraint and use `ON CONFLICT DO NOTHING`. For task titles, a per-job `import_key` column is the honest choice.

### F.5 Export without CSV injection

Spreadsheet apps execute cells that begin with `=`, `+`, `-`, or `@`. A task titled `=HYPERLINK("http://evil","click")` becomes a live formula when exported.

```python
def safe_cell(value: object) -> str:
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text
```

Stream with a BOM so Excel detects UTF-8, and set an explicit filename:

```python
async def csv_rows(tasks: AsyncIterator[Task]):
    yield "\ufeff"
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(["id", "title", "status", "created_at"])
    async for task in tasks:
        writer.writerow([task.id, safe_cell(task.title), task.status, task.created_at])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)

return StreamingResponse(
    csv_rows(),
    media_type="text/csv; charset=utf-8",
    headers={"Content-Disposition": 'attachment; filename="tasks.csv"'},
)
```

### F.6 Excel, if you must

`openpyxl` with `read_only=True, data_only=True` avoids loading the whole workbook and ignores formulas:

```python
from openpyxl import load_workbook

workbook = load_workbook(path, read_only=True, data_only=True)
sheet = workbook.active
for row in sheet.iter_rows(min_row=2, values_only=True):
    title, status = row[0], row[1]
```

Excel files are ZIP archives: enforce a compressed-size limit **and** a decompressed-size/row limit, or a 1 MB file can expand into gigabytes. Prefer CSV for imports you control; accept Excel only because your users demand it.

### F.7 Project M2 specification

**Problem statement.** Accept a CSV or Excel file of tasks, validate every row, create the valid rows in the background, and produce a downloadable error report.

**Functional requirements.**

- `POST /api/v1/imports` accepts multipart, validates header and size, stores the file, returns `202` with a `job_id`.
- The worker streams the file, validates each row, inserts valid rows, and records per-row errors.
- `GET /api/v1/jobs/{id}` reports `queued/running/succeeded/failed`, `processed`, `total`, and `result`.
- `GET /api/v1/jobs/{id}/errors.csv` returns the row errors.
- Re-uploading the same content within 24 hours returns the original job.
- `GET /api/v1/tasks/export.csv` streams with a BOM and neutralizes formula injection.

**Acceptance tests.**

1. A valid 1,000-row file creates 1,000 tasks and reports `created: 1000`.
2. A file with five bad rows creates the good rows and reports five errors with row numbers.
3. A file missing the `title` header returns `400` before a job is created.
4. A file over the row cap returns `413`.
5. Re-uploading the same bytes returns the same job id.
6. Exporting a title that starts with `=` produces a cell beginning with `'`.
7. Killing the worker mid-import and restarting resumes without duplicating rows.

---

## Part G — PostgreSQL full-text search

### G.1 Start with the database you have

A `LIKE '%term%'` query cannot use a normal B-tree index; it scans every row. PostgreSQL has a real full-text engine built in:

- `to_tsvector` normalizes text into lexemes (stemmed words with positions);
- `to_tsquery` / `websearch_to_tsquery` turns a user query into a search expression;
- a GIN index makes `@@` fast;
- `ts_rank_cd` scores relevance;
- `pg_trgm` adds fuzzy matching for typos.

For tens of thousands of tasks or products this is enough. Elasticsearch earns its place when you need faceting, multilingual analyzers, custom ranking, or hundreds of millions of documents.

### G.2 The generated column

Add a stored generated column and a GIN index. Weight the title above the description so a title match outranks a body mention:

```sql
-- RUN IN: psql (PostgreSQL 19)
ALTER TABLE tasks
  ADD COLUMN IF NOT EXISTS search_vector tsvector
  GENERATED ALWAYS AS (
    setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
    setweight(to_tsvector('english', coalesce(description, '')), 'B')
  ) STORED;

CREATE INDEX IF NOT EXISTS ix_tasks_search_vector
  ON tasks USING GIN (search_vector);

CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX IF NOT EXISTS ix_tasks_title_trgm
  ON tasks USING GIN (title gin_trgm_ops);
```

A generated column cannot drift from its source rows, so you never need a trigger to keep it fresh. `to_tsvector('english', ...)` with a constant configuration is immutable, which is what PostgreSQL requires for generated columns. On a managed database, `CREATE EXTENSION pg_trgm` may need an administrator; run it once in a migration with a role that is allowed to install extensions.

Declare the same expression on the model so `alembic check` does not propose dropping the column:

```python
from sqlalchemy import Computed
from sqlalchemy.dialects.postgresql import TSVECTOR

# inside class Task
search_vector: Mapped[str | None] = mapped_column(
    TSVECTOR,
    Computed(
        "setweight(to_tsvector('english', coalesce(title, '')), 'A') || "
        "setweight(to_tsvector('english', coalesce(description, '')), 'B')",
        persisted=True,
    ),
)
```

### G.3 The query

`app/services/search.py`:

```python
from sqlalchemy import Select, func, select

from app.models import Task


def build_search(
    q: str, *, owner_id=None, limit: int = 20
) -> Select:
    tsquery = func.websearch_to_tsquery("english", q)
    rank = func.ts_rank_cd(Task.search_vector, tsquery).label("rank")
    snippet = func.ts_headline(
        "english",
        func.coalesce(Task.description, Task.title),
        tsquery,
        "StartSel=<mark>, StopSel=</mark>, MaxFragments=2",
    ).label("snippet")

    stmt = (
        select(Task, rank, snippet)
        .where(Task.deleted_at.is_(None), Task.search_vector.op("@@")(tsquery))
        .order_by(rank.desc(), Task.created_at.desc())
        .limit(limit)
    )
    if owner_id is not None:
        stmt = stmt.where(Task.owner_id == owner_id)
    return stmt
```

`websearch_to_tsquery` understands `"quoted phrases"`, `OR`, and `-exclusions` without throwing syntax errors on arbitrary user input. Prefer it to `to_tsquery`, which raises on a stray `&`.

### G.4 Typos and prefixes

Full-text search is exact about lexemes: `pyhton` does not match `python`. Add a trigram fallback for short or misspelled queries:

```python
def fuzzy_fallback(q: str, limit: int = 20) -> Select:
    return (
        select(Task)
        .where(Task.deleted_at.is_(None), Task.title.op("%")(q))
        .order_by(func.similarity(Task.title, q).desc())
        .limit(limit)
    )
```

`%` uses the `pg_trgm` similarity threshold (`pg_trgm.similarity_threshold`, default `0.3`). Tune it per column and query length. For example, the typo `deplyo` scores `0.22` against `Deploy the API`, so it only matches after you lower the threshold:

```sql
-- RUN IN: psql (PostgreSQL 19)
SET pg_trgm.similarity_threshold = 0.2;
SELECT title FROM tasks WHERE title % 'deplyo';   -- Deploy the API
```

Trigram indexes also accelerate case-insensitive `ILIKE '%term%'`, which is useful for admin search. Set the threshold deliberately and test it against real misspellings; a threshold that is too low returns unrelated rows and makes the fallback worse than no fallback.

Use the full-text path first, then the trigram path only when it returns nothing. Running both and merging results costs more and complicates ranking.

### G.5 Read the plan

```sql
-- RUN IN: psql (PostgreSQL 19)
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title
FROM tasks
WHERE search_vector @@ websearch_to_tsquery('english', 'deploy rollback')
ORDER BY ts_rank_cd(search_vector, websearch_to_tsquery('english', 'deploy rollback')) DESC
LIMIT 20;
```

Expected shape on a table with a useful number of rows:

```text
Limit
  ->  Sort
        Sort Key: (ts_rank_cd(search_vector, ...)) DESC
        ->  Bitmap Heap Scan on tasks
              Recheck Cond: (search_vector @@ ...)
              ->  Bitmap Index Scan on ix_tasks_search_vector
```

If you see `Seq Scan`, the table may simply be tiny (the planner is right) or the index is missing, invalid, or unused because the query casts the column. `REINDEX INDEX CONCURRENTLY` fixes a bloated or corrupted index.

### G.6 Maintaining the index

- The GIN index updates automatically on insert/update/delete.
- `REINDEX INDEX CONCURRENTLY` rebuilds without blocking writes (PostgreSQL 12+).
- A language or weighting change requires altering the generated column, then rebuilding the index.
- `VACUUM` and autovacuum still matter; GIN indexes benefit from `gin_pending_list_limit` tuning under heavy write load.

### G.7 When to add Elasticsearch

| Signal | PostgreSQL FTS | Elasticsearch |
|---|---|---|
| Data size | up to millions of rows | hundreds of millions+ |
| Facets/aggregations | awkward | native |
| Multilingual analyzers | limited configs | rich |
| Custom relevance | limited | scripted scoring |
| Typo tolerance | `pg_trgm` fallback | fuzzy queries |
| Team and ops cost | already running PG | a second distributed system |

If you adopt it, keep PostgreSQL as the source of truth and feed changes through the outbox. Make indexing idempotent (document id = row id, version = `updated_at`), track a checkpoint, and run a periodic reconciliation job. Search being briefly stale is acceptable; search **lying** after a successful write is a bug.

### G.8 Checkpoint

- [ ] Search uses a GIN index, confirmed by `EXPLAIN`.
- [ ] The title is weighted above the description.
- [ ] `websearch_to_tsquery` handles arbitrary input without a `500`.
- [ ] A trigram fallback handles typos.
- [ ] Snippets are escaped by the client, not trusted as HTML.
- [ ] A language/weight change has a reindex plan.

---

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

**Fix:** commit the insert and `job.processed` together (Chapter 10 pattern), or add a unique key and `ON CONFLICT DO NOTHING`. Test by killing the worker mid-import.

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
Wrap the `UploadFile` in an async generator, pass it to `storage.save`, and have `save` raise `PayloadTooLargeError`. After saving, compare `stored.head` with the magic table and delete the object on a mismatch.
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
    key = f"{current_user.id}/{uuid4().hex}"
    stored = await request.app.state.storage.save(chunks(file), key, MAX_BYTES)
    if not matches_magic(file.content_type, stored.head):
        await request.app.state.storage.delete(key)
        raise BadRequestError("File content does not match its type")
    attachment = Attachment(
        owner_id=current_user.id,
        original_name=(file.filename or "upload")[:255],
        content_type=file.content_type,
        size_bytes=stored.size,
        storage_key=key,
        checksum_sha256=stored.checksum,
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return attachment
```

**Expected output:** a 1.5 MB PNG returns `201`; a 3 MB file returns `413`; an `.exe` renamed `.png` returns `400` and leaves no object.

**Common wrong turns:** reading the whole file first, checking `file.size` (it can be `None` and is not authoritative), and trusting `file.content_type` without the magic check.
</details>

### Exercise 2 — Pre-signed upload + completion (time-box: 50 minutes)

Add `POST /attachments/presign` and `POST /attachments/{id}/complete`. The complete step must `HEAD` the object, verify the size and type, and only then set `status = ready`.

<details><summary>Hint 1 — direction</summary>
Create a `pending` row before signing. Sign a `put_object` URL for that key. On completion, call `head_object` and compare `ContentLength` and `ContentType`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Call `boto3` from `anyio.to_thread.run_sync` because it is synchronous. If `head_object` raises `ClientError` with a `404`, the client never uploaded; return `409` or delete the pending row.
</details>

<details><summary>Full solution</summary>

```python
from uuid import UUID, uuid4

import anyio
from fastapi import Request

from app.api.deps import CurrentUser, DbSession, SettingsDep
from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Attachment
from app.schemas.attachment import AttachmentRead, PresignRequest, PresignedUpload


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

    storage = request.app.state.storage
    try:
        meta = await anyio.to_thread.run_sync(storage.head, attachment.storage_key)
    except Exception as exc:  # narrow to botocore ClientError in real code
        raise BadRequestError("Upload was not found") from exc

    if meta["ContentLength"] > attachment.size_bytes:
        await storage.delete(attachment.storage_key)
        raise BadRequestError("Uploaded object is larger than declared")
    if meta.get("ContentType") != attachment.content_type:
        raise BadRequestError("Uploaded object type does not match")

    attachment.size_bytes = meta["ContentLength"]
    attachment.status = "ready"
    await db.commit()
    await db.refresh(attachment)
    return attachment
```

**Expected output:** the client PUTs to the returned URL, calls `complete`, and receives `{"status": "ready"}`. A missing object returns `400`.

**Common wrong turns:** trusting the pre-signed URL's declared size, marking `ready` without a `HEAD`, and leaving the secret key in client code (it belongs only on the server).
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
    try:
        parts = dict(item.split("=", 1) for item in header.split(","))
        timestamp = int(parts["t"])
        signature = parts["v1"]
    except (KeyError, ValueError):
        return False
    if abs(time.time() - timestamp) > tolerance:
        return False
    expected = hmac.new(
        secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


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

### Exercise 4 — Idempotent webhook delivery with retries (time-box: 60 minutes)

Deliver each event once per endpoint, retry `5xx`/timeouts with backoff, and dead-letter after the cap.

<details><summary>Hint 1 — direction</summary>
Use a `webhook_deliveries` row with a unique `(endpoint_id, event_id)`. Claim due rows with `FOR UPDATE SKIP LOCKED`, send, then update the row in the same transaction.
</details>

<details><summary>Hint 2 — specific approach</summary>
On success set `delivered_at` and `status = delivered`. On failure increment `attempts` and set `next_attempt_at = now + min(3600, 2 ** attempts) + jitter`. At the cap, set `status = dead` and `dead_at`.
</details>

<details><summary>Full solution</summary>

```python
import random
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import WebhookDelivery, WebhookEndpoint
from app.services.webhook_delivery import sign


async def deliver_due(
    db: AsyncSession, client: httpx.AsyncClient, *, limit: int = 20
) -> int:
    now = datetime.now(UTC)
    rows = (
        await db.execute(
            select(WebhookDelivery)
            .where(
                WebhookDelivery.status == "pending",
                WebhookDelivery.next_attempt_at <= now,
            )
            .order_by(WebhookDelivery.next_attempt_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()

    delivered = 0
    for delivery in rows:
        endpoint = await db.get(WebhookEndpoint, delivery.endpoint_id)
        if endpoint is None or not endpoint.active:
            delivery.status = "dead"
            delivery.dead_at = now
            continue

        body = json_canonical(delivery.payload)
        timestamp = int(now.timestamp())
        headers = {
            "X-Webhook-Id": str(delivery.event_id),
            "X-Webhook-Timestamp": str(timestamp),
            "X-Webhook-Signature": (
                f"t={timestamp},v1={sign(endpoint.secret, timestamp, body)}"
            ),
            "Content-Type": "application/json",
        }
        delivery.attempts += 1
        try:
            response = await client.post(
                endpoint.url, content=body, headers=headers, follow_redirects=False
            )
            delivery.response_status = response.status_code
            if response.is_success:
                delivery.status = "delivered"
                delivery.delivered_at = now
                delivered += 1
                continue
            delivery.last_error = f"HTTP {response.status_code}"
        except httpx.HTTPError as exc:
            delivery.last_error = type(exc).__name__

        if delivery.attempts >= 8:
            delivery.status = "dead"
            delivery.dead_at = now
        else:
            backoff = min(3600, 2 ** delivery.attempts)
            delivery.next_attempt_at = now + timedelta(
                seconds=backoff + random.uniform(0, backoff * 0.2)
            )

    await db.commit()
    return delivered
```

**Expected output:** a failing endpoint moves from `pending` to `dead` after eight attempts; a duplicate event never creates a second row; a successful attempt sets `delivered_at`.

**Common wrong turns:** sending inside the request path, committing before the send (losing the attempt count), and retrying without jitter.
</details>

### Exercise 5 — CSV import with an error report (time-box: 60 minutes)

Accept a CSV with `title,status`, create valid tasks in a job, and expose the per-row errors.

<details><summary>Hint 1 — direction</summary>
Validate the header before creating the job. In the worker, use `csv.reader` per line, validate the title length and the status enum, and collect `{row, error}` entries.
</details>

<details><summary>Hint 2 — specific approach</summary>
Commit `job.processed` with each batch so a retry resumes. Store the first 1,000 errors in `job.result`; write the full report to storage if you need every row.
</details>

<details><summary>Full solution</summary>

```python
import csv

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Job, Task

STATUSES = {"todo", "in_progress", "done"}


async def run_csv_import(job: Job, db: AsyncSession, lines) -> dict:
    errors: list[dict] = []
    created = 0
    processed = job.processed

    for line in lines:
        processed += 1
        if processed <= job.processed:
            continue
        try:
            row = next(csv.reader([line]))
            title = (row[0] if row else "").strip()
            status = (row[1] if len(row) > 1 else "todo").strip()
            if not 1 <= len(title) <= 200:
                raise ValueError("title must be 1–200 characters")
            if status not in STATUSES:
                raise ValueError(f"unknown status: {status!r}")
            db.add(Task(owner_id=job.owner_id, title=title, status=status))
            created += 1
        except (ValueError, IndexError) as exc:
            if len(errors) < 1000:
                errors.append({"row": processed, "error": str(exc)})

        job.processed = processed
        if processed % 100 == 0:
            await db.commit()

    await db.commit()
    return {"created": created, "errors": errors}
```

**Expected output:** a valid file reports `created: N`; a file with bad rows reports the row numbers and still creates the good rows; a re-run resumes.

**Common wrong turns:** loading the whole file into memory, committing after every row (slow), and reporting only the first error.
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

Deck export: [`book/revision/11-files-email-integrations-search.tsv`](revision/11-files-email-integrations-search.tsv).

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
