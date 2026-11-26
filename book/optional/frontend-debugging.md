# Optional frontend debugging notes (moved from chapter 01)

> Moved out of the core backend path during the 2026-11-25 Template v2 audit. Keep for optional frontend debugging; chapter 01 retains the network-tab lab.

## Production Considerations (Part E)

- **DevTools performance panel:** Use for identifying render-blocking resources, long tasks, and layout shifts.
- **Network throttling:** Test on 3G/4G profiles to simulate real-world conditions.
- **Cache inspection:** Verify `Cache-Control` headers and service worker behavior in Application tab.
- **Source maps:** Enable for production debugging; disable in builds for security.

## Security Notes (Part E)

- **Network tab exposure:** All headers, cookies, and tokens are visible; never log secrets in browser.
- **Mixed content:** DevTools flags insecure resources on HTTPS pages; fix before deploying.
- **CSP violations:** Check Console for Content Security Policy errors; report-only mode for testing.
- **Third-party scripts:** Audit Network requests for unexpected domains; use subresource integrity.


### 5-Week Recall
1. Compare the security implications of `SameSite=Strict` vs `SameSite=Lax` vs `SameSite=None`.
2. Explain the difference between offset and cursor pagination from an API design perspective.
3. Why might a browser request fail with CORS while curl succeeds?

### 5-Month Recall
1. Design a production-ready HTTP client configuration (timeouts, retries, idempotency, headers).
2. Explain how CDN caching interacts with `Cache-Control` and `ETag`.
3. Walk through a full HTTP request/response cycle including proxy headers.

---

## Part C — REST API design

### C.1 REST in one sentence

REST is a style for building APIs around **resources**, addressed by **URLs**, manipulated with **HTTP methods**, and represented as **documents** such as JSON.

A REST API is stateless: every request carries the information needed to process it. Authentication tokens, API keys, and pagination parameters travel with each request.

### C.2 Use nouns, not verbs

Good:

```text
GET    /tasks
POST   /tasks
GET    /tasks/42
PATCH  /tasks/42
DELETE /tasks/42
```

Bad:

```text
GET  /getAllTasks
POST /createTask
POST /deleteTask?id=42
```

The method is the verb. The URL is the noun.

### C.3 Design the Task API

| Method | Path | Purpose | Success | Common errors |
|---|---|---|---|---|
| `GET` | `/v1/tasks` | List tasks | `200` | `400`, `401` |
| `POST` | `/v1/tasks` | Create a task | `201` + `Location` | `400`, `401`, `422` |
| `GET` | `/v1/tasks/{id}` | Read one task | `200` | `401`, `404` |
| `PATCH` | `/v1/tasks/{id}` | Update fields | `200` | `400`, `401`, `403`, `404`, `422` |
| `PUT` | `/v1/tasks/{id}` | Replace a task | `200` | `400`, `401`, `403`, `404`, `422` |
| `DELETE` | `/v1/tasks/{id}` | Delete a task | `204` | `401`, `403`, `404` |
| `GET` | `/v1/tasks?done=false&limit=20&offset=0` | Filter and paginate | `200` | `400`, `401` |

### C.4 Request and response examples

Create:

```http
POST /v1/tasks HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer <token>

{"title":"Learn HTTP","done":false}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /v1/tasks/42

{"id":42,"title":"Learn HTTP","done":false,"created_at":"2026-11-22T10:30:00Z"}
```

Read one:

```http
GET /v1/tasks/42 HTTP/1.1
Host: api.example.com
Authorization: Bearer <token>
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"id":42,"title":"Learn HTTP","done":false,"created_at":"2026-11-22T10:30:00Z"}
```

Partial update:

```http
PATCH /v1/tasks/42 HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer <token>

{"done":true}
```

Delete:

```http
DELETE /v1/tasks/42 HTTP/1.1
Host: api.example.com
Authorization: Bearer <token>
```

```http
HTTP/1.1 204 No Content
```

### C.5 A consistent error format

Pick one shape and use it everywhere:

