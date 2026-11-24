# 01 — Web Fundamentals: How the Internet Works

> **You are here:** Phase 1 → [00 Setup](00-setup.md) → **01 Web Fundamentals** → 02 Git & First Deployment
>
> **Roadmap reference:** [Part 1 — Web Fundamentals](../Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals)

## What you will build

By the end of this chapter you will have a `web-lab` folder that proves you understand the web from the inside out:

```text
web-lab/
├── index.html            # a page served by your own local HTTP server
├── task-api-design.md    # a complete REST contract for a Task API
└── notes.md              # your answers to the experiments
```

You will also run real requests against real servers and read the raw HTTP that most people never see.

## Why it matters

Every backend bug is eventually one of these:

- The client asked for the wrong URL.
- DNS sent the request to the wrong place.
- A proxy or firewall blocked the connection.
- TLS failed.
- The server returned the wrong status code.
- The response body was not what the client expected.
- A retry created a duplicate record because the endpoint was not idempotent.

If you can read a request and a response, you can debug all of them. This chapter gives you that skill before you write a single FastAPI route.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **URL** | The full address of a resource on the web. | `https://api.example.com/v1/tasks?done=false` |
| **DNS** | The internet’s phone book: names to IP addresses. | `example.com` → `104.20.23.154` |
| **IP address** | A numeric address for a machine on a network. | `127.0.0.1`, `104.20.23.154` |
| **TCP** | A reliable, ordered connection between two machines. | HTTP runs on TCP |
| **UDP** | A fast, unreliable datagram protocol. | DNS queries, video, games |
| **Port** | A number that identifies a service on a machine. | `443`, `5432`, `8000` |
| **TLS** | Encryption and identity for a connection. | The `s` in `https` |
| **HTTP** | The language clients and servers use to exchange requests and responses. | `GET /tasks HTTP/1.1` |
| **HTTPS** | HTTP sent over a TLS-protected connection. | `https://example.com` |
| **Request** | What the client sends: method, path, headers, optional body. | `GET /tasks` |
| **Response** | What the server sends back: status, headers, optional body. | `200 OK` |
| **Header** | Metadata about a request or response. | `Content-Type: application/json` |
| **Body** | The actual data, often JSON. | `{"title":"Learn HTTP"}` |
| **Status code** | A three-digit number that summarizes the result. | `404 Not Found` |
| **Method** | The action a request asks for. | `GET`, `POST`, `PATCH` |
| **JSON** | A text format for structured data. | `{"done": false}` |
| **REST** | A style for designing APIs around resources and HTTP methods. | `/tasks/{id}` |
| **Safe method** | A method that should not change server state. | `GET`, `HEAD` |
| **Idempotent** | Repeating the request has the same effect as doing it once. | `PUT`, `DELETE` |
| **Stateless** | Each request contains everything needed to understand it. | A token on every request |
| **CDN** | A network of servers that caches content close to users. | Cloudflare, Fastly |
| **Proxy** | A server that forwards requests for you. | Corporate proxy |
| **CORS** | A browser rule about which origins may call an API. | `Access-Control-Allow-Origin` |
| **Cookie** | A small piece of data the browser stores and sends back. | `session_id=abc` |
| **Rate limit** | A cap on how many requests a client may make. | `429 Too Many Requests` |

## Before you start

You need:

- Completed [00 Setup](00-setup.md).
- PowerShell open.
- A browser (Edge, Chrome, or Firefox).
- `curl.exe` available.
- `python` available.

Verify:

`RUN IN: PowerShell`

```powershell
curl.exe --version
python --version
```

`EXPECTED:` a curl version and a Python version.

> **PowerShell alias warning:** In PowerShell, `curl` is an alias for `Invoke-WebRequest`. Always type `curl.exe` to get the real curl. If `curl.exe` opens Git’s curl and fails, use the full path `C:\Windows\System32\curl.exe`.

> **Use a lab folder:** All experiments happen in `web-lab`. Do not run them in the same folder as your future application code.

