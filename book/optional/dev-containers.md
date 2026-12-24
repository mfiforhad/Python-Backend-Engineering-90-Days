# Optional — Dev Containers

> **You are here:** Optional → [Book index](../README.md) → **Optional · Dev Containers**
>
> **Companion chapter:** [13 — Deployment & DevOps](../13-deployment-devops/README.md)
>
> **Tier:** 🔵 Optional · **Time:** 2–4 hours · **Prerequisite chapters:** `02`, `13`

## What you will build

A reproducible development environment defined as code. A teammate clones the repo, opens it in a container-aware editor (VS Code, Codespaces, or DevPod), and gets the exact Python version, database client, and tooling the project expects — without "works on my machine" setup drift.

You will write a `devcontainer.json`, a development `Dockerfile`, and lifecycle hooks, then verify the environment starts and the test suite runs inside it.

By the end you will be able to:

- Explain what a dev container is and is not.
- Write a `devcontainer.json` with features, ports, and mounts.
- Wire PostgreSQL and Redis through Compose without conflicting with the host.
- Run tests and the app inside the container.
- Decide when a dev container helps and when it is overkill.

## Why it matters

The first day on a project is often lost to environment setup: the wrong Python, a missing `libpq`, a different Node version, a database on the wrong port. A dev container makes the environment **part of the repository**, so onboarding is "open and run" instead of a wiki of tribal steps. It is the development-side twin of the deployment container from Chapter 13.

> 🌍 **Real-world analogy:** a standardized workshop bench that every craftsperson gets identically equipped, instead of each person bringing their own tools and adapters.

## New terms

| Term | Meaning |
|---|---|
| **Dev container** | A container-defined development environment the editor attaches to |
| **`devcontainer.json`** | The config: image or Dockerfile, features, ports, mounts, lifecycle commands |
| **Feature** | A prebuilt add-on (Python, Node, Docker-in-Docker, Postgres client) |
| **Lifecycle command** | `onCreateCommand`, `postCreateCommand`, `postStartCommand` hooks |
| **`forwardPorts`** | Ports the editor forwards from the container to your machine |
| **Mount** | A host path or volume made available inside the container |
| **Codespaces** | GitHub-hosted dev containers in the cloud |
| **DevPod** | An open-source client that runs dev containers on any backend |

## Before you start

- Docker Desktop (engine running) and a container-aware editor (VS Code with the Dev Containers extension, or Codespaces).
- The `task-api` project from Chapters 05–13.

```bash
# RUN IN: Any shell — verify Docker is actually running
docker version
```

> ⚠️ If the Docker engine is not running, these steps are `NOT YET RUN`. Do not claim a dev container works until you have opened it and run the tests inside.

## Part A — 🔵 The contract

### A.1 What it is

A dev container is a Docker container plus a config that tells the editor how to build it, what to install, which ports to forward, and what to run after creation. The source of truth is the repository, not your laptop.

### A.2 The files

```text
.devcontainer/
├── devcontainer.json
└── Dockerfile
```

### A.3 A minimal devcontainer.json

```json
{
  "name": "task-api",
  "build": { "dockerfile": "Dockerfile" },
  "features": {
    "ghcr.io/devcontainers/features/python:1": { "version": "3.12" }
  },
  "forwardPorts": [8000],
  "postCreateCommand": "uv sync",
  "customizations": {
    "vscode": {
      "extensions": ["ms-python.python", "charliermarsh.ruff"]
    }
  }
}
```

### A.4 A development Dockerfile

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl git \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /workspace
```

### A.5 Checkpoint

- [ ] You can explain each key in `devcontainer.json`.
- [ ] You know why the dev image differs from the production image.

## Part B — 🔵 Services and lifecycle

### B.1 Adding PostgreSQL and Redis

Use Compose so the services share a network with the app container.

```yaml
# .devcontainer/compose.yaml
services:
  app:
    build: .
    volumes:
      - ..:/workspace:cached
    command: sleep infinity
    environment:
      DATABASE_URL: postgresql+asyncpg://app:app@db:5432/app
      REDIS_URL: redis://redis:6379/0
  db:
    image: postgres:19
    environment:
      POSTGRES_USER: app
      POSTGRES_PASSWORD: app
      POSTGRES_DB: app
    volumes:
      - pgdata:/var/lib/postgresql/data
  redis:
    image: redis:7
