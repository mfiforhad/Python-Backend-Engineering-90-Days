# 08.5 — Application Security and OWASP

Apply secure coding practices to injection, XSS, CSRF, SSRF, file uploads, security headers, CORS, rate limiting, and dependency hygiene.

## Part C — Application security and the OWASP Top 10

### C.1 The map

| OWASP risk | What it looks like here | Default defense |
|---|---|---|
| **A01 Broken access control** | reading another user’s task | ownership dependency, 404, tests |
| **A02 Cryptographic failures** | plaintext passwords, weak hashing | Argon2, TLS, no secrets in code |
| **A03 Injection** | SQL built with f-strings | SQLAlchemy parameters, validation |
| **A04 Insecure design** | no lockout, no rate limit | threat model, limits, safe defaults |
| **A05 Security misconfiguration** | debug on in prod, default secret | validated settings, headers |
| **A06 Vulnerable components** | outdated dependency | `pip-audit`, Dependabot, pinning |
| **A07 Identification/auth failures** | credential stuffing | lockout, MFA, rate limit |
| **A08 Integrity failures** | unsigned updates, unsafe deserialization | trusted sources, no `pickle` on input |
| **A09 Logging/monitoring failures** | no audit trail | structured logs, audit log, alerts |
| **A10 SSRF** | server fetches arbitrary URL | allowlist, block private ranges |

### C.2 SQL injection

SQLAlchemy’s ORM and `text()` with bound parameters prevent injection:

```python
# Safe: the value is a bound parameter.
db.execute(text("SELECT * FROM tasks WHERE status = :status"), {"status": status})

# Dangerous: never do this with user input.
db.execute(text(f"SELECT * FROM tasks WHERE status = '{status}'"))
```

The dangerous version lets `status = "todo'; DROP TABLE tasks; --"` change the statement. ORM filters (`Task.status == status`) are parameterized for you.

### C.3 XSS

A JSON API is less exposed to XSS than an HTML app, but not immune:

- Return JSON, not HTML, from API routes.
- Never reflect user input into an HTML page without escaping.
- Keep `Content-Security-Policy: default-src 'none'` on API responses.
- If you add a frontend, use framework escaping and avoid `innerHTML` with untrusted data.
- Store tokens in `HttpOnly` cookies or memory, not `localStorage`, to reduce the impact of an XSS bug.

### C.4 CSRF

CSRF abuses the browser’s automatic cookie sending. This API uses two defenses:

1. Access tokens travel in the `Authorization` header, which a cross-site form cannot set.
2. The refresh cookie is `SameSite=Strict`, `HttpOnly`, and scoped to `/api/v1/auth`.

If you switch to cookie-based access tokens, add a CSRF token (double-submit cookie or synchronizer token) and check `Origin`/`Referer` for state-changing requests.

### C.5 SSRF, unsafe deserialization, and file uploads

- **SSRF:** if a feature fetches a URL (webhooks, image import), validate the scheme, resolve the host, and block loopback, link-local, and private ranges. An allowlist is stronger than a blocklist.
- **Unsafe deserialization:** never `pickle.loads`, `yaml.load` without `SafeLoader`, or `eval` untrusted data. Accept JSON with a schema.
- **File uploads:** validate size, content type, and magic bytes; store outside the web root; generate new names; never trust the extension; scan if you can; serve with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`. Chapter 11 covers uploads in depth.

### C.6 Security headers and secure cookies

`app/core/middleware.py` adds a small, safe set:

```python
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}
```

Auth responses also get `Cache-Control: no-store`, and when `SECURE_COOKIES=true` the app adds HSTS. Verified response headers from a live run:

```text
x-content-type-options: nosniff
x-frame-options: DENY
content-security-policy: default-src 'none'; frame-ancestors 'none'
```

### C.7 CORS is not CSRF protection

CORS controls which **origins** may read responses. It does not stop a cross-site form POST, and `allow_origins=["*"]` with credentials is dangerous. Keep the CORS allowlist explicit and never use a wildcard with cookies.

### C.8 Rate limiting, brute force, and DDoS

`FILE: app/core/rate_limit.py` — the local teaching implementation is a per-process sliding window:

```python
from collections import defaultdict, deque
import threading
import time


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def hit(self, key: str, limit: int, window_seconds: float) -> int | None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, int(hits[0] + window_seconds - now) + 1)
            hits.append(now)
            return None