```json
{
  "error": {
    "code": "validation_error",
    "message": "The request body is invalid.",
    "details": [
      {"field": "title", "issue": "must not be empty"}
    ]
  }
}
```

Why a shape matters: clients can handle errors programmatically instead of scraping prose. Include a stable `code`, a human `message`, and optional `details`.

### C.6 Pagination, filtering, and sorting

| Concern | Common pattern | Example |
|---|---|---|
| Pagination | `limit` + `offset` | `/tasks?limit=20&offset=40` |
| Cursor pagination | Opaque cursor | `/tasks?limit=20&cursor=abc` |
| Filtering | Query parameters | `/tasks?done=false` |
| Sorting | `sort` with `-` for descending | `/tasks?sort=-created_at` |
| Search | `q` | `/tasks?q=http` |

Always return pagination metadata:

```json
{
  "items": [],
  "limit": 20,
  "offset": 0,
  "total": 137
}
```

> **Offset vs cursor:** Offset is simple but gets slower and can skip or repeat rows when data changes. Cursor pagination is more stable for large, changing datasets.

### C.7 Versioning

Put the version in the path:

```text
/v1/tasks
```

Why path versioning: it is visible, easy to route, and easy to test. Header versioning is cleaner in theory but harder to debug. Pick one and be consistent.

### C.8 Idempotency and retries

| Method | Retry safe? | Notes |
|---|---|---|
| `GET` | Yes | No state change |
| `HEAD` | Yes | No state change |
| `PUT` | Yes | Same final state |
| `DELETE` | Yes | Same final state |
| `PATCH` | Usually no | Depends on the operation |
| `POST` | No | May create duplicates |

For unsafe operations, accept an idempotency key:

```http
POST /v1/payments HTTP/1.1
Idempotency-Key: 7c9e6679-7425-40de-944b-e07fc1f90ae7
Content-Type: application/json

{"amount":1000,"currency":"USD"}
```

The server stores the key and returns the same result for repeats.

### C.9 When to use REST, and when not to

| Situation | Use |
|---|---|
| CRUD over resources | REST |
| Public API with simple clients | REST |
| Browser and mobile clients | REST |
| Flexible client-driven queries | GraphQL |
| High-performance internal service calls | gRPC |
| Real-time bidirectional updates | WebSockets |
| Server-to-server event notification | Webhooks |
| Streaming large data | Streaming endpoints |

REST is a default, not a religion. Choose the simplest tool that fits the problem.

### Checkpoint C

- [ ] I can explain REST in one sentence.
- [ ] I can design CRUD endpoints with nouns and methods.
- [ ] I can choose status codes for common operations.
- [ ] I can write a consistent error response.
- [ ] I can explain pagination, filtering, and sorting.
- [ ] I can explain why `POST` needs idempotency keys for retries.
- [ ] I know when REST is not the right choice.

---

## Production Considerations (Part C)

- **API versioning:** Use path versioning (`/v1/`) for visibility; deprecate with `Sunset` headers.
- **Pagination defaults:** Enforce max `limit` (e.g., 100) to prevent DoS; never return unbounded results.
- **Error format consistency:** Use RFC 7807 (Problem Details) for standardized error responses.
- **Rate limiting:** Implement per-client limits with `Retry-After`; communicate limits via headers (`X-RateLimit-*`).
- **Idempotency storage:** Store keys with TTL (24h); use Redis or DB with unique constraints.

## Security Notes (Part C)

- **Authentication before authorization:** Always return 401 before 403 to avoid user enumeration.
- **Error details:** Never leak stack traces, SQL, or internal paths in production error responses.
- **Input validation:** Validate and sanitize all inputs; use allow-lists for sort/filter fields.
- **Mass assignment:** Explicitly allow only permitted fields in PATCH/PUT; never blindly bind request to model.
- **CORS:** Configure `Access-Control-Allow-Origin` per environment; never use `*` with credentials.

---

## Hint-Ladder Exercises (Part C)

### Exercise C.1 — Design a Book API
**Task:** Design CRUD endpoints for a Book resource with fields: id, title, author, isbn, published_year.

