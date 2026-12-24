# 01.3 — REST API Design

Design a resource-oriented API contract, including versioning, representations, pagination, filtering, and API-paradigm tradeoffs.

## Part C — REST design

Part B taught you to speak HTTP. Part C teaches you to design the contract other people will build against. A REST API is not a list of endpoints; it is a set of resources, representations, and promises about what each request means.

### C.1 Resources, not verbs

Name nouns, not actions. The URL identifies a resource; the method describes the operation.

| Weak | Better | Why |
|---|---|---|
| `GET /getTasks` | `GET /v1/tasks` | The collection is the resource. |
| `POST /createTask` | `POST /v1/tasks` | `POST` already means create in a collection. |
| `POST /tasks/42/complete` | `PATCH /v1/tasks/42` | The task's state is a field, not a new resource. |
| `GET /tasks?ownerId=7` | `GET /v1/tasks?owner_id=7` | Query parameters filter a collection. |

Use plural collection names, stable identifiers, and nested routes only when the child cannot exist without the parent.

### C.2 Design the Task API contract

Create a design note before you write code:

`FILE: task-api-design.md`

```markdown
### Task API — v1 contract

#### Resources
- Task: id, title, notes, status, due_at, created_at, updated_at
- Tag: id, name
- TaskTag: task_id, tag_id

#### Routes
| Method | Path | Purpose | Success | Idempotent |
|---|---|---|---|---|
| GET | /v1/tasks | List and filter tasks | 200 | Yes |
| POST | /v1/tasks | Create a task | 201 | No |
| GET | /v1/tasks/{id} | Read one task | 200 | Yes |
| PATCH | /v1/tasks/{id} | Partially update a task | 200 | Yes* |
| DELETE | /v1/tasks/{id} | Delete a task | 204 | Yes |
| GET | /v1/tags | List tags | 200 | Yes |
| POST | /v1/tasks/{id}/tags | Attach a tag | 200 | Yes (effect)* |

#### Rules
- Every response is JSON except `204 No Content`.
- `PATCH` is idempotent only because this contract sets absolute values; an increment-style patch would not be.
- Errors use RFC 9457 `application/problem+json`.
- `POST /v1/tasks` accepts an `Idempotency-Key` header.
- `POST /v1/tasks/{id}/tags` is idempotent in **effect** only: a unique `(task_id, tag_id)` key makes a duplicate attach a no-op. The POST method itself is still non-idempotent under HTTP semantics.
- `PATCH` accepts only mutable fields: title, notes, status, due_at.
- `status` is one of: open, in_progress, done, cancelled.
- List responses use cursor pagination, not unbounded arrays.
- All timestamps are UTC ISO 8601 strings.

#### Status codes
- 400 malformed JSON or unknown query parameter
- 401 missing or invalid token
- 403 authenticated but not allowed
- 404 missing task
- 409 duplicate idempotency key with a different body, or state conflict
- 422 valid JSON but invalid field values
- 429 rate limited
```

`EXPECTED:` a one-page contract you can review before implementation. If you cannot fill a row, the design is not ready.

### C.3 Versioning

Version the contract, not every endpoint. The simplest public default is a major version in the path:

```text
GET /v1/tasks
```

Header-based versioning is also valid:

```text
Accept: application/vnd.taskapi.v1+json
```

Rules:

- Additive changes (new optional field, new endpoint) do not need a new major version.
- Removing or renaming a field, changing a type, or changing meaning requires a new major version.
- Announce deprecation with `Deprecation` and `Sunset` headers, a changelog, and a migration window.
- Never change the meaning of an existing field silently. Clients cache and persist data.

### C.4 Content negotiation

`Accept` says what the client can read. `Content-Type` says what the request body is. They are different promises.

| Situation | Response |
|---|---|
| Client sends `Accept: application/json` | `200` with `Content-Type: application/json` |
| Client sends `Accept: application/xml` and you do not support XML | `406 Not Acceptable` |
| Client sends `Content-Type: text/plain` to a JSON endpoint | `415 Unsupported Media Type` |
| Client sends malformed JSON | `400 Bad Request` |
| Client sends valid JSON with invalid values | `422 Unprocessable Content` |

FastAPI returns `422` for body parsing and validation by default. If the contract promises `400` for malformed JSON, add a handler that maps JSON parse errors to `400` and leaves schema errors at `422`:

```python
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    malformed = any(err["type"] in {"json_invalid", "json_type"} for err in exc.errors())
    code = status.HTTP_400_BAD_REQUEST if malformed else status.HTTP_422_UNPROCESSABLE_CONTENT
    return JSONResponse(
        status_code=code,
        media_type="application/problem+json",
        content={"type": "about:blank", "title": "Bad request" if malformed else "Validation error", "status": code},
    )
```

Error bodies should be machine-readable. RFC 9457 problem details:

```json
{
  "type": "https://example.com/problems/invalid-status",
  "title": "Invalid task status",
  "status": 422,
  "detail": "status must be one of open, in_progress, done, cancelled",
  "instance": "/v1/tasks/42"
}
```

