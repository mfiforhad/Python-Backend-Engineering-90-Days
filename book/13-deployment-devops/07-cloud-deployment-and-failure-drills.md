# 13.7 — Cloud Deployment and Failure Drills

Deploy a concrete cloud path, verify it with smoke tests, and understand transferable cloud and cost concepts.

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
