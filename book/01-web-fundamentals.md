# 01 — Web Fundamentals: How the Internet Works

> **You are here:** Stage 1 → [00 Setup](00-setup.md) → **01 Web Fundamentals** → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md)
>
> **Roadmap reference:** [Part 1 — Web Fundamentals](../archive/Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals)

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

## Analogies

| Concept | Analogy |
|---|---|
| **DNS** | The internet’s phone book: it turns a name into an address. |
| **IP address and port** | A building address plus an apartment number. |
| **TCP** | Registered mail: delivery is confirmed and order is preserved. |
| **TLS** | A sealed, tamper-evident envelope that also proves who sent it. |
| **HTTP request/response** | A letter with a standard envelope and a reply with a status stamp. |
| **Cache** | A sticky note with an expiry time, so you do not redo the same work. |
| **Reverse proxy** | A receptionist who greets visitors, checks the rules, and routes them inside. |
| **Rate limit** | A bouncer who lets a limited number of people in per minute. |

## Production Considerations
- **TLS is mandatory:** Even internal traffic crosses networks you don't control.
- **Idempotency is crucial:** Operations whose side effects must not repeat (for example payment creation) need idempotency handling when clients retry. Not every mutation requires a key; define the retry contract per operation.
- **CORS is for browsers:** The browser enforces the cross-origin response policy using headers configured by the server. It is not authentication or authorization; non-browser clients are not constrained by CORS.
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

RUN IN: PowerShell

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

RUN IN: PowerShell

```powershell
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

RUN IN: PowerShell

```powershell
Resolve-DnsName example.com
```

| Shell | Command |
|---|---|
| PowerShell | `Resolve-DnsName example.com` |
| CMD | `nslookup -type=MX example.com` |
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

### A.4a Routers, NAT, firewalls, and port forwarding

Your request rarely travels directly from your laptop to the server. It passes through several network boundaries.

| Device or concept | What it does | Why it matters |
|---|---|---|
| **Router** | Forwards packets between networks | Chooses the next hop toward the destination |
| **NAT** | Translates private addresses to a public address | Many devices share one public IPv4 address |
| **Firewall** | Allows or denies traffic by IP, port, and protocol | A blocked port looks like a timeout or connection refused |
| **Port forwarding** | Maps a public port to an internal host and port | Lets external traffic reach a service behind NAT |
| **Security group** | A cloud firewall attached to an instance | Must allow the port before the service is reachable |

**NAT in one sentence:** your laptop uses a private address such as `192.168.1.20`; the router rewrites it to its public address and tracks the connection so replies come back to you.

**Firewall debugging:** if `curl` times out, check the host firewall, the cloud security group, and the service binding. A service bound to `127.0.0.1` is not reachable from another machine even if the firewall allows the port. A service bound to `0.0.0.0` listens on every interface, which is why production servers usually sit behind a reverse proxy and a restricted firewall.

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

RUN IN: PowerShell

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

### A.8a HTTP caching and conditional requests

Caching avoids sending the same bytes twice. The server describes how long a response may be reused, and the client can ask “has this changed?” before downloading it again.

| Header | Direction | Meaning |
|---|---|---|
| `Cache-Control: max-age=60` | Response | Reuse for 60 seconds |
| `Cache-Control: no-store` | Response | Do not store the response at all |
| `Cache-Control: no-cache` | Response | Store it, but revalidate before every reuse |
| `Cache-Control: private` | Response | Only the browser may cache it; not a shared CDN |
| `Cache-Control: public, s-maxage=300` | Response | Shared caches may keep it for 300 seconds |
| `ETag` | Response | A version fingerprint for the representation |
| `If-None-Match` | Request | “Send the body only if the ETag differs” |
| `Last-Modified` | Response | When the representation last changed |
| `If-Modified-Since` | Request | “Send the body only if it changed after this time” |
| `Vary` | Response | Which request headers change the cached representation |

A **conditional request** turns a cache hit into a cheap `304 Not Modified` with no body. A **strong ETag** changes whenever the bytes change. A **weak ETag** (`W/"..."`) means semantically equivalent, not byte-identical.

RUN IN: PowerShell

```powershell
curl.exe -i https://httpbin.org/etag/abc
curl.exe -i -H 'If-None-Match: "abc"' https://httpbin.org/etag/abc
```

`EXPECTED:` the first response includes `ETag: "abc"` and a body. The second returns `304 Not Modified` with no body. In production, choose a cache policy per resource: immutable static assets can use long `max-age`; authenticated API responses usually use `no-store` or `private` with revalidation.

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

### Active recall — Part A

Answer with the book closed.

**Basic (5)**
1. What are the parts of a URL?
2. What does DNS do?
3. What is the difference between TCP and UDP?
4. What three properties does TLS provide?
5. What are the three parts of an HTTP request?

**Conceptual (5)**
6. Why does a request pass through NAT?
7. What is the difference between a firewall and a security group?
8. Why does an ETag allow a `304 Not Modified` response?
9. What is the difference between `Cache-Control: no-store` and `no-cache`?
10. When would HTTP/3 be better than HTTP/1.1?

**Coding (3)**
11. Write a PowerShell command to look up `example.com`.
12. Write a `curl.exe` command that shows response headers only.
13. Write a conditional request using `If-None-Match`.

**Real-world scenario (2)**
14. A site works on your laptop but not on a colleague’s. How can DNS and CDN geography explain the difference?
15. A local server is reachable at `127.0.0.1:8000` but not `localhost:8000`. What is the likely cause?

**Explain it to a child (1)**
16. How would you explain the journey from a URL to a web page to a 10-year-old?

<details>
<summary>Show answers</summary>

1. Scheme, host, optional port, path, optional query string, and optional fragment.
2. It translates human-readable names into IP addresses.
3. TCP is reliable and ordered; UDP is faster but does not guarantee delivery.
4. Encryption, integrity, and identity.
5. Request line, headers, and an optional body.
6. Private devices share one public address; NAT rewrites addresses and tracks connections.
7. A firewall filters traffic; a security group is a cloud firewall attached to a resource.
8. The client sends the stored ETag in `If-None-Match`; the server returns `304` when it still matches.
9. `no-store` forbids storing the response; `no-cache` allows storage but requires revalidation.
10. On lossy or high-latency networks where QUIC’s faster setup and recovery help.
11. `Resolve-DnsName example.com` or `nslookup example.com`.
12. `curl.exe -I https://example.com`.
13. `curl.exe -i -H 'If-None-Match: "abc"' https://httpbin.org/etag/abc`.
14. DNS may return different CDN edge IPs by location, and one path may be blocked or stale.
15. `localhost` may resolve to IPv6 `::1` while the server listens only on IPv4 `127.0.0.1`.
16. A child-friendly answer: the browser asks the internet’s phone book for an address, knocks on the server’s door, asks for a page, and draws what comes back.