---

## Part A — The journey of a URL

### A.1 What happens when you press Enter

When you type `https://example.com` and press Enter, roughly this happens:

1. The browser parses the URL.
2. It asks DNS for the IP address of `example.com`.
3. It opens a TCP connection to that IP on port `443`.
4. It performs a TLS handshake.
5. It sends an HTTP request.
6. The server sends an HTTP response.
7. The browser parses the HTML and requests more resources (CSS, JavaScript, images).
8. It renders the page.

Each step can fail in a different way. That is why the error messages look different: DNS errors, connection errors, TLS errors, and HTTP errors are not the same problem.

### A.2 Anatomy of a URL

```text
https://api.example.com:443/v1/tasks?done=false&limit=20#top
└─┬─┘   └─────┬──────┘└┬┘└───┬───┘└──────┬──────┘└┬┘
scheme      host      port   path       query    fragment
```

| Part | Meaning | In the example |
|---|---|---|
| Scheme | The protocol | `https` |
| Host | The server name | `api.example.com` |
| Port | The service on that server | `443` (default for HTTPS) |
| Path | The resource | `/v1/tasks` |
| Query string | Optional key-value parameters | `done=false&limit=20` |
| Fragment | A location inside the page; not sent to the server | `#top` |

> **Important:** The fragment (`#top`) is handled by the browser. The server never sees it. Do not put data the server needs in the fragment.

### A.3 DNS: names to addresses

Humans use names. Machines use IP addresses. DNS translates one to the other.

`RUN IN: PowerShell`

```powershell
nslookup example.com
```

`EXPECTED:` something like:

```text
Non-authoritative answer:
Name:    example.com
Addresses:  2606:4700:10::ac42:93f3
            104.20.23.154
```

You may see different addresses. Large sites use many servers and a CDN.

A more PowerShell-native command:

```powershell
Resolve-DnsName example.com
```

`EXPECTED:` a table with `Name`, `Type`, `TTL`, and `IPAddress` columns.

Common DNS record types:

| Type | Meaning | Example |
|---|---|---|
| `A` | IPv4 address | `example.com → 104.20.23.154` |
| `AAAA` | IPv6 address | `example.com → 2606:...` |
| `CNAME` | Alias to another name | `www.example.com → example.com` |
| `MX` | Mail server | `example.com → mail.example.com` |
| `TXT` | Text records, often verification | `v=spf1 ...` |
| `NS` | Name servers for the zone | `ns1.example.com` |

**TTL** means “time to live.” It tells resolvers how long they may cache an answer. A short TTL means changes propagate faster but cause more DNS lookups.

> **When to use DNS tools:** Use them when a hostname does not resolve, when you need to verify a domain change, or when you suspect a CDN or proxy is sending you somewhere unexpected.

### A.4 IP addresses and ports

An IP address identifies a machine. A port identifies a service on that machine.

| Address | Meaning |
|---|---|
| `127.0.0.1` | This computer (IPv4 loopback) |
| `::1` | This computer (IPv6 loopback) |
| `0.0.0.0` | All IPv4 interfaces on this machine |
| `localhost` | A name that usually resolves to `127.0.0.1` and/or `::1` |

Common ports:

| Port | Service |
|---|---|
| `80` | HTTP |
| `443` | HTTPS |
| `5432` | PostgreSQL |
| `6379` | Redis |
| `8000` | Common local development server |

> **Windows gotcha:** `localhost` may resolve to IPv6 `::1` first. If a local server is bound only to `127.0.0.1`, open `http://127.0.0.1:8000/` instead of `http://localhost:8000/`.

### A.5 TCP vs UDP

| | TCP | UDP |
|---|---|---|
| Connection | Establishes a connection | No connection |
| Reliability | Retransmits lost packets, preserves order | No guarantees |
| Speed | Slightly slower setup | Lower overhead |
| Used by | HTTP/1.1, HTTP/2, PostgreSQL, SSH | DNS, video, games, HTTP/3 (QUIC) |

