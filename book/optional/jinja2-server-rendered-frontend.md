# Optional — Jinja2 Server-Rendered Frontend

> **You are here:** Optional → [Book index](../README.md) → **Optional · Jinja2 Server-Rendered Frontend**
>
> **Companion chapter:** [07 — Professional FastAPI](../07-professional-fastapi/README.md) (section 7.9)
>
> **Tier:** 🔵 Optional · **Time:** 4–6 hours · **Prerequisite chapters:** `06`, `07`, `08`

## What you will build

A small server-rendered admin UI for the Task API using Jinja2: a list page with a filter form, a create form with validation errors, and a detail page. You will use template inheritance, autoescaping, CSRF protection, and session-based auth, and you will know exactly when a JSON API is the better choice.

By the end you will be able to:

- Decide between server-rendered HTML and a JSON API + SPA.
- Structure templates with a base layout and blocks.
- Render forms, show validation errors, and preserve input.
- Prevent XSS with autoescaping and a strict policy.
- Protect state-changing forms with CSRF.
- Test HTML responses with `TestClient`.

## Why it matters

Not every product needs a single-page app. Server-rendered pages are simpler to build, faster to first paint, better for SEO, and easier to secure when done right. Many internal tools, admin panels, and content sites are best served by HTML rendered on the server. Knowing Jinja2 means you can ship a full product without a separate frontend stack.

> 🌍 **Real-world analogy:** a restaurant that plates the dish in the kitchen (the server) and sends it ready to the table, versus sending ingredients and a recipe for the customer to assemble (the SPA).

## New terms

| Term | Meaning |
|---|---|
| **Jinja2** | Python templating engine used by FastAPI/Flask |
| **Autoescaping** | Automatic HTML-escaping of variables to prevent XSS |
| **Template inheritance** | `{% extends %}` + `{% block %}` to share a layout |
| **Context** | Variables passed into a template |
| **CSRF** | Cross-site request forgery; forged state-changing requests |
| **CSRF token** | A per-session secret embedded in forms |
| **SSR** | Server-side rendering of HTML |
| **HTMX** | HTML-over-the-wire partial updates without a SPA |
| **Static files** | CSS/JS/images served by the app or a CDN |
| **Flash message** | A one-time notice shown after a redirect |

## Before you start

```bash
# RUN IN: Any shell
uv add jinja2 itsdangerous python-multipart
```

Create:

```text
app/
├── templates/
│   ├── base.html
│   ├── tasks/
│   │   ├── list.html
│   │   ├── form.html
│   │   └── detail.html
└── static/
    └── app.css
```

## Part A — 🔵 Decide the rendering model

### A.1 SSR vs SPA

| Need | SSR (Jinja2) | SPA (JSON + JS) |
|---|---|---|
| Fast first paint | ✅ | Needs hydration |
| SEO | ✅ | Extra work |
| Internal admin tool | ✅ | Often overkill |
| Rich offline UI | ❌ | ✅ |
| One codebase | ✅ | Often two |
| Simple auth (cookies) | ✅ | More moving parts |

Start with SSR unless you have a concrete need for a SPA. You can add JSON endpoints later; the API and the HTML views can coexist.

### A.2 Checkpoint

- [ ] You can name one project where SSR is the right call and why.

## Part B — 🔵 Templates

### B.1 Base layout

```html
<!-- app/templates/base.html -->
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Tasks{% endblock %}</title>
  <link rel="stylesheet" href="{{ url_for('static', path='app.css') }}">
</head>
<body>
  <nav><a href="/tasks">Tasks</a></nav>
  {% block content %}{% endblock %}
</body>
</html>
```

### B.2 List with a filter form

```html
{% extends "base.html" %}
{% block content %}
<h1>Tasks</h1>
<form method="get" action="/tasks">
  <input name="q" value="{{ q }}" placeholder="Search">
  <select name="status">
    <option value="">Any</option>
    <option value="todo" {% if status == 'todo' %}selected{% endif %}>Todo</option>
    <option value="done" {% if status == 'done' %}selected{% endif %}>Done</option>
  </select>
  <button type="submit">Filter</button>
</form>
<ul>
  {% for task in tasks %}
    <li><a href="/tasks/{{ task.id }}">{{ task.title }}</a> — {{ task.status }}</li>
  {% else %}
    <li>No tasks yet.</li>
  {% endfor %}
</ul>
{% endblock %}
```

### B.3 Wires it up

```python
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

@app.get("/tasks", response_class=HTMLResponse)
async def list_tasks(request: Request, q: str = "", status: str = ""):
    tasks = await service.list(q=q, status=status)
    return templates.TemplateResponse(
        "tasks/list.html",
        {"request": request, "tasks": tasks, "q": q, "status": status},
    )
```

### B.4 Checkpoint