**Hint 1:** Use plural nouns (`/books`) and standard HTTP methods.
**Hint 2:** Include filtering by author and pagination.
**Hint 3:** Define success and error status codes for each endpoint.

<details>
<summary>Solution</summary>

| Method | Path | Purpose | Success | Common errors |
|--------|------|---------|---------|---------------|
| GET | `/v1/books` | List books | 200 | 400, 401 |
| POST | `/v1/books` | Create a book | 201 | 400, 401, 422, 409 |
| GET | `/v1/books/{id}` | Read one book | 200 | 401, 404 |
| PATCH | `/v1/books/{id}` | Update a book | 200 | 400, 401, 403, 404, 422 |
| DELETE | `/v1/books/{id}` | Delete a book | 204 | 401, 403, 404 |

Filter: `GET /v1/books?author=tolkien&limit=20&offset=0`

</details>

### Exercise C.2 — Choose the right status code
**Task:** Match each scenario to the correct HTTP status code.

**Hint 1:** Resource created → 201. Resource deleted, no body → 204.
**Hint 2:** Invalid JSON → 400. Valid JSON but missing required field → 422.
**Hint 3:** No auth → 401. Authenticated but not allowed → 403. Not found → 404.

<details>
<summary>Solution</summary>

| Scenario | Code |
|----------|------|
| Book created | 201 Created |
| Book deleted, no body | 204 No Content |
| Invalid JSON | 400 Bad Request |
| Valid JSON, missing title | 422 Unprocessable Content |
| No token provided | 401 Unauthorized |
| Token valid, not owner | 403 Forbidden |
| Book ID not found | 404 Not Found |
| Duplicate ISBN | 409 Conflict |
| Too many requests | 429 Too Many Requests |
| Server bug | 500 Internal Server Error |

</details>

### Exercise C.3 — Write an error response
**Task:** Create a JSON error response for a validation error on the `email` field (must be valid format).

**Hint 1:** Use the standard error shape with `code`, `message`, and `details`.
**Hint 2:** The `code` should be a stable identifier like `validation_error`.
**Hint 3:** Include the field name and specific issue in `details`.

<details>
<summary>Solution</summary>

```json
{
  "error": {
    "code": "validation_error",
    "message": "The request body is invalid.",
    "details": [
      {"field": "email", "issue": "must be a valid email address"}
    ]
  }
}
```

</details>

### Exercise C.4 — Pagination design
**Task:** Design the response format for a paginated list endpoint including metadata.

**Hint 1:** Include `items` array and pagination metadata.
**Hint 2:** Metadata should include `limit`, `offset` (or `cursor`), and `total`.
**Hint 3:** Consider cursor pagination for large datasets.

<details>
<summary>Solution</summary>

```json
{
  "items": [
    {"id": 1, "title": "Book 1", "author": "Author A"},
    {"id": 2, "title": "Book 2", "author": "Author B"}
  ],
  "limit": 20,
  "offset": 0,
  "total": 137
}
```

Cursor variant:
```json
{
  "items": [...],
  "limit": 20,
  "cursor": "eyJpZCI6MjB9",
  "has_more": true
}
```

</details>

### Exercise C.5 — Idempotency key flow
**Task:** Describe the server-side flow for handling an `Idempotency-Key` header on a POST request.

**Hint 1:** Check if key exists in store. If yes, return stored response.
**Hint 2:** If not, process request, store response with key, then return.
**Hint 3:** Use TTL to auto-expire keys.

<details>
<summary>Solution</summary>

1. Extract `Idempotency-Key` from header.
2. Look up key in Redis/DB.
3. If found: return stored response (status, headers, body).
4. If not found: process request normally.
5. Store response (status, headers, body) with key and TTL (e.g., 24h).
6. Return response to client.

</details>

---

## Recall Sets — Part C

### 5-Minute Recall
1. What is REST in one sentence? (Resources, URLs, HTTP methods, documents)
2. Why use nouns not verbs in URLs? (Method is the verb)
3. What status code for "created"? (201)
4. What is the standard error shape? (code, message, details)
5. When is POST not idempotent? (Creates duplicate resources)

