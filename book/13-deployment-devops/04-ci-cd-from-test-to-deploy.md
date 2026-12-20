# 13.4 — CI/CD from Test to Deploy

Build a release pipeline that tests, builds, publishes, migrates, and deploys in a controlled order.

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