- [ ] The page renders with the base layout.
- [ ] The filter form changes the result set.

## Part C — 🔵 Forms, errors, and POST

### C.1 Create form with CSRF

```html
<form method="post" action="/tasks">
  <input type="hidden" name="csrf_token" value="{{ csrf_token }}">
  <input name="title" value="{{ form.title or '' }}">
  {% if errors.title %}<p class="error">{{ errors.title }}</p>{% endif %}
  <button type="submit">Create</button>
</form>
```

### C.2 POST handler

```python
@app.post("/tasks")
async def create_task(request: Request, title: str = Form(...), csrf_token: str = Form(...)):
    verify_csrf(request, csrf_token)
    try:
        task = await service.create(title)
    except ValidationError as exc:
        return templates.TemplateResponse(
            "tasks/form.html",
            {"request": request, "form": {"title": title}, "errors": exc.errors()},
            status_code=422,
        )
    return RedirectResponse("/tasks", status_code=303)
```

> ⚠️ Use **303 See Other** after a POST so the browser re-fetches with GET. A 307 would resubmit.

### C.3 Checkpoint

- [ ] Submitting an empty title re-renders with an error and the typed value preserved.
- [ ] A request without a valid CSRF token is rejected.

## Part D — 🔵 Security

### D.1 Autoescaping

Jinja2 autoescapes HTML in `.html` templates. **Never** mark user input safe:

```html
<!-- safe: autoescaped -->
<p>{{ task.title }}</p>

<!-- DANGEROUS: XSS if title contains <script> -->
<p>{{ task.title | safe }}</p>
```

### D.2 Content Security Policy

Start with a strict CSP and relax only what you need:

```text
default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'
```

Avoid inline scripts; move JS to static files.

### D.3 Session auth

Use signed, HTTP-only, `Secure`, `SameSite=Lax` cookies. Store only a session id, not roles you do not re-check.

### D.4 Checkpoint

- [ ] A title containing `<script>alert(1)</script>` renders as text.
- [ ] The CSP header is present on HTML responses.

## Part E — 🔵 HTMX and progressive enhancement

HTMX lets you fetch HTML fragments and swap them into the page without a SPA.

```html
<button hx-get="/tasks/{{ task.id }}/row" hx-target="#task-{{ task.id }}" hx-swap="outerHTML">
  Refresh
</button>
```

Start with full-page forms; add HTMX only when a full reload is genuinely worse. Progressive enhancement: the app works without JavaScript, then gets nicer with it.

## When to use / when not to

**Use SSR when:** admin tools, content sites, forms, SEO, small teams, cookie auth.

**Avoid SSR when:** you need rich offline interactions, complex client state, or a team already invested in a SPA.

## Production considerations

- Serve static assets with a CDN and long cache headers.
- Cache rendered fragments carefully; user-specific content must not be shared.
- Set security headers: CSP, `X-Content-Type-Options`, `Referrer-Policy`.
- Template rendering is CPU work; keep templates simple and avoid N+1 service calls.

## Security notes

- Autoescape is on by default; never disable it for user data.
- Validate and escape on output, not only on input.
- CSRF tokens on every state-changing form.
- Use `SameSite` cookies and HTTPS.
- Avoid `|safe` and `Markup` on untrusted data.
- Do not leak stack traces into templates.

## Common errors

**1. Blank page, no error** — a template variable is missing from the context. Ensure `request` and every referenced name is passed.
**2. XSS** — `|safe` or `Markup` on user input. Remove it; rely on autoescaping.
**3. CSRF failures** — token missing from the form or the session cookie is not sent. Include the hidden field and check `SameSite`.
**4. Resubmit on refresh** — returning `TemplateResponse` after POST. Redirect with 303.
**5. 404 on CSS** — `StaticFiles` not mounted or wrong `url_for` name.

## Practice

### Exercise 1 — Base + list (30 min)
**Problem:** Render a task list with a status filter using inheritance. Acceptance: the layout is shared and the filter works.
<details><summary>Hint 1</summary> `{% extends %}` and `{% block content %}`.</details>
<details><summary>Hint 2</summary> Pass `tasks`, `q`, and `status` into the context.</details>
<details><summary>Full solution</summary> Use Parts B.1–B.3. Expected: the list re-renders with the selected filter. Common wrong turn: forgetting `"request": request` — FastAPI templates require it.
</details>

### Exercise 2 — Form with errors (40 min)
**Problem:** Preserve the typed title and show a field error on validation failure. Acceptance: empty title returns 422 with the value and message.
<details><summary>Hint 1</summary> Re-render the form template with `form` and `errors` in context.</details>
<details><summary>Hint 2</summary> Return status 422, not 200.</details>
<details><summary>Full solution</summary> See Part C.2. Expected: the page shows the error under the field. Common wrong turn: raising an exception instead of re-rendering, which loses the form state.
</details>

