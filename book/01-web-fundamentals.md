# 01 — Web Fundamentals: How the Internet Works

> **You are here:** Phase 1 → [00 Setup](00-setup.md) → **01 Web Fundamentals** → 02 Git & First Deployment
>
> **Roadmap reference:** [Part 1 — Web Fundamentals](../Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals)

## Overview
This chapter builds your understanding of the web from the inside out. You will run real requests against real servers and read the raw HTTP that most people never see.

## What you will build
By the end of this chapter you will have a `web-lab` folder:

```text
web-lab/
├── index.html            # a page served by your own local HTTP server
├── task-api-design.md    # a complete REST contract for a Task API
└── notes.md              # your answers to the experiments
```

## Why it matters
Every backend bug eventually boils down to one of these:
- The client asked for the wrong URL.
- DNS sent the request to the wrong place.
- A proxy or firewall blocked the connection.
- TLS failed.
- The server returned the wrong status code.
- The response body was not what the client expected.
- A retry created a duplicate record because the endpoint was not idempotent.

If you can read a request and a response, you can debug all of them. This chapter gives you that skill before you write a single FastAPI route.

## Shell Variants
All commands in this guide are provided for:

- **PowerShell** (Windows default, recommended for this course)
- **CMD** (Legacy Windows shell)
- **Git Bash** (Linux-like shell on Windows)

> **Pro-Tip:** If a PowerShell command fails, try `curl.exe` specifically rather than the `curl` alias (which may be `Invoke-WebRequest` in PowerShell).

## Command Analogies

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| List files | `ls` | `dir` | `ls -la` |
| Make directory | `mkdir` | `mkdir` | `mkdir -p` |
| Change directory | `cd` | `cd` | `cd` |
| Print environment | `Get-ChildItem Env:` | `set` | `env` |
| Remove file | `rm` | `del` | `rm` |

## Production Considerations
- **TLS is mandatory:** Even internal traffic crosses networks you don't control.
- **Idempotency is crucial:** Unsafe operations (POST) without idempotency keys cause duplicate billing or data corruption upon network retries.
- **CORS is for browsers:** Servers must enforce it; relying on it for security is a common mistake.
- **CDN Behavior:** DNS responses change based on location; never assume static IP mapping for production endpoints.

## Security Notes
- **HTTPS:** Always encrypt. No exceptions.
- **Sensitive data:** Never send secrets to public testing services like `httpbin.org`.
- **401 vs 403:** Authenticate (`401`) before checking permission (`403`). Never leak internal state via error details.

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
- A shell (PowerShell, CMD, or Git Bash).
- A browser (Edge, Chrome, or Firefox).
- `curl.exe` available.
- `python` available.

Verify:

`RUN IN: Shell`

```bash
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

```mermaid
sequenceDiagram
    participant B as Browser
    participant D as DNS
    participant S as Server
    B->>D: Resolve example.com
    D-->>B: IP address
    B->>S: TCP connection and TLS handshake
    B->>S: HTTP request
    S-->>B: HTTP response
```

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

`RUN IN: Shell`

```bash
nslookup example.com
```

| Shell | Command |
|---|---|
| PowerShell | `nslookup example.com` |
| CMD | `nslookup example.com` |
| Git Bash | `nslookup example.com` |

`EXPECTED:` something like:

```text
Non-authoritative answer:
Name:    example.com
Addresses:  2606:4700:10::ac42:93f3
            104.20.23.154
```

You may see different addresses. Large sites use many servers and a CDN.

A more PowerShell-native command:

```bash
Resolve-DnsName example.com
```

| Shell | Command |
|---|---|
| PowerShell | `Resolve-DnsName example.com` |
| CMD | `Resolve-DnsName example.com` |
| Git Bash | `dig example.com` |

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

**TTL** means "time to live." It tells resolvers how long they may cache an answer. A short TTL means changes propagate faster but cause more DNS lookups.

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

`RUN IN: Shell`

```bash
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

## Production Considerations (Part A)