volumes:
  pgdata:
```

Point `devcontainer.json` at it:

```json
{
  "dockerComposeFile": "compose.yaml",
  "service": "app",
  "workspaceFolder": "/workspace"
}
```

### B.2 Lifecycle order

| Hook | Runs | Use for |
|---|---|---|
| `onCreateCommand` | Once, on first create | Installing OS packages |
| `postCreateCommand` | After create | `uv sync`, migrations |
| `postStartCommand` | Every start | Starting a dev server |
| `postAttachCommand` | On attach | Printing a hint |

> 💡 Keep `postCreateCommand` idempotent. It runs again after a rebuild.

### B.3 Checkpoint

- [ ] `docker compose -f .devcontainer/compose.yaml up -d` starts db and redis.
- [ ] The app container reaches `db:5432` by service name.

## Part C — 🔵 Working inside it

```bash
# RUN IN: dev container terminal
uv run pytest -q
uv run fastapi dev app/main.py --host 0.0.0.0
alembic upgrade head
```

Forwarded port `8000` appears on your host. Database access from the host uses a forwarded port or `docker compose exec db psql`.

### C.1 Checkpoint

- [ ] Tests pass inside the container.
- [ ] The app is reachable on the forwarded port.
- [ ] A schema migration runs against the containerized database.

## When to use / when not to

**Use it when:** the team is larger than one, onboarding is painful, or you need Codespaces.

**Skip it when:** you are a solo developer who already has a stable environment, or the project has no service dependencies.

## Production considerations

- The dev image may include compilers and clients the production image must not.
- Pin feature and image versions; "latest" breaks reproducibility.
- Do not bake secrets into the image; use the environment.
- Keep the workspace mount working; do not copy source at build time for development.

## Security notes

- A dev container often runs privileged or with the Docker socket mounted; treat it as trusted code.
- Do not commit tokens or `.env` files that the container mounts.
- Limit forwarded ports to those you need.

## Common errors

**1. Engine not running** — `Cannot connect to the Docker daemon`. Start Docker Desktop; re-check with `docker version`.
**2. Services unreachable by name** — using `localhost` inside the container. Use the Compose service name (`db`).
**3. `uv sync` fails on every start** — non-idempotent `postCreateCommand`. Make it safe to rerun.
**4. Port already in use** — the host already binds 5433/8000. Change the forwarded/host port.

## Practice

### Exercise 1 — Minimal container (20 min)
**Problem:** Create a `devcontainer.json` that installs Python 3.12 and runs `uv sync` after creation. Acceptance: reopening the container installs dependencies.
<details><summary>Hint 1</summary> Use the `python` feature and a `postCreateCommand`.</details>
<details><summary>Hint 2</summary> The command runs from the workspace folder.</details>
<details><summary>Full solution</summary>

```json
{
  "name": "task-api",
  "image": "mcr.microsoft.com/devcontainers/base:ubuntu",
  "features": { "ghcr.io/devcontainers/features/python:1": { "version": "3.12" } },
  "postCreateCommand": "uv sync"
}
```

Expected: the terminal shows dependency installation on first create. Common wrong turn: `pip install` instead of `uv sync`, leaving the lockfile unused.
</details>

### Exercise 2 — Add Postgres (30 min)
**Problem:** Add a Postgres service and make the app connect via `db:5432`. Acceptance: `psql` inside the app container connects.
<details><summary>Hint 1</summary> Use `dockerComposeFile` with an `app` service and a `db` service.</details>
<details><summary>Hint 2</summary> Set `DATABASE_URL` to the service hostname.</details>
<details><summary>Full solution</summary> Use the Compose file from Part B.1; set `DATABASE_URL=postgresql://app:app@db:5432/app`; run `docker compose exec app psql "$DATABASE_URL" -c 'select 1'`. Expected: `1`. Common wrong turn: `localhost` — resolves to the app container, not the database.
</details>

### Exercise 3 — Idempotent hooks (20 min)
**Problem:** Make `postCreateCommand` safe to run twice. Acceptance: running it again does not fail.
<details><summary>Hint 1</summary> Dependency sync is idempotent; a plain `mkdir` is not.</details>
<details><summary>Hint 2</summary> Guard file creation with `-p` or `test -f`.</details>
<details><summary>Full solution</summary> `uv sync` is already idempotent; replace `mkdir data` with `mkdir -p data`. Expected: a second run exits 0. Common wrong turn: running migrations that are not idempotent in `postCreateCommand` without checking state.
</details>

