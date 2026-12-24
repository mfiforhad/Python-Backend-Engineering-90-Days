# 01.2 — HTTP in Practice

Use a local lab and command-line requests to inspect HTTP behavior, headers, status codes, and common intermediaries.

## Part B — HTTP in your terminal

### B.1 Create the lab folder

RUN IN: PowerShell

```powershell
cd ~/projects/backend-journey
mkdir web-lab
cd web-lab
```

| Shell | Command |
|---|---|
| PowerShell | `cd $env:USERPROFILE\projects\backend-journey; mkdir web-lab; cd web-lab` |
| CMD | `cd %USERPROFILE%\projects\backend-journey && mkdir web-lab && cd web-lab` |
| Git Bash | `cd ~/projects/backend-journey && mkdir -p web-lab && cd web-lab` |

`EXPECTED:` no output, and your prompt ends with `web-lab>`.

Create a page:

`FILE: index.html`

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Web Lab</title>
  </head>
  <body>
    <h1>Hello, HTTP!</h1>
    <p>This page is served by Python's built-in HTTP server.</p>
  </body>
</html>
```

Create a notes file:

`FILE: notes.md`

```markdown
### Web Lab Notes

#### Part A — URL journey

#### Part B — HTTP experiments

#### Part C — REST design

#### Questions I still have
```

### B.2 Serve the page locally

RUN IN: PowerShell (from `web-lab`)

```powershell
python -m http.server 8000 --bind 127.0.0.1
```

`EXPECTED:` something like:

```text
Serving HTTP on 127.0.0.1 port 8000 (http://127.0.0.1:8000/) ...
```

Leave this terminal running. It is now a web server.

`BROWSER:`

```text
http://127.0.0.1:8000/
```

You should see "Hello, HTTP!"

Now make a request from a second terminal:

RUN IN: PowerShell (new window)

```powershell
curl.exe -i http://127.0.0.1:8000/
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -i http://127.0.0.1:8000/` |
| CMD | `curl.exe -i http://127.0.0.1:8000/` |
| Git Bash | `curl -i http://127.0.0.1:8000/` |

`EXPECTED:` response headers followed by the HTML:

```text
HTTP/1.0 200 OK
Server: SimpleHTTP/0.6 Python/3.13.7
Content-type: text/html
Content-Length: 226
Last-Modified: ...

<!doctype html>
...
```

Look at the first terminal. You will see a log line like:

```text
127.0.0.1 - - [22/Nov/2026 10:24:18] "GET / HTTP/1.1" 200 -
```

That line is the server's view of your request: client IP, date, request line, and status code.

> **What just happened?** Your browser and curl both sent `GET / HTTP/1.1`. The server found `index.html`, returned `200 OK`, and logged the request. You are now on both sides of the conversation.

Stop the server with **Ctrl+C** in the first terminal.

### B.3 Inspect a real site's headers

RUN IN: PowerShell

```powershell
curl.exe -I https://example.com
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -I https://example.com` |
| CMD | `curl.exe -I https://example.com` |
| Git Bash | `curl -I https://example.com` |

`EXPECTED:` something like:

```text
HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
Connection: keep-alive
Server: cloudflare
```

`-I` sends a `HEAD` request: same headers as `GET`, but no body. It is a cheap way to inspect a site.

### B.4 Fetch JSON

RUN IN: PowerShell

```powershell
curl.exe -s https://httpbin.org/get
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s https://httpbin.org/get` |
| CMD | `curl.exe -s https://httpbin.org/get` |
| Git Bash | `curl -s https://httpbin.org/get` |

`EXPECTED:` JSON like:

```json
{
  "args": {},
  "headers": {
    "Accept": "*/*",
    "Host": "httpbin.org",
    "User-Agent": "curl/8.14.1"
  },
  "method": "GET",
  "origin": "203.0.113.10",
  "url": "https://httpbin.org/get"
}
```

`-s` means silent: no progress meter.

Pretty-print it with Python:

RUN IN: PowerShell

```powershell
curl.exe -s https://httpbin.org/get | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| CMD | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| Git Bash | `curl -s https://httpbin.org/get | python -m json.tool` |

> **httpbin.org** is a free service for testing HTTP. Do not send real secrets to it.

### B.5 Query parameters

RUN IN: PowerShell

```powershell
curl.exe -s "https://httpbin.org/get?role=backend&level=junior" | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s "https://httpbin.org/get?role=backend&level=junior" | python -m json.tool` |
| CMD | `curl.exe -s "https://httpbin.org/get?role=backend&level=junior" | python -m json.tool` |
| Git Bash | `curl -s "https://httpbin.org/get?role=backend&level=junior" | python -m json.tool` |

`EXPECTED:` the `args` object contains:

```json
"args": {
  "level": "junior",
  "role": "backend"
}
```

Query parameters are part of the URL. They are used for filtering, sorting, pagination, and search.

### B.6 POST JSON

RUN IN: PowerShell

```powershell
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool` |
| CMD | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d "{\"title\":\"Learn HTTP\",\"done\":false}" | python -m json.tool` |
| Git Bash | `curl -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool` |

`EXPECTED:` a JSON object with:

```json
"json": {
  "done": false,
  "title": "Learn HTTP"
},
"headers": {
  "Content-Type": "application/json"
}
```

What each flag does:

| Flag | Meaning |
|---|---|
| `-X POST` | Use the POST method |
| `-H "Content-Type: application/json"` | Tell the server the body is JSON |
| `-d '...'` | Send this body |

> **Quoting:** PowerShell uses single quotes around JSON. CMD requires escaped double quotes. Git Bash works like PowerShell.

### B.7 Status codes in practice

RUN IN: PowerShell

```powershell
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/500
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -o NUL -w '%{http_code}\n' https://httpbin.org/status/404` |
| CMD | `curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/404` |
| Git Bash | `curl -s -o /dev/null -w "%{http_code}\n" https://httpbin.org/status/404` |

`EXPECTED:`

```text
404
500
```

`-o NUL` discards the body on Windows. On macOS/Linux, use `-o /dev/null` and write `\n` instead of `` `n `` inside `-w`.

Status code classes:

| Class | Meaning | Examples |
|---|---|---|
| `1xx` | Informational | `100 Continue` |
| `2xx` | Success | `200 OK`, `201 Created`, `204 No Content` |
| `3xx` | Redirection | `301 Moved Permanently`, `302 Found` |
| `4xx` | Client error | `400`, `401`, `403`, `404`, `409`, `422`, `429` |
| `5xx` | Server error | `500`, `502`, `503`, `504` |

The ones you will use most:

| Code | Name | When to use |
|---|---|---|
| `200` | OK | Successful read or update |
| `201` | Created | A new resource was created; include `Location` |
| `204` | No Content | Success with no body, often `DELETE` |
| `301` | Moved Permanently | Permanent redirect |
| `302` | Found | Temporary redirect |
| `304` | Not Modified | Cached copy is still valid |
| `400` | Bad Request | Malformed request |
| `401` | Unauthorized | Not authenticated |
| `403` | Forbidden | Authenticated but not allowed |
| `404` | Not Found | Resource does not exist |
| `405` | Method Not Allowed | Wrong method for this path |
| `409` | Conflict | Duplicate or state conflict |
| `422` | Unprocessable Content | Valid JSON but invalid data |
| `429` | Too Many Requests | Rate limit exceeded |
| `500` | Internal Server Error | A bug on the server |
| `503` | Service Unavailable | Overloaded or down; include `Retry-After` |

> **401 vs 403:** `401` means “I do not know who you are.” `403` means “I know who you are, but you may not do this.”

### B.8 Redirects

RUN IN: PowerShell

```powershell
curl.exe -s -I https://httpbin.org/redirect/1
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -I https://httpbin.org/redirect/1` |
| CMD | `curl.exe -s -I https://httpbin.org/redirect/1` |
| Git Bash | `curl -s -I https://httpbin.org/redirect/1` |

`EXPECTED:`

```text
HTTP/1.1 302 Found
location: /get
```

The server says "look somewhere else." Curl does not follow by default.

Follow it:

RUN IN: PowerShell

```powershell
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -L -o NUL -w '%{http_code} %{num_redirects}\n' https://httpbin.org/redirect/2` |
| CMD | `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |
| Git Bash | `curl -s -L -o /dev/null -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |

`EXPECTED:`

```text
200 2
```

`-L` follows redirects. `%{num_redirects}` tells you how many hops happened.

> **Why it matters:** A redirect can turn a `POST` into a `GET` (`302`/`303`), or preserve the method (`307`/`308`). That difference can break an API client.

### B.9 Measure where time goes

RUN IN: PowerShell

```powershell
curl.exe -s -o NUL -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n" https://example.com
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -o NUL -w 'dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n' https://example.com` |
| CMD | `curl.exe -s -o NUL -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n" https://example.com` |
| Git Bash | `curl -s -o /dev/null -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n" https://example.com` |

`EXPECTED:` numbers like:

```text
dns=0.006s connect=0.012s tls=0.034s total=0.046s
```

| Measurement | Meaning |
|---|---|
| `time_namelookup` | DNS resolution |
| `time_connect` | TCP connection |
| `time_appconnect` | TLS handshake |
| `time_total` | Full request |

If DNS dominates, fix DNS or caching. If connect dominates, the network or server is slow. If TLS dominates, the handshake or proxy is slow.

### B.10 Methods, safety, and idempotency

| Method | Purpose | Safe? | Idempotent? | Body? |
|---|---|---|---|---|
| `GET` | Read a resource | Yes | Yes | No |
| `HEAD` | Read headers only | Yes | Yes | No |
| `OPTIONS` | Ask what is allowed | Yes | Yes | No |
| `POST` | Create or trigger | No | No | Yes |
| `PUT` | Replace a resource | No | Yes | Yes |
| `PATCH` | Partially update | No | Not guaranteed | Yes |
| `DELETE` | Remove a resource | No | Yes | Optional |

- **Safe** means “does not change server state.”
- **Idempotent** means “doing it twice has the same effect as doing it once.”

`POST /tasks` twice usually creates two tasks. `PUT /tasks/42` twice leaves task 42 in the same state. `DELETE /tasks/42` twice leaves it deleted (the second call may return `404`, but the state is the same).

> **Why idempotency matters:** Networks retry. If a payment endpoint is not idempotent, a retry can charge the customer twice. Production APIs often accept an `Idempotency-Key` header to make `POST` safe to retry.

### B.11 Headers that matter

| Header | Direction | Meaning |
|---|---|---|
| `Host` | Request | Which site the client wants |
| `User-Agent` | Request | Client software |
| `Accept` | Request | Desired response format |
| `Content-Type` | Both | Format of the body |
| `Content-Length` | Both | Body size in bytes |
| `Authorization` | Request | Credentials, often `Bearer <token>` |
| `Cache-Control` | Both | Caching rules |
| `ETag` | Response | Version identifier for caching |
| `If-None-Match` | Request | “Only send if changed” |
| `Location` | Response | Redirect target or new resource URL |
| `Set-Cookie` | Response | Ask the browser to store a cookie |
| `Cookie` | Request | Send stored cookies back |
| `X-Request-Id` | Both | Correlation ID for tracing |
| `Retry-After` | Response | How long to wait before retrying |
| `X-Forwarded-For` | Request | Original client IP behind a proxy |
| `X-Forwarded-Proto` | Request | Original scheme behind a proxy |

`Content-Type` describes the body you sent. `Accept` describes the body you want back. They are not the same.

### B.12 Cookies, CORS, proxies, and CDNs

**Cookies and sessions.** HTTP is stateless: each request stands alone. A server can set a cookie, and the browser sends it back on later requests. That is how many login sessions work.

**CORS.** Browsers block JavaScript from calling a different origin unless the server allows it. The server sends headers such as `Access-Control-Allow-Origin`. Curl does not enforce CORS; browsers do. This is why an API can work in curl but fail in a browser.

**Proxies.** A proxy forwards requests. Corporate networks often require one. Behind a proxy, the server may see the proxy’s IP, so trusted proxies add `X-Forwarded-For`.

**Forward vs reverse proxy.** A forward proxy acts for the client; a reverse proxy acts for the server.

| Type | Sits in front of | Typical job |
|---|---|---|
| **Forward proxy** | The client | Corporate egress, caching, filtering, hiding the client |
| **Reverse proxy** | The server | TLS termination, routing, load balancing, caching, rate limiting |

Nginx, Caddy, and cloud load balancers are usually reverse proxies. They may add `X-Forwarded-For`, `X-Forwarded-Proto`, and `X-Forwarded-Host`; trust those headers only from a proxy you control.

**CDNs.** A CDN caches content at edge locations near users. It reduces latency and absorbs traffic. It can also hide the origin server, which is why DNS may return a CDN IP instead of your server.

### B.13 Rate limiting and throttling

A rate limit caps how many requests a client may make in a time window. Throttling slows or rejects excess traffic. Both protect availability, cost, and fairness.

| Concept | Meaning |
|---|---|
| **Limit** | Maximum requests per window, e.g. 100 requests per minute |
| **Window** | Fixed, sliding, or token-bucket interval |
| **Scope** | Per IP, user, API key, tenant, or endpoint |
| **`429 Too Many Requests`** | The request was rejected because the limit was hit |
| **`Retry-After`** | Seconds (or a date) before the client should retry |
| **`RateLimit-Limit` / `Remaining` / `Reset`** | Common response headers describing the budget |

Common algorithms:

- **Fixed window:** simple, but a burst at a window boundary can double the allowed rate.
- **Sliding window:** smoother, more state to track.
- **Token bucket:** allows short bursts up to a bucket size while enforcing an average rate.
- **Leaky bucket:** smooths output to a steady rate.

Apply limits at the edge (CDN, reverse proxy, API gateway) for coarse protection and in the application for per-user or per-tenant rules. Decide deliberately whether a limiter fails open (allow traffic when the limiter is down) or closed (reject). Return `429` with `Retry-After`, and never count a retried idempotent request twice.

### B.14 Error responses and RFC 9457

RFC 9457 defines **Problem Details for HTTP APIs**. Use the media type `application/problem+json` and a stable shape:

```json
{
  "type": "https://example.com/problems/validation-error",
  "title": "Validation failed",
  "status": 422,
  "detail": "The request body contains invalid fields.",
  "instance": "/v1/tasks",
  "errors": [
    {"field": "title", "message": "must not be empty"}
  ]
}
```

| Member | Purpose |
|---|---|
| `type` | A URI identifying the problem type; documentation lives there |
| `title` | Short, human-readable summary |
| `status` | HTTP status code; must match the response status |
| `detail` | Explanation specific to this occurrence |
| `instance` | URI identifying this occurrence |

Extension members such as `errors` are allowed. Do not leak stack traces, SQL, or secrets. Keep error shapes consistent so clients can branch on `type` and `status` instead of parsing prose.

### B.15 Real-time transport choices

HTTP is request/response, but clients often need updates. Choose the simplest transport that meets the requirement.

| Technique | Direction | Best for | Trade-offs |
|---|---|---|---|
| **Short polling** | Client → server repeatedly | Simple status checks | Wasted requests, latency up to the interval |
| **Long polling** | Server holds a request until data or timeout | Compatibility with old clients | Ties up connections; reconnect logic |
| **Server-Sent Events (SSE)** | Server → client | Live feeds, progress, notifications | One-way; text-based; browser reconnect built in |
| **WebSockets** | Bidirectional | Chat, collaboration, games | Stateful connections; scaling and heartbeats needed |

Start with polling if updates are infrequent. Use SSE for one-way streams over HTTP. Use WebSockets only when the client must also push messages continuously. In FastAPI, SSE can use a streaming response; WebSockets use the `WebSocket` route. Always define reconnect, backoff, heartbeat, and authorization behavior.

### Checkpoint B

- [ ] I served a local page and saw the request in the server log.
- [ ] I inspected response headers with `curl.exe -I`.
- [ ] I fetched and pretty-printed JSON.
- [ ] I sent a `POST` with a JSON body.
- [ ] I saw `404` and `500` status codes.
- [ ] I followed a redirect and counted the hops.
- [ ] I measured DNS, connect, TLS, and total time.
- [ ] I can explain safe and idempotent methods.
- [ ] I can trigger a `304` with `ETag` and `If-None-Match`.
- [ ] I can explain how a `429` and `Retry-After` protect a service.
- [ ] I can write an RFC 9457 problem response.
- [ ] I can choose between polling, SSE, and WebSockets.

---

## Production Considerations (Part B)

- **Server headers:** Strip `Server:` headers in production to reduce fingerprinting.
- **Connection reuse:** Use HTTP/2 or keep-alive to avoid repeated TLS handshakes.
- **Timeouts:** Configure client timeouts (`--max-time`) to prevent hanging requests.
- **Redirect loops:** Limit max redirects (`--max-redirs`) to prevent infinite loops.
- **Idempotency keys:** Use idempotency keys for retryable operations whose duplicate side effects would be harmful, such as payment or order creation; define key scope, request-hash matching, retention, and replay behavior.

## Security Notes (Part B)

- **HTTP vs HTTPS:** Never use plain HTTP in production; Use HSTS after HTTPS is correctly deployed. Avoid general-purpose certificate pinning for ordinary web clients unless you have a carefully managed rotation and recovery strategy.
- **Cookie security:** Set `Secure`, `HttpOnly`, and `SameSite=Strict/Lax` on all auth cookies.
- **CORS:** Restrict `Access-Control-Allow-Origin` to specific origins; never use `*` with credentials.
- **Proxies:** Validate `X-Forwarded-For` only from trusted proxies to prevent IP spoofing.
- **Rate limiting:** Implement at edge (nginx, Cloudflare) and application layer.

---

## Hint-Ladder Exercises (Part B)

### Exercise B.1 — Serve and request locally (time-box: 5 minutes)
**Task:** Start Python's HTTP server on port 8000, then request it with curl and inspect the response headers.

**Hint 1:** Use `python -m http.server 8000 --bind 127.0.0.1` in one terminal.
**Hint 2:** In another terminal, use `curl.exe -i` to see headers.
**Hint 3:** Check the server log for the request line.

<details>
<summary>Solution</summary>

Terminal 1:
RUN IN: PowerShell

```powershell
python -m http.server 8000 --bind 127.0.0.1
```

Terminal 2:
RUN IN: PowerShell

```powershell
curl.exe -i http://127.0.0.1:8000/
```

</details>

### Exercise B.2 — Inspect headers with HEAD (time-box: 5 minutes)
**Task:** Use `curl.exe -I` to fetch headers only from `https://example.com`.

**Hint 1:** The `-I` flag sends a HEAD request.
**Hint 2:** No body is returned, only headers.
**Hint 3:** Look for `Server`, `Content-Type`, and `Cache-Control`.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -I https://example.com
```

</details>

### Exercise B.3 — POST JSON and verify (time-box: 10 minutes)
**Task:** POST `{"title":"Test","done":false}` to `https://httpbin.org/post` and confirm the server echoed it back.

**Hint 1:** Use `-X POST`, `-H "Content-Type: application/json"`, and `-d '...'`.
**Hint 2:** Pipe to `python -m json.tool` for pretty output.
**Hint 3:** Check that `json.title` and `headers.Content-Type` match.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Test","done":false}' | python -m json.tool
```

</details>

### Exercise B.4 — Status code classes (time-box: 5 minutes)
**Task:** Request status codes 200, 201, 301, 400, 401, 404, 500 from httpbin and verify each.

**Hint 1:** Use `curl -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/XXX`.
**Hint 2:** Replace XXX with each code.
**Hint 3:** Group them by 2xx, 3xx, 4xx, 5xx classes.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
foreach ($code in 200,201,301,400,401,404,500) {
  curl.exe -s -o NUL -w "%{http_code}\n" "https://httpbin.org/status/$code"
}
```

</details>

### Exercise B.5 — Follow redirects (time-box: 5 minutes)
**Task:** Request `https://httpbin.org/redirect/3` with and without `-L`, and count the hops.

**Hint 1:** Without `-L`, you'll see a 302 with a `location` header.
**Hint 2:** With `-L`, curl follows automatically.
**Hint 3:** Use `%{num_redirects}` in the write-out format.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s -I https://httpbin.org/redirect/3
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/3
```

</details>

### Exercise B.6 — Time a request (time-box: 5 minutes)
**Task:** Measure DNS, connect, TLS, and total time for `https://example.com`.

**Hint 1:** Use curl's `-w` format with `time_namelookup`, `time_connect`, `time_appconnect`, `time_total`.
**Hint 2:** Run multiple times to see variance.
**Hint 3:** Identify which phase dominates.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s -o NUL -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n" https://example.com
```

</details>

### Exercise B.7 — Safe vs idempotent (time-box: 5 minutes)
**Task:** For each method (GET, POST, PUT, PATCH, DELETE), state whether it's safe and/or idempotent.

**Hint 1:** Safe = no state change. Idempotent = repeatable with same effect.
**Hint 2:** GET is both. POST is neither. PUT and DELETE are idempotent but not safe.
**Hint 3:** PATCH depends on the operation.

<details>
<summary>Solution</summary>

| Method | Safe | Idempotent |
|--------|------|------------|
| GET    | Yes  | Yes        |
| POST   | No   | No         |
| PUT    | No   | Yes        |
| PATCH  | No   | Not guaranteed |
| DELETE | No   | Yes        |

</details>

---

## Active recall — Part B

Answer with the book closed.

**Basic (5)**
1. What does `curl -I` do?
2. What flag makes curl follow redirects?
3. What does `-s` do?
4. Name the five status code classes.
5. Which standard methods are safe?

**Conceptual (5)**
6. What is the difference between `Content-Type` and `Accept`?
7. What is the purpose of `X-Forwarded-For`?
8. Why does curl not enforce CORS but browsers do?
9. How do you measure TLS handshake time with curl?
10. What does `204 No Content` mean, and when is it used?

**Coding (3)**
11. Write a curl command that POSTs JSON and prints only the status code.
12. Write a curl command that follows redirects and prints the number of hops.
13. Write a conditional request that uses an ETag.

**Real-world scenario (2)**
14. Your API starts returning `429` under load. What do you check, and what do you return to clients?
15. A browser request fails with a CORS error, but the same request works in curl. What do you check?

**Explain it to a child (1)**
16. How would you explain the difference between a forward proxy and a reverse proxy to a 10-year-old?

<details>
<summary>Show answers</summary>

1. Sends a `HEAD` request and prints headers only.
2. `-L`.
3. Silent mode: hides the progress meter.
4. `1xx`, `2xx`, `3xx`, `4xx`, `5xx`.
5. `GET`, `HEAD`, and `OPTIONS`.
6. `Content-Type` describes the body you sent; `Accept` describes the body you want.
7. It carries the original client IP through a trusted proxy chain.
8. CORS is a browser security policy; curl is not a browser and does not enforce it.
9. Use `-w "%{time_appconnect}"`.
10. Success with no body, often after `DELETE` or an update that returns nothing.
11. `curl.exe -s -o NUL -w "%{http_code}\n" -X POST -H "Content-Type: application/json" -d '{"title":"x"}' https://httpbin.org/post`.
12. `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2`.
13. `curl.exe -i -H 'If-None-Match: "abc"' https://httpbin.org/etag/abc`.
14. Check the limit scope and window, whether a retry storm is amplifying traffic, and whether the limiter is per user or per IP; return `429` with `Retry-After` and rate-limit headers.
15. Check `Access-Control-Allow-Origin`, credentials, preflight `OPTIONS`, allowed methods/headers, and whether the origin matches exactly.
16. A forward proxy is a helper who fetches things on your behalf; a reverse proxy is a receptionist who greets visitors before they reach the office.

</details>

---