- **DNS caching:** Production systems should respect TTL but also have fallback resolvers.
- **TLS termination:** Offload TLS at the load balancer/reverse proxy; don't terminate at the application server.
- **IPv6 readiness:** Ensure services bind to `::` or both `0.0.0.0` and `::` for dual-stack.
- **Port exposure:** Only expose necessary ports. Use non-standard ports for internal services behind firewalls.

## Security Notes (Part A)

- **DNS spoofing:** Use DNSSEC and DoH/DoT where possible.
- **Certificate validation:** Never disable TLS verification in production (`curl -k` is for debugging only).
- **HTTP headers:** Strip server version headers (`Server: nginx/1.18`) to reduce fingerprinting.
- **Fragment leakage:** Never put tokens or sensitive data in URL fragments.

## Part B — HTTP in your terminal

### B.1 Create the lab folder

`RUN IN: Shell`

```bash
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
# Web Lab Notes

## Part A — URL journey

## Part B — HTTP experiments

## Part C — REST design

## Questions I still have
```

### B.2 Serve the page locally

`RUN IN: Shell` from `web-lab`

```bash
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

`RUN IN: Shell` (new window)

```bash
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

`RUN IN: Shell`

```bash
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

`RUN IN: Shell`

```bash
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

```bash
curl.exe -s https://httpbin.org/get | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| CMD | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| Git Bash | `curl -s https://httpbin.org/get | python -m json.tool` |

> **httpbin.org** is a free service for testing HTTP. Do not send real secrets to it.

### B.5 Query parameters

`RUN IN: Shell`

```bash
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

`RUN IN: Shell`

```bash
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

`RUN IN: Shell`

```bash
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/500
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -o NUL -w "%{http_code}\`n" https://httpbin.org/status/404` |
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

`RUN IN: Shell`

```bash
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

```bash
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\`n" https://httpbin.org/redirect/2` |
| CMD | `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |
| Git Bash | `curl -s -L -o /dev/null -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |

`EXPECTED:`

```text
200 2
```

`-L` follows redirects. `%{num_redirects}` tells you how many hops happened.

> **Why it matters:** A redirect can turn a `POST` into a `GET` (`302`/`303`), or preserve the method (`307`/`308`). That difference can break an API client.

### B.9 Measure where time goes

`RUN IN: Shell`

```bash
curl.exe -s -o NUL -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n" https://example.com
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -o NUL -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\`n" https://example.com` |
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

## Production Considerations (Part B)

- **Server headers:** Strip `Server:` headers in production to reduce fingerprinting.
- **Connection reuse:** Use HTTP/2 or keep-alive to avoid repeated TLS handshakes.
- **Timeouts:** Configure client timeouts (`--max-time`) to prevent hanging requests.
- **Redirect loops:** Limit max redirects (`--max-redirs`) to prevent infinite loops.
- **Idempotency keys:** Generate and store idempotency keys for all mutating operations.

## Security Notes (Part B)

- **HTTP vs HTTPS:** Never use plain HTTP in production; HSTS and certificate pinning recommended.
- **Cookie security:** Set `Secure`, `HttpOnly`, and `SameSite=Strict/Lax` on all auth cookies.
- **CORS:** Restrict `Access-Control-Allow-Origin` to specific origins; never use `*` with credentials.
- **Proxies:** Validate `X-Forwarded-For` only from trusted proxies to prevent IP spoofing.
- **Rate limiting:** Implement at edge (nginx, Cloudflare) and application layer.

---

## Hint-Ladder Exercises (Part B)

### Exercise B.1 — Serve and request locally
**Task:** Start Python's HTTP server on port 8000, then request it with curl and inspect the response headers.

**Hint 1:** Use `python -m http.server 8000 --bind 127.0.0.1` in one terminal.
**Hint 2:** In another terminal, use `curl -i` to see headers.
**Hint 3:** Check the server log for the request line.

<details>
<summary>Solution</summary>

Terminal 1:
```bash
python -m http.server 8000 --bind 127.0.0.1
```

Terminal 2:
```bash
curl -i http://127.0.0.1:8000/
```

</details>

### Exercise B.2 — Inspect headers with HEAD
**Task:** Use `curl -I` to fetch headers only from `https://example.com`.