TCP performs a three-step handshake:

```text
Client → Server: SYN
Server → Client: SYN-ACK
Client → Server: ACK
```

Only after that does HTTP data flow. This is why a “connection refused” error is different from a “timeout”: refused means the machine answered and said no; timeout means nobody answered.

### A.6 TLS: encryption, integrity, identity

TLS gives you three things:

1. **Encryption:** others cannot read the traffic.
2. **Integrity:** others cannot silently modify it.
3. **Identity:** the certificate proves you are talking to the right server.

The TLS handshake, simplified:

1. Client says hello and lists supported algorithms.
2. Server says hello, sends its certificate, and chooses algorithms.
3. Client verifies the certificate against trusted authorities.
4. Both sides derive shared keys.
5. Encrypted HTTP begins.

See it happen:

`RUN IN: PowerShell`

```powershell
curl.exe -v https://example.com -o NUL
```

`EXPECTED:` verbose lines including:

```text
* Host example.com:443 was resolved.
* Connected to example.com (...) port 443
* schannel: SSL/TLS connection renegotiated
> GET / HTTP/1.1
< HTTP/1.1 200 OK
```

> **When to use HTTPS:** Always, for anything real. Even “internal” traffic crosses networks you do not control.

### A.7 The HTTP request

A raw HTTP request looks like this:

```http
GET /v1/tasks?done=false HTTP/1.1
Host: api.example.com
User-Agent: curl/8.14.1
Accept: application/json
Authorization: Bearer eyJhbGciOi...
```

It has three parts:

1. **Request line:** method, path, HTTP version.
2. **Headers:** metadata, one per line.
3. **Blank line**, then an optional body.

A `POST` with JSON adds a body:

```http
POST /v1/tasks HTTP/1.1
Host: api.example.com
Content-Type: application/json
Content-Length: 35

{"title":"Learn HTTP","done":false}
```

### A.8 The HTTP response

```http
HTTP/1.1 201 Created
Content-Type: application/json
Location: /v1/tasks/42
Cache-Control: no-store

{"id":42,"title":"Learn HTTP","done":false}
```

It also has three parts:

1. **Status line:** HTTP version, status code, reason phrase.
2. **Headers:** metadata.
3. **Blank line**, then an optional body.

### A.9 HTTP versions in one minute

| Version | Transport | Key idea |
|---|---|---|
| HTTP/1.1 | TCP | One request at a time per connection; keep-alive reuses connections |
| HTTP/2 | TCP | Multiplexed streams over one connection; header compression |
| HTTP/3 | QUIC (UDP) | Faster setup and better recovery on lossy networks |

You do not choose the version in application code. The client and server negotiate it. FastAPI and most web servers support HTTP/1.1 and HTTP/2; a CDN or reverse proxy often handles HTTP/3.

### A.10 What the browser does next

The browser parses the HTML, discovers CSS, JavaScript, images, and fonts, and requests each one. A single page can trigger dozens or hundreds of requests.

Open DevTools with **F12**, go to **Network**, and reload a page. You will see the request waterfall, status codes, sizes, and timings.

### Checkpoint A

- [ ] I can label the parts of a URL.
- [ ] I can explain what DNS does.
- [ ] I know the difference between TCP and UDP.
- [ ] I can explain what TLS protects.
- [ ] I can describe the three parts of an HTTP request and response.

---

## Part B — HTTP in your terminal

### B.1 Create the lab folder

`RUN IN: PowerShell`

```powershell
cd C:\Users\<your-name>\projects\backend-journey
mkdir web-lab
cd web-lab
```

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
# Web Lab Notes

## Part A — URL journey

## Part B — HTTP experiments

## Part C — REST design

