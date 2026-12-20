# 13.1 — Production Container Image

> **You are here:** Stage 4 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](../08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](../09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](../10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](../10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](../11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](../12-testing-code-quality/README.md) → **13 Deployment & DevOps** → [14 Observability](../14-observability/README.md)
>
> **Roadmap reference:** [Part 13 — Deployment and DevOps](../../archive/Python-Backend-Engineering-90-Days.md#part-13-deployment-and-devops)
>
> **Tier:** 🟢 Core + 🟡 Professional · **Time:** 14–18 hours · **Core prerequisites:** `02`, `02a`, `05`–`09`, and the Core path of `12`. **Professional extension prerequisites:** `10`, `10a`, `11`, and the Professional testing labs in `12`.

## What you will build

The Core path uses the Task API from Chapters 05–09 and the Core testing practices from Chapter 12 to make a small service safe to **ship**. The Professional extension adds deployment for queues, real-time connections, and integrations from Chapters 10, 10a, and 11:

1. **A production image** — a multi-stage Docker build with a lockfile, a non-root user, a health check, and no build tools in the runtime layer.
2. **A deployable stack** — API, worker, PostgreSQL, Redis, and Nginx behind HTTPS, with health-gated startup and a one-shot migration job.
3. **A CI/CD pipeline** — the same checks you run locally, an image build pushed to a registry, a migration step, and a deploy that can be rolled back.
4. **Zero-downtime database changes** — expand/contract migrations, backfills, and the deploy order that keeps old and new code compatible.
5. **Safe releases** — graceful shutdown on `SIGTERM`, readiness that removes an instance before it dies, feature flags, rolling updates, and a blue-green switch.
6. **One concrete cloud path** — Docker deploy to Render with managed PostgreSQL; plus orientation on IAM, VPC, object storage, and cost so the concepts transfer.

```text
task-api/
├── Dockerfile                         # NEW: multi-stage build
├── .dockerignore                      # NEW
├── compose.prod.yaml                  # NEW: api, worker, nginx, db, redis
├── deploy/
│   ├── nginx.conf                     # NEW: TLS + proxy + WebSocket upgrade
│   ├── migrate.sh                     # NEW: one-shot migration runner
│   └── render.yaml                    # NEW: blueprint for the concrete path
├── .github/workflows/
│   └── release.yml                    # NEW: test -> build -> push -> deploy
└── scripts/
    └── backfill_priority.py           # NEW: batched backfill
```

By the end you will:

- Build an image that runs as a non-root user and contains only runtime files.
- Explain why the API listens on `0.0.0.0`, not `127.0.0.1`, inside a container.
- Put Nginx in front of the app, terminate TLS, and proxy WebSocket upgrades without breaking them.
- Run migrations **once**, before new replicas start, without two deploys racing each other.
- Add a nullable column, backfill it, and only later make it required — with no downtime.
- Drain in-flight requests when a container receives `SIGTERM`.
- Roll out a change with a feature flag, a rolling update, or a blue-green switch, and roll back.
- Name the cost, security, and configuration differences between local Compose and a managed platform.

## Why it matters

Think of a restaurant.

- **The Dockerfile** is the recipe plus a sealed ingredient box: the kitchen can reproduce the dish anywhere, without "but it worked on my laptop".
- **The CI pipeline** is the kitchen line: every plate passes the same checks before it leaves, and a failed check stops the line.
- **The migration** is changing the menu while customers are eating. You add the new dish first, teach the kitchen, then remove the old one — never rip the menu out from under a full dining room.
- **Graceful shutdown** is a waiter finishing the order they already took instead of dropping the tray when their shift ends.
- **Blue-green** is opening a second identical dining room, testing it, then walking guests over; if the new room smells of paint, you walk them back.
- **Observability**, next chapter, is the manager watching service, wait times, and complaints instead of asking "is it busy?"

Deployment is where all the invisible assumptions become visible: the missing environment variable, the file written to a read-only layer, the migration that took a lock for four seconds, the WebSocket that dies at the proxy, the new container killed mid-request. A good deployment does not eliminate these; it makes them **small, reversible, and observable**.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Image** | A read-only filesystem snapshot plus startup metadata | `task-api:sha-abc1234` |
| **Container** | A running process from an image | one API replica |
| **Layer** | A cached filesystem diff in an image | `COPY pyproject.toml` |
| **Multi-stage build** | Build in one image, copy artifacts into a smaller one | builder → runtime |
| **Registry** | A store for images | GHCR, Docker Hub, ECR |
| **Tag** | A name for an image version | `sha-abc1234` |
| **Digest** | A content hash that never changes | `@sha256:...` |
| **Non-root user** | A container process without root privileges | `USER app` |
| **Health check** | A command that says the container is alive | `python -c "..."` |
| **Readiness** | Whether an instance should receive traffic | DB reachable |
| **Liveness** | Whether the process must be restarted | event loop stuck |
| **Reverse proxy** | A server that forwards requests to your app | Nginx |
| **TLS termination** | Decrypting HTTPS at the edge | Nginx holds the cert |
| **`SIGTERM`** | "Please stop" signal; finish current work | container stop |
| **Grace period** | Time allowed to finish after `SIGTERM` | 30 seconds |
| **Rolling deploy** | Replace instances a few at a time | 1 of 3, then next |
| **Blue-green** | Two environments; switch traffic atomically | blue → green |
| **Canary** | Send a small share of traffic to the new version | 5% |
| **Feature flag** | Runtime switch for unfinished or risky code | `EXPORT_V2=true` |
| **Expand/contract** | Add compatible schema first, remove old last | add `priority` |
| **Backfill** | Populate new columns for existing rows | batched `UPDATE` |
| **Lock timeout** | Fail instead of waiting forever on a lock | `lock_timeout=3s` |
| **`CREATE INDEX CONCURRENTLY`** | Build an index without blocking writes | large tables |
| **Idempotent migration** | Safe to run twice | guarded `IF NOT EXISTS` |
| **Pre-stop hook** | Runs before the process is signalled | wait for LB removal |
| **Secret** | A credential injected at runtime | DB password |
| **Immutable infrastructure** | Replace, do not patch, running hosts | new image per deploy |
| **Blue-green switch** | Point the proxy at the other stack | upstream change |
| **Smoke test** | A few checks against a deployment | health + login |
| **RTO / RPO** | Recovery time / data-loss window | 15 min / 5 min |

## Before you start

Use the `task-api` project from Chapters 05–12. The application version is **1.5.0** and exposes `GET /api/v1/health`, which checks the database.

Environment for the chapter: Windows, uv 0.12.7, Python 3.13.7, Git 2.50.1, Docker 29.8.2 (installed; the daemon was **not running** during authoring). Cloud and CI steps could not be executed here, so every container, registry, HTTPS, and cloud run below is labeled **NOT YET RUN**; the configuration is written against the versions named in each section.

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
uv --version
docker --version
git --version
```

Production work belongs on Linux. On Windows, run the container commands in **WSL2 (Bash)**, where Docker and Nginx behave as they do on a server. PowerShell can build images if Docker Desktop is running, but Compose bind mounts and file permissions differ; use WSL2 for the chapters that change ownership.

**Checkpoint before you continue:** the suite from Chapter 12 passes (`uv run pytest -q -m "not e2e"`) and `uv run alembic check` is clean.

---

## Part A — 🟢 A production image

### A.1 Why a single-stage image is not production-ready

A naive Dockerfile installs build tools, tests, and caches into the runtime image. That image is large, has a bigger attack surface, and can behave differently because it carries state you did not intend. A production image should contain:

- the interpreter and **runtime dependencies only**,
- your application code,
- a non-root user,
- a health check,
- a single, explicit start command.

Everything else is build-time.

### A.2 The multi-stage Dockerfile

```dockerfile
# FILE: Dockerfile
# syntax=docker/dockerfile:1

FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.12.7 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Dependency layer: changes only when the lockfile changes.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Application layer.
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
COPY scripts ./scripts
RUN uv sync --frozen --no-dev

FROM python:3.12-slim AS runtime
RUN groupadd --system app && useradd --system --gid app --create-home app

WORKDIR /app
COPY --from=builder --chown=app:app /app /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER app
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

What each choice buys:

| Choice | Why |
|---|---|
| `python:3.12-slim` | matches `requires-python = ">=3.12"`; small and maintained |
| `uv sync --frozen --no-dev` | lockfile is authoritative; tests and linters stay out of runtime |
| copy `pyproject.toml`/`uv.lock` first | dependency layer is cached until the lock changes |
| `--no-install-project` in the first sync | installs deps before app code exists, then the second sync completes |
| `UV_COMPILE_BYTECODE=1` | faster cold start; no `.pyc` writes at runtime (`PYTHONDONTWRITEBYTECODE=1`) |
| non-root `app` user | a compromised process does not own the container |
| `HEALTHCHECK` with Python | `curl` is not in `slim`; do not install a package just to check health |
| `--host 0.0.0.0` | a process bound to `127.0.0.1` is unreachable from outside the container |

### A.3 `.dockerignore`

```text
# FILE: .dockerignore
.git
.github
.venv
__pycache__
*.py[cod]
.pytest_cache
.mypy_cache
.ruff_cache
.coverage
htmlcov
tests
var
tmp
*.md
.env
.env.*
!.env.example
```

`tests` and caches are excluded from the **build context**, not just the final image. That makes the build faster and prevents secrets in `.env` from being copied by an accidental `COPY . .`.

### A.4 Build and inspect

```bash
# RUN IN: WSL2 (Bash) or any shell with Docker running
docker build -t task-api:local .
docker images task-api:local
```

**NOT YET RUN** in the authoring environment (Docker daemon unavailable). Expected shape: a `task-api` image whose size is a few hundred MB, not multi-GB. If your image is over 1 GB, you are probably on a single stage or copying `.venv`.

```bash
# RUN IN: Any shell with Docker running
docker run --rm -p 8000:8000 --env-file .env task-api:local
```

Pin the image in CI by **digest** for the base images if you need reproducibility; a tag like `python:3.12-slim` moves. At minimum, rebuild on a schedule so base-image security patches reach you.

### A.5 🟡 Container security defaults

- **Non-root.** Set `USER` and make mounted volumes writable by that UID (A.8 trap).
- **Read-only root filesystem** where possible: `read_only: true` plus a writable `tmpfs` for `/tmp` and a volume for uploads.
- **No secrets in the image.** Inject at runtime; `/proc/1/environ` is readable to a process in the container.
- **Minimal base, pinned versions.** Scan the image in CI (`trivy image`, `grype`), and fail on critical fixable findings.
- **Drop capabilities** and avoid `--privileged`; never mount `docker.sock` into an app container.
- **Resource limits.** Without CPU/memory limits one container can starve the host; with limits, OOM behaviour is predictable.
- **One process per container.** Run the worker as its own service so it restarts and scales independently.

### A.6 Checkpoint

- [ ] The image builds from the lockfile with `--frozen`.
- [ ] The runtime stage has no build tools and runs as a non-root user.
- [ ] The health check uses a tool that exists in the image.
- [ ] `.dockerignore` excludes secrets, VCS, tests, and caches.

> **Optional:** the production image above is the deployment-side container. For its development-side twin — a reproducible contributor environment defined in `.devcontainer/devcontainer.json` — see the optional [Dev Containers](../optional/dev-containers.md) tutorial. It covers features, forwarded ports, mounts, and lifecycle hooks without repeating this deployment build.

---