### 5-Hour Recall
1. Explain the difference between PUT and PATCH.
2. What are the two pagination strategies and when to use each?
3. Why put version in the path vs header?
4. What does `Idempotency-Key` enable?
5. When would you choose GraphQL over REST?

### 5-Day Recall
1. Design a complete error response for a 409 Conflict on duplicate email.
2. Explain why `401` must come before `403` in authentication flow.
3. How does cursor pagination avoid the "skip/repeat" problem of offset?
4. What fields should be in a pagination response?

### 5-Week Recall
1. Compare REST, GraphQL, and gRPC for a mobile app backend.
2. Design an idempotency key storage schema with TTL.
3. Explain the security risk of mass assignment and how to prevent it.

### 5-Month Recall
1. Design a versioning strategy for a public API with 3+ versions.
2. Walk through the complete request/response cycle for a PATCH with idempotency key.
3. How would you implement rate limiting that distinguishes authenticated vs anonymous users?

---

## Part D — Write the Task API contract

Create a design document before writing code. This is what senior engineers do: agree on the contract first, then implement it.

`FILE: task-api-design.md` in `web-lab`

Use this template:

````markdown
# Task API — v1 Contract

## Base URL

`https://api.example.com/v1`

## Authentication

Bearer token in the `Authorization` header.

## Resources

### Task

| Field | Type | Rules |
|---|---|---|
| id | integer | Read-only |
| title | string | Required, 1–200 characters |
| done | boolean | Default false |
| created_at | string (ISO 8601) | Read-only |

## Endpoints

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | /tasks | List tasks | 200 |
| POST | /tasks | Create a task | 201 |
| GET | /tasks/{id} | Read one task | 200 |
| PATCH | /tasks/{id} | Update fields | 200 |
| DELETE | /tasks/{id} | Delete a task | 204 |

## Errors

All errors use:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": []
  }
}
```

## Examples

Add one request and one response for each endpoint.
````

Fill it in. Then compare with a complete example.

<details>
<summary>Show a complete example</summary>

````markdown
# Task API — v1 Contract

## Base URL

`https://api.example.com/v1`

## Authentication

Bearer token in the `Authorization` header.

## Resources

### Task

| Field | Type | Rules |
|---|---|---|
| id | integer | Read-only |
| title | string | Required, 1–200 characters |
| done | boolean | Default false |
| created_at | string (ISO 8601) | Read-only |

## Endpoints

### List tasks

`GET /tasks?done=false&limit=20&offset=0`

Response `200`:

```json
{
  "items": [
    {"id": 42, "title": "Learn HTTP", "done": false, "created_at": "2026-11-22T10:30:00Z"}
  ],
  "limit": 20,
  "offset": 0,
  "total": 1
}
```

### Create a task

`POST /tasks`

Request:

```json
{"title": "Learn HTTP"}
```

Response `201` with `Location: /v1/tasks/42`:

```json
{"id": 42, "title": "Learn HTTP", "done": false, "created_at": "2026-11-22T10:30:00Z"}
```

### Read one task

`GET /tasks/{id}`

Response `200`:

```json
{"id": 42, "title": "Learn HTTP", "done": false, "created_at": "2026-11-22T10:30:00Z"}
```

### Update a task

`PATCH /tasks/{id}`

Request:

```json
{"done": true}
```

Response `200`:

```json
{"id": 42, "title": "Learn HTTP", "done": true, "created_at": "2026-11-22T10:30:00Z"}
```

### Delete a task

`DELETE /tasks/{id}`

Response `204` with no body.

## Errors