## Questions I still have
```

### B.2 Serve the page locally

`RUN IN: PowerShell` from `web-lab`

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

You should see “Hello, HTTP!”

Now make a request from a second terminal:

`RUN IN: PowerShell` (new window)

```powershell
curl.exe -i http://127.0.0.1:8000/
```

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

That line is the server’s view of your request: client IP, date, request line, and status code.

> **What just happened?** Your browser and curl both sent `GET / HTTP/1.1`. The server found `index.html`, returned `200 OK`, and logged the request. You are now on both sides of the conversation.

Stop the server with **Ctrl+C** in the first terminal.

### B.3 Inspect a real site’s headers

`RUN IN: PowerShell`

```powershell
curl.exe -I https://example.com
```

`EXPECTED:` something like:

```text
HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
Connection: keep-alive
Server: cloudflare
```

`-I` sends a `HEAD` request: same headers as `GET`, but no body. It is a cheap way to inspect a site.

### B.4 Fetch JSON

`RUN IN: PowerShell`

```powershell
curl.exe -s https://httpbin.org/get
```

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

```powershell
curl.exe -s https://httpbin.org/get | python -m json.tool
```

> **httpbin.org** is a free service for testing HTTP. Do not send real secrets to it.

### B.5 Query parameters

`RUN IN: PowerShell`

```powershell
curl.exe -s "https://httpbin.org/get?role=backend&level=junior" | python -m json.tool
```

`EXPECTED:` the `args` object contains:

```json
"args": {
  "level": "junior",
  "role": "backend"
}
```

Query parameters are part of the URL. They are used for filtering, sorting, pagination, and search.

### B.6 POST JSON

`RUN IN: PowerShell`

```powershell
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool
```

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

> **PowerShell quoting:** Wrap the JSON in single quotes. PowerShell passes it as one argument, and the inner double quotes survive.

### B.7 Status codes in practice

`RUN IN: PowerShell`

```powershell
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/500
```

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

`RUN IN: PowerShell`

```powershell
curl.exe -s -I https://httpbin.org/redirect/1
```

`EXPECTED:`

```text
HTTP/1.1 302 Found
location: /get
```

The server says “look somewhere else.” Curl does not follow by default.

Follow it:

```powershell
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}`n" https://httpbin.org/redirect/2
```

`EXPECTED:`

```text
200 2
```

`-L` follows redirects. `%{num_redirects}` tells you how many hops happened.

> **Why it matters:** A redirect can turn a `POST` into a `GET` (`302`/`303`), or preserve the method (`307`/`308`). That difference can break an API client.

### B.9 Measure where time goes

`RUN IN: PowerShell`