```

In `app/api/v1/auth.py`, create one shared instance for login and MFA routes:

```python
from app.core.rate_limit import InMemoryRateLimiter

login_limiter = InMemoryRateLimiter()
```

It returns `Retry-After` and a `429`. For multiple workers, use Redis (Chapter 10). DDoS protection belongs at the edge (CDN/WAF); application rate limits are for fairness and credential attacks, not volumetric floods.

**Behind a proxy, `request.client.host` is the proxy.** If you deploy behind Nginx, a load balancer, or a platform router, either trust the platform's forwarding headers or every client shares one rate-limit bucket. Run Uvicorn with `--proxy-headers` and set `--forwarded-allow-ips` to the exact proxy addresses; never accept `X-Forwarded-For` from the public internet. If you cannot trust the header, rate-limit on an authenticated user id or an edge token instead of the IP.

### C.9 Dependency and secret hygiene

- Run `pip-audit` (or `uv pip audit`) in CI. **Verified 2026-12-03:** `uv run --with pip-audit pip-audit` reported `No known vulnerabilities found` for the `task-api` environment.
- Enable Dependabot or Renovate for patch updates.
- Pin application dependencies with a lockfile (`uv.lock` is committed).
- Enable secret scanning on the repository and block pushes that contain keys.
- Review new transitive dependencies; typosquatting is real.
- Never install from an untrusted index or run unpinned scripts in production.

### Checkpoint C

- [ ] `nosniff`, `DENY`, and CSP headers are present.
- [ ] Auth responses have `Cache-Control: no-store`.
- [ ] A bad login returns `401`; repeated attempts return `423`; a flood returns `429`.
- [ ] SQL examples use bound parameters or the ORM.
- [ ] CORS origins are explicit.
- [ ] The project has a plan for `pip-audit` and secret scanning.

### Active recall — Part C

**Basic (5)**
1. Which OWASP category is object-level authorization?
2. How does SQLAlchemy prevent SQL injection?
3. Why does `SameSite=Strict` help against CSRF?
4. Why is CORS not a CSRF defense?
5. What is SSRF, and why is an allowlist better than a blocklist?

**Conceptual (5)**
6. What do `nosniff` and `frame-ancestors 'none'` prevent?
7. Why is a per-process rate limiter insufficient in production?
8. Why should you avoid `pickle` for untrusted input?
9. What does `Cache-Control: no-store` protect on auth responses?
10. Why is dependency scanning a security control, not just maintenance?

**Coding (3)**
11. Write the security-headers middleware and the `no-store` rule for `/api/v1/auth`.
12. Write the CORS configuration for one production origin with credentials.
13. Write a rate-limit key that includes the IP and the normalized email.

**Real-world scenario (2)**
14. A stolen session cookie is replayed from another site. Which browser control blocks the cross-site request, and why is CORS irrelevant?
15. An upload declares `image/png` but contains a script. Which checks do you apply before trusting it?

**Explain it to a child (1)**
16. How would you explain CSRF to a 10-year-old?

### Production considerations — Part C

- Put TLS and HSTS in front of every environment that handles real credentials.
- Use a WAF/CDN for volumetric attacks and bot mitigation.
- Centralize security headers so every response gets them.
- Treat rate limits as configuration and monitor 429 rates.
- Run dependency and container scanning in CI, and fail the build on critical findings.
- Keep a vulnerability disclosure path and a patch SLA.

### Security notes — Part C

- Never return stack traces or SQL in production errors; Chapter 07’s problem details already avoid that.
- Never trust `Content-Type` alone for uploads.
- Do not log full request bodies on auth routes.
- Block dangerous HTTP methods at the edge if the API does not use them.