All errors use:

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": []
  }
}
```

Examples:

| Status | Code | When |
|---|---|---|
| 400 | `invalid_json` | Body is not valid JSON |
| 401 | `unauthenticated` | Missing or invalid token |
| 403 | `forbidden` | Not the owner |
| 404 | `not_found` | Task does not exist |
| 409 | `conflict` | Duplicate or state conflict |
| 422 | `validation_error` | Field rules violated |
| 429 | `rate_limited` | Too many requests |
| 500 | `internal_error` | Unexpected server bug |
````

</details>

### Checkpoint D

- [ ] `task-api-design.md` exists in `web-lab`.
- [ ] Every endpoint has a method, path, purpose, and success status.
- [ ] Every error has a stable code.
- [ ] At least one request and response example exists per endpoint.

---

## Production Considerations (Part D)

- **Contract-first development:** Share the design doc with frontend/mobile teams before implementation.
- **OpenAPI/Swagger:** Generate from the contract for client SDKs and testing.
- **Breaking changes:** Only in new versions; use deprecation headers (`Sunset`, `Deprecation`).
- **Examples as tests:** Use request/response examples as contract tests in CI.

## Security Notes (Part D)

- **Scope the contract:** Only document what clients need; hide internal fields.
- **Authentication scheme:** Document Bearer token format; specify token lifetime and refresh.
- **Error codes:** Use stable, non-enumerable codes; don't leak internal state.

---

## Hint-Ladder Exercises (Part D)

### Exercise D.1 — Complete the Task API contract
**Task:** Fill in the template with all endpoints, error codes, and at least one request/response example per endpoint.

**Hint 1:** Use the examples from Part C as a reference.
**Hint 2:** Include pagination for the list endpoint.
**Hint 3:** Define error codes for each possible failure case.

<details>
<summary>Solution</summary>

See the complete example in the chapter (expand the "Show a complete example" section).

</details>

### Exercise D.2 — Add filtering and sorting
**Task:** Extend the list endpoint to support filtering by `done` status and sorting by `created_at`.

**Hint 1:** Add query parameters `done` (boolean) and `sort` (string with `-` for desc).
**Hint 2:** Document the default sort order.
**Hint 3:** Validate allowed sort fields to prevent injection.

<details>
<summary>Solution</summary>

```
GET /tasks?done=false&sort=-created_at&limit=20&offset=0
```

Response includes pagination metadata.

</details>

---

## Recall Sets — Part D

### 5-Minute Recall
1. What is contract-first development? (Design doc before code)
2. What four things must every endpoint have? (Method, path, purpose, success status)
3. What makes an error code "stable"? (Same code for same error across versions)
4. Why include request/response examples? (Clarity for consumers, basis for tests)
5. Where does the contract file live? (`web-lab/task-api-design.md`)

### 5-Hour Recall
1. Explain the difference between the template and the complete example.
2. What authentication scheme does the Task API use? (Bearer token)
3. Which endpoints require pagination metadata? (List endpoints)
4. What error code for "not the owner"? (`forbidden` / 403)

### 5-Day Recall
1. How would you extend the contract for a new `priority` field on tasks?
2. What happens to the contract when you release v2?
3. Why are examples valuable as contract tests?

### 5-Week Recall
1. Compare contract-first vs code-first API development.
2. How do you handle backward-compatible additions to the contract?
3. What tooling generates client SDKs from the contract?

### 5-Month Recall
1. Design a process for API contract review and approval.
2. How would you automate contract validation in CI/CD?
3. Explain the relationship between the contract, OpenAPI spec, and implementation.

---

## Part E — Read the browser’s network tab

The browser is a second pair of eyes. It shows what curl cannot: the full page load, subresources, timing, and JavaScript behavior.

1. Open `https://example.com` (or your local `http://127.0.0.1:8000/`) in your browser.
2. Press **F12**.
3. Click **Network**.
4. Reload the page with **Ctrl+R**.
5. Click the first document request.
6. Inspect:
   - **Headers** → request URL, method, status, response headers.
   - **Response** → the HTML body.
   - **Timing** → DNS, connection, TLS, waiting, content download.

Try this on a site you use daily. Notice how many requests one page makes.

> **When to use DevTools:** When a browser request fails but curl works, suspect CORS, cookies, JavaScript, or a browser extension. DevTools shows the difference.

### Checkpoint E

- [ ] I opened the Network tab and inspected a request.
- [ ] I found the status code and response headers.
- [ ] I found the timing breakdown.
- [ ] I can explain why a browser request might fail while curl succeeds.

---

## Production Considerations (Part E)

