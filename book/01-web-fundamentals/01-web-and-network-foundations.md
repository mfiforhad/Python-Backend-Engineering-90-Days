# 01.1 — Web and Network Foundations

> **You are here:** Stage 1 → [00 Setup](../00-setup.md) → **01 Web Fundamentals** → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md)
>
> **Roadmap reference:** [Part 1 — Web Fundamentals](../../archive/Python-Backend-Engineering-90-Days.md#part-1-web-fundamentals)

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
- Completed [00 Setup](../00-setup.md).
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
