# 02.6 — First Cloud Deployment

Deploy the starter API to Render and verify health, configuration, and logs.

## Part F — Deploy to Render

Render is a PaaS: you connect a Git repository, give it build and start commands, and it runs your app with HTTPS.

> **Free tier:** Render's free web service costs $0 and spins down after about 15 minutes of inactivity. The next request wakes it up, which can take tens of seconds. That is normal for a learning deployment.

### Mermaid: Deploy flow

```mermaid
flowchart LR
    A[git push origin main] --> B[Render detects change]
    B --> C[Build: uv sync --frozen --no-dev]
    C --> D[Start: uv run uvicorn...]
    D --> E[Health check: GET /health]
    E -->|200| F[Live: traffic routed]
    E -->|fail| G[Keep previous deploy]
    G --> F
```

### F.1 Create an account

| Action | Web Browser |
|---|---|
| Sign up | 1. Open `https://render.com`<br>2. Click **Sign up with GitHub**<br>3. Authorize Render to access your repositories |

> **Analogy:** Signing up with GitHub is like giving Render a keycard that only opens the specific storage units (repos) you authorize.

### F.2 Create a web service

| Action | Web Browser (Render Dashboard) |
|---|---|
| New service | 1. Click **New** → **Web Service**<br>2. Connect `task-api` repository<br>3. If missing, click **Configure GitHub App** and grant access |

### F.3 Configure the service

Use these values:

| Setting | Value |
|---|---|
| Name | `task-api` |
| Region | Closest to you |
| Branch | `main` |
| Language | `Python 3` |
| Build Command | `uv sync --frozen --no-dev` |
| Start Command | `uv run --no-dev --frozen uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Instance Type | `Free` |
| Health Check Path | `/health` |

Why these commands:

| Part | Meaning |
|---|---|
| `uv sync --frozen` | Install exactly what `uv.lock` says; fail if the lockfile is out of date |
| `--no-dev` | Skip development-only tools in production |
| `uv run ...` | Run inside the project environment |
| `uvicorn app.main:app` | Start the ASGI server with the app object |
| `--host 0.0.0.0` | Listen on all interfaces so the platform can reach it |
| `--port $PORT` | Use the port Render assigns |
| `/health` | Render probes this path to decide if the app is alive |

> **Do not use `--reload` in production.** It watches files and restarts workers. Production should be stable and predictable.

> **Analogy:** The build command is "assemble the machine from the blueprint." The start command is "turn it on." The health check is "verify it's running before letting customers in."

### F.4 Add environment variables

In the Render service, open **Environment** and add:

| Key | Value | Source |
|---|---|---|
| `ENVIRONMENT` | `production` | Static |
| `LOG_LEVEL` | `info` | Static |
| `SECRET_KEY` | Generated random value | `python -c "import secrets; print(secrets.token_urlsafe(32))"` |

Generate the secret locally:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Generate secret | `python -c "import secrets; print(secrets.token_urlsafe(32))"` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` |

Paste the output into Render. Do not commit it.

> **Why not `.env` in production?** The platform injects environment variables securely. The repository should contain only `.env.example`.

> **Analogy:** Environment variables in Render are like a secure vault. The app reads from the vault at runtime. The vault is managed by the platform, not checked into source control.

### F.5 Deploy and watch logs

Click **Create Web Service**.

Watch the **Logs** tab. `EXPECTED:` something like:

```text
==> Using Python version 3.12...
==> Running build command 'uv sync --frozen --no-dev'...
==> Running start command 'uv run --no-dev --frozen uvicorn app.main:app --host 0.0.0.0 --port $PORT'...
INFO:     Started server process [...]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:10000
```

The port number is assigned by Render. Do not hardcode it.

### F.6 Verify the public URL

Render shows a URL such as:

```text
https://task-api-xxxx.onrender.com
```

Test endpoints:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Root | `curl.exe -s https://<your-service>.onrender.com/` | `curl.exe -s https://<your-service>.onrender.com/` | `curl -s https://<your-service>.onrender.com/` |
| Health | `curl.exe -s https://<your-service>.onrender.com/health` | `curl.exe -s https://<your-service>.onrender.com/health` | `curl -s https://<your-service>.onrender.com/health` |
| Config | `curl.exe -s https://<your-service>.onrender.com/config` | `curl.exe -s https://<your-service>.onrender.com/config` | `curl -s https://<your-service>.onrender.com/config` |
| Version | `curl.exe -s https://<your-service>.onrender.com/version` | `curl.exe -s https://<your-service>.onrender.com/version` | `curl -s https://<your-service>.onrender.com/version` |
| Health status | `curl.exe -s -o NUL -w "%{http_code}\n" https://<your-service>.onrender.com/health` | `curl.exe -s -o NUL -w "%{http_code}\n" https://<your-service>.onrender.com/health` | `curl -s -o /dev/null -w "%{http_code}\n" https://<your-service>.onrender.com/health` |

`EXPECTED:`

```text
{"message":"Hello, backend!","status":"ok"}
{"status":"healthy"}
{"environment":"production","log_level":"info"}
{"version":"0.1.0"}
```

`EXPECTED:` `200`

> **Analogy:** Testing the deployed URL is like walking up to the storefront and checking if the "Open" sign is lit, the door unlocks, and the cash register works.