- **DevTools performance panel:** Use for identifying render-blocking resources, long tasks, and layout shifts.
- **Network throttling:** Test on 3G/4G profiles to simulate real-world conditions.
- **Cache inspection:** Verify `Cache-Control` headers and service worker behavior in Application tab.
- **Source maps:** Enable for production debugging; disable in builds for security.

## Security Notes (Part E)

- **Network tab exposure:** All headers, cookies, and tokens are visible; never log secrets in browser.
- **Mixed content:** DevTools flags insecure resources on HTTPS pages; fix before deploying.
- **CSP violations:** Check Console for Content Security Policy errors; report-only mode for testing.
- **Third-party scripts:** Audit Network requests for unexpected domains; use subresource integrity.

---

## Hint-Ladder Exercises (Part E)

### Exercise E.1 — Inspect a page load
**Task:** Open a site you use daily, open DevTools Network tab, reload, and identify the document request, its timing breakdown, and 3 subresources.

**Hint 1:** The first request is usually the HTML document.
**Hint 2:** Click Timing tab for DNS, TCP, TLS, TTFB, and content download.
**Hint 3:** Filter by "JS", "CSS", "Img" to find subresource types.

<details>
<summary>Solution</summary>

1. Open DevTools (F12) → Network tab.
2. Reload page (Ctrl+R).
3. Click first row (document).
4. Timing tab shows: Queueing, DNS, TCP, TLS, Waiting (TTFB), Content Download.
5. Filter "JS" → find 3 JavaScript files.
6. Filter "CSS" → find 3 stylesheets.
7. Filter "Img" → find 3 images.

</details>

### Exercise E.2 — Debug a failed request
**Task:** Find a request that returned 4xx or 5xx, inspect its headers and response, and explain the failure.

**Hint 1:** Red entries in Network tab indicate failures.
**Hint 2:** Response tab shows error body; Headers tab shows request/response headers.
**Hint 3:** Check if it's CORS (no response), auth (401/403), or server error (500).

<details>
<summary>Solution</summary>

1. Filter for failed requests (red).
2. Click one → Headers → check status code.
3. Response tab → read error message.
4. If CORS: no response body, check Console for CORS error.
5. If 401: missing/invalid token.
6. If 500: server bug, check server logs.

</details>

### Exercise E.3 — Compare curl vs browser
**Task:** Request the same URL with curl and in browser DevTools; compare headers and timing.

**Hint 1:** Browser sends cookies, referer, accept-language automatically.
**Hint 2:** curl sends minimal headers unless specified.
**Hint 3:** Timing differences due to TLS session reuse, HTTP/2, caching.

<details>
<summary>Solution</summary>

```bash
curl -v https://example.com
```

Compare with DevTools Network → first request → Headers.
Note differences in: Cookie, Referer, Accept-Language, User-Agent, Accept-Encoding.

</details>

---

## Recall Sets — Part E

### 5-Minute Recall
1. What key does DevTools show for timing breakdown? (Timing tab)
2. What does TTFB stand for? (Time To First Byte)
3. What filter shows only JavaScript requests? (JS)
4. What color indicates a failed request? (Red)
5. What header does the browser send that curl does not by default? (Cookie, Referer, Accept-Language)

### 5-Hour Recall
1. Explain the difference between "Waiting (TTFB)" and "Content Download" in timing.
2. How do you inspect response headers in DevTools?
3. What does the "Initiator" column tell you?
4. How can you simulate slow network in DevTools?
5. Why might a request succeed in curl but fail in browser?

### 5-Day Recall
1. Walk through using DevTools to debug a CORS error.
2. How do you verify cache behavior (memory vs disk vs service worker)?
3. What is the difference between "Disable cache" and hard reload?

### 5-Week Recall
1. Design a DevTools-based workflow for performance regression testing.
2. Explain how to use the Performance panel to find long tasks blocking the main thread.
3. How would you audit third-party scripts loaded on a page?

### 5-Month Recall
1. Build a checklist for a production DevTools audit (security, performance, accessibility).
2. Explain how the Network tab timing maps to curl's `-w` timing variables.
3. How do you debug a service worker cache issue?


