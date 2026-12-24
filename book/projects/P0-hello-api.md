# P0 — Hello API

**Series:** P (multi-chapter, portfolio-grade)
**Chapters:** `02`, `06`, `07`
**Estimated time:** 4–6 hours
**Prerequisite:** the local toolchain from Chapter 00 and a Git repository.

## 1. Problem statement

Deploy a small FastAPI service to a public URL. The point is not the feature; it is proving that you can move code from your machine to a running environment with a health check, configuration, and logs.

Real-world analogue: the first service a team ships to validate its deployment pipeline.

## 2. Requirements

Functional:

- `GET /` returns `{"service": "hello-api", "status": "ok"}`.
- `GET /health` returns `{"status": "ok"}` with `200`.
- `GET /version` returns the version from an environment variable.
- An unknown route returns a JSON `404`, not an HTML error page.

Non-functional:

- No database.
- Configuration comes from environment variables.
- The service starts with one command.
- A test suite covers the three routes.
- A README explains local run, test, and deploy.

## 3. Architecture

```text
client -> platform router -> FastAPI app -> JSON response
                              |
                              +-> /health
                              +-> /version (env)
```

Keep it one process. No background workers, cache, or database.

## 4. API design

| Method | Path | Success | Error |
|---|---|---|---|
| GET | `/` | `200` service info | — |
| GET | `/health` | `200` healthy | — (no dependencies) |
| GET | `/version` | `200` version | — |

## 5. Milestones and acceptance tests

### M0.1 — Local app

- [ ] `uv run uvicorn app.main:app --reload` serves the routes.
- [ ] `curl http://127.0.0.1:8000/health` returns `200`.
- [ ] Unknown route returns JSON `404`.

### M0.2 — Tests

- [ ] `uv run pytest -q` passes.
- [ ] Tests use `TestClient` and do not require a network.
- [ ] A test asserts the unknown-route response is JSON.

### M0.3 — Deploy

- [ ] The service is reachable at a public URL.
- [ ] The platform health check points at `/health`.
- [ ] Logs show the startup and at least one request.
- [ ] `PORT` from the environment is honored.

### M0.4 — README

- [ ] Local run, test, and deploy commands are copy-pasteable.
- [ ] The deployed URL is listed.
- [ ] One screenshot or curl transcript is included.

## 6. Testing, security, deployment, performance

- Testing: route tests plus one deployment smoke test.
- Security: no secrets in Git; `.env.example` only; do not expose debug mode.
- Deployment: use the platform's buildpack or a small Dockerfile; set a health check.
- Performance: not a target; measure cold start and one request in the README.

## 7. Rubric

| Criterion | Points |
|---|---|
| Routes and JSON contract | 25 |
| Tests | 20 |
| Deployment and health check | 25 |
| README and reproducibility | 20 |
| Security hygiene | 10 |

Extension challenges:

- Add structured request logging with a request id.
- Add a `Dockerfile` and run the same image locally.
- Add a GitHub Actions workflow that runs tests on push.

## 8. Practice

Coding (time-box: 20 minutes each):

1. Add middleware that accepts or generates `X-Request-ID` and returns it on every response.
2. Add `/ready` that returns `200` only when required environment variables are set, without ever returning their values.
3. Replace the default 404 with an RFC 9457 problem-details body and a test that asserts `application/problem+json`.

Data and configuration design (time-box: 15 minutes):

4. Write a table for every environment variable: name, type, required, default, and whether it is secret. Include `PORT` and the version variable.
5. Sketch the JSON schema for `/`, `/health`, `/version`, and the error body. State which fields are stable contract and which are informational.
6. Explain why this project has no database, and name the first table you would add if `/version` needed an audit of deploys.

## 9. Chapter links

- [Chapter 02 — Git and first deployment](../02-git-and-first-deployment.md)
- [Chapter 06 — FastAPI fundamentals](../06-fastapi-fundamentals/README.md)
- [Chapter 07 — Professional FastAPI](../07-professional-fastapi/README.md)
