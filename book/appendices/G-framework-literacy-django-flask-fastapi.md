# Appendix G — Framework Literacy: Django, Flask, FastAPI

> **You are here:** Reference → [Book index](../README.md) → **Appendix G · Framework Literacy**
>
> **Use for:** reading a job posting or a codebase that is not FastAPI. The goal is not to master all three; it is to recognize the same concepts in a different shape.

## 1. The one-paragraph comparison

All three are Python web frameworks. **Django** is a "batteries-included" full-stack framework with a built-in ORM, admin, auth, and templating — best when you want one opinionated path. **Flask** is a small, synchronous-first core you compose with extensions — best for small services and maximum control. **FastAPI** is async-first, built on Starlette and Pydantic, with automatic OpenAPI docs and type-driven validation — best for typed JSON APIs and modern async backends.

## 2. Side-by-side

| Dimension | Django | Flask | FastAPI |
|---|---|---|---|
| Philosophy | Batteries included | Micro, compose yourself | Typed, async, API-first |
| Default concurrency | Sync (ASGI in recent versions) | Sync (some async support) | Async-first |
| Validation | Forms/serializers (DRF) | Manual or extensions | Pydantic, native |
| ORM | Built-in Django ORM | None (SQLAlchemy common) | None (SQLAlchemy common) |
| Admin UI | Built-in | None | None |
| Auth | Built-in users/permissions | Extensions | DIY (OAuth2/JWT patterns) |
| API docs | DRF + schema tooling | Extensions | OpenAPI/Swagger automatic |
| Learning curve | Steep breadth | Gentle | Gentle core, async depth |
| Best for | Content sites, admin-heavy apps | Small services, prototypes | JSON APIs, async systems |

## 3. Where the same concept lives

| Concept | Django | Flask | FastAPI |
|---|---|---|---|
| Route | `path()` in `urls.py` | `@app.route` | `@app.get` |
| Request body | `request.POST` / DRF serializer | `request.get_json()` | Pydantic model parameter |
| Validation | Form/serializer | Manual | Type hints + Pydantic |
| Dependency | Middleware / signals | Extensions | `Depends()` |
| Session/DB | `models.Model`, `objects` | SQLAlchemy manual | SQLAlchemy + `Depends` |
| Config | `settings.py` | `app.config` | `pydantic-settings` |
| Error response | `HttpResponse` + status | `abort()` | `HTTPException` |
| Testing | `django.test.TestCase` | `test_client()` | `TestClient` / `httpx` |
| Async | Added support | Limited | Native |

## 4. Request lifecycle

### Django

```mermaid
flowchart LR
    R[Request] --> M[Middleware] --> U[URL resolver] --> V[View] --> O[ORM] --> T[Template/JSON]
```

*Figure G.1 — middleware, URL resolver, view, ORM, response.*

### Flask

```mermaid
flowchart LR
    R[Request] --> B[before_request] --> V[View] --> A[after_request] --> Resp[Response]
```

*Figure G.2 — a small hookable request cycle.*

### FastAPI

```mermaid
flowchart LR
    R[Request] --> MW[Middleware] --> D[Depends] --> V[Path operation] --> P[Pydantic] --> Resp[Response]
```

*Figure G.3 — middleware, dependency injection, path operation, validation.*

The shape is similar; the difference is where validation and dependency wiring live. FastAPI makes both first-class and type-driven.

## 5. Minimal app in each

```python
# Django (views.py + urls.py)
from django.http import JsonResponse

def health(request):
    return JsonResponse({"status": "ok"})
```

```python
# Flask
from flask import Flask, jsonify

app = Flask(__name__)

@app.get("/health")
def health():
    return jsonify(status="ok")
```

```python
# FastAPI
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

## 6. When to choose which

| Choose… | When |
|---|---|
| **Django** | You need admin, auth, and an ORM out of the box; a content or internal app; a team already on Django. |
| **Flask** | A small service; you want to pick every component; you have a synchronous workload. |
| **FastAPI** | A typed JSON API; async I/O; automatic docs; a modern Python team. |

None is "best". The right choice depends on the team, the workload, and how much you want the framework to decide for you.

## 7. Reading a non-FastAPI codebase

- Find the **routing table** first (`urls.py`, `@app.route`, `@app.get`).
- Find the **validation layer** (serializers, forms, Pydantic).
- Find the **data layer** (models, repositories, ORM).
- Find the **config** and the **startup** (settings, `create_app`, lifespan).
- Find the **tests** to learn the intended behavior.

That map is portable across all three.

## 8. Common misconceptions

| Belief | Reality |
|---|---|
| "Django cannot do APIs." | Django REST Framework is mature and widely used. |
| "Flask is only for tiny apps." | Large apps exist; you assemble the structure yourself. |
| "FastAPI replaces Django." | They optimize for different things; both are healthy. |
| "Async makes everything faster." | It improves I/O-bound throughput; CPU work still blocks. |

## See also

- [06 — FastAPI Fundamentals](../06-fastapi-fundamentals/README.md)
- [07 — Professional FastAPI](../07-professional-fastapi/README.md)
- [Appendix F — Python Bridge](F-python-bridge.md)