### Exercise 3 — CSRF (30 min)
**Problem:** Reject a POST without a valid token. Acceptance: a forged POST returns 403.
<details><summary>Hint 1</summary> Issue a token into the session; embed it in the form.</details>
<details><summary>Hint 2</summary> Compare with `secrets.compare_digest`.</details>
<details><summary>Full solution</summary> Generate a token on session creation, store it in the signed cookie, embed as a hidden field, and verify on POST with constant-time comparison. Expected: missing/invalid token → 403. Common wrong turn: a token that never changes per session.
</details>

### Exercise 4 — XSS check (20 min)
**Problem:** Prove a `<script>` title renders inert. Acceptance: the response contains escaped `&lt;script&gt;`.
<details><summary>Hint 1</summary> Do not use `|safe`.</details>
<details><summary>Hint 2</summary> Inspect the raw HTML in a test.</details>
<details><summary>Full solution</summary> Create a task titled `<script>alert(1)</script>`; assert the HTML contains `&lt;script&gt;`. Expected: escaped text. Common wrong turn: testing the visible page only — inspect the HTML source.
</details>

### Exercise 5 — Security headers (25 min)
**Problem:** Add CSP and `X-Content-Type-Options` to HTML responses. Acceptance: headers present in a test.
<details><summary>Hint 1</summary> Middleware is simplest.</details>
<details><summary>Hint 2</summary> Apply only to HTML routes if needed.</details>
<details><summary>Full solution</summary> Add middleware that sets the headers on responses. Expected: `client.get("/tasks").headers` contains both. Common wrong turn: a CSP so strict the page's own CSS is blocked — use `'self'`.
</details>

## Active recall

1. When is SSR better than a SPA?
2. What does autoescaping prevent?
3. How does template inheritance work?
4. What is the template context?
5. Why use 303 after POST?
6. What is CSRF, and how do you prevent it?
7. Why is `|safe` dangerous?
8. What is a CSP?
9. How do you serve static files in FastAPI?
10. What cookie flags matter for sessions?
11. What is HTMX?
12. What is progressive enhancement?
13. How do you test HTML output?
14. Why keep templates free of heavy queries?
15. What is a flash message?
16. What should never appear in a template?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Jinja2 | Python templating engine |
| 2 | Autoescaping | HTML-escapes variables by default |
| 3 | `{% extends %}` | Inherit a base layout |
| 4 | `{% block %}` | Overridable named region |
| 5 | Context | Variables passed to a template |
| 6 | `TemplateResponse` | Renders a template with context |
| 7 | `request` in context | Required by FastAPI templates |
| 8 | 303 | Redirect after POST, re-fetch with GET |
| 9 | CSRF token | Per-session secret in forms |
| 10 | `|safe` | Disables escaping — dangerous |
| 11 | CSP | Restricts resource sources |
| 12 | StaticFiles | Serves CSS/JS/images |
| 13 | `url_for` | Builds static URLs |
| 14 | HTMX | HTML-over-the-wire partial updates |
| 15 | Progressive enhancement | Works without JS, better with it |
| 16 | SameSite | Cookie cross-site sending policy |
| 17 | HTTP-only cookie | Not readable by JavaScript |
| 18 | Secure cookie | Sent only over HTTPS |
| 19 | Flash message | One-time notice after redirect |
| 20 | SSR vs SPA | Server HTML vs client-rendered app |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Build the base layout and list page. |
| 3 | Add the form with validation errors. |
| 7 | Add CSRF and prove a forged POST fails. |
| 14 | Add CSP and test the XSS case. |
| 30 | Add one HTMX fragment. |
| 60 | Review the SSR-vs-SPA decision. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [Jinja2 Docs](https://jinja.palletsprojects.com/) | Templates and escaping | Easy |
| [FastAPI Templates](https://fastapi.tiangolo.com/advanced/templates/) | Integration | Easy |
| [HTMX](https://htmx.org/docs/) | Partial updates | Easy |
| [OWASP XSS](https://owasp.org/www-community/attacks/xss/) | The attack | Medium |

## Quick reference

| Need | Do |
|---|---|
| Render HTML | `TemplateResponse("x.html", {"request": request, ...})` |
| Share layout | `{% extends "base.html" %}` |
| Escape | Do nothing; autoescape is on |
| CSRF | Hidden token + verify on POST |
| Redirect | `RedirectResponse(..., status_code=303)` |
| Static | `app.mount("/static", StaticFiles(...))` |
| Headers | Middleware |
| Fragment | HTMX `hx-get`/`hx-target` |

## Next

Return to the [book index](../README.md), or continue to [Elasticsearch and search engineering](elasticsearch-search-engineering.md).
