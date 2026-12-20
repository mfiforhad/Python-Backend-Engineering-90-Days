# 11.1 — Secure File Uploads

> **You are here:** Stage 4 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](../10a-realtime-websockets-sse.md) → **11 Files, Email, Integrations & Search** → 12 Testing & Code Quality
>
> **Roadmap reference:** [Part 11 — Files, Email, Integrations, and Search](../../archive/Python-Backend-Engineering-90-Days.md#part-11-files-email-integrations-and-search)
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
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejected_reason: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

Two deliberate choices:

1. `original_name` is **display data**, never a path. It is shown back to the user and sanitized again at download time.
2. `status` separates `pending` (pre-signed URL issued, bytes not confirmed), `ready` (verified), `rejected` (upload existed but failed validation), `missing` (the metadata exists but the object vanished), and `expired` (pending too long). Validation sets `rejected`; reconciliation sets `missing` and `expired`, so a pending row that is never completed is cleaned up later.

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

    async def read_prefix(self, key: str, size: int) -> bytes: ...

    async def checksum(self, key: str) -> str: ...

    async def list_keys(self, prefix: str = "") -> list[str]: ...

    async def modified_at(self, key: str) -> datetime: ...

    def download_url(self, key: str, expires_in: int) -> str: ...

    def path_for(self, key: str) -> Path: ...
```

`StoredObject.head` holds the first bytes seen during an upload, used for magic-byte validation. `read_prefix` is the equivalent for an object that already exists in S3: it performs a ranged read rather than trusting metadata. S3's synchronous `head` returns object metadata (size and content type), so wrap it with `anyio.to_thread.run_sync`. `checksum` is used to prove an import file did not change after upload, and `list_keys`/`modified_at` power reconciliation. The local implementation writes to a temporary file and renames it at the end, so a failed upload never leaves a half-written object at the real key:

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
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, File, UploadFile

from app.api.deps import CurrentUser, DbSession, SettingsDep, StorageDep
from app.core.exceptions import BadRequestError
from app.models import Attachment
from app.services.storage import matches_magic

router = APIRouter(prefix="/attachments", tags=["attachments"])
TEXT_TYPES = {"text/csv", "text/plain"}


@router.post("", status_code=201)
async def upload_attachment(
    file: Annotated[UploadFile, File()],
    db: DbSession,
    storage: StorageDep,
    settings: SettingsDep,
    current_user: CurrentUser,
) -> Attachment:
    if file.content_type not in settings.allowed_upload_types:
        raise BadRequestError("Unsupported file type")

    head = await file.read(16)
    if file.content_type not in TEXT_TYPES and not matches_magic(
        file.content_type, head
    ):
        raise BadRequestError("File content does not match its content type")
    await file.seek(0)

    suffix = Path(file.filename or "").suffix.lower()[:10]
    key = f"{current_user.id}/attachments/{uuid4()}{suffix}"

    async def chunks():
        while chunk := await file.read(64 * 1024):
            yield chunk

    stored = await storage.save(chunks(), key, settings.max_upload_bytes)
    if stored.size == 0:
        await storage.delete(key)
        raise BadRequestError("File is empty")

    attachment = Attachment(
        owner_id=current_user.id,
        original_name=(file.filename or "upload")[:255],
        content_type=file.content_type or "application/octet-stream",
        size_bytes=stored.size,
        storage_key=key,
        checksum_sha256=stored.checksum,
        status="ready",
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

The size limit and the magic check are enforced **before** the metadata row exists. If anything fails, there is nothing to clean up in the database.

There is still a two-system gap: the object write and the database commit cannot be one atomic transaction. If the commit fails, the `except` block deletes the object. If the process dies between the two steps, reconciliation cleans up the orphan. Do not pretend the `except` block removes every failure mode; write down the age threshold and run reconciliation on a schedule.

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
- [ ] Failed uploads leave neither a database row nor a partial file; a database commit failure deletes the stored object, and reconciliation catches the remaining crash window.
- [ ] Download requires authentication, object-level authorization, and `status = ready`.
- [ ] Responses carry `X-Content-Type-Options: nosniff`.

---