```powershell
curl.exe -s -o NUL -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s`n" https://example.com
```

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

**CDNs.** A CDN caches content at edge locations near users. It reduces latency and absorbs traffic. It can also hide the origin server, which is why DNS may return a CDN IP instead of your server.

### Checkpoint B

- [ ] I served a local page and saw the request in the server log.
- [ ] I inspected response headers with `curl.exe -I`.
- [ ] I fetched and pretty-printed JSON.
- [ ] I sent a `POST` with a JSON body.
- [ ] I saw `404` and `500` status codes.
- [ ] I followed a redirect and counted the hops.
- [ ] I measured DNS, connect, TLS, and total time.
- [ ] I can explain safe and idempotent methods.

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

## Common errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `curl: (6) Could not resolve host` | DNS failure or typo | Check the spelling; run `nslookup <host>` |
| `curl: (7) Failed to connect` | Nothing listening, firewall, or wrong port | Check the server and port; run `Test-NetConnection <host> -Port <port>` |
| `curl: (28) Operation timed out` | Network or server too slow | Increase `--max-time`; check the server |
| `curl: (35) SSL connect error` | TLS handshake or proxy issue | Try another network; check proxy settings |
| `curl: (60) SSL certificate problem` | Untrusted certificate | Do not disable verification in production; fix the certificate |
| `404 Not Found` | Wrong path | Check the URL and route |
| `405 Method Not Allowed` | Wrong method for the path | Check the API contract |
| `401 Unauthorized` | Missing or invalid credentials | Send a valid token |
| `403 Forbidden` | Authenticated but not allowed | Check ownership and permissions |
| Browser CORS error | Server did not allow the origin | Add the correct `Access-Control-Allow-Origin` |
| `localhost` fails but `127.0.0.1` works | IPv6/IPv4 mismatch | Use `127.0.0.1` or bind the server to `localhost` |
| `Address already in use` | Another process owns the port | Use a different port or stop the other process |
| `curl` opens PowerShell help | You typed the alias, not the executable | Type `curl.exe` |

---

## Practice

Do the exercises before opening the solutions.

### Exercise 1 — Compare DNS answers

Look up `github.com` and `example.com`. What addresses do you get? Why might they differ?

<details>
<summary>Show solution</summary>

```powershell
nslookup github.com
nslookup example.com
```

`github.com` resolves to GitHub’s servers. `example.com` resolves to a reserved example domain, often behind a CDN. Addresses differ because different domains point to different infrastructure, and CDNs return different IPs based on location and load.

</details>

### Exercise 2 — Check a port

Check whether `github.com` accepts connections on ports `443` and `80`.

<details>
<summary>Show solution</summary>

```powershell
Test-NetConnection github.com -Port 443 -InformationLevel Quiet
Test-NetConnection github.com -Port 80 -InformationLevel Quiet
```

`True` means the TCP connection succeeded. Port `80` may still redirect to `443`. A successful TCP connection does not prove the HTTP response is correct.

</details>

### Exercise 3 — Identify request headers

Fetch `https://httpbin.org/get` and find the `Host`, `User-Agent`, and `method` values.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s https://httpbin.org/get | python -m json.tool
```

Look at:

```json
"method": "GET",
"headers": {
  "Host": "httpbin.org",
  "User-Agent": "curl/8.14.1"
}
```

The `Host` header tells the server which site you want. `User-Agent` identifies your client.

</details>

### Exercise 4 — Send JSON and verify the echo

POST `{"title":"Learn HTTP","done":false}` to `https://httpbin.org/post`. Confirm the server received JSON and the correct content type.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool
```

Look for:

```json
"json": {
  "done": false,
  "title": "Learn HTTP"
},
"headers": {
  "Content-Type": "application/json"
}
```

If `json` is empty, the body or `Content-Type` was wrong.

</details>

### Exercise 5 — Status code scavenger hunt

Request these status codes and record the output: `200`, `201`, `204`, `400`, `401`, `403`, `404`, `500`.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/200
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/201
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/204
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/400
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/401
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/403
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}`n" https://httpbin.org/status/500
```

Expected: the same code you requested, one per line. The status code is the server’s summary of the result.

</details>

### Exercise 6 — Follow a redirect chain

Inspect `https://httpbin.org/redirect/1` without following it, then follow `https://httpbin.org/redirect/2`.

<details>
<summary>Show solution</summary>

```powershell
curl.exe -s -I https://httpbin.org/redirect/1
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}`n" https://httpbin.org/redirect/2
```

The first shows `302 Found` and a `location` header. The second shows `200 2`: two redirects followed, ending in success.

</details>

### Exercise 7 — See your own request

Start a local server, request the page, and find the request line in the server log.

<details>
<summary>Show solution</summary>

Terminal 1:

```powershell
cd C:\Users\<your-name>\projects\backend-journey\web-lab
python -m http.server 8000 --bind 127.0.0.1
```

Terminal 2:

```powershell
curl.exe -i http://127.0.0.1:8000/
```

In terminal 1, look for:

```text
127.0.0.1 - - [date] "GET / HTTP/1.1" 200 -
```

Stop the server with **Ctrl+C**.

</details>

### Exercise 8 — Design a Bookstore API

Design CRUD endpoints for books. Include filtering by author and pagination.

<details>
<summary>Show solution</summary>

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/v1/books` | List books | 200 |
| POST | `/v1/books` | Create a book | 201 |
| GET | `/v1/books/{id}` | Read one book | 200 |
| PATCH | `/v1/books/{id}` | Update a book | 200 |
| DELETE | `/v1/books/{id}` | Delete a book | 204 |

