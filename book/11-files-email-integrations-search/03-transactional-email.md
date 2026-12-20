# 11.3 — Transactional Email

Send templated email through a background job, understand sender authentication, and handle bounces and complaints.

## Part C — Email that lands in the inbox

### C.1 Transactional email is a job, not a request

Chapter 08 sent verification mail from the request handler (inside `run_in_threadpool`). That is acceptable for a local lab and wrong for production: an SMTP server that takes eight seconds turns a 100 ms registration into an eight-second one, and a timeout after commit leaves the user registered but unverified with no retry.

The production shape is:

```text
request → commit user + outbox event → 202/201
worker → render template → send → record result
```

Chapter 10's outbox already gives you the durable event. Add an `email.send` handler to the worker.

### C.2 Templates with autoescaping

`app/templates/email/verify.txt` and `verify.html`:

```jinja
{# app/templates/email/verify.html #}
<p>Hello {{ display_name }},</p>
<p>Confirm your email address:</p>
<p><a href="{{ link }}">Verify email</a></p>
<p>This link expires in {{ minutes }} minutes.</p>
```

```python
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

templates = Environment(
    loader=FileSystemLoader(Path(__file__).parent.parent / "templates" / "email"),
    autoescape=select_autoescape(["html", "xml"]),
)
```

`autoescape=True` matters: a display name of `<script>alert(1)</script>` must render as text, not HTML. Never build HTML with f-strings.

### C.3 Multipart send

```python
import smtplib
from email.message import EmailMessage

from app.core.config import Settings


def send_email(
    settings: Settings,
    *,
    to: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
) -> None:
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text_body)
    if html_body is not None:
        message.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_user and settings.smtp_password:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
```

Always send **both** a text and an HTML part. Some clients and many spam filters prefer text; a text-only fallback also makes the message readable when images or CSS are blocked.

Never put a password, a full session token, or sensitive PII in an email. Send a short-lived, single-use link.

### C.4 SPF, DKIM, and DMARC

Authentication is about proving that the server sending mail for `@yourdomain` is allowed to do so.

| Record | Question it answers | Example |
|---|---|---|
| **SPF** | Which IPs may send as this domain? | `v=spf1 include:amazonses.com -all` |
| **DKIM** | Was this message signed by the domain, and unchanged? | `selector._domainkey` public key |
| **DMARC** | What should the receiver do when SPF/DKIM fail, and where to report? | `v=DMARC1; p=quarantine; rua=mailto:dmarc@example.com` |

A minimal DNS setup for `taskapi.example`:

```dns
; SPF — one record per domain, never two
taskapi.example.             TXT  "v=spf1 include:_spf.provider.example -all"

; DKIM — selector and key are issued by the provider
mail2026._domainkey.taskapi.example.  CNAME  mail2026.dkim.provider.example.

; DMARC — start at p=none, read reports, then tighten
_dmarc.taskapi.example.      TXT  "v=DMARC1; p=none; rua=mailto:dmarc@example.com; adkim=s; aspf=s; pct=100"
```

How to roll out DMARC without losing mail:

1. Start at `p=none` and collect aggregate reports for two to four weeks.
2. Fix legitimate senders that fail alignment.
3. Move to `p=quarantine`, then `p=reject`.
4. Keep `rua` and add `ruf` only if you will process forensic reports.

**Alignment** is the subtle part. DMARC passes only if the domain that passed SPF or DKIM matches the `From:` domain (or a subdomain, depending on `adkim`/`aspf`). A provider that sends from its own domain on your behalf will fail alignment even with a valid SPF record.

Use a dedicated subdomain such as `mail.example.com` for transactional mail so a marketing mistake cannot damage the root domain's reputation. Add one-click unsubscribe for any bulk or marketing mail; transactional mail still needs a preference center and a suppression list.

### C.5 Bounces and complaints

Providers report delivery problems through webhooks. Treat them as first-class events:

- **Hard bounce** (mailbox does not exist): suppress the address immediately.
- **Soft bounce** (mailbox full, temporary): retry with backoff, then suppress after repeated failures.
- **Complaint**: suppress and investigate; repeated complaints get your domain blocked.
- **Unsubscribe**: persist it; never rely on the client.

Store a `email_suppressions` table keyed by lowercased address with a reason and timestamp, and check it before every send.

### C.6 Local verification with Mailpit

```bash
# RUN IN: Git Bash / WSL2 Bash
docker compose up -d mailpit
# compose maps 1025 (SMTP) and 8025 (web UI)
open http://localhost:8025   # or paste the URL into a browser
```

Mailpit accepts every message and never delivers it. That is exactly what you want in tests: assert on the message, not on the internet.

### C.7 Checkpoint

- [ ] Registration does not block on SMTP.
- [ ] Templates autoescape user data.
- [ ] Both text and HTML parts are present.
- [ ] SPF has a single record and ends in `-all` (or `~all` while testing).
- [ ] DKIM signs outgoing mail.
- [ ] DMARC starts at `p=none` and has a reporting address.
- [ ] Bounces and complaints feed a suppression list.

---