</details>

---

## Production Considerations (Part A)

- **DNS caching:** Production systems should respect TTL but also have fallback resolvers.
- **TLS termination:** TLS commonly terminates at a load balancer/reverse proxy, but end-to-end TLS or application-server termination may be appropriate depending on the trust boundary.
- **IPv6 readiness:** Ensure services bind to `::` or both `0.0.0.0` and `::` for dual-stack.
- **Port exposure:** Expose only necessary ports. Changing a port number is not a security control; restrict internal services with network policy/firewall rules and authentication.

## Security Notes (Part A)

- **DNS spoofing:** DNSSEC authenticates DNS data and helps detect forged DNS answers. DoH/DoT encrypt the client-to-resolver transport; they solve different problems and neither replaces TLS certificate validation.
- **Certificate validation:** Never disable TLS verification in production (`curl -k` is for debugging only).
- **HTTP headers:** Strip server version headers (`Server: nginx/1.18`) to reduce fingerprinting.
- **Fragment leakage:** Never put tokens or sensitive data in URL fragments.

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
# Web Lab Notes

## Part A — URL journey

## Part B — HTTP experiments

## Part C — REST design

## Questions I still have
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
# Task API — v1 contract

## Resources
- Task: id, title, notes, status, due_at, created_at, updated_at
- Tag: id, name
- TaskTag: task_id, tag_id

## Routes
| Method | Path | Purpose | Success | Idempotent |
|---|---|---|---|---|
| GET | /v1/tasks | List and filter tasks | 200 | Yes |
| POST | /v1/tasks | Create a task | 201 | No |
| GET | /v1/tasks/{id} | Read one task | 200 | Yes |
| PATCH | /v1/tasks/{id} | Partially update a task | 200 | Yes* |
| DELETE | /v1/tasks/{id} | Delete a task | 204 | Yes |
| GET | /v1/tags | List tags | 200 | Yes |
| POST | /v1/tasks/{id}/tags | Attach a tag | 200 | Yes (effect)* |