Filter and paginate:

```text
GET /v1/books?author=ursula-le-guin&limit=20&offset=0
```

Error cases: `400` malformed JSON, `401` missing token, `403` not the owner, `404` missing book, `409` duplicate ISBN, `422` invalid fields.

</details>

### Exercise 9 — Classify methods

For each method, say whether it is safe and whether it is idempotent: `GET`, `HEAD`, `OPTIONS`, `POST`, `PUT`, `PATCH`, `DELETE`.

<details>
<summary>Show solution</summary>

| Method | Safe | Idempotent |
|---|---|---|
| GET | Yes | Yes |
| HEAD | Yes | Yes |
| OPTIONS | Yes | Yes |
| POST | No | No |
| PUT | No | Yes |
| PATCH | No | Not guaranteed |
| DELETE | No | Yes |

Safe means no state change. Idempotent means repeating has the same effect as doing it once. `PATCH` depends on the operation: `{"done": true}` is idempotent in effect, but `{"count": count + 1}` is not.

</details>

### Exercise 10 — Choose the status code

Pick the best status code:

1. Task created.
2. Task deleted, no body.
3. Invalid JSON.
4. Valid JSON but missing `title`.
5. No token.
6. Valid token, but not the task owner.
7. Task does not exist.
8. Duplicate email.
9. Too many requests.
10. Unexpected bug.

<details>
<summary>Show solution</summary>

| Situation | Code |
|---|---|
| Task created | `201 Created` |
| Task deleted, no body | `204 No Content` |
| Invalid JSON | `400 Bad Request` |
| Valid JSON but missing `title` | `422 Unprocessable Content` |
| No token | `401 Unauthorized` |
| Not the owner | `403 Forbidden` |
| Task does not exist | `404 Not Found` |
| Duplicate email | `409 Conflict` |
| Too many requests | `429 Too Many Requests` |
| Unexpected bug | `500 Internal Server Error` |

</details>

### Exercise 11 — Write an error response

Design a JSON error for a missing `title`.

<details>
<summary>Show solution</summary>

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

Use the same shape for every error so clients can handle it consistently.

</details>

### Exercise 12 — Inspect a browser request

Open a site, inspect one request in DevTools, and record its method, status, content type, and total time.

<details>
<summary>Show solution</summary>

1. Press **F12** → **Network**.
2. Reload with **Ctrl+R**.
3. Click the document request.
4. Record:
   - Method: usually `GET`.
   - Status: usually `200`.
   - Content type: usually `text/html`.
   - Time: from the **Timing** tab.

If the browser fails but curl works, check CORS, cookies, and JavaScript errors in the **Console**.

</details>

---

## Active recall

Answer with the book closed.

1. What happens, in order, when you type a URL and press Enter?
2. What is the difference between DNS and an IP address?
3. When would you use TCP, and when UDP?
4. What three properties does TLS provide?
5. What is the difference between `401` and `403`?
6. What is the difference between `PUT` and `PATCH`?
7. Which methods are safe? Which are idempotent?
8. Why is `POST` usually not idempotent?
9. What does `Content-Type` tell the server?
10. What is CORS, and why does it only affect browsers?
11. What is a CDN, and why does it change DNS answers?
12. Why should you version an API?

<details>
<summary>Show answers</summary>