### C.5 Pagination, filtering, sorting, and search

Never return an unbounded collection. Choose offset pagination for small, stable datasets and cursor pagination for feeds and large tables.

```text
GET /v1/tasks?status=open&sort=-created_at&limit=20&cursor=eyJjcmVhdGVkX2F0IjoiMjAyNi0wMS0wMVQwMDowMDowMFoiLCJpZCI6NDJ9
```

| Parameter | Meaning | Rule |
|---|---|---|
| `limit` | Page size | Default 20, maximum 100. |
| `cursor` | Opaque position | Encode the last row's sort key and id. |
| `status` | Filter | Validate against the allowed enum. |
| `sort` | Order | Prefix `-` for descending; allowlist fields. |
| `q` | Search | Search only indexed text columns; document the behavior. |

Cursor pagination needs a stable total order:

```sql
ORDER BY created_at DESC, id DESC
```

Without the tie-breaker, rows with the same timestamp can be skipped or repeated. The cursor must carry both the sort key and the tie-breaker (`created_at`, `id`), as the example above does. Match the index to the query: a reusable index for any status is `(status, created_at DESC, id DESC)`; for a single hot status, a partial index on `(created_at DESC, id DESC) WHERE status = 'open'` is smaller and equally fast.

Offset pagination is easy but drifts when rows are inserted or deleted:

```text
GET /v1/tasks?limit=20&offset=40
```

Use it for admin tables where a page number matters, not for infinite feeds.

### C.6 REST vs GraphQL vs gRPC

| Style | Best for | Trade-off |
|---|---|---|
| REST | Public resources, caching, simple CRUD, browser clients | Multiple round trips for nested data; over/under-fetching |
| GraphQL | Clients that need flexible nested shapes and one round trip | Complex authorization, caching, and query-cost limits |
| gRPC | Internal service-to-service calls, streaming, strict schemas | Less browser-native; tooling and debugging are heavier |

Decision rules:

- Start with REST when the resource model is clear and HTTP caching matters.
- Choose GraphQL when many client shapes need different fields from the same graph and you can enforce query depth and cost limits.
- Choose gRPC when low latency, streaming, or a strongly typed internal contract dominates.
- Do not use GraphQL to avoid designing authorization. Every field still needs a policy.

### C.7 Contract review and checkpoint

Before implementation, review the contract with these questions:

- Can every route be described as a resource and a method?
- Does every success and error case have a status code?
- Are list endpoints bounded and stably ordered?
- Is the versioning and deprecation policy written down?
- Does the contract say what happens on retries and duplicate writes?

### Checkpoint C

You can explain why `PATCH /v1/tasks/42` is better than `POST /completeTask`, how `Accept` differs from `Content-Type`, why cursor pagination needs a tie-breaker, and when you would choose GraphQL or gRPC over REST.

## Production Considerations (Part C)

- Publish an OpenAPI schema and treat it as the contract. Generate clients and contract tests from it.
- Put a gateway or reverse proxy in front of the API for TLS, request IDs, rate limits, and version routing.
- Log the route template, status code, latency, and request ID, not the raw body.
- Cap page size, query depth, and request body size. Reject unknown query parameters instead of ignoring them.
- Use `Cache-Control` and `ETag` for safe, cacheable `GET` responses; never cache authenticated responses without `Vary` and private directives.

## Security Notes (Part C)

- Authorize every object access, not just the route. `GET /v1/tasks/42` must check that the caller can read task 42.
- Do not expose sequential database IDs if enumeration is a risk; use UUIDs or opaque public IDs.
- Validate enums, lengths, and formats at the boundary. Reject unknown fields in `PATCH` unless you explicitly support extension fields.
- Use idempotency keys for create and payment-like operations, and store the key with the response for replay.
- Return `404` instead of `403` when revealing existence is itself sensitive, and document the choice.

## Hint-Ladder Exercises (Part C)

### Exercise C.1 — Design a partial update (time-box: 10 minutes)

Design `PATCH /v1/tasks/{id}`. Decide which fields are mutable, how you distinguish “leave unchanged” from “set to null,” and which status codes apply.

<details>
<summary>Hint 1 — direction</summary>

Think about JSON Merge Patch and the difference between an absent key and a key whose value is `null`.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Allowlist `title`, `notes`, `status`, and `due_at`. Reject unknown fields with `422`. Use `null` only for nullable fields such as `notes` and `due_at`.

</details>

<details>
<summary>Full solution</summary>

```text
PATCH /v1/tasks/42
Content-Type: application/merge-patch+json

{"title": "Ship the API contract", "due_at": null}
```

- Absent key: leave the field unchanged.
- `null`: clear a nullable field; reject `null` for `title` and `status`.
- `200` with the updated representation.
- `404` if the task does not exist.
- `409` if the task is already deleted or the update conflicts with its state.
- `422` for unknown fields, wrong types, or an invalid enum.
- `428 Precondition Required` if you require `If-Match` for concurrent edits.

