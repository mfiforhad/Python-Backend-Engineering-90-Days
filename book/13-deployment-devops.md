# 13 — Deployment & DevOps

> **You are here:** Stage 4 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals/README.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](07-professional-fastapi/README.md) → [08 Auth, Authorization & Security](08-auth-authorization-security/README.md) → [09 Async Python & Concurrency](09-async-python-concurrency/README.md) → [10 Caching, Jobs & Messaging](10-caching-jobs-messaging/README.md) → [10a Real-time: WebSockets & SSE](10a-realtime-websockets-sse.md) → [11 Files, Email, Integrations & Search](11-files-email-integrations-search/README.md) → [12 Testing & Code Quality](12-testing-code-quality/README.md) → **13 Deployment & DevOps** → 14 Observability
>
> **Roadmap reference:** [Part 13 — Deployment and DevOps](../archive/Python-Backend-Engineering-90-Days.md#part-13-deployment-and-devops)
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

> **Optional:** the production image above is the deployment-side container. For its development-side twin — a reproducible contributor environment defined in `.devcontainer/devcontainer.json` — see the optional [Dev Containers](optional/dev-containers.md) tutorial. It covers features, forwarded ports, mounts, and lifecycle hooks without repeating this deployment build.

---

## Part B — 🟢 A deployable stack

### B.1 Compose is not production, but it is the same shape

Local Compose and production Compose differ in secrets, volumes, replicas, and TLS termination, not in the service graph. Build the graph once:

```mermaid
flowchart LR
    U[Browser] --> N[Nginx :443]
    N --> A[API :8000]
    A --> D[(PostgreSQL)]
    A --> R[(Redis)]
    W[Worker] --> D
    W --> R
    M[Migrate job] --> D
```

*Caption: Nginx is the only public entry point; the API and worker are private; the migrate job runs once before new API replicas start.*

### B.2 The stack file

```yaml
# FILE: compose.prod.yaml
name: taskapi-prod

services:
  db:
    image: postgres:19
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-app}
      POSTGRES_USER: ${POSTGRES_USER:-app}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?set POSTGRES_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 20
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redisdata:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 20
    restart: unless-stopped

  api:
    build: .
    image: ${IMAGE:-task-api:prod}
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://${POSTGRES_USER:-app}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB:-app}
      REDIS_URL: redis://redis:6379/0
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    expose: ["8000"]
    stop_grace_period: 30s
    restart: unless-stopped

  worker:
    build: .
    image: ${IMAGE:-task-api:prod}
    command: ["python", "-m", "app.worker"]
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://${POSTGRES_USER:-app}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB:-app}
      REDIS_URL: redis://redis:6379/0
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    stop_grace_period: 60s
    restart: unless-stopped

  nginx:
    image: nginx:1.27-alpine
    ports: ["80:80", "443:443"]
    volumes:
      - ./deploy/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./deploy/certs:/etc/nginx/certs:ro
    depends_on: [api]
    restart: unless-stopped

  migrate:
    build: .
    image: ${IMAGE:-task-api:prod}
    command: ["alembic", "upgrade", "head"]
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://${POSTGRES_USER:-app}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB:-app}
    depends_on:
      db:
        condition: service_healthy
    profiles: ["tools"]

volumes:
  pgdata:
  redisdata:
```

Notes that matter in production:

- **`migrate` is a one-shot service with a profile**, so a normal `up` does not run it forever. Run it explicitly before deploying new API replicas.
- **`env_file` plus explicit `environment`**: the URL override points at the Compose service name `db`, not `localhost`. A URL copied from your laptop is the most common deploy failure.
- **`stop_grace_period`** is longer for the worker because a job may still be running.
- **No `ports` on `api`**: only Nginx is public.

```bash
# RUN IN: WSL2 (Bash)
docker compose -f compose.prod.yaml up -d db redis
docker compose -f compose.prod.yaml run --rm migrate
docker compose -f compose.prod.yaml up -d api worker nginx
docker compose -f compose.prod.yaml ps
```

**NOT YET RUN** (Docker daemon unavailable). Expected: `db`/`redis` healthy, the migrate job exits `0`, and API/worker/nginx are `running`.

### B.3 Config is not code

Every environment-specific value comes from the environment: database URL, Redis URL, JWT secret, storage bucket, SMTP host, log level. Twelve-factor configuration means the **same image** runs in staging and production; only injected values differ.

Rules:

1. `.env` is local only; `.env.example` documents every key with a fake value.
2. Production secrets live in the platform's secret store, not in Git, not in an image layer, not in a Compose file committed to the repo.
3. Validate settings at startup (Chapter 07 already uses Pydantic settings). A missing secret should fail fast, not at the first request.
4. Namespace by environment: `taskapi-prod` and `taskapi-staging` must not share a database or bucket.

### B.4 Checkpoint

- [ ] The stack has one public entry point and private app services.
- [ ] Migrations run once, before new replicas.
- [ ] Container URLs use service names, not `localhost`.
- [ ] Configuration is injected, not baked into the image.

---

## Part C — 🟢 Nginx, HTTPS, and the hard edges

### C.1 Why a reverse proxy

Nginx (or Caddy, Traefik, or a cloud load balancer) gives you TLS in one place, request limits, timeouts, compression, and a stable public entry point while the app stays private. It also terminates WebSocket upgrades cleanly if configured correctly.

### C.2 The configuration

```nginx
# FILE: deploy/nginx.conf
worker_processes auto;

events { worker_connections 1024; }

http {
  include /etc/nginx/mime.types;
  default_type application/octet-stream;
  sendfile on;
  server_tokens off;

  map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
  }

  upstream api {
    server api:8000;
    keepalive 32;
  }

  server {
    listen 80;
    server_name _;
    return 301 https://$host$request_uri;
  }

  server {
    listen 443 ssl;
    http2 on;
    server_name _;

    ssl_certificate     /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;

    client_max_body_size 10m;
    proxy_read_timeout 60s;
    proxy_send_timeout 60s;

    location / {
      proxy_pass http://api;
      proxy_http_version 1.1;
      proxy_set_header Host $host;
      proxy_set_header X-Real-IP $remote_addr;
      proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
      proxy_set_header X-Forwarded-Proto $scheme;
      proxy_set_header Upgrade $http_upgrade;
      proxy_set_header Connection $connection_upgrade;
      proxy_request_buffering off;
    }

    location = /healthz {
      proxy_pass http://api/api/v1/health;
      access_log off;
    }
  }
}
```

The lines that cause real incidents:

- **`proxy_http_version 1.1` + `Upgrade`/`Connection` map** for WebSockets. Without them the handshake fails with a `400` or the connection closes immediately after `101`.
- **`client_max_body_size`** must be at least your upload limit, or Nginx returns `413` before FastAPI sees the file. Chapter 11's limit is enforced in the app; the proxy must allow it.
- **`proxy_request_buffering off`** streams uploads instead of buffering a large body to disk first.
- **Timeouts** should be slightly longer than the slowest legitimate request. A report export that takes 90 seconds needs an async job, not a forever timeout.
- **`X-Forwarded-For` / `X-Forwarded-Proto`** let the app log the real client and build correct absolute URLs. Trust them only from your proxy.

### C.3 TLS

For a real domain, use Let's Encrypt with Certbot or a platform-managed certificate:

```bash
# RUN IN: WSL2 (Bash), on the server
sudo certbot --nginx -d api.example.com
sudo certbot renew --dry-run
```

**NOT YET RUN.** For local practice, a self-signed certificate is enough to test the proxy:

```bash
# RUN IN: WSL2 (Bash) with openssl
mkdir -p deploy/certs
openssl req -x509 -nodes -newkey rsa:2048 -days 30 \
  -keyout deploy/certs/privkey.pem \
  -out deploy/certs/fullchain.pem \
  -subj "/CN=localhost"
```

**NOT YET RUN.** Browsers will warn on a self-signed certificate; that is expected locally. Never ship a self-signed certificate to users, and never commit a private key.

### C.4 Validate before deploying

```bash
# RUN IN: WSL2 (Bash)
docker compose -f compose.prod.yaml run --rm nginx nginx -t
```

**NOT YET RUN.** `nginx -t` parses the configuration and checks certificate paths; it catches syntax errors and missing files before the proxy takes traffic.

### C.5 Checkpoint

- [ ] HTTPS redirects from port 80.
- [ ] WebSocket upgrades pass through the proxy.
- [ ] The upload limit matches the app's limit.
- [ ] `nginx -t` passes and the key is not committed.

---

## Part D — 🟢 CI/CD from test to deploy

### D.1 The pipeline shape

```mermaid
flowchart LR
    P[Push / PR] --> T[Lint + types + tests]
    T --> B[Build image]
    B --> S[Scan image]
    S --> R[Push to registry]
    R --> M[Run migrations]
    M --> D[Deploy + smoke test]
    D -->|fail| RB[Rollback to previous image]
```

*Caption: tests gate the build; the image is immutable; migrations run once before new replicas; a failed smoke test rolls back to the previous tag.*

### D.2 The workflow

```yaml
# FILE: .github/workflows/release.yml
name: release

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  packages: write

env:
  IMAGE: ghcr.io/${{ github.repository }}/task-api

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      db:
        image: postgres:19
        env:
          POSTGRES_DB: app_test
          POSTGRES_USER: app
          POSTGRES_PASSWORD: app
        ports: ["5433:5432"]
        options: >-
          --health-cmd "pg_isready -U app -d app_test"
          --health-interval 5s --health-timeout 3s --health-retries 20
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 5s --health-timeout 3s --health-retries 20
    env:
      DATABASE_URL: postgresql+psycopg://app:app@localhost:5433/app_test
      TEST_DATABASE_URL: postgresql+psycopg://app:app@localhost:5433/app_test
      REDIS_URL: redis://localhost:6379/0
      JWT_SECRET: ci-throwaway-secret
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: uv sync --frozen
      - run: uv run ruff check app tests
      - run: uv run mypy app
      - run: uv run alembic upgrade head
      - run: uv run pytest -q -m "not e2e"

  image:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - uses: docker/build-push-action@v6
        with:
          context: .
          push: true
          tags: |
            ${{ env.IMAGE }}:sha-${{ github.sha }}
            ${{ env.IMAGE }}:latest
          cache-from: type=gha
          cache-to: type=gha,mode=max

  deploy:
    needs: image
    runs-on: ubuntu-latest
    environment: production
    steps:
      - name: Trigger platform deploy
        run: |
          curl -fsS -X POST "$DEPLOY_HOOK" \
            -H "Authorization: Bearer $DEPLOY_TOKEN" \
            -d "image=${IMAGE}:sha-${GITHUB_SHA}"
        env:
          DEPLOY_HOOK: ${{ secrets.DEPLOY_HOOK }}
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
      - name: Smoke test
        run: |
          for i in $(seq 1 30); do
            if curl -fsS "$BASE_URL/api/v1/health"; then exit 0; fi
            sleep 5
          done
          exit 1
        env:
          BASE_URL: ${{ secrets.BASE_URL }}
```

**NOT YET RUN** (no GitHub runner or registry access during authoring). Notes:

- **`permissions: packages: write`** is required to push to GHCR; keep `contents: read`.
- **The image tag is the commit SHA**, not `latest` only. You cannot roll back to a tag that moves.
- **`needs:`** encodes the gate: a failing test never produces a deployable image.
- **`environment: production`** lets you require manual approval and scope secrets.
- **The smoke test polls** because a platform returns success before the new instance is ready; it fails the job if health never comes up.
- **Secrets** (`DEPLOY_HOOK`, `DEPLOY_TOKEN`, `BASE_URL`) belong to the environment, never the repository README.

### D.3 The migration step

Run migrations **once per release**, before new application replicas take traffic:

```bash
# RUN IN: Any shell with access to the target database
alembic upgrade head
```

In Compose, that is `docker compose run --rm migrate`. On a platform, it is a **pre-deploy command** or a one-off job. Never run migrations from every API replica's startup; concurrent `alembic upgrade` attempts race on the version table and can deadlock.

For safety, wrap the migration in timeouts so a bad lock fails fast instead of blocking the deploy:

```sql
-- RUN IN: psql (set per session, or in the migration)
SET lock_timeout = '3s';
SET statement_timeout = '60s';
```

**NOT YET RUN** as a production drill. A long `ALTER TABLE` that waits behind an open transaction can stall writes; fail the deploy and investigate rather than waiting indefinitely.

### D.4 Makefile/Taskfile in the pipeline

Chapter 02 introduced one-command workflows. Keep them in CI too, so local and CI run the same thing:

```makefile
# FILE: Makefile (added in Chapter 02)
.PHONY: check migrate deploy

check:
	uv run ruff check app tests
	uv run ruff format --check app tests
	uv run mypy app
	uv run pytest -q -m "not e2e"

migrate:
	uv run alembic upgrade head

deploy:
	docker compose -f compose.prod.yaml up -d --build
```

Then the workflow calls `make check` and `make migrate` instead of duplicating flags. A pipeline that drifts from the local command is a pipeline developers stop trusting.

### D.5 Checkpoint

- [ ] Tests gate the image build.
- [ ] The image is tagged with an immutable SHA.
- [ ] Migrations run once, before replicas, with timeouts.
- [ ] A smoke test decides success, and a rollback path exists.

---

## Part E — 🟡 Zero-downtime migrations

### E.1 The compatibility rule

During a rolling deploy, **old and new code run at the same time**. A schema change is safe only if both versions can run against it. That gives one rule:

> Add first, switch later, remove last. Never break the running version.

### E.2 Expand/contract in three releases

Suppose you add `tasks.priority`.

**Release 1 — expand.** Add a nullable column. Old code ignores it; new code writes it.

```python
# FILE: migrations/versions/xxxx_add_priority.py
from alembic import op
import sqlalchemy as sa

revision = "xxxx_add_priority"
down_revision = "4f2a9c7e1b55"

def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("priority", sa.String(length=20), nullable=True),
    )

def downgrade() -> None:
    op.drop_column("tasks", "priority")
```

Deploy order: **migrate, then deploy code** that can read and write `priority` with a default of `"normal"`.

**Release 2 — backfill, then contract.** Backfill existing rows in batches while the app runs:

```python
# FILE: scripts/backfill_priority.py
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

BATCH = 1000


async def main(database_url: str) -> None:
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        while True:
            result = await conn.execute(
                text(
                    "UPDATE tasks SET priority = 'normal' "
                    "WHERE id IN ("
                    "  SELECT id FROM tasks WHERE priority IS NULL LIMIT :n"
                    ")"
                ),
                {"n": BATCH},
            )
            if result.rowcount == 0:
                break
    await engine.dispose()


if __name__ == "__main__":
    import os

    asyncio.run(main(os.environ["DATABASE_URL"]))
```

Only after every row is backfilled and the new code has been live long enough that no old replica remains do you:

```python
op.alter_column("tasks", "priority", nullable=False, server_default="normal")
op.create_index(
    "ix_tasks_priority",
    "tasks",
    ["priority"],
    postgresql_concurrently=True,
)
```

**Release 3 — contract.** Drop the old unused column or default when you are certain nothing reads it.

Never do in one release: rename a column (old code breaks), change a type in place, add `NOT NULL` without a default/backfill, or build a large index under a write lock.

### E.3 Lock-safe index builds

`CREATE INDEX` takes a `SHARE` lock that blocks writes for the duration. On a large table, use:

```sql
-- RUN IN: psql
CREATE INDEX CONCURRENTLY ix_tasks_priority ON tasks (priority);
```

`CONCURRENTLY` cannot run inside a transaction. In Alembic, use an autocommit block:

```python
with op.get_context().autocommit_block():
    op.create_index(
        "ix_tasks_priority", "tasks", ["priority"],
        postgresql_concurrently=True,
    )
```

If it fails, it leaves an **invalid** index; drop and retry. Check with:

```sql
-- RUN IN: psql
SELECT indexrelid::regclass, indisvalid
FROM pg_index
WHERE indexrelid = 'ix_tasks_priority'::regclass;
```

### E.4 Deploy order

```mermaid
sequenceDiagram
    participant CI
    participant DB
    participant Old as Old replicas
    participant New as New replicas
    CI->>DB: expand migration (compatible)
    CI->>New: start replicas, wait for readiness
    New->>DB: read/write new column
    CI->>Old: drain and stop (graceful)
    Note over CI: later release: backfill + contract
```

*Caption: the expand migration lands before any new code; old replicas keep working because the change is backward compatible.*

### E.5 Checkpoint

- [ ] The expand migration is backward compatible.
- [ ] Backfills are batched and resumable.
- [ ] `NOT NULL` and large indexes come after backfill.
- [ ] Old and new code can run together during the rollout.

---

## Part F — 🟡 Graceful shutdown, readiness, and safe releases

### F.1 What happens on deploy

When a platform replaces a container it sends `SIGTERM`, waits for a grace period, then sends `SIGKILL`. If your process ignores `SIGTERM`, in-flight requests are cut off; if readiness never flips, traffic keeps arriving during shutdown.

The sequence you want:

1. Load balancer removes the instance from rotation (**pre-stop**).
2. The process receives `SIGTERM`.
3. Uvicorn stops accepting new connections.
4. In-flight requests finish (within the timeout).
5. The worker stops claiming new jobs and finishes the current one.
6. The process exits `0`; after the grace period, `SIGKILL` is a bug.

### F.2 Uvicorn and the worker

Uvicorn handles `SIGTERM` and waits for active requests up to its shutdown timeout:

```bash
# RUN IN: Any shell (inside the container)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --timeout-graceful-shutdown 20
```

The worker loop (Chapter 10) checks a stop flag between jobs:

```python
# FILE: app/worker.py (shape already in the lab)
stop = asyncio.Event()

# signal handler sets stop, then the loop finishes the current job and exits
```

Rules:

- **Grace period > request timeout.** If a request may take 20 seconds, allow 30.
- **The worker's grace is longer** than the API's, because a job may be mid-payment.
- **Do not kill a worker mid-external-call.** Finish or let the lease expire and leave the job retryable.
- **On Windows**, `SIGTERM` semantics differ; test graceful shutdown in WSL2/Linux, which is what production runs.

### F.3 Readiness checks that actually protect

Two endpoints with different jobs:

| Check | Question | Failure action |
|---|---|---|
| **Liveness** | Is the process alive and not deadlocked? | restart container |
| **Readiness** | Can this instance serve traffic now? | remove from load balancer |

Do **not** put the database in the liveness check. A brief database blip would restart every healthy container at once — a restart storm on top of an outage. Liveness should be shallow; readiness may check dependencies.

The lab's `/api/v1/health` checks the database, so use it for **readiness** and smoke tests, and add a shallow `/livez` if your platform distinguishes them:

```python
# FILE: app/api/v1/health.py (addition)
@router.get("/livez", include_in_schema=False)
async def livez() -> dict[str, str]:
    return {"status": "ok"}
```

### F.4 Feature flags

Ship code dark, turn it on deliberately:

```python
# FILE: app/core/config.py (addition)
export_v2_enabled: bool = False
```

```python
# FILE: app/api/v1/tasks.py (usage)
if settings.export_v2_enabled:
    return export_v2(...)
return export_v1(...)
```

Flag rules:

- **Default off** for risky work; opt in per environment.
- **Kill switch first**: the flag must be able to turn the feature off without a deploy.
- **One owner and an expiry date.** A flag that lives forever is a second code path nobody tests.
- **Never a security boundary.** Authorization is enforced in code, not by whether a flag is on.

### F.5 Rolling vs blue-green vs canary

| Strategy | How | Strength | Cost |
|---|---|---|---|
| **Rolling** | Replace instances a few at a time behind a load balancer | simple, no double capacity | mixed versions during rollout |
| **Blue-green** | Run two full stacks; switch the proxy | instant switch and rollback | double capacity; DB must be compatible |
| **Canary** | Send a small share of traffic to the new version | limits blast radius | needs traffic splitting and good metrics |

All three depend on Chapter 12's tests, the expand/contract rule, and readiness. A blue-green switch with an incompatible schema is just a faster way to take everything down.

### F.6 Rollback

Rollback is a deploy of the **previous image tag**, not `git revert` on the server. Keep:

- the last known-good image **digest**,
- the previous configuration and secrets,
- a tested rollback command,
- a note on whether the migration is reversible. If it is not, roll forward with a fix.

Practice the rollback before you need it. An untested rollback is a hope.

### F.7 Checkpoint

- [ ] `SIGTERM` finishes in-flight work within the grace period.
- [ ] Liveness is shallow; readiness reflects the ability to serve.
- [ ] Feature flags default off and can be killed without a deploy.
- [ ] You can name the rollback image and command.

---

## Part G — 🟡 One concrete cloud path (Render)

The course deployed the Hello API to Render in Chapter 02. Use the same account for the Task API; the steps transfer to any container platform.

### G.1 Deploy the image

1. Create a **Web Service** from the repository.
2. Choose **Docker** as the environment (Render builds the `Dockerfile`) or deploy a prebuilt image from GHCR.
3. Set the health check path to `/api/v1/health`.
4. Set the start command to the image `CMD` (do not override it with a shell string that loses `exec`).
5. Add environment variables (or a secret group) for `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`, `STORAGE_BUCKET`, `SMTP_URL`.
6. Create a **managed PostgreSQL** instance and copy its **internal** connection URL; the public URL adds latency and exposure.
7. Add a **pre-deploy command** (`alembic upgrade head`) or a one-off job so migrations run once per release.
8. Configure **auto-deploy on the tracked branch**; Render performs a rolling replacement.

A minimal blueprint:

```yaml
# FILE: deploy/render.yaml
services:
  - type: web
    name: task-api
    runtime: docker
    plan: starter
    healthCheckPath: /api/v1/health
    autoDeploy: true
    preDeployCommand: "alembic upgrade head"
    envVars:
      - key: ENVIRONMENT
        value: production
      - key: DATABASE_URL
        fromDatabase:
          name: task-api-db
          property: connectionString
      - key: JWT_SECRET
        generateValue: true

  - type: worker
    name: task-api-worker
    runtime: docker
    plan: starter
    dockerCommand: "python -m app.worker"
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: task-api-db
          property: connectionString
      - key: REDIS_URL
        sync: false

databases:
  - name: task-api-db
    plan: basic-256mb
    postgresMajorVersion: "19"
```

**NOT YET RUN** (no cloud account session during authoring, and provider plans/limits change). Check the current plan names and free-tier behaviour before copying; a free web service often sleeps, which makes the first request slow and the health check fail if it is too strict.

### G.2 Smoke test after deploy

```bash
# RUN IN: Any shell
curl -fsS https://<your-service>.onrender.com/api/v1/health
```

**NOT YET RUN.** `curl` is available in Git Bash/WSL2 and PowerShell (`curl.exe`; the PowerShell `curl` alias is a different command — see Chapter 00). Expected: `{"status":"ok"}` or the lab's health payload with a version.

### G.3 Cloud concepts that transfer

| Concept | What it means | Where you meet it |
|---|---|---|
| **IAM** | Identities and least-privilege permissions | deploy role, CI token, app role |
| **VPC** | A private network boundary | database not publicly reachable |
| **Subnets** | Public vs private address ranges | app in private, LB in public |
| **Managed PostgreSQL** | A database you do not patch or back up by hand | Render/RDS/Cloud SQL |
| **Object storage** | Durable blobs with lifecycle rules | S3/GCS/R2 |
| **Secret manager** | Encrypted, injected credentials | platform secrets, Vault |
| **Region** | Physical location; affects latency and law | choose near users/data |
| **Cost** | Egress, storage, always-on instances, support | read the bill, set budgets |

🟡 For a deeper AWS-shaped path, the concepts are: an ECS/Fargate service behind an ALB in private subnets, RDS PostgreSQL in the same VPC, an S3 bucket with a least-privilege task role, and secrets in Secrets Manager. Terraform can define all of it; see the planned optional `book/optional/cloud-terraform-and-iac.md` chapter. Do not run this for the first time in production.

### G.4 Cost awareness

- **Egress** usually costs more than compute for file-heavy APIs. Use pre-signed URLs and a CDN.
- **Always-on instances** cost more than sleeping free tiers but remove cold starts; match the plan to the SLA.
- **Managed databases** charge for storage, backups, and high availability. A replica doubles the database line item.
- **Logs and metrics** have a retention cost. Sample what you do not query.
- **Set a budget alert** before the first surprise invoice.

### G.5 Checkpoint

- [ ] The service deploys from the image, not a hand-configured server.
- [ ] Migrations run once as a pre-deploy step.
- [ ] The database is private and the app uses the internal URL.
- [ ] The smoke test checks health through the public entry point.
- [ ] You know the monthly cost shape and where to set a budget.

---

## Part H — Failure drills

Run these deliberately; each should degrade safely.

| Drill | Inject | Expected behaviour |
|---|---|---|
| New image is bad | deploy a commit that fails health | only if the platform's configured health-check rollback behavior is enabled; otherwise the release fails and an operator must redeploy the previous image |
| Migration holds a lock | open a long transaction, then migrate | `lock_timeout` fails the deploy instead of hanging |
| Instance killed mid-request | `docker kill -s SIGTERM api` during a slow request | request finishes; no 502 for in-flight work |
| Database down | stop `db` | readiness fails, traffic leaves the API, health reports unhealthy, no restart storm |
| Redis down | stop `redis` | cache/rate-limit degrade per Chapter 10; login lockout falls back or fails closed |
| Proxy misconfigured | remove the `Upgrade` headers | WebSocket handshake fails; HTTP still works |
| Upload over the proxy limit | upload 12 MB with a 10 MB `client_max_body_size` | `413` from Nginx before the app |
| Rollback | redeploy the previous known-good image digest/SHA through the documented release procedure | service returns to previous behavior only if the platform supports the action and the database schema remains backward-compatible |
| Secret missing | remove `JWT_SECRET` | startup fails fast with a clear error, not a silent insecure default |

Record the result in `PROGRESS.md`; an untested drill is a story. The sample workflow's failing smoke-test step only fails the job; it does not itself roll back a deployment. The operator/platform rollback action must be a separately configured step and verified on the chosen platform.

---

## When to use / when not to

**Use Docker in production when:**
- you want the same artifact in every environment, or
- your platform runs containers (most do).

**Use Nginx when:**
- you need TLS, WebSocket proxying, upload limits, or a stable entry point.

**Use Kubernetes when:**
- you have multiple services, teams, and a platform team that can operate it. Awareness is enough for now; see the optional chapter.

**Use blue-green when:**
- a bad release is expensive and you can afford double capacity.

**Use a feature flag when:**
- you want to ship dark, roll out gradually, or kill a feature without a deploy.

**Use a dev container when:**
- contributors need an identical toolchain and you are tired of "works on my machine" setup docs; see the optional [Dev Containers](optional/dev-containers.md) tutorial. It is a development aid, not a production deployment substitute.

**Do not:**
- run migrations from every replica's startup;
- bake secrets into an image;
- use `latest` as the only tag;
- restart on a database blip (liveness checking the DB);
- rename or retype a column during a rolling deploy;
- run a stateful database in the same container as the API;
- deploy on Friday without a rollback plan (the day is a proxy for "without preparation").

## Production considerations

- **Immutable artifacts.** Build once, promote the same digest through staging and production.
- **Deployment frequency and batch size.** Small, frequent deploys are easier to reason about and roll back than monthly epics.
- **Configuration parity.** Staging must use the same image, engine versions, and topology shape as production.
- **Backups before destructive migrations.** Take a verified backup before a contract migration; know the restore time.
- **Resource limits.** CPU/memory limits prevent noisy neighbours; set them from observed usage, not guesses.
- **Log and metric retention.** Keep enough to debug the last incident, not so much that the bill dominates.
- **Base-image patching.** Rebuild regularly; a pinned digest without a patch cadence is frozen vulnerability.
- **Access control.** Few humans deploy by hand; CI uses a scoped token; SSH is key-only and audited.
- **Time sync.** TLS, JWTs, and webhook signatures assume clocks agree; enable NTP.
- **Disaster recovery.** Deployment is not backup. Chapter 17 covers RPO/RTO, PITR, and game days.

## Security notes

- **Never commit secrets.** `.env` is ignored; `.env.example` has placeholders; CI uses environment secrets.
- **Run as non-root**, drop capabilities, and avoid `--privileged` or a mounted Docker socket.
- **Pin and scan images.** Use a minimal base, pin versions/digests, and fail CI on critical fixable CVEs.
- **Terminate TLS at the edge** with a real certificate; redirect HTTP; set HSTS after you are sure HTTPS works everywhere.
- **Trust forwarded headers only from your proxy**; otherwise a client can spoof its IP and protocol.
- **Limit request size and rate** at the proxy as well as in the app.
- **Keep the database private.** Use security groups/VPC rules; do not expose port 5432 to the internet.
- **Separate environments.** Production credentials must never be valid in staging or on a laptop.
- **Least privilege for CI and the app.** The deploy token can deploy; the app role cannot alter schemas it does not own.
- **Audit and rotate.** Log deploys, rotate secrets on a schedule, and remove access for people who leave.
- **Failed shutdowns are a security risk too.** A container killed mid-write can leave partial state; graceful shutdown protects integrity.

## Common errors and fixes

### 1. Nginx returns `502 Bad Gateway`

**Symptom:** the proxy is up; every request returns `502`, and Nginx logs `connect() failed (111: Connection refused)`.

**Cause:** the upstream name/port is wrong (`api:8000` vs `api:80`), the app binds `127.0.0.1` instead of `0.0.0.0`, or the API crashed on startup.

**Fix:** check `docker compose ps`, then `docker compose logs api`. Confirm the start command uses `--host 0.0.0.0` and that `hostname`/`EXPOSE` match the upstream. Inside Compose, the service name resolves; from the host it does not.

### 2. WebSockets connect then immediately close

**Symptom:** the handshake returns `101`, then the socket closes; polling endpoints still work.

**Cause:** the proxy is missing `proxy_http_version 1.1`, the `Upgrade`/`Connection` headers, or a read timeout shorter than the idle socket.

**Fix:** add the `map` block and the three proxy headers from C.2, raise `proxy_read_timeout`, and keep application-level heartbeats.

### 3. The container exits immediately with `ModuleNotFoundError`

**Symptom:** the container exits `1`; logs show `No module named app`.

**Cause:** the code was copied to a different working directory, the virtualenv is not on `PATH`, or the command runs from the wrong `WORKDIR`.

**Fix:** verify `WORKDIR /app` and `ENV PATH="/app/.venv/bin:$PATH"`, run `docker run --rm -it <image> python -c "import app"`, and check that `COPY app ./app` exists.

### 4. Migrations fail with `relation ... already exists` or two heads

**Symptom:** the pre-deploy migration job fails on a fresh or existing database.

**Cause:** a non-idempotent migration, a partially applied revision, or two branches with different heads.

**Fix:** inspect `alembic current`/`alembic history`; run `alembic merge` for multiple heads; use `IF NOT EXISTS` where appropriate; restore from a backup before editing a migration that already ran in production.

### 5. Health check fails with `exec: "curl": executable file not found`

**Symptom:** the container is running but marked unhealthy.

**Cause:** `slim` images do not include `curl`, and the health check shells out to it.

**Fix:** use the Python `urllib` health check from A.2, or install a minimal HTTP client deliberately. Do not install a full toolchain to satisfy a health check.

### 6. `Permission denied` writing uploads

**Symptom:** uploads work locally and fail in the container.

**Cause:** the volume is owned by root or a different UID, but the process runs as `app`.

**Fix:** `chown` the volume to the runtime UID, or set `user:`/`fsGroup` for the platform. The same issue appears with a read-only root filesystem; mount a writable volume for files.

### 7. Deploy kills in-flight requests

**Symptom:** a rolling deploy produces a burst of `502`/`499`, or a long request fails exactly at deploy time.

**Cause:** the container is stopped before requests finish, readiness never flips, or the grace period is shorter than the request timeout.

**Fix:** increase `stop_grace_period`/termination grace, add a pre-stop delay so the load balancer removes the instance first, and make readiness fail before shutdown. Confirm uvicorn's graceful shutdown timeout.

### 8. The image is over 1 GB

**Symptom:** slow pushes, slow autoscaling, large attack surface.

**Cause:** a single-stage build that keeps compilers, pip cache, `.venv` extras, tests, or `.git`.

**Fix:** use the multi-stage Dockerfile, `uv sync --no-dev`, `.dockerignore` for VCS/tests/caches, and inspect layers with `docker history <image>`.

### 9. `alembic upgrade` hangs during deploy

**Symptom:** the migration waits indefinitely; the deploy times out.

**Cause:** an `ALTER TABLE` or `CREATE INDEX` waiting on locks held by a long transaction.

**Fix:** set `lock_timeout`/`statement_timeout`, find the blocker in `pg_stat_activity`, and use `CREATE INDEX CONCURRENTLY` for large tables. Fail and retry rather than waiting forever.

### 10. Staging works and production returns `500` on the first request

**Symptom:** deploy is healthy, but requests fail on a missing setting or wrong URL.

**Cause:** configuration drift: a secret missing in production, a `localhost` URL, or a bucket that does not exist.

**Fix:** validate settings at startup, compare env keys across environments in CI, and add a post-deploy smoke test that exercises login and one database read.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — Build a multi-stage image (time-box: 60 minutes)

Write the `Dockerfile` and `.dockerignore`, build the image, run the API, and compare the size to a naive single-stage build. Confirm the process is not root and the health check passes.

<details><summary>Hint 1 — direction</summary>
Copy the lockfile first, sync dependencies without the project, then copy the app and sync again. Use `python:3.12-slim`, not `alpine` (wheels for psycopg/asyncpg are easier on glibc). Create a system user and `USER` it.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `uv sync --frozen --no-dev --no-install-project` in the dependency layer, then `uv sync --frozen --no-dev` after copying `app/`. The health check must use `python`, not `curl`. Run `docker run --rm <image> id` to prove the UID is not 0.
</details>

<details><summary>Full solution</summary>
Use the Dockerfile from A.2 and the `.dockerignore` from A.3.

```bash
# RUN IN: WSL2 (Bash) with Docker running
docker build -t task-api:local .
docker images task-api:local
docker run --rm task-api:local id
docker run --rm -p 8000:8000 --env-file .env task-api:local
```

**Expected output:** `uid=...` non-zero for `id`; the API starts and `/api/v1/health` responds. **NOT YET RUN** here (no daemon).

**Common wrong turns:** copying `COPY . .` before dependencies (cache invalidated on every code edit), forgetting `--host 0.0.0.0`, and installing build tools in the runtime stage.
</details>

### Exercise 2 — Bring up the full stack (time-box: 60 minutes)

Create `compose.prod.yaml`, run the migrate job once, start the API and worker, and confirm only Nginx is exposed. Then stop the API and verify Nginx returns `502` rather than hanging.

<details><summary>Hint 1 — direction</summary>
Use `depends_on` with `condition: service_healthy` for `db`/`redis`. Put the migrate command behind a Compose profile. Do not publish the API port.
</details>

<details><summary>Hint 2 — specific approach</summary>
`docker compose -f compose.prod.yaml run --rm migrate` runs the one-shot job. `docker compose -f compose.prod.yaml up -d api worker nginx`. Check `docker compose ps` and `docker compose port nginx 443`.
</details>

<details><summary>Full solution</summary>
Use B.2.

```bash
# RUN IN: WSL2 (Bash)
docker compose -f compose.prod.yaml up -d db redis
docker compose -f compose.prod.yaml run --rm migrate
docker compose -f compose.prod.yaml up -d api worker nginx
docker compose -f compose.prod.yaml ps
curl -k https://localhost/api/v1/health
```

**Expected output:** the migrate job exits `0`; `curl -k` (self-signed cert) returns the health payload. **NOT YET RUN.**

**Common wrong turns:** a `DATABASE_URL` pointing at `localhost` inside the API (use `db`), publishing `api` and bypassing the proxy, and running the migration service without a profile so it never exits.
</details>

### Exercise 3 — Put Nginx in front with TLS and WebSockets (time-box: 50 minutes)

Configure the proxy from C.2. Verify HTTP redirects to HTTPS, uploads up to 10 MB pass, a 12 MB upload gets `413`, and a WebSocket connection stays open for 30 seconds.

<details><summary>Hint 1 — direction</summary>
Create a self-signed certificate for local testing. The `Upgrade`/`Connection` headers are mandatory for WebSockets. Set `client_max_body_size` above the app limit you want to test.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `curl -I http://localhost` to see the `301`, `curl -k -X POST --data-binary @large.bin` for the size check, and `websocat` or a small Python client for the socket. Run `nginx -t` first.
</details>

<details><summary>Full solution</summary>
Use C.2 and C.3.

```bash
# RUN IN: WSL2 (Bash)
openssl req -x509 -nodes -newkey rsa:2048 -days 30 \
  -keyout deploy/certs/privkey.pem -out deploy/certs/fullchain.pem \
  -subj "/CN=localhost"
docker compose -f compose.prod.yaml up -d nginx
docker compose -f compose.prod.yaml run --rm nginx nginx -t
curl -I http://localhost
```

**Expected output:** `301` to `https://`, `nginx: configuration file ... test is successful`, and a successful WebSocket `101` followed by a stable connection. **NOT YET RUN.**

**Common wrong turns:** forgetting `proxy_http_version 1.1`, setting `Connection: upgrade` unconditionally instead of using the map, and a `proxy_read_timeout` too short for idle sockets.
</details>

### Exercise 4 — A CI pipeline with a rollback tag (time-box: 60 minutes)

Add `release.yml` that runs tests, builds and pushes an image tagged with the commit SHA, and calls a deploy hook. Make the deploy job fail if the health check does not pass. Explain how you would roll back.

<details><summary>Hint 1 — direction</summary>
Use `needs:` to gate jobs, `permissions: packages: write` for GHCR, and `docker/build-push-action` with a SHA tag. The smoke test should poll, not sleep once.
</details>

<details><summary>Hint 2 — specific approach</summary>
Store `DEPLOY_HOOK`, `DEPLOY_TOKEN`, and `BASE_URL` as environment secrets. A rollback is redeploying the previous SHA tag; make sure the platform accepts an image tag as an input.
</details>

<details><summary>Full solution</summary>
Use D.2.

```bash
# RUN IN: Any shell (local check of the same commands)
uv sync --frozen
uv run ruff check app tests
uv run mypy app
uv run pytest -q -m "not e2e"
docker build -t task-api:sha-test .
```

**Expected output:** CI green through tests, an image pushed as `...:sha-<commit>`, and a smoke check that passes only when health returns `200`. **NOT YET RUN** (no runner/registry).

Rollback: deploy `...:sha-<previous-good-commit>`. If the schema is not backward compatible, roll forward with a fix instead.

**Common wrong turns:** tagging only `latest`, deploying before tests, and a smoke test that accepts any HTTP response (including `503`).
</details>

### Exercise 5 — Expand/contract migration with a backfill (time-box: 70 minutes)

Add `tasks.priority` with the three-release sequence. Prove that old code still works after the expand migration, run the backfill twice safely, and only then make the column `NOT NULL` and add a concurrent index.

<details><summary>Hint 1 — direction</summary>
Expand adds a nullable column. Deploy code that writes a default and reads with a fallback. Backfill in batches. Contract adds `NOT NULL`/index later.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `op.add_column` for expand, the batched `UPDATE ... WHERE id IN (SELECT ... LIMIT ...)` for the backfill, and `autocommit_block()` with `postgresql_concurrently=True` for the index. Set `lock_timeout` before the `ALTER`.
</details>

<details><summary>Full solution</summary>
Use E.2–E.3.

```bash
# RUN IN: Any shell
uv run alembic upgrade head
uv run python scripts/backfill_priority.py
uv run python scripts/backfill_priority.py
uv run alembic upgrade head
```

**Expected output:** the second backfill updates `0` rows; the contract migration succeeds with no invalid index. **NOT YET RUN** (no database daemon).

**Common wrong turns:** adding `NOT NULL` with no default in the expand release (old code inserts fail), one giant `UPDATE` that holds locks for minutes, and `CREATE INDEX` (without `CONCURRENTLY`) on a live table.
</details>

### Exercise 6 — Prove graceful shutdown (time-box: 45 minutes)

Add a deliberately slow endpoint (`asyncio.sleep(5)`), start a request, send `SIGTERM` to the API container, and confirm the request completes. Then set `stop_grace_period` to `1s` and observe the failure.

<details><summary>Hint 1 — direction</summary>
Uvicorn waits for active requests up to its graceful-shutdown timeout. The container's grace period must exceed the request time. Use two terminals.
</details>

<details><summary>Hint 2 — specific approach</summary>
Start `curl` against the slow endpoint, then `docker kill -s SIGTERM <api-container>` after one second. Keep `stop_grace_period: 30s`. Compare with a 1-second grace.
</details>

<details><summary>Full solution</summary>
Add the endpoint in a lab-only router:

```python
# FILE: app/api/v1/lab.py (lab only; do not ship)
import asyncio

from fastapi import APIRouter

router = APIRouter(tags=["lab"])


@router.get("/slow")
async def slow() -> dict[str, str]:
    await asyncio.sleep(5)
    return {"status": "finished"}
```

```bash
# RUN IN: WSL2 (Bash)
docker compose -f compose.prod.yaml up -d api
curl -s http://localhost/api/v1/lab/slow &
sleep 1
docker kill -s SIGTERM "$(docker compose -f compose.prod.yaml ps -q api)"
wait
```

**Expected output:** the `curl` request returns `{"status":"finished"}`; with `stop_grace_period: 1s` it fails. **NOT YET RUN.**

Remove the lab route before shipping. **Common wrong turns:** testing with a grace period shorter than the request, killing with `SIGKILL`, and assuming Windows signal semantics match Linux.
</details>

## Active recall

Answer before opening the details.

<details><summary>1. Why does the container bind `0.0.0.0` rather than `127.0.0.1`?</summary>
`127.0.0.1` is reachable only inside the container's loopback. The proxy and the platform connect from outside that namespace, so the app must listen on all interfaces.
</details>

<details><summary>2. What does a multi-stage build keep out of the runtime image?</summary>
Compilers, build dependencies, caches, tests, and source tooling. Only the interpreter, runtime dependencies, and application files remain.
</details>

<details><summary>3. Why copy `pyproject.toml`/`uv.lock` before the app code?</summary>
Docker caches the dependency layer, so editing code does not reinstall dependencies. Only a lockfile change invalidates that layer.
</details>

<details><summary>4. What is the difference between liveness and readiness?</summary>
Liveness asks whether the process should be restarted; readiness asks whether it should receive traffic. Liveness must be shallow; readiness may check dependencies.
</details>

<details><summary>5. Why should the liveness check avoid the database?</summary>
A temporary database blip would otherwise restart every healthy instance at once, turning an outage into a restart storm.
</details>

<details><summary>6. What is the expand/contract rule?</summary>
Add compatible schema first, deploy code that handles both, backfill, then remove the old schema last. Old and new code must run together during a rolling deploy.
</details>

<details><summary>7. Why use `CREATE INDEX CONCURRENTLY`?</summary>
A normal index build can block writes for the duration. `CONCURRENTLY` avoids the long write lock, at the cost of a slower build and an invalid index on failure.
</details>

<details><summary>8. Why run migrations once before new replicas, not in each replica's startup?</summary>
Concurrent `alembic upgrade` attempts race on the version table and can deadlock or partially apply. A single job makes the order deterministic.
</details>

<details><summary>9. What happens when a container receives `SIGTERM`?</summary>
The process should stop accepting new work, finish in-flight requests/jobs within the grace period, and exit `0`. After the grace period the platform sends `SIGKILL`.
</details>

<details><summary>10. Why must the grace period exceed the request timeout?</summary>
Otherwise a legitimate slow request is killed mid-flight during a deploy, producing errors that look like an application bug.
</details>

<details><summary>11. What does a feature flag let you do that a deploy does not?</summary>
Turn a behaviour on or off at runtime without shipping new code, which supports dark launches, gradual rollout, and an instant kill switch.
</details>

<details><summary>12. Rolling vs blue-green?</summary>
Rolling replaces instances a few at a time and mixes versions briefly. Blue-green runs two full stacks and switches traffic atomically, at the cost of double capacity.
</details>

<details><summary>13. Why tag images with a commit SHA instead of only `latest`?</summary>
`latest` moves, so you cannot reliably identify or roll back to a specific build. A SHA tag is immutable and traceable to the commit.
</details>

<details><summary>14. What is the correct rollback if a migration is not backward compatible?</summary>
Roll forward with a fix. Reverting the image while leaving the new schema can break the old code; a destructive down-migration risks data.
</details>

<details><summary>15. Name four things that belong in a secret store, not the image.</summary>
Database password/URL, JWT signing secret, SMTP or third-party API keys, object-storage credentials. Also deploy tokens and webhook secrets.
</details>

<details><summary>16. Explain deployment to a child <span aria-hidden="true">🧸</span></summary>
You built a toy at your desk. To give it to your friend, you put it in a sealed box with instructions (the image), check it works before opening the shop (CI), and switch the sign on the door to say "open" (deploy). If the toy breaks, you put the old toy back on the shelf (rollback) until you fix it.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Build the multi-stage image; run `id` in the container and explain non-root. |
| **Day 3** | Bring up the Compose stack; break the proxy and fix the `502`. |
| **Day 7** | Add the CI pipeline; push a SHA-tagged image and write the rollback command. |
| **Day 14** | Run the expand/contract migration and a batched backfill twice. |
| **Day 30** | Kill an API container during a slow request; verify graceful shutdown, then lower the grace and observe the failure. |
| **Day 60** | Deploy to the cloud path; write a one-page runbook: deploy, smoke, rollback, migrate, secrets. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 13-001 | Multi-stage build | Build in one image, copy artifacts into a smaller runtime image |
| 13-002 | Image digest | Content hash that identifies an immutable image |
| 13-003 | Non-root container | Process runs without root inside the container |
| 13-004 | Liveness check | Shallow check that decides whether to restart the process |
| 13-005 | Readiness check | Check that decides whether an instance receives traffic |
| 13-006 | Reverse proxy | Server that terminates TLS and forwards to the app |
| 13-007 | `SIGTERM` | Graceful stop signal; finish in-flight work then exit |
| 13-008 | Grace period | Time allowed between `SIGTERM` and `SIGKILL` |
| 13-009 | Rolling deploy | Replace instances gradually behind a load balancer |
| 13-010 | Blue-green deploy | Two stacks; switch traffic atomically |
| 13-011 | Canary release | Send a small traffic share to the new version |
| 13-012 | Feature flag | Runtime switch for a risky or unfinished feature |
| 13-013 | Expand/contract | Add compatible schema, backfill, remove old last |
| 13-014 | Backfill | Populate new columns for existing rows, usually in batches |
| 13-015 | Lock timeout | Fail instead of waiting indefinitely on a database lock |
| 13-016 | `CREATE INDEX CONCURRENTLY` | Build an index without blocking writes |
| 13-017 | Immutable artifact | Build once and promote the same image everywhere |
| 13-018 | Smoke test | A few checks against a fresh deployment |
| 13-019 | IAM | Identity and least-privilege permission model |
| 13-020 | RTO / RPO | Recovery time objective / maximum data loss window |

Deck export: [`book/revision/13-deployment-devops.tsv`](revision/13-deployment-devops.tsv).

## Quick reference

### Commands

```bash
# RUN IN: WSL2 (Bash) with Docker running
cd projects/backend-journey/task-api
docker build -t task-api:local .
docker compose -f compose.prod.yaml up -d db redis
docker compose -f compose.prod.yaml run --rm migrate
docker compose -f compose.prod.yaml up -d api worker nginx
docker compose -f compose.prod.yaml ps
docker compose -f compose.prod.yaml run --rm nginx nginx -t
docker compose -f compose.prod.yaml logs -f api
```

```bash
# RUN IN: Any shell
uv run alembic upgrade head
uv run python scripts/backfill_priority.py
curl -fsS http://localhost/api/v1/health
```

### Release checklist

- [ ] Tests, lint, and types pass on the commit.
- [ ] Image built from the lockfile and tagged with the SHA.
- [ ] Image scanned; no critical fixable findings.
- [ ] Expand migration is backward compatible.
- [ ] Migration runs once, with timeouts, before new replicas.
- [ ] Readiness gates traffic; grace period exceeds request timeout.
- [ ] Smoke test passes after deploy.
- [ ] Previous image tag and rollback command are known.
- [ ] Secrets are injected, not baked.
- [ ] Logs and metrics confirm the new version is healthy (next chapter).

### Dockerfile rules

| Rule | Why |
|---|---|
| multi-stage | small, tool-free runtime |
| lockfile first | cached dependencies |
| `--no-dev` | no tests/linters in production |
| non-root `USER` | least privilege |
| health check with Python | `curl` may be absent |
| `--host 0.0.0.0` | reachable from outside the container |
| `PYTHONUNBUFFERED=1` | logs appear immediately |
| one process per container | independent restarts and scaling |

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Docker — Multi-stage builds](https://docs.docker.com/build/building/multi-stage/) | Builder/runtime split | The production image | 🟢 |
| [Docker — Build best practices](https://docs.docker.com/build/building/best-practices/) | Caching, layer order, size | Fewer rebuilds, smaller images | 🟢 |
| [uv — Docker guide](https://docs.astral.sh/uv/guides/integration/docker/) | Installing and syncing with uv | The exact tool in this course | 🟢 |
| [Nginx — Reverse proxy](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/) | `proxy_pass` and headers | The edge configuration | 🟢 |
| [Nginx — WebSocket proxying](https://nginx.org/en/docs/http/websocket.html) | Upgrade headers | The most common proxy bug | 🟡 |
| [Uvicorn — Deployment](https://www.uvicorn.org/deployment/) | Workers, shutdown, proxies | Running the app | 🟢 |
| [Gunicorn — Settings](https://docs.gunicorn.org/en/stable/settings.html) | Workers, timeouts, graceful stop | Linux process manager | 🟡 |
| [Docker — Compose file reference](https://docs.docker.com/compose/compose-file/) | Services, health, depends_on | The stack file | 🟢 |
| [GitHub Actions — Workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) | Jobs, needs, permissions | The pipeline | 🟢 |
| [GitHub — Container registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) | GHCR auth and tags | Image publishing | 🟢 |
| [Alembic — Operations](https://alembic.sqlalchemy.org/en/latest/ops.html) | `autocommit_block`, index ops | Lock-safe migrations | 🟡 |
| [PostgreSQL — `CREATE INDEX`](https://www.postgresql.org/docs/current/sql-createindex.html) | Concurrent builds | Zero-downtime indexes | 🟡 |
| [PostgreSQL — Explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html) | Lock modes and conflicts | Why migrations block | 🟡 |
| [Render — Docker deploys](https://render.com/docs/docker) | The concrete cloud path | Deploy this app | 🟢 |
| [Render — Blueprints](https://render.com/docs/blueprint-spec) | `render.yaml` | Repeatable services | 🟡 |
| [OWASP — Docker security](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html) | Container hardening | The security checklist | 🟡 |
| [OWASP — Secrets management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) | Storage and rotation | Never bake secrets | 🟡 |
| [Trivy](https://trivy.dev/) | Image and dependency scanning | CI security gate | 🟢 |
| [Certbot](https://certbot.eff.org/) | Let's Encrypt certificates | Real TLS | 🟢 |
| [Google — SRE book: release engineering](https://sre.google/sre-book/release-engineering/) | Safe releases | The discipline behind the drills | 🟡 |

## Next

Chapter 14 makes the deployment **visible**: structured logs with request IDs, RED/USE metrics, health and readiness, OpenTelemetry traces, SLIs and SLOs, alerting, incident response, blameless postmortems, runbooks, and production profiling with `py-spy`. Deployment without observation is guessing with extra steps.