1. Parse the URL, resolve DNS, open TCP, perform TLS, send HTTP, receive HTTP, parse and render, then fetch subresources.
2. DNS is a name-to-address lookup service; an IP address is the numeric address of a machine.
3. TCP when you need reliable, ordered delivery; UDP when low latency matters more than guaranteed delivery.
4. Encryption, integrity, and identity.
5. `401` means not authenticated; `403` means authenticated but not allowed.
6. `PUT` replaces the whole resource; `PATCH` changes only the supplied fields.
7. Safe: `GET`, `HEAD`, `OPTIONS`. Idempotent: `GET`, `HEAD`, `OPTIONS`, `PUT`, `DELETE`; `PATCH` depends on the operation.
8. Because two identical `POST` requests can create two resources.
9. The format of the request body, such as `application/json`.
10. A browser rule that blocks cross-origin JavaScript requests unless the server allows them.
11. A CDN caches content at edge servers; DNS may return the nearest edge IP, which varies by location and load.
12. So clients can keep working while you change the API, and so you can retire old behavior deliberately.

</details>

---

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Explain the URL-to-page journey without notes. |
| Day 3 | List the status code classes and five common codes. |
| Day 7 | Explain safe vs idempotent and give one example of each. |
| Day 14 | Design CRUD endpoints for a new resource from memory. |
| Day 30 | Explain REST, CORS, and idempotency to someone else. |

---

## Quick reference

### curl

| Command | What it does |
|---|---|
| `curl.exe -I https://example.com` | HEAD request: headers only |
| `curl.exe -i https://example.com` | Include response headers |
| `curl.exe -s https://example.com` | Silent mode |
| `curl.exe -v https://example.com` | Verbose: show the conversation |
| `curl.exe -L https://example.com` | Follow redirects |
| `curl.exe -X POST <url>` | Use a specific method |
| `curl.exe -H "Content-Type: application/json" <url>` | Add a header |
| `curl.exe -d '{"key":"value"}' <url>` | Send a body |
| `curl.exe -o NUL <url>` | Discard the body on Windows |
| ``curl.exe -w "%{http_code}`n" <url>`` | Print the status code |

### Status codes

| Code | Meaning |
|---|---|
| `200` | OK |
| `201` | Created |
| `204` | No Content |
| `301` | Moved Permanently |
| `302` | Found |
| `304` | Not Modified |
| `400` | Bad Request |
| `401` | Unauthorized |
| `403` | Forbidden |
| `404` | Not Found |
| `405` | Method Not Allowed |
| `409` | Conflict |
| `422` | Unprocessable Content |
| `429` | Too Many Requests |
| `500` | Internal Server Error |
| `502` | Bad Gateway |
| `503` | Service Unavailable |
| `504` | Gateway Timeout |

### Methods

| Method | Use | Safe | Idempotent |
|---|---|---|---|
| `GET` | Read | Yes | Yes |
| `HEAD` | Read headers | Yes | Yes |
| `OPTIONS` | Discover | Yes | Yes |
| `POST` | Create | No | No |
| `PUT` | Replace | No | Yes |
| `PATCH` | Partial update | No | Not guaranteed |
| `DELETE` | Remove | No | Yes |

### Network commands

| Command | What it does |
|---|---|
| `nslookup example.com` | DNS lookup |
| `Resolve-DnsName example.com` | DNS lookup with record details |
| `Test-NetConnection example.com -Port 443` | TCP port check |
| `ping -n 2 example.com` | ICMP reachability (may be blocked) |
| `curl.exe -v https://example.com` | See DNS, TCP, TLS, and HTTP |

### Ports

| Port | Service |
|---|---|
| `80` | HTTP |
| `443` | HTTPS |
| `5432` | PostgreSQL |
| `6379` | Redis |
| `8000` | Local development server |

---

## What just happened

You learned the full path of a web request:

- A URL names a resource.
- DNS turns a name into an IP address.
- TCP opens a reliable connection.
- TLS encrypts and authenticates it.
- HTTP carries a request and a response.
- Status codes summarize the result.
- REST organizes resources around URLs and methods.
- Idempotency makes retries safe.

You also built a `web-lab` with a local server, real curl experiments, and a written API contract.

## Next

Next chapter: `02-git-and-first-deployment.md` (planned). You will turn this knowledge into a real repository, push it to GitHub, and deploy a tiny API.