</details>

### Exercise C.2 — Design a stable page (time-box: 10 minutes)

Design a cursor-paginated list for open tasks sorted newest first. Define the cursor, the SQL order, and the index.

<details>
<summary>Hint 1 — direction</summary>

The cursor must encode every column used in the `ORDER BY`, not just the primary key.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Order by `created_at DESC, id DESC`. Encode both values in an opaque cursor. Filter with a row comparison such as `(created_at, id) < (:created_at, :id)`.

</details>

<details>
<summary>Full solution</summary>

```text
GET /v1/tasks?status=open&sort=-created_at&limit=20&cursor=eyJjcmVhdGVkX2F0IjoiMjAyNi0xMi0wNVQxMDowMDowMFoiLCJpZCI6NDJ9
```

```sql
SELECT id, title, status, created_at
FROM tasks
WHERE status = 'open'
  AND (created_at, id) < (:cursor_created_at, :cursor_id)
ORDER BY created_at DESC, id DESC
LIMIT :limit;
```

Index:

```sql
CREATE INDEX tasks_open_created_idx
ON tasks (created_at DESC, id DESC)
WHERE status = 'open';
```

The cursor is opaque to clients, signed or encrypted if it contains sensitive data, and rejected with `400` if it cannot be decoded.

</details>

### Exercise C.3 — Choose the style (time-box: 5 minutes)

Choose REST, GraphQL, or gRPC for each case and justify it:

1. A public task API used by a web app and a mobile app.
2. An internal recommendation service that streams results to the gateway.
3. A dashboard that needs different nested shapes for five teams.

<details>
<summary>Hint 1 — direction</summary>

Ask whether the main pressure is HTTP caching, streaming and latency, or flexible client-shaped data.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Public CRUD with caching points to REST. Streaming internal calls point to gRPC. Many nested client shapes point to GraphQL, but only with query-cost controls.

</details>

<details>
<summary>Full solution</summary>

1. REST. The resource model is clear, HTTP caching and status codes matter, and both clients can use the same contract.
2. gRPC. Streaming and a strict internal schema fit better than request/response JSON.
3. GraphQL. Clients need different nested shapes in one round trip; add depth limits, cost limits, and field-level authorization.

</details>

## Active recall — Part C

Answer with the book closed.

**Basic (5)**
1. What does `GET /v1/tasks` represent?
2. Which method partially updates a resource?
3. What status code means the request body's media type is unsupported?
4. What status code means the client's `Accept` header cannot be satisfied?
5. Why should list endpoints have a maximum page size?

**Conceptual (5)**
6. Why is `POST /completeTask` a weaker design than `PATCH /v1/tasks/{id}`?
7. When does an additive change require a new API version?
8. Why does cursor pagination need a tie-breaker?
9. What is the difference between `400` and `422`?
10. When is GraphQL a better fit than REST?

**Coding (3)**
11. Write a `GET` request for open tasks, newest first, 20 per page, using a cursor.
12. Write the SQL order and filter for a cursor page after `(created_at, id)`.
13. Write a problem-details response for an invalid task status.

**Real-world scenario (2)**
14. A client retries `POST /v1/tasks` after a timeout and creates duplicates. What contract change fixes it?
15. A mobile client receives `406` after sending `Accept: application/xml`. What do you check and return?

**Explain it to a child (1)**
16. How would you explain a resource and an HTTP method to a 10-year-old?

<details>
<summary>Show answers</summary>

1. The collection of tasks, filtered and paginated by query parameters.
2. `PATCH`.
3. `415 Unsupported Media Type`.
4. `406 Not Acceptable`.
5. To bound memory, database work, and response time, and to prevent a single client from starving others.
6. `POST /completeTask` invents an action endpoint and hides the state change; `PATCH` updates the task resource and keeps the contract uniform.
7. It does not. Additive changes are backward compatible; removing, renaming, retyping, or changing meaning requires a new major version.
8. Without a unique tie-breaker, rows with equal sort keys can be skipped or repeated across pages.
9. `400` is malformed syntax or an invalid request; `422` is syntactically valid but semantically invalid.
10. When clients need different nested shapes from the same graph in one round trip and you can enforce query depth, cost, and field-level authorization.
11. `curl.exe -s "https://api.example.com/v1/tasks?status=open&sort=-created_at&limit=20&cursor=..."`.
12. `WHERE status = 'open' AND (created_at, id) < (:created_at, :id) ORDER BY created_at DESC, id DESC LIMIT 20`.
13. `{"type":"https://example.com/problems/invalid-status","title":"Invalid task status","status":422,"detail":"status must be one of open, in_progress, done, cancelled","instance":"/v1/tasks/42"}`.
14. Require an `Idempotency-Key` on create, store it with the response, and replay the stored response for a repeated key.
15. Check the `Accept` header and the server's supported media types. If XML is unsupported, return `406` with a problem-details body and list the supported types.
16. A resource is a thing, such as a task; a method is the verb that says what to do with it, such as read, create, update, or delete.

</details>

---