**Hint 1:** The `-I` flag sends a HEAD request.
**Hint 2:** No body is returned, only headers.
**Hint 3:** Look for `Server`, `Content-Type`, and `Cache-Control`.

<details>
<summary>Solution</summary>

```bash
curl -I https://example.com
```

</details>

### Exercise B.3 — POST JSON and verify
**Task:** POST `{"title":"Test","done":false}` to `https://httpbin.org/post` and confirm the server echoed it back.

**Hint 1:** Use `-X POST`, `-H "Content-Type: application/json"`, and `-d '...'`.
**Hint 2:** Pipe to `python -m json.tool` for pretty output.
**Hint 3:** Check that `json.title` and `headers.Content-Type` match.

<details>
<summary>Solution</summary>

```bash
curl -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Test","done":false}' | python -m json.tool
```

</details>

### Exercise B.4 — Status code classes
**Task:** Request status codes 200, 201, 301, 400, 401, 404, 500 from httpbin and verify each.

**Hint 1:** Use `curl -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/XXX`.
**Hint 2:** Replace XXX with each code.
**Hint 3:** Group them by 2xx, 3xx, 4xx, 5xx classes.

<details>
<summary>Solution</summary>

```bash
for code in 200 201 301 400 401 404 500; do curl -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/$code; done
```

</details>

### Exercise B.5 — Follow redirects
**Task:** Request `https://httpbin.org/redirect/3` with and without `-L`, and count the hops.

**Hint 1:** Without `-L`, you'll see a 302 with a `location` header.
**Hint 2:** With `-L`, curl follows automatically.
**Hint 3:** Use `%{num_redirects}` in the write-out format.

<details>
<summary>Solution</summary>

```bash
curl -s -I https://httpbin.org/redirect/3
curl -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/3
```

</details>

### Exercise B.6 — Time a request
**Task:** Measure DNS, connect, TLS, and total time for `https://example.com`.

**Hint 1:** Use curl's `-w` format with `time_namelookup`, `time_connect`, `time_appconnect`, `time_total`.
**Hint 2:** Run multiple times to see variance.
**Hint 3:** Identify which phase dominates.

<details>
<summary>Solution</summary>

```bash
curl -s -o NUL -w "dns=%{time_namelookup}s connect=%{time_connect}s tls=%{time_appconnect}s total=%{time_total}s\n" https://example.com
```

</details>

### Exercise B.7 — Safe vs idempotent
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

## Recall Sets — Part B

### 5-Minute Recall
1. What does `curl -I` do? (HEAD request, headers only)
2. What flag makes curl follow redirects? (`-L`)
3. What does `-s` do? (silent mode, no progress bar)
4. Name three status code classes. (2xx, 3xx, 4xx, 5xx)
5. Which method is safe but not idempotent? (None - safe implies idempotent for standard methods)

### 5-Hour Recall
1. Explain the difference between `Content-Type` and `Accept` headers.
2. What is the purpose of `X-Forwarded-For`?
3. Why does curl not enforce CORS but browsers do?
4. How do you measure TLS handshake time with curl?
5. What does `204 No Content` mean and when is it used?

### 5-Day Recall
1. Design a curl command that POSTs JSON, follows redirects, times the request, and outputs only the status code.
2. Explain why `POST` is not idempotent and how idempotency keys fix this.
3. What headers should you set on cookies for security?
4. How would you debug a redirect loop?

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

```bash
nslookup github.com
nslookup example.com
```

| Shell | Command |
|---|---|
| PowerShell | `nslookup github.com` |
| CMD | `nslookup github.com` |
| Git Bash | `nslookup github.com` |

`github.com` resolves to GitHub’s servers. `example.com` resolves to a reserved example domain, often behind a CDN. Addresses differ because different domains point to different infrastructure, and CDNs return different IPs based on location and load.

</details>

### Exercise 2 — Check a port

Check whether `github.com` accepts connections on ports `443` and `80`.

<details>
<summary>Show solution</summary>

```bash
Test-NetConnection github.com -Port 443 -InformationLevel Quiet
Test-NetConnection github.com -Port 80 -InformationLevel Quiet
```