## Rules
- Every response is JSON except `204 No Content`.
- `PATCH` is idempotent only because this contract sets absolute values; an increment-style patch would not be.
- Errors use RFC 9457 `application/problem+json`.
- `POST /v1/tasks` accepts an `Idempotency-Key` header.
- `POST /v1/tasks/{id}/tags` is idempotent in **effect** only: a unique `(task_id, tag_id)` key makes a duplicate attach a no-op. The POST method itself is still non-idempotent under HTTP semantics.
- `PATCH` accepts only mutable fields: title, notes, status, due_at.
- `status` is one of: open, in_progress, done, cancelled.
- List responses use cursor pagination, not unbounded arrays.
- All timestamps are UTC ISO 8601 strings.

## Status codes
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

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| **HTTP/2 or HTTP/3** | Many parallel requests, mobile or lossy networks | A legacy client or middlebox cannot negotiate it |
| **`Cache-Control: public`** | Static assets or shared, non-user-specific data | Responses contain personal or authenticated data |
| **`no-store`** | Secrets, tokens, and sensitive account data | The response is safe to reuse and you need speed |
| **ETag revalidation** | Large or changing resources that clients refetch | Every response is unique or tiny |
| **Edge rate limiting** | Coarse protection against floods and abuse | You need per-user or per-tenant business limits (add app-level too) |
| **Application rate limiting** | Fairness, quotas, and per-account limits | You only need blunt volumetric protection |
| **Short polling** | Updates are infrequent and simplicity wins | You need low latency or many clients |
| **SSE** | One-way live updates over HTTP | The client must push messages back continuously |
| **WebSockets** | Bidirectional, low-latency interaction | A simple request/response or one-way stream is enough |
| **Forward proxy** | Client egress control, filtering, or anonymity | You control the server and need routing or TLS termination |
| **Reverse proxy** | TLS, routing, load balancing, caching, rate limits | You are debugging a single local process |
| **RFC 9457 problem details** | Public APIs need consistent, machine-readable errors | An internal script only needs a status code |
| **REST** | Clear resources, HTTP caching, simple CRUD | Clients need many nested shapes in one round trip |
| **GraphQL** | Flexible client-shaped queries over one graph | You cannot enforce query depth, cost, and field authorization |
| **gRPC** | Internal streaming or low-latency typed calls | The client is a browser and you need simple HTTP semantics |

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

### Exercise 1 — Compare DNS answers (time-box: 5 minutes)

Look up `github.com` and `example.com`. What addresses do you get? Why might they differ?

<details>
<summary>Hint 1 — direction</summary>

Use a DNS lookup tool rather than a browser.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Look up both names, then compare whether the answers look like one server or a CDN.

</details>

<details>
<summary>Show solution</summary>

RUN IN: PowerShell

```powershell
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

### Exercise 2 — Check a port (time-box: 5 minutes)

Check whether `github.com` accepts connections on ports `443` and `80`.

<details>
<summary>Hint 1 — direction</summary>

Test TCP connectivity, not HTTP correctness.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Try 443 and 80 separately; a redirect on 80 still means the port accepted a connection.

</details>

<details>
<summary>Show solution</summary>

RUN IN: PowerShell

```powershell
Test-NetConnection github.com -Port 443 -InformationLevel Quiet
Test-NetConnection github.com -Port 80 -InformationLevel Quiet
```

| Shell | Command |
|---|---|
| PowerShell | `Test-NetConnection github.com -Port 443 -InformationLevel Quiet` |
| CMD | `curl.exe -v --connect-timeout 5 https://github.com` |
| Git Bash | `nc -zv github.com 443` (or `timeout 1 bash -c "cat < /dev/null > /dev/tcp/github.com/443"`) |

`True` means the TCP connection succeeded. Port `80` may still redirect to `443`. A successful TCP connection does not prove the HTTP response is correct.

</details>

### Exercise 3 — Identify request headers (time-box: 5 minutes)

Fetch `https://httpbin.org/get` and find the `Host`, `User-Agent`, and `method` values.

<details>
<summary>Hint 1 — direction</summary>

Send a request you can inspect.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `curl -s` against `https://httpbin.org/get`; the JSON echoes `headers` (`Host`, `User-Agent`) and `method`.

</details>

<details>
<summary>Show solution</summary>

RUN IN: PowerShell

```powershell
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

### Exercise 4 — Send JSON and verify the echo (time-box: 10 minutes)

POST `{"title":"Learn HTTP","done":false}` to `https://httpbin.org/post`. Confirm the server received JSON and the correct content type.

<details>
<summary>Hint 1 — direction</summary>

