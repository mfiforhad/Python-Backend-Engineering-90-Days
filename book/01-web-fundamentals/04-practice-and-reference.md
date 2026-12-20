# 01.4 — Practice and Reference

Consolidate the chapter with guided exercises, answer hints, active recall, flashcards, and further resources.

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

Deck export: [`book/revision/00-03-foundations.tsv`](../revision/00-03-foundations.tsv), cards `01-001` to `01-012`.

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

Next chapter: [02 Git and First Deployment](../02-git-and-first-deployment.md). You will turn this knowledge into a real repository, push it to GitHub, and deploy a tiny API.
