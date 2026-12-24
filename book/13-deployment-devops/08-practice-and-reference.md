# 13.8 — Practice and Reference

Consolidate deployment decisions with production/security guidance, troubleshooting, exercises, recall, and resources.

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
- contributors need an identical toolchain and you are tired of "works on my machine" setup docs; see the optional [Dev Containers](../optional/dev-containers.md) tutorial. It is a development aid, not a production deployment substitute.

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

Deck export: [`book/revision/13-deployment-devops.tsv`](../revision/13-deployment-devops.tsv).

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