Set the request body type explicitly.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

POST JSON to `https://httpbin.org/post`; the response echoes the parsed `json` field.

</details>

<details>
<summary>Show solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d '{"title":"Learn HTTP","done":false}' | python -m json.tool` |
| CMD | `curl.exe -s -X POST https://httpbin.org/post -H "Content-Type: application/json" -d "{\"title\":\"Learn HTTP\",\"done\":false}" | python -m json.tool` |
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

### Exercise 5 — Status code scavenger hunt (time-box: 15 minutes)

Request these status codes and record the output: `200`, `201`, `204`, `400`, `401`, `403`, `404`, `500`.

<details>
<summary>Hint 1 — direction</summary>

Group codes by class first.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `https://httpbin.org/status/N` for the 2xx, 4xx, and 5xx codes in the list.

</details>

<details>
<summary>Show solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/200
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/201
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/204
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/400
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/401
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/403
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/404
curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/500
```

| Shell | Command (example for 200) |
|---|---|
| PowerShell | `curl.exe -s -o NUL -w '%{http_code}\n' https://httpbin.org/status/200` |
| CMD | `curl.exe -s -o NUL -w "%{http_code}\n" https://httpbin.org/status/200` |
| Git Bash | `curl -s -o /dev/null -w "%{http_code}\n" https://httpbin.org/status/200` |

Expected: the same code you requested, one per line. The status code is the server’s summary of the result.

</details>

### Exercise 6 — Follow a redirect chain (time-box: 5 minutes)

Inspect `https://httpbin.org/redirect/1` without following it, then follow `https://httpbin.org/redirect/2`.

<details>
<summary>Hint 1 — direction</summary>

Ask curl to follow and count.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Use `-L` with `-w "%{num_redirects}"` and compare with and without `-L`.

</details>

<details>
<summary>Show solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s -I https://httpbin.org/redirect/1
curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2
```

| Shell | Command |
|---|---|
| PowerShell | `curl.exe -s -I https://httpbin.org/redirect/1` / `curl.exe -s -L -o NUL -w '%{http_code} %{num_redirects}\n' https://httpbin.org/redirect/2` |
| CMD | `curl.exe -s -I https://httpbin.org/redirect/1` / `curl.exe -s -L -o NUL -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |
| Git Bash | `curl -s -I https://httpbin.org/redirect/1` / `curl -s -L -o /dev/null -w "%{http_code} %{num_redirects}\n" https://httpbin.org/redirect/2` |

The first shows `302 Found` and a `location` header. The second shows `200 2`: two redirects followed, ending in success.

</details>

### Exercise 7 — See your own request (time-box: 5 minutes)

Start a local server, request the page, and find the request line in the server log.

<details>
<summary>Hint 1 — direction</summary>

Inspect what the server receives.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Start `python -m http.server 8000 --bind 127.0.0.1` in one terminal, request it with `curl -i http://127.0.0.1:8000/` from another, then read the request line and headers printed in the server log.

</details>

<details>
<summary>Show solution</summary>

Terminal 1:

RUN IN: PowerShell

```powershell
python -m http.server 8000 --bind 127.0.0.1
```

| Shell | Command |
|---|---|
| PowerShell | `python -m http.server 8000 --bind 127.0.0.1` |
| CMD | `python -m http.server 8000 --bind 127.0.0.1` |
| Git Bash | `python -m http.server 8000 --bind 127.0.0.1` |

Terminal 2:

RUN IN: PowerShell

