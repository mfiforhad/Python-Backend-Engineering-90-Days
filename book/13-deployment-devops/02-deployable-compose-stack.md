# 13.2 — Deployable Compose Stack

Configure a deployable multi-service stack and keep secrets and environment configuration out of code.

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