| Shell | Command |
|---|---|
| PowerShell | `Test-NetConnection github.com -Port 443 -InformationLevel Quiet` |
| CMD | `Test-NetConnection github.com -Port 443 -InformationLevel Quiet` |
| Git Bash | `nc -zv github.com 443` (or `timeout 1 bash -c "cat < /dev/null > /dev/tcp/github.com/443"`) |

`True` means the TCP connection succeeded. Port `80` may still redirect to `443`. A successful TCP connection does not prove the HTTP response is correct.

</details>

### Exercise 3 — Identify request headers

Fetch `https://httpbin.org/get` and find the `Host`, `User-Agent`, and `method` values.

<details>
<summary>Show solution</summary>

```bash
curl.exe -s https://httpbin.org/get | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| CMD | `curl.exe -s https://httpbin.org/get | python -m json.tool` |
| Git Bash | `curl -s https://httpbin.org/get | python -m json.tool` |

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

```bash
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool` |
| CMD | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d "{"title":"Learn HTTP","done":false}" | python -m json.tool` |
| Git Bash | `curl -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool` |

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

```bash
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/200
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/201
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/204
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/400
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/401
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/403
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/500
```

| Shell | Command (example for 200) |
|---|---|
| PowerShell | `curl.exe -s -o NUL -w "%{http_code}\`n" https://httpbin.org/status/200` |
| CMD | `curl.exe -s -o NUL -w "%{http_code}
" https://httpbin.org/status/200` |
| Git Bash | `curl -s -o /dev/null -w "%{http_code}
" https://httpbin.org/status/200` |

Expected: the same code you requested, one per line. The status code is the server’s summary of the result.

</details>

### Exercise 6 — Follow a redirect chain

Inspect `https://httpbin.org/redirect/1` without following it, then follow `https://httpbin.org/redirect/2`.

<details>
<summary>Show solution</summary>

```bash
curl.exe -s -I https://httpbin.org/redirect/1
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}
" https://httpbin.org/redirect/2
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -I https://httpbin.org/redirect/1` / `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\`n" https://httpbin.org/redirect/2` |
| CMD | `curl.exe -s -I https://httpbin.org/redirect/1` / `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}
" https://httpbin.org/redirect/2` |
| Git Bash | `curl -s -I https://httpbin.org/redirect/1` / `curl -s -L -o /dev/null -w "%{http_code} %{num_redirects}
" https://httpbin.org/redirect/2` |

The first shows `302 Found` and a `location` header. The second shows `200 2`: two redirects followed, ending in success.

</details>

### Exercise 7 — See your own request

Start a local server, request the page, and find the request line in the server log.

<details>
<summary>Show solution</summary>

Terminal 1:

```bash
python -m http.server 8000 --bind 127.0.0.1
```

| Shell | Command |
|---|---|
| PowerShell | `python -m http.server 8000 --bind 127.0.0.1` |
| CMD | `python -m http.server 8000 --bind 127.0.0.1` |
| Git Bash | `python -m http.server 8000 --bind 127.0.0.1` |

Terminal 2:

```bash
curl.exe -i http://127.0.0.1:8000/
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -i http://127.0.0.1:8000/` |
| CMD | `curl.exe -i http://127.0.0.1:8000/` |
| Git Bash | `curl -i http://127.0.0.1:8000/` |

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

## Flashcards

Deck export: [`book/revision/00-03-foundations.tsv`](revision/00-03-foundations.tsv), cards `01-001` to `01-012`.