```powershell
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

### Exercise 8 — Design a Bookstore API (time-box: 15 minutes)

Design CRUD endpoints for books. Include filtering by author and pagination.

<details>
<summary>Hint 1 — direction</summary>

Name resources, then map methods.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Include collection and item routes, filter and pagination parameters, and the main error statuses.

</details>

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

### Exercise 9 — Classify methods (time-box: 5 minutes)

For each method, say whether it is safe and whether it is idempotent: `GET`, `HEAD`, `OPTIONS`, `POST`, `PUT`, `PATCH`, `DELETE`.

<details>
<summary>Hint 1 — direction</summary>

Separate safety from idempotency.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Safe means no intended state change; idempotent means repeating has the same effect.

</details>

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

Safe means no state change. Idempotent means repeating has the same effect as doing it once. `PATCH` depends on the operation: `{"done": true}` is idempotent in effect, but `{"count": count + 1}` is not. A `POST` can be made idempotent **in effect** with a unique key or an `Idempotency-Key`, as attaching a tag is, but the method itself is still classified as non-idempotent.

</details>

### Exercise 10 — Choose the status code (time-box: 10 minutes)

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
<summary>Hint 1 — direction</summary>

Match the outcome to a class.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Created is 2xx, validation is 4xx, missing is 404, conflict is 409, auth is 401/403.

</details>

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

### Exercise 11 — Write an error response (time-box: 10 minutes)

Design a JSON error for a missing `title`.

<details>
<summary>Hint 1 — direction</summary>

Use the RFC 9457 fields.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Include `type`, `title`, `status`, `detail`, and `instance`; use `application/problem+json`.

</details>

<details>
<summary>Show solution</summary>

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

Use `Content-Type: application/problem+json` and the same shape for every error so clients can handle it consistently.

</details>

### Exercise 12 — Inspect a browser request (time-box: 5 minutes)

Open a site, inspect one request in DevTools, and record its method, status, content type, and total time.

<details>
<summary>Hint 1 — direction</summary>

Open the Network panel before reloading.

</details>

<details>
<summary>Hint 2 — specific approach</summary>

Select the document request and read request headers, status, and response headers.

</details>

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
13. How do `ETag` and `If-None-Match` produce a `304`?
14. Why does a rate limit return `429`, and what header helps clients back off?
15. What shape does an RFC 9457 problem response use?
16. When would you choose SSE over WebSockets?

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
13. The server returns an `ETag`; the client sends it in `If-None-Match`; the server returns `304 Not Modified` when it still matches.
14. The client exceeded its budget; `Retry-After` tells it when to retry.
15. `type`, `title`, `status`, `detail`, and `instance`, served as `application/problem+json`.
16. When updates flow only from server to client and you want a simple HTTP stream with built-in reconnect.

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
| Day 60 | Trace a URL through DNS, TCP, TLS, HTTP, caching, and a reverse proxy; then design the error, rate-limit, and real-time strategy for a small API. |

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
| Send a body | `curl.exe -d '{"key":"value"}' <url>` | `curl.exe -d @body.json <url>` | `curl -d '{"key":"value"}' <url>` |
| Discard the body | `curl.exe -o NUL <url>` | `curl.exe -o NUL <url>` | `curl -o /dev/null <url>` |
| Print the status code | `curl.exe -w '%{http_code}\n' <url>` | `curl.exe -w "%{http_code}\n" <url>` | `curl -w "%{http_code}\n" <url>` |

> **CMD quoting:** nested JSON quotes are fragile in CMD. Put the body in `body.json` and use `curl.exe -d @body.json <url>`.

> **CMD batch files:** in a `.cmd` file, double the percent signs (`%%{http_code}`); at the interactive prompt, use a single `%`. If you see `curl: (2) no URL specified`, CMD consumed a `%` or a quote.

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
| DNS lookup with record details | `Resolve-DnsName example.com` | `nslookup -type=MX example.com` | `dig example.com` |
| TCP port check | `Test-NetConnection example.com -Port 443` | `powershell -NoProfile -Command "Test-NetConnection example.com -Port 443"` | `nc -zv example.com 443` |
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
| [MDN — HTTP caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Caching) | `Cache-Control`, ETags, and revalidation | Intermediate |
| [RFC 9457 — Problem Details](https://www.rfc-editor.org/rfc/rfc9457) | Standard error responses for HTTP APIs | Intermediate |
| [MDN — Server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events) | One-way real-time streams over HTTP | Intermediate |
| [MDN — WebSockets](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API) | Bidirectional real-time connections | Intermediate |

## What just happened

You learned the full path of a web request:

- A URL names a resource.
- DNS turns a name into an IP address.
- TCP opens a reliable connection.
- TLS encrypts and authenticates it.
- HTTP carries a request and a response.
- Status codes summarize the result.
- Caching uses `Cache-Control`, `ETag`, and `304` to avoid repeated downloads.
- NAT, firewalls, and forward/reverse proxies shape how traffic reaches a service.
- Rate limits and `429` protect availability.
- REST organizes resources around URLs and methods.
- Versioning, content negotiation, and bounded pagination make the contract stable.
- REST, GraphQL, and gRPC are different trade-offs, not a ranking.
- Idempotency makes retries safe.
- Polling, SSE, and WebSockets cover different real-time needs.

You also built a `web-lab` with a local server, real curl experiments, and a written API contract.

## Next

Next chapter: [02 Git and First Deployment](02-git-and-first-deployment.md). You will turn this knowledge into a real repository, push it to GitHub, and deploy a tiny API.
