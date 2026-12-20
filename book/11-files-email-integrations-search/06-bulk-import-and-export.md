# 11.6 — Bulk Import and Export

Validate bulk uploads, process imports idempotently, and export data without CSV injection.

## Part F — Bulk import and export (Project M2)

### F.1 The shape of a safe bulk import

A 50 MB CSV cannot be parsed in a request. The flow is:

```mermaid
flowchart LR
    A[POST /imports multipart] --> B[Store file, validate header]
    B --> C[Create job, return 202]
    C --> D[Worker streams rows]
    D --> E[Parse logical records with csv.reader]
    E --> F[Validate each row]
    F --> G[Insert task + import_row + checkpoint in one transaction]
    F --> H[Persist row errors and cumulative counters]
    G --> I[Progress + stats]
    H --> J[Error report CSV]
```

Chapter 07 added a JSON import of a title list, and Chapter 10 made imports resumable by committing each task with `job.processed`. This chapter adds a file-based import: an uploaded CSV or Excel file, per-row validation, and a downloadable error report. It is a new `POST /imports` resource; the Chapter 07 endpoint can stay for small JSON batches or be retired once clients move.

For a file import, `job.processed` alone is not enough. A crash after a task insert
but before the checkpoint must not duplicate the row, and errors from an earlier
run must survive the restart. Commit the task, an `import_rows` record with a
unique `(job_id, row_number)`, and the new checkpoint in **one transaction**. The
row record is the per-row idempotency key; the checkpoint is a fast skip. Counters
are derived from `import_rows`, so a retry does not reset them.

### F.2 Upload validation

Check before you enqueue:

- **size** (while streaming, same as Part A);
- **encoding** (`utf-8-sig` tolerates Excel's BOM);
- **header** exactly once, with the exact `title,description,status` columns;
- **row cap** (reject a 2-million-row file you cannot finish);
- **null bytes** and binary junk.

```python
import csv

REQUIRED = ["title", "description", "status"]


def validate_header(values: list[str] | tuple[object, ...]) -> list[str]:
    cleaned = [str(value or "").strip().lower() for value in values]
    if cleaned != REQUIRED:
        raise ValueError("header must be exactly: title,description,status")
    return cleaned


# The file is bounded by the upload/row caps; csv.reader handles quoted newlines.
reader = csv.reader(lines)
header = validate_header(next(reader))
for row_number, values in enumerate(reader, start=2):
    values = list(values)
    if len(values) != len(header):
        row = {"__row_error": f"expected {len(header)} columns, got {len(values)}"}
    else:
        row = dict(zip(header, values, strict=True))
```

Do not feed one physical line at a time to `csv.reader([line])`. A quoted field can
contain a newline, so the parser must own the complete line iterator. Excel rows
use the same header validation and the same logical row numbers.

### F.3 The worker

Parse logical records, validate, and commit the task, the row record, and the
checkpoint together:

```python
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attachment, ImportRow, Job, Task
from app.services.jobs import _clean_row, _import_counts, _rows
from app.services.storage import build_storage

async def run_csv_import(
    job: Job, db: AsyncSession, settings
) -> dict:
    attachment = await db.get(Attachment, job.payload["attachment_id"])
    storage = build_storage(settings)
    if await storage.checksum(attachment.storage_key) != job.import_hash:
        raise ValueError("import source changed after upload")

    start = job.processed
    rows_seen = 0
    async for row_number, row in _rows(
        storage, attachment.storage_key, attachment.original_name
    ):
        rows_seen += 1
        if rows_seen <= job.processed:
            continue  # committed by an earlier run

        cleaned = _clean_row(row)
        if isinstance(cleaned, str):
            db.add(
                ImportRow(
                    job_id=job.id,
                    row_number=row_number,
                    status="error",
                    error=cleaned,
                )
            )
        else:
            title, description, status = cleaned
            task = Task(
                owner_id=job.owner_id,
                title=title,
                description=description,
                status=status,
            )
            db.add(task)
            await db.flush()
            db.add(
                ImportRow(
                    job_id=job.id,
                    row_number=row_number,
                    status="created",
                    task_id=task.id,
                )
            )
        job.processed = rows_seen
        await db.commit()  # task/error + row record + checkpoint atomically

    if rows_seen != job.total:
        raise ValueError("import row count changed")
    created, error_count = await _import_counts(db, job.id)
    return {"created": created, "error_count": error_count, "skipped": start}
```

`_rows` reads the bounded file and gives `csv.reader` the complete line iterator,
so quoted newlines are one logical record. The physical line number is not the
row number; count logical records from the header. `_counts` runs
`GROUP BY import_rows.status`, not a local counter, so a restart reports cumulative
results. `/imports/{job_id}/errors.csv` reads `import_rows` too, so errors written
before a crash remain downloadable while the job is still running.

The unique `(job_id, row_number)` constraint is the per-row idempotency guard. If a
future change commits the task but loses the checkpoint, the retry cannot silently
insert the same row twice. For very large files, batch the inserts and checkpoint
per batch, but keep the same invariant: the batch and its checkpoint commit
together.

### F.4 Idempotent retries

Uploads get retried by users and clients. Two mechanisms:

1. **Content hash:** store `sha256(file)` in `jobs.import_hash` with a unique `(owner_id, import_hash)` constraint and return the existing job for the same owner and bytes. A double-click cannot create two imports; a concurrent duplicate gets an integrity error and returns the winner.
2. **Row identity:** enforce unique `(job_id, row_number)` in `import_rows`; insert the task, row record, and checkpoint in one transaction. If the file has a meaningful business key (SKU, email), add a second unique constraint/upsert for that key. For free-form task titles, do not pretend the title is a key — the job row number is the honest identity.

### F.5 Export without CSV injection

Spreadsheet apps execute cells that begin with `=`, `+`, `-`, or `@`. A task titled `=HYPERLINK("http://evil","click")` becomes a live formula when exported.

```python
def safe_cell(value: object) -> str:
    text = "" if value is None else str(value)
    stripped = text.lstrip(" \t\r\n")
    if stripped.startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text
```

A leading space or tab can hide the payload from a naive `startswith` check, so
strip whitespace first; the test covers `"  =HYPERLINK(...)"`.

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

Excel files are ZIP archives: enforce a compressed-size limit **and** a decompressed-size/row limit, or a 1 MB file can expand into gigabytes. The lab checks the ZIP directory's total uncompressed size before `openpyxl` parses it, then applies `IMPORT_MAX_ROWS`. Prefer CSV for imports you control; accept Excel only because your users demand it.

The CSV path also catches `UnicodeDecodeError` and turns it into a `400`/failed
validation instead of a stack trace, and `_clean_row` rejects NUL characters that
PostgreSQL text columns cannot store.

### F.7 Project M2 specification

**Problem statement.** Accept a CSV or Excel file of tasks, validate every row, create the valid rows in the background, and produce a downloadable error report.

**Functional requirements.**

- `POST /api/v1/imports` accepts multipart, validates header and size, stores the file, returns `202` with a `job_id`.
- The worker parses logical records, validates each row, inserts valid rows, and commits the row record plus checkpoint transactionally.
- `GET /api/v1/jobs/{id}` reports `queued/running/succeeded/failed`, `processed`, `total`, and `result`.
- `GET /api/v1/imports/{id}/errors.csv` returns persisted row errors, including errors written before a crash.
- Re-uploading the same content returns the original job via the unique owner/hash constraint.
- `GET /api/v1/tasks/export.csv` streams with a BOM and neutralizes formula injection.

**Acceptance tests.**

1. A valid 1,000-row file creates 1,000 tasks and reports `created: 1000`.
2. A file with five bad rows creates the good rows and reports five errors with row numbers.
3. A file missing the `title` header returns `400` before a job is created.
4. A file over the row cap returns `413`.
5. Re-uploading the same bytes returns the same job id, including under concurrent uploads.
6. Exporting a title that starts with `=`, or with leading whitespace then `=`, produces a cell beginning with `'`; the test is repeated in the spreadsheet(s) you support.
7. Killing the worker mid-import and restarting resumes without duplicating rows; per-row errors and cumulative counters survive the restart.
8. A quoted field containing a newline is parsed as one row, not two.
9. A malformed column count is recorded as a row error, not a lost row.

---