| # | Front | Back |
|---|---|---|
| 1 | What are the main parts of a URL? | Scheme, host, optional port, path, optional query string, and optional fragment. |
| 2 | What does DNS do? | Translates human-readable names into IP addresses. |
| 3 | TCP vs UDP? | TCP is reliable and ordered; UDP is fast and does not guarantee delivery. |
| 4 | What does TLS provide? | Encryption and identity for a connection, which is the `s` in HTTPS. |
| 5 | What are the parts of an HTTP request? | Method, path, headers, and an optional body. |
| 6 | What are the parts of an HTTP response? | Status code, headers, and an optional body. |
| 7 | Safe vs idempotent? | A safe method does not change server state; an idempotent method has the same effect when repeated. |
| 8 | `PUT` vs `PATCH`? | `PUT` replaces the resource and is idempotent; `PATCH` applies a partial update and is not guaranteed idempotent. |
| 9 | `401` vs `403`? | `401` means unauthenticated; `403` means authenticated but not allowed. |
| 10 | `404` vs `409`? | `404` means the resource does not exist; `409` means the request conflicts with current state. |
| 11 | What does `429` mean? | Too Many Requests: the client hit a rate limit. |
| 12 | What makes an API RESTful and stateless? | It models resources with HTTP methods, and each request carries everything needed to understand it. |

## Quick reference

### curl

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| HEAD request (headers only) | `curl.exe -I https://example.com` | `curl.exe -I https://example.com` | `curl -I https://example.com` |
| Include response headers | `curl.exe -i https://example.com` | `curl.exe -i https://example.com` | `curl -i https://example.com` |
| Silent mode | `curl.exe -s https://example.com` | `curl.exe -s https://example.com` | `curl -s https://example.com` |
| Verbose: show the conversation | `curl.exe -v https://example.com` | `curl.exe -v https://example.com` | `curl -v https://example.com` |
| Follow redirects | `curl.exe -L https://example.com` | `curl.exe -L https://example.com` | `curl -L https://example.com` |
| Use a specific method | `curl.exe -X POST <url>` | `curl.exe -X POST <url>` | `curl -X POST <url>` |
| Add a header | `curl.exe -H "Content-Type: application/json" <url>` | `curl.exe -H "Content-Type: application/json" <url>` | `curl -H "Content-Type: application/json" <url>` |
| Send a body | `curl.exe -d '{"key":"value"}' <url>` | `curl.exe -d "{\"key\":\"value\"}" <url>` | `curl -d '{"key":"value"}' <url>` |
| Discard the body | `curl.exe -o NUL <url>` | `curl.exe -o NUL <url>` | `curl -o /dev/null <url>` |
| Print the status code | `curl.exe -w "%{http_code}\`n" <url>` | `curl.exe -w "%{http_code}\n" <url>` | `curl -w "%{http_code}\n" <url>` |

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

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| DNS lookup | `nslookup example.com` | `nslookup example.com` | `nslookup example.com` |
| DNS lookup with record details | `Resolve-DnsName example.com` | `Resolve-DnsName example.com` | `dig example.com` |
| TCP port check | `Test-NetConnection example.com -Port 443` | `Test-NetConnection example.com -Port 443` | `nc -zv example.com 443` |
| ICMP reachability | `ping -n 2 example.com` | `ping -n 2 example.com` | `ping -c 2 example.com` |
| See DNS, TCP, TLS, and HTTP | `curl.exe -v https://example.com` | `curl.exe -v https://example.com` | `curl -v https://example.com` |

### Ports

| Port | Service |
|---|---|
| `80` | HTTP |
| `443` | HTTPS |
| `5432` | PostgreSQL |
| `6379` | Redis |
| `8000` | Local development server |

---

## Further resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [MDN — How the web works](https://developer.mozilla.org/en-US/docs/Learn/Getting_started_with_the_web/How_the_Web_works) | The browser-to-server path in plain language | Beginner |
| [MDN — HTTP overview](https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview) | Requests, responses, headers, and methods | Beginner |
| [Cloudflare — What is DNS?](https://www.cloudflare.com/learning/dns/what-is-dns/) | Name resolution and DNS record types | Beginner |
| [REST API Tutorial](https://restfulapi.net/) | Resource modeling and HTTP semantics | Beginner–Intermediate |
| [curl manual](https://curl.se/docs/manpage.html) | Every curl flag used in this chapter and more | Intermediate |
| [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110) | The authoritative HTTP specification | Advanced |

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

Next chapter: [02 Git and First Deployment](02-git-and-first-deployment.md). You will turn this knowledge into a real repository, push it to GitHub, and deploy a tiny API.