### F.7 Understand auto-deploy

Render watches the `main` branch. When you push to `main`, it builds and deploys automatically.

The flow is:

```text
git push origin main → Render build → health check → live
```

If the build or health check fails, Render keeps the last successful deploy live. That is your safety net.

> **Analogy:** Auto-deploy is a conveyor belt. You put a finished product (commit on main) on one end, and a live service comes out the other. If the product fails quality control (health check), the belt stops and the previous good product stays on the shelf.

### Checkpoint F

- [ ] The Render service exists.
- [ ] The build succeeds.
- [ ] The logs show Uvicorn running.
- [ ] The public `/health` returns `200`.
- [ ] `/config` shows `production`.
- [ ] `/version` returns `0.1.0`.
- [ ] `/docs` opens.
- [ ] I know where the logs and environment variables are.

## Production considerations (Part F)

- **Instance sizing:** Free tier spins down after 15 min inactivity. For production, use paid instances with persistent uptime and configurable resources.
- **Health checks:** The `/health` endpoint must be lightweight (no DB calls, no external API calls). It should only verify the app process is alive.
- **Build reproducibility:** `uv sync --frozen` guarantees the exact same dependencies every deploy. Never use `pip install -r requirements.txt` in production without a lockfile.
- **Environment parity:** Keep local, staging, and production configs identical except for secrets and `ENVIRONMENT`. Use `.env.example` to document required vars.
- **Logging:** Render captures stdout/stderr. Structure logs as JSON for parsing. Set `LOG_LEVEL=info` in production; `debug` only for troubleshooting.
- **Scaling:** Free tier is single-instance. Paid tiers support horizontal scaling. Design stateless services (no in-memory session state).

## Security notes (Part F)

- **Secrets management:** Never commit `SECRET_KEY`, database URLs, or API keys. Render's environment variables are encrypted at rest.
- **GitHub App permissions:** Grant Render minimal access (specific repos only). Review OAuth scopes during authorization.
- **HTTPS enforcement:** Render provides TLS termination. The app receives HTTP internally; Render handles HTTPS externally. Do not terminate TLS in the app.
- **DDoS protection:** Render includes basic DDoS mitigation. For production, consider a WAF (Cloudflare, AWS WAF) in front.
- **Dependency scanning:** `uv sync --frozen` uses the lockfile, but you should still run `pip-audit` or `snyk test` in CI to catch vulnerable dependencies.

---

## Hint-Ladder Exercises (Part F)

### Exercise F.1 — Deploy to Render manually
**Task:** Create a Render web service for your repo, configure build/start commands, and verify deployment.

**Hint 1:** Sign up at render.com with GitHub, click New → Web Service.
**Hint 2:** Use build: `uv sync --frozen --no-dev`, start: `uv run --no-dev --frozen uvicorn app.main:app --host 0.0.0.0 --port $PORT`
**Hint 3:** Add env vars: `ENVIRONMENT=production`, `LOG_LEVEL=info`, `SECRET_KEY=<generated>`
**Hint 4:** Watch logs for "Application startup complete", then test `/health` returns 200.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Generate secret locally
python -c "import secrets; print(secrets.token_urlsafe(32))"
# Then in Render dashboard: create service, configure, add env vars, deploy
# Test
curl.exe -s https://<your-service>.onrender.com/health
curl.exe -s -o NUL -w "%{http_code}\n" https://<your-service>.onrender.com/health
```

</details>

### Exercise F.2 — Generate production secret
**Task:** Generate a secure `SECRET_KEY` and add it to Render without exposing it in shell history.

**Hint 1:** Use Python's `secrets` module: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
**Hint 2:** Copy output directly to Render dashboard (don't save to file).
**Hint 3:** In PowerShell, avoid history: `$env:PSReadLineOption.HistorySaveStyle = "SaveNothing"` temporarily.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
# Paste directly into Render Environment tab
```

</details>

### Exercise F.3 — Verify health check behavior
**Task:** Temporarily break `/health` locally, deploy, and observe Render's rollback.

**Hint 1:** Create branch, change health to raise error, push.
**Hint 2:** `gh pr create --fill --base main`, `gh pr merge --squash --delete-branch`.
**Hint 3:** Watch Render logs: build succeeds, health check fails, previous deploy stays live.
**Hint 4:** Revert the change, merge again, verify recovery.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git switch -c test/break-health
# Edit app/main.py: raise RuntimeError in health()
git add app/main.py
git commit -m "test: break health"
git push -u origin test/break-health
gh pr create --fill --base main
gh pr merge --squash --delete-branch
# Watch Render dashboard
# Then revert
git switch main
git pull --rebase
# Push fix (or revert commit)
```

</details>

---

## Active recall — Part F

**Basic (5):** What is the build command? The start command? What does `--frozen` do? What does a health check probe? What does `$PORT` expand to?
**Conceptual (5):** Why not `--reload` in production? How do you generate `SECRET_KEY`? Free vs paid tier trade-offs? What does “keep last successful deploy” protect? Which env vars are secrets?
**Coding (3):** Create a web service; set environment variables; deploy; verify the public URL; read the logs.
**Real-world scenario (2):** The build fails on Render; how do you reproduce it locally? The app starts but crashes on the first request; what do you check?
**Explain it to a child (1):** Explain deploying to a platform to a 10-year-old.