### Exercise 4 — Codespaces (15 min)
**Problem:** Configure the repo to open in Codespaces. Acceptance: a Codespace builds and forwards 8000.
<details><summary>Hint 1</summary> Codespaces reads the same `.devcontainer/devcontainer.json`.</details>
<details><summary>Hint 2</summary> Ensure `forwardPorts` includes 8000.</details>
<details><summary>Full solution</summary> Keep the config in `.devcontainer/`; add `"forwardPorts": [8000]`; open the repo in a Codespace. Expected: the port panel shows 8000. Common wrong turn: a config path outside `.devcontainer/`.
</details>

### Exercise 5 — Compare images (20 min)
**Problem:** Explain two differences between the dev image and the production image. Acceptance: a written note in `docs/dev-env.md`.
<details><summary>Hint 1</summary> Compilers and shell tools.</details>
<details><summary>Hint 2</summary> User and size.</details>
<details><summary>Full solution</summary> Dev includes `build-essential`, `git`, and the DB client for convenience; production is minimal, non-root, and built with `uv sync --no-dev`. Expected: a short note listing size and security differences. Common wrong turn: shipping the dev image to production.
</details>

## Active recall

1. What is a dev container?
2. What does `devcontainer.json` control?
3. What is a dev container feature?
4. Difference between `postCreateCommand` and `postStartCommand`?
5. Why use a Compose service name instead of `localhost`?
6. What is `forwardPorts` for?
7. How do you mount the workspace?
8. Why keep hooks idempotent?
9. When is a dev container overkill?
10. What does Codespaces provide?
11. Why pin feature and image versions?
12. What should never be baked into a dev image?
13. How does the dev image differ from production?
14. What does DevPod do?
15. How do you run tests inside the container?
16. What is the biggest security caveat?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Dev container | Editor-attached container-defined dev environment |
| 2 | `devcontainer.json` | Config for image, features, ports, hooks |
| 3 | Feature | Prebuilt add-on for a dev container |
| 4 | `postCreateCommand` | Runs after the container is created |
| 5 | `postStartCommand` | Runs every start |
| 6 | `onCreateCommand` | Runs once on first create |
| 7 | `forwardPorts` | Ports forwarded to the host |
| 8 | Compose integration | `dockerComposeFile` + `service` |
| 9 | Service name DNS | Containers reach each other by service name |
| 10 | Codespaces | GitHub-hosted dev containers |
| 11 | DevPod | Open-source dev-container client |
| 12 | Idempotent hook | Safe to run more than once |
| 13 | Workspace mount | Binds repo into the container |
| 14 | Dev vs prod image | Dev has tools; prod is minimal, non-root |
| 15 | Version pinning | Reproducibility across rebuilds |
| 16 | Docker socket risk | Privileged access; treat as trusted |
| 17 | `.env` caution | Never commit secrets |
| 18 | Forward vs expose | Forward to host vs internal only |
| 19 | Rebuild trigger | Config changes require a rebuild |
| 20 | When to skip | Solo dev with a stable env |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Rebuild the container from scratch. |
| 3 | Add a service and connect by name. |
| 7 | Explain the hook order without notes. |
| 14 | Compare dev vs prod image. |
| 30 | Onboard an imaginary teammate with only the repo. |
| 60 | Revisit and pin any floating versions. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [Dev Containers spec](https://containers.dev/) | The standard | Easy |
| [VS Code Dev Containers](https://code.visualstudio.com/docs/devcontainers/containers) | Practical setup | Easy |
| [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/) | Python in images | Easy |

## Quick reference

| Need | Setting |
|---|---|
| Python | `features.python` version |
| Services | `dockerComposeFile` + `service` |
| Ports | `forwardPorts` |
| Deps | `postCreateCommand: "uv sync"` |
| Extensions | `customizations.vscode.extensions` |
| Workspace | `workspaceFolder` |

## Next

Return to the [book index](../README.md), or continue to [Jinja2 server-rendered frontend](jinja2-server-rendered-frontend.md).
