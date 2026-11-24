# 02 — Git, GitHub, and Your First Deployment

> **You are here:** Phase 1 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → **02 Git & First Deployment** → 03 SQL & Database Design
>
> **Roadmap reference:** [Part 2 — Git, GitHub, and Your First Deployment](../Python-Backend-Engineering-90-Days.md#part-2-git-github-and-your-first-deployment)

## What you will build

You will create a real repository, make a real pull request, and deploy a real public API:

```text
task-api/
├── .github/
│   └── workflows/
│       └── ci.yml            # optional, added near the end
├── app/
│   ├── __init__.py
│   └── main.py               # FastAPI Hello API
├── .env.example              # names of required variables, no secrets
├── .gitignore
├── .python-version
├── CHANGELOG.md
├── README.md
├── pyproject.toml
└── uv.lock
```

Final result:

- A GitHub repository with clean history.
- A feature branch merged through a pull request.
- A deployed API with a public HTTPS URL.
- A `/health` endpoint you can verify.
- A `v0.1.0` tag and changelog.
- A practiced rollback.

## Why it matters

You can write the best API in the world, but if you cannot:

- save your work safely,
- collaborate without overwriting each other,
- ship it to a server,
- verify it is healthy,
- and undo a bad release,

then it is not a real backend yet.

Git and deployment are not “extra” skills. They are the difference between code on your laptop and a service people can use.

> **Deploy on day one.** A tiny deployed app teaches you more about production than a perfect local app. You will deploy before the app has a database, authentication, or tests. That is intentional.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Repository** | A folder tracked by Git, with its full history. | `task-api` |
| **Commit** | A snapshot of your project plus metadata. | `chore: scaffold task-api` |
| **Working tree** | The files you see and edit. | `app/main.py` |
| **Staging area** | The changes selected for the next commit. | `git add app/main.py` |
| **Index** | Another name for the staging area. | `git diff --staged` |
| **HEAD** | A pointer to the commit you are currently on. | `HEAD -> main` |
| **Branch** | A movable line of work. | `feature/version` |
| **Main** | The primary branch that should stay deployable. | `main` |
| **Merge** | Combine two branches into one history. | `git merge feature/version` |
| **Fast-forward** | A merge that only moves a pointer forward. | No merge commit |
| **Rebase** | Replay commits onto a new base. | `git rebase main` |
| **Remote** | A copy of the repository somewhere else. | `origin` |
| **Origin** | The default name for your main remote. | `origin/main` |
| **Upstream** | The remote branch your local branch tracks. | `git push -u origin main` |
| **Pull request (PR)** | A request to review and merge a branch. | GitHub PR #1 |
| **Tag** | A permanent label on a commit. | `v0.1.0` |
| **Release** | A tag plus notes and artifacts on GitHub. | GitHub Releases |
| **Semantic versioning** | `MAJOR.MINOR.PATCH` version numbers. | `1.4.2` |
| **CI** | Continuous integration: automated checks on every push. | GitHub Actions |
| **CD** | Continuous deployment: automatic release after checks. | Render auto-deploy |
| **PaaS** | Platform as a service: a host that runs your app for you. | Render, Railway |
| **Build command** | The command that installs dependencies. | `uv sync --frozen` |
| **Start command** | The command that starts the server. | `uvicorn app.main:app` |
| **Health check** | An endpoint the platform probes to decide if the app is alive. | `/health` |
| **Environment variable** | A named value supplied by the environment. | `ENVIRONMENT=production` |
| **Secret** | A sensitive value such as a password or key. | `SECRET_KEY` |
| **Rollback** | Return to a previous working deployment. | Redeploy previous build |
| **RTO** | Recovery time objective: how long recovery may take. | 5 minutes |
| **Lockfile** | A file pinning exact dependency versions. | `uv.lock` |
| **Reflog** | A local log of where `HEAD` has been. | `git reflog` |

## Before you start

You need:

- Completed [00 Setup](00-setup.md) and [01 Web Fundamentals](01-web-fundamentals.md).
- PowerShell open.
- Git installed and configured.
- GitHub CLI (`gh`) installed and authenticated.
- `uv` installed.
- A browser.
- A free GitHub account.
- A free Render account (created later).

Verify:

`RUN IN: PowerShell`

```powershell
git --version
gh --version
gh auth status
uv --version
```

`EXPECTED:` a Git version, a GitHub CLI version, a logged-in account, and a uv version.

If `gh auth status` says you are not logged in:

```powershell
gh auth login
```

Choose **GitHub.com**, **HTTPS**, **Login with a web browser**, and accept the defaults.

> **Time:** 2–4 hours for the core path.
>
> **Cost:** GitHub and the Render free web service cost $0. Render’s free service spins down after inactivity, so the first request after a pause is slow.

---

## Part A — The Git mental model

### A.1 Snapshots, not diffs

Git stores **snapshots** of your project. Each commit points to a complete tree of files plus metadata. Git can compute diffs, but the underlying model is snapshots.

Think of it as a video game save system:

- A commit is a save file.
- A branch is a parallel save file.
- `main` is the save you intend to keep working.
- A pull request is a review before merging a parallel save back.

### A.2 The four places your code lives

| Place | What it is | Command that moves code there |
|---|---|---|
| **Working tree** | Your actual files | Edit in VS Code |
| **Staging area** | Changes selected for the next commit | `git add` |
| **Local repository** | Commits on your machine | `git commit` |
| **Remote** | GitHub’s copy | `git push` |

A change travels:

```text
working tree → staging area → local repository → remote
             git add        git commit         git push
```

### A.3 What a commit contains

A commit contains:

- A snapshot of the tracked files.
- A pointer to the parent commit.
- The author and committer.
- A timestamp.
- A message.
- A unique hash such as `a1b2c3d`.

The hash is how Git names the commit. You will use short hashes in commands.

### A.4 The commit graph and branches

```mermaid
flowchart LR
    A["commit A"] --> B["commit B"] --> C["commit C"]
    C --> D["feature/version"]
    C --> E["main"]
    D --> F["merge"]
    E --> F
```

A branch is just a movable pointer to a commit. Creating a branch is cheap. Switching branches changes which snapshot is in your working tree.

`HEAD` points to your current branch and commit. `HEAD -> main` means you are on `main`.

### Checkpoint A

- [ ] I can explain the working tree, staging area, local repository, and remote.
- [ ] I can explain what a commit contains.
- [ ] I can explain what a branch is.
- [ ] I know what `HEAD` means.

---

## Part B — Create the project and first commit

### B.1 Create the project

`RUN IN: PowerShell`

```powershell
cd C:\Users\<your-name>\projects\backend-journey
uv init --bare --vcs none task-api
cd task-api
```

`EXPECTED:`

```text
Initialized project `task-api` at `C:\Users\<your-name>\projects\backend-journey\task-api`
```

`--bare` creates only `pyproject.toml`. We will create the app structure ourselves. `--vcs none` stops uv from creating a Git repository before you are ready; you will run `git init` yourself so you can see each step.

### B.2 Pin Python and add dependencies

`RUN IN: PowerShell` from `task-api`

```powershell
uv python pin 3.12
uv add fastapi "uvicorn[standard]"
```

`EXPECTED:` uv writes `.python-version`, creates `uv.lock`, creates `.venv`, and installs FastAPI and Uvicorn.

Check:

```powershell
uv run python --version
uv run python -c "import fastapi, uvicorn; print(fastapi.__version__, uvicorn.__version__)"
```

`EXPECTED:` a Python 3.12 version and two package versions.

> **Why commit `uv.lock`?** `pyproject.toml` declares version ranges. `uv.lock` records the exact versions that worked. Committing the lockfile makes local, CI, and production installs reproducible.

### B.3 Create the app

Create the package marker:

`FILE: app/__init__.py`

Leave it empty.

Create the application:

`FILE: app/main.py`

```python
import os

from fastapi import FastAPI

app = FastAPI(title="Hello API", version="0.1.0")


@app.get("/")
def root():
    return {"message": "Hello, backend!", "status": "ok"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/config")
def config():
    return {
        "environment": os.getenv("ENVIRONMENT", "development"),
        "log_level": os.getenv("LOG_LEVEL", "info"),
    }
```

What each part does:

| Code | Meaning |
|---|---|
| `import os` | Read environment variables |
| `FastAPI(...)` | Create the app object |
| `@app.get("/")` | Register a GET route |
| `def root()` | The function that handles the request |
| `return {...}` | FastAPI converts the dict to JSON |
| `os.getenv(..., default)` | Read a variable or use a default |

> **Why `/config`?** It proves environment variables work in production without exposing secrets. It returns only non-sensitive values.

### B.4 Create `.gitignore`

`FILE: .gitignore`

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
.env.*
!.env.example
.pytest_cache/
.ruff_cache/
.mypy_cache/
htmlcov/
.coverage
dist/
build/
*.egg-info/
*.sqlite3
*.log
.DS_Store
```

Why each important line exists:

| Pattern | Why |
|---|---|
| `.venv/` | Machine-specific, large, reproducible from the lockfile |
| `__pycache__/` | Generated bytecode |
| `.env` | Local secrets |
| `.env.*` | Other local environment files |
| `!.env.example` | Keep the safe template |
| `*.log` | Local logs |
| `dist/`, `build/` | Generated packages |

> **Never commit `.env`.** Once a secret is in Git history, assume it is compromised. Rotate it.

### B.5 Create `.env.example`

`FILE: .env.example`

```text
ENVIRONMENT=development
LOG_LEVEL=info
SECRET_KEY=replace-with-a-random-value
```

This file is committed. It documents the variable names and safe placeholders. It must never contain a real secret.

Generate a real local secret for later:

`RUN IN: PowerShell`

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

`EXPECTED:` a long random string. Do not paste it into `.env.example`.

> **Where does `.env` come from?** In Part 7 you will load `.env` automatically with `pydantic-settings`. For now, PowerShell environment variables are enough. The `.gitignore` already protects `.env` when you create it.

### B.6 Create README and CHANGELOG

`FILE: README.md`

````markdown
# Task API

A small FastAPI service used to learn Git, GitHub, and deployment.

## Live API

https://<your-service>.onrender.com

## Requirements

- Python 3.12+
- uv

## Run locally

```powershell
uv sync
uv run uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Hello message |
| GET | `/health` | Health check |
| GET | `/config` | Non-sensitive configuration |
| GET | `/version` | App version |

## Test

```powershell
curl.exe -s http://127.0.0.1:8000/health
```

## Deploy

Deployed on Render from the `main` branch.

## Project structure

```text
app/
  __init__.py
  main.py
```
````

`FILE: CHANGELOG.md`

```markdown
# Changelog

All notable changes to this project are documented here.

## [0.1.0] - 2026-11-22

### Added

- Hello API with `/`, `/health`, and `/config` endpoints.
```

> **Why a changelog?** It tells future you and your team what changed and when. It is also the raw material for release notes.

### B.7 Initialize Git

`RUN IN: PowerShell` from `task-api`

```powershell
git init -b main
```

`EXPECTED:`

```text
Initialized empty Git repository in C:/Users/<your-name>/projects/backend-journey/task-api/.git/
```

Set `main` as the default for future repositories:

```powershell
git config --global init.defaultBranch main
```

Check your identity:

```powershell
git config --global user.name
git config --global user.email
```

`EXPECTED:` your name and email. If either is empty, set it:

```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

### B.8 Stage and inspect

See what Git sees:

```powershell
git status
```

`EXPECTED:` something like:

```text
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
        .env.example
        .gitignore
        .python-version
        CHANGELOG.md
        README.md
        app/
        pyproject.toml
        uv.lock

nothing added to commit but untracked files present (use "git add" to track)
```

Notice what is **missing**: `.venv/` and `.env` do not appear. `.gitignore` is working.

Stage everything:

```powershell
git add .
```

Check again:

```powershell
git status
```

`EXPECTED:`

```text
Changes to be committed:
  (use "git rm --cached <file>..." to unstage)
        new file:   .env.example
        new file:   .gitignore
        new file:   .python-version
        new file:   CHANGELOG.md
        new file:   README.md
        new file:   app/__init__.py
        new file:   app/main.py
        new file:   pyproject.toml
        new file:   uv.lock
```

Inspect exactly what will be committed:

```powershell
git diff --staged
```

> **`git add` does not save a commit.** It only selects changes for the next commit. You can still unstage with `git restore --staged <file>`.

### B.9 Commit

```powershell
git commit -m "chore: scaffold task-api"
```

`EXPECTED:` something like:

```text
[main (root-commit) a1b2c3d] chore: scaffold task-api
 9 files changed, ...
```

The hash will differ.

Check the working tree:

```powershell
git status
```

`EXPECTED:`

```text
On branch main
nothing to commit, working tree clean
```

### B.10 Read the history

```powershell
git log --oneline --graph --decorate
```

`EXPECTED:`

```text
* a1b2c3d (HEAD -> main) chore: scaffold task-api
```

Show what changed in the last commit:

```powershell
git show --stat HEAD
```

> **Windows line-ending warning:** Git may warn “LF will be replaced by CRLF”. That is normal on Windows. Do not panic. A `.gitattributes` file can standardize line endings later.

### Checkpoint B

- [ ] `task-api` exists with `app/main.py`.
- [ ] `.venv/` and `.env` are ignored.
- [ ] `.env.example` is tracked.
- [ ] `uv.lock` is tracked.
- [ ] The first commit exists.
- [ ] `git status` says the working tree is clean.

---

## Part C — Run and verify locally

### C.1 Start the development server

`RUN IN: PowerShell` from `task-api`

```powershell
uv run uvicorn app.main:app --reload
```

`EXPECTED:`

```text
INFO:     Will watch for changes in these directories: ['...\task-api']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [...]
INFO:     Started server process [...]
INFO:     Application startup complete.
```

Leave this terminal running.

### C.2 Test the endpoints

`RUN IN: PowerShell` (new window)

```powershell
curl.exe -s http://127.0.0.1:8000/
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s http://127.0.0.1:8000/config
```

`EXPECTED:`

```text
{"message":"Hello, backend!","status":"ok"}
{"status":"healthy"}
{"environment":"development","log_level":"info"}
```

Check the status code:

```powershell
curl.exe -s -o NUL -w "%{http_code}`n" http://127.0.0.1:8000/health
```

`EXPECTED:`

```text
200
```

### C.3 Test environment variables

Stop the server with **Ctrl+C**, then set variables in PowerShell:

```powershell
$env:ENVIRONMENT = "production"
$env:LOG_LEVEL = "debug"
uv run uvicorn app.main:app --reload
```

In a second terminal:

```powershell
curl.exe -s http://127.0.0.1:8000/config
```

`EXPECTED:`

```text
{"environment":"production","log_level":"debug"}
```

Stop the server and clear the variables:

```powershell
Remove-Item Env:ENVIRONMENT
Remove-Item Env:LOG_LEVEL
```

> **Why this matters:** Production configuration comes from environment variables, not from code. The same code runs locally and in the cloud with different values.

### C.4 Open the docs

`BROWSER:`

```text
http://127.0.0.1:8000/docs
```

FastAPI generated interactive documentation from your code. You did not write it by hand.

Also try:

```text
http://127.0.0.1:8000/openapi.json
```

That JSON is the OpenAPI description of your API.

### C.5 Stop the server

Press **Ctrl+C** in the terminal running Uvicorn.

### Checkpoint C

- [ ] The server starts without errors.
- [ ] `/` returns the hello JSON.
- [ ] `/health` returns `200`.
- [ ] `/config` reflects environment variables.
- [ ] `/docs` opens.
- [ ] I can stop the server cleanly.

---

## Part D — Push to GitHub

### D.1 Verify GitHub CLI auth

`RUN IN: PowerShell`

```powershell
gh auth status
```

`EXPECTED:` something like:

```text
github.com
  ✓ Logged in to github.com account <your-username>
```

If not, run `gh auth login` and follow the prompts.

### D.2 Create the remote repository

`RUN IN: PowerShell` from `task-api`

```powershell
gh repo create task-api --public --source=. --remote=origin --push
```

`EXPECTED:` something like:

```text
✓ Created repository <your-username>/task-api on GitHub
✓ Added remote origin
✓ Pushed commits to https://github.com/<your-username>/task-api.git
```

If the name is taken, use a unique name:

```powershell
gh repo create task-api-<your-initials> --public --source=. --remote=origin --push
```

> **Public vs private:** A public repo is fine for learning and helps you share your work. Never put secrets in either kind of repo. If you prefer privacy, use `--private`.

### D.3 Verify the remote

```powershell
git remote -v
```

`EXPECTED:`

```text
origin  https://github.com/<your-username>/task-api.git (fetch)
origin  https://github.com/<your-username>/task-api.git (push)
```

Check the branch tracking:

```powershell
git branch -vv
```

`EXPECTED:` `main` tracks `origin/main`.

### D.4 Browser alternative

If you prefer the GitHub website:

1. Open `https://github.com/new`.
2. Name the repository `task-api`.
3. Choose **Public** or **Private**.
4. Do **not** add a README, `.gitignore`, or license. You already have them.
5. Click **Create repository**.
6. Copy the repository URL.
7. Run:

```powershell
git remote add origin https://github.com/<your-username>/task-api.git
git push -u origin main
```

> **Why no README on GitHub?** Creating one remotely would make the remote and local histories unrelated. Starting empty avoids a confusing first pull.

### Checkpoint D

- [ ] The repository exists on GitHub.
- [ ] `git remote -v` shows `origin`.
- [ ] `git branch -vv` shows `main` tracking `origin/main`.
- [ ] The code is visible on GitHub.
- [ ] No `.env` or `.venv` is on GitHub.

---

## Part E — Branch, commit, PR, merge

### E.1 Create a branch

`RUN IN: PowerShell` from `task-api`

```powershell
git switch -c feature/version
```

`EXPECTED:`

```text
Switched to a new branch 'feature/version'
```

Why branch: `main` stays deployable. You do new work on a short-lived branch, then merge it through a pull request.

### E.2 Add a small feature

Add a `/version` endpoint:

`FILE: app/main.py`

Append:

```python
@app.get("/version")
def version():
    return {"version": app.version}
```

The full file now has four routes: `/`, `/health`, `/config`, and `/version`.

Test locally:

```powershell
uv run uvicorn app.main:app --reload
```

In a second terminal:

```powershell
curl.exe -s http://127.0.0.1:8000/version
```

`EXPECTED:`

```text
{"version":"0.1.0"}
```

Stop the server with **Ctrl+C**.

### E.3 Commit and push

```powershell
git status
git diff
git add app/main.py
git commit -m "feat: add version endpoint"
git push -u origin feature/version
```

`EXPECTED:` the push prints a URL for creating a pull request.

Check the log:

```powershell
git log --oneline --graph --decorate --all
```

`EXPECTED:` two commits and two branch labels.

### E.4 Open a pull request

```powershell
gh pr create --fill --base main
```

`EXPECTED:` a URL such as:

```text
https://github.com/<your-username>/task-api/pull/1
```

`--fill` uses the commit message as the PR title and body. For a real team, write a better body:

````markdown
## What changed

Added `GET /version` so clients can check the deployed version.

## Why

Makes it easy to verify which build is live.

## How to test

```powershell
curl.exe -s https://<your-service>.onrender.com/version
```

## Rollback

Revert this commit.
````

### E.5 Review the diff

Open the PR in your browser:

```powershell
gh pr view --web
```

Review:

- **Files changed**: only what you intended.
- **Commits**: clear messages.
- **Checks**: none yet, unless you added CI.
- **Secrets**: none.
- **Generated files**: none.

Self-review is a real skill. Read your own diff as if a stranger wrote it.

### E.6 Merge and clean up

```powershell
gh pr merge --squash --delete-branch
```

`EXPECTED:` the PR is merged, the remote branch is deleted, and you are switched back to `main`.

Why squash: one clean commit per PR on `main`. It keeps history readable for a solo developer and small teams.

### E.7 Pull main

```powershell
git switch main
git pull --rebase
git log --oneline --graph --decorate
```

`EXPECTED:` `main` contains the squashed feature commit.

> **Merge vs rebase vs squash:**
> - **Merge commit** preserves branch history and adds a merge commit.
> - **Rebase** replays commits for a linear history and rewrites commit hashes.
> - **Squash merge** combines a PR into one commit on `main`.
>
> Rebase your own local branch. Never rebase shared `main`.

### Checkpoint E

- [ ] The feature branch exists.
- [ ] The `/version` endpoint works locally.
- [ ] The branch is pushed.
- [ ] A pull request exists.
- [ ] The PR is merged with squash.
- [ ] The remote branch is deleted.
- [ ] Local `main` is up to date.

---

## Part F — Deploy to Render

Render is a PaaS: you connect a Git repository, give it build and start commands, and it runs your app with HTTPS.

> **Free tier:** Render’s free web service costs $0 and spins down after about 15 minutes of inactivity. The next request wakes it up, which can take tens of seconds. That is normal for a learning deployment.

### F.1 Create an account

1. Open `https://render.com`.
2. Sign up with GitHub.
3. Authorize Render to read the repository you want to deploy.

### F.2 Create a web service

1. In the Render dashboard, click **New**.
2. Choose **Web Service**.
3. Connect the `task-api` repository.
4. If the repo is missing, click **Configure GitHub App** and grant access.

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

### F.4 Add environment variables

In the Render service, open **Environment** and add:

| Key | Value |
|---|---|
| `ENVIRONMENT` | `production` |
| `LOG_LEVEL` | `info` |
| `SECRET_KEY` | A generated random value |

Generate the secret locally:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Paste the output into Render. Do not commit it.

> **Why not `.env` in production?** The platform injects environment variables securely. The repository should contain only `.env.example`.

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

`BROWSER:`

```text
https://<your-service>.onrender.com/docs
```

Test from PowerShell:

```powershell
curl.exe -s https://<your-service>.onrender.com/
curl.exe -s https://<your-service>.onrender.com/health
curl.exe -s https://<your-service>.onrender.com/config
curl.exe -s https://<your-service>.onrender.com/version
```

`EXPECTED:`

```text
{"message":"Hello, backend!","status":"ok"}
{"status":"healthy"}
{"environment":"production","log_level":"info"}
{"version":"0.1.0"}
```

Check the health status code:

```powershell
curl.exe -s -o NUL -w "%{http_code}`n" https://<your-service>.onrender.com/health
```

`EXPECTED:`

```text
200
```

### F.7 Understand auto-deploy

Render watches the `main` branch. When you push to `main`, it builds and deploys automatically.

The flow is:

```text
git push origin main → Render build → health check → live
```

If the build or health check fails, Render keeps the last successful deploy live. That is your safety net.

### Checkpoint F

- [ ] The Render service exists.
- [ ] The build succeeds.
- [ ] The logs show Uvicorn running.
- [ ] The public `/health` returns `200`.
- [ ] `/config` shows `production`.
- [ ] `/version` returns `0.1.0`.
- [ ] `/docs` opens.
- [ ] I know where the logs and environment variables are.

---

## Part G — Practice a rollback

A rollback you have never practiced is a hope, not a plan.

> **Safety:** Do this in your learning repo, not in a production system with real users. You will intentionally break `/health`, then recover.

### G.1 Record the current state

```powershell
git switch main
git pull --rebase
git log --oneline -3
```

Write down the current commit hash and the deployed URL. Note the time.

### G.2 Break health on a branch

```powershell
git switch -c experiment/break-health
```

`FILE: app/main.py`

Change the health function to:

```python
@app.get("/health")
def health():
    raise RuntimeError("intentional health failure")
```

Commit and push:

```powershell
git add app/main.py
git commit -m "test: intentionally break health check"
git push -u origin experiment/break-health
```

### G.3 Merge and watch the deploy

Open and merge the PR:

```powershell
gh pr create --fill --base main
gh pr merge --squash --delete-branch
```

Render starts deploying `main`.

Watch the **Logs** and **Events** tabs. You should see the health check fail, or the service become unhealthy.

Test the public URL:

```powershell
curl.exe -s -o NUL -w "%{http_code}`n" https://<your-service>.onrender.com/health
```

Depending on the platform behavior, you may see:

- `500` if the bad deploy went live.
- `200` if Render kept the previous healthy deploy.

Both are useful lessons. The platform is trying to protect you.

### G.4 Roll back

In Render:

1. Open the service.
2. Go to **Deploys** (or **Events**).
3. Find the last healthy deploy.
4. Click **Rollback** or **Redeploy**.
5. Wait for the health check to pass.

Verify:

```powershell
curl.exe -s https://<your-service>.onrender.com/health
```

`EXPECTED:`

```text
{"status":"healthy"}
```

### G.5 Fix with Git

A platform rollback fixes production, but `main` still contains the bad code. Fix the source:

```powershell
git switch main
git pull --rebase
git log --oneline -3
```

Find the bad commit hash, then:

```powershell
git revert <bad-commit-hash> --no-edit
git push
```

Render deploys the revert automatically.

Verify again:

```powershell
curl.exe -s -o NUL -w "%{http_code}`n" https://<your-service>.onrender.com/health
```

`EXPECTED:`

```text
200
```

### G.6 Record your RTO

Write down:

- Time the bad deploy started.
- Time `/health` returned `200` again.
- What you did.

The difference is your **RTO** for this exercise. The goal is not zero; the goal is known and small.

> **Rollback vs revert:**
> - **Platform rollback** is fast and does not change Git history.
> - **Git revert** creates a new commit that undoes the bad change and keeps history honest.
> - **`git reset --hard`** rewrites history. Never use it on shared `main`.
>
> A squash merge creates a normal commit, so `git revert <sha>` works. If you revert a merge commit, add `-m 1`: `git revert -m 1 <sha>`.

### Checkpoint G

- [ ] I intentionally broke `/health`.
- [ ] I watched the deploy or health check fail.
- [ ] I rolled back to a healthy deploy.
- [ ] I reverted the bad commit in Git.
- [ ] `/health` returns `200`.
- [ ] I recorded my RTO.

---

## Part H — Finish the release

### H.1 Update the README

Make sure the README includes:

- What the project is.
- The live URL.
- Requirements.
- How to run locally.
- Endpoints.
- How to test.
- How to deploy.
- Project structure.

A README is the front door of your repository. Recruiters and teammates read it before they read your code.

### H.2 Update the CHANGELOG

`FILE: CHANGELOG.md`

```markdown
# Changelog

All notable changes to this project are documented here.

## [0.1.0] - 2026-11-22

### Added

- Hello API with `/`, `/health`, and `/config` endpoints.
- `/version` endpoint.
- Render deployment with a health check.
- Rollback practice.
```

### H.3 Tag v0.1.0

```powershell
git add README.md CHANGELOG.md
git commit -m "docs: document v0.1.0"
git tag -a v0.1.0 -m "Hello API v0.1.0"
```

Check:

```powershell
git tag
git show v0.1.0 --stat
```

`EXPECTED:` the tag exists and points to the documentation commit.

### H.4 Push the tag

```powershell
git push
git push origin v0.1.0
```

Tags are not pushed by a normal `git push` unless you configure it. Push the tag explicitly.

> **Tag vs release:** A tag is a Git label. A GitHub Release is a tag plus notes and downloadable artifacts. You can create a release from the tag later:
>
> ```powershell
> gh release create v0.1.0 --generate-notes
> ```

### Checkpoint H

- [ ] README is complete.
- [ ] CHANGELOG has `0.1.0`.
- [ ] `v0.1.0` tag exists locally.
- [ ] `v0.1.0` tag exists on GitHub.
- [ ] The deployed app still returns `200` on `/health`.

---

## Part I — Optional: first CI

CI runs checks automatically on every push. Start small: lint the code.

### I.1 Add ruff

`RUN IN: PowerShell` from `task-api`

```powershell
uv add --dev ruff
uv run ruff check .
```

`EXPECTED:`

```text
All checks passed!
```

If ruff reports issues, fix them before continuing.

### I.2 Add the workflow

Create the folders:

```powershell
mkdir .github\workflows
```

`FILE: .github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v10.3.3
      - run: uv sync --frozen
      - run: uv run ruff check .
```

Why these pieces:

| Line | Meaning |
|---|---|
| `on:` | When the workflow runs |
| `permissions` | Least privilege for the token |
| `runs-on` | The runner operating system |
| `actions/checkout` | Download your repository |
| `setup-uv` | Install uv |
| `uv sync --frozen` | Install exactly the lockfile, including the dev group by default |
| `uv run ruff check .` | Lint the code |

> **Action versions:** Use a full tag such as `v10.3.3`, or pin a commit SHA for stricter supply-chain security. Avoid assuming a floating major tag will always exist.

### I.3 Push and watch

```powershell
git switch -c ci/ruff
git add .github/workflows/ci.yml pyproject.toml uv.lock
git commit -m "ci: add ruff checks"
git push -u origin ci/ruff
gh pr create --fill --base main
```

Watch the checks:

```powershell
gh pr checks
```

Merge when green:

```powershell
gh pr merge --squash --delete-branch
git switch main
git pull --rebase
```

### Checkpoint I

- [ ] `ruff` is a dev dependency.
- [ ] `uv run ruff check .` passes.
- [ ] The workflow file exists.
- [ ] The PR checks run on GitHub.
- [ ] The PR is merged after checks pass.

---

## When to use / when not to

| Decision | Use it when | Avoid it when |
|---|---|---|
| **Git** | Always, for any code you care about | Never skip it |
| **Feature branch** | Any change beyond a trivial typo | A one-line docs fix on a solo repo is fine on `main` |
| **Pull request** | You want review, CI, or a record | A throwaway experiment you will delete |
| **Squash merge** | You want one clean commit per PR | You need the individual commits preserved |
| **Merge commit** | You want explicit branch history | You want a perfectly linear log |
| **Rebase** | Cleaning up your own local branch | The branch is shared with others |
| **Tag** | Marking a release or milestone | Every commit |
| **PaaS (Render, Railway)** | You want to ship fast with managed HTTPS | You need full OS control or custom networking |
| **VPS** | You need control, custom services, or lower cost at scale | You do not want to manage Linux, security, backups |
| **Public repo** | Learning, portfolio, open source | The code or data is sensitive |
| **Private repo** | Client work, internal tools | You want to share and showcase the code |

---

## Common errors and fixes

| Error | Likely cause | Fix |
|---|---|---|
| `git: command not found` | Git not installed or PATH not refreshed | Reopen PowerShell; reinstall Git |
| `Author identity unknown` | `user.name` or `user.email` missing | Set them with `git config --global` |
| `fatal: not a git repository` | You are in the wrong folder | `cd` into the project; check `git status` |
| `src refspec main does not match any` | No commit yet, or wrong branch name | Commit first; check `git branch --show-current` |
| `remote origin already exists` | A remote is already configured | `git remote -v`, then `git remote set-url origin <url>` |
| `failed to push some refs` | Remote has commits you do not have | `git pull --rebase`, resolve, then push |
| `Updates were rejected because the remote contains work` | Same as above | Pull before pushing |
| `Permission denied (publickey)` | SSH key not configured | Use `gh auth login` with HTTPS, or add an SSH key |
| `Repository not found` | Wrong URL or no access | Check the URL and GitHub permissions |
| `CONFLICT (content)` | Two branches changed the same lines | Edit the conflict markers, `git add`, `git commit` |
| Detached HEAD | You checked out a commit, not a branch | `git switch main` or create a branch |
| `gh: command not found` | GitHub CLI not installed or PATH stale | Reopen PowerShell; reinstall `gh` |
| `gh auth status` says not logged in | No token | `gh auth login` |
| Render build fails: `No module named fastapi` | Dependencies not installed | Check `pyproject.toml`, `uv.lock`, build command |
| Render: `No open ports detected` | Wrong host or port | Bind `0.0.0.0` and `$PORT` |
| Render: health check fails | `/health` not `200` or wrong path | Fix the endpoint; set Health Check Path to `/health` |
| Render: first request is slow | Free tier spun down | Wait for the cold start; upgrade if needed |
| `.env` was committed | `.gitignore` missing or file added before ignore | Remove it from tracking, rotate secrets, then fix `.gitignore` |
| `uv.lock` conflict | Two branches changed dependencies | Resolve, run `uv lock`, commit the result |
| `git revert` says “is a merge but no -m option was given” | You are reverting a merge commit | `git revert -m 1 <sha>` |

### Resolving a merge conflict

When Git cannot combine changes automatically:

```text
<<<<<<< HEAD
main version
=======
feature version
>>>>>>> feature/version
```

1. Open the file in VS Code.
2. Choose the correct content, or combine both.
3. Delete the conflict markers.
4. Save.
5. `git add <file>`
6. `git commit`

VS Code’s merge editor makes this easier. Use it.

---

## Practice

Do the exercises before opening the solutions.

### Exercise 1 — Read the three states

Create a small change in `README.md`. Run `git status`, `git diff`, `git add README.md`, `git status`, and `git diff --staged`. Explain what changed at each step.

<details>
<summary>Show solution</summary>

```powershell
git status
git diff
git add README.md
git status
git diff --staged
```

- `git status` shows the file as modified in the working tree.
- `git diff` shows unstaged changes.
- `git add` moves the change to the staging area.
- `git status` shows it under “Changes to be committed.”
- `git diff --staged` shows exactly what will go into the next commit.

</details>

### Exercise 2 — Write five commit messages

Write five Conventional Commit messages for changes you might make this week.

<details>
<summary>Show solution</summary>

```text
feat: add version endpoint
fix: return 404 for missing task
docs: document local setup
test: cover health endpoint
chore: upgrade dependencies
```

Format: `type(scope): imperative summary`. Use the body to explain **why**, not what.

</details>

### Exercise 3 — Branch and squash merge

Create a branch, make two commits, open a PR, squash merge it, and explain what happened to the two commits.

<details>
<summary>Show solution</summary>

```powershell
git switch -c feature/docs
# make two changes and commit each
git push -u origin feature/docs
gh pr create --fill --base main
gh pr merge --squash --delete-branch
git switch main
git pull --rebase
```

The two branch commits become one squashed commit on `main`. The branch history remains on the PR page but not in `main`’s linear history.

</details>

### Exercise 4 — Unstage and discard

Stage a change, unstage it, then discard it.

<details>
<summary>Show solution</summary>

```powershell
git add README.md
git restore --staged README.md
git restore README.md
```

`git restore --staged` moves the change back to the working tree. `git restore` discards the working-tree change.

</details>

### Exercise 5 — Recover a deleted file

Delete `README.md`, commit the deletion, then restore it from the previous commit.

<details>
<summary>Show solution</summary>

```powershell
Remove-Item README.md
git add README.md
git commit -m "docs: remove readme"
git log --oneline -3
git checkout HEAD~1 -- README.md
git add README.md
git commit -m "docs: restore readme"
```

`git checkout <commit> -- <file>` copies the file from that commit into your working tree and staging area.

</details>

### Exercise 6 — Revert vs reset

Explain why `git revert` is safer than `git reset --hard` on a shared branch.

<details>
<summary>Show solution</summary>

`git revert` creates a new commit that undoes an earlier change. History is preserved, so teammates are not surprised.

`git reset --hard` moves the branch pointer and discards commits. On a shared branch, this rewrites history and can destroy others’ work. Use it only on local, unshared work.

</details>

### Exercise 7 — Confirm `.env` is ignored

Create `.env`, run `git status`, and confirm it does not appear. Then confirm `.env.example` is tracked.

<details>
<summary>Show solution</summary>

```powershell
Set-Content .env "SECRET_KEY=dev-only"
git status
git check-ignore -v .env
git ls-files .env.example
```

`.env` should be ignored. `.env.example` should be listed as tracked.

</details>

### Exercise 8 — Create and push a tag

Create an annotated tag `v0.1.0`, verify it, and push it.

<details>
<summary>Show solution</summary>

```powershell
git tag -a v0.1.0 -m "Hello API v0.1.0"
git tag
git show v0.1.0 --stat
git push origin v0.1.0
```

A normal `git push` does not push tags unless configured, so push the tag explicitly.

</details>

### Exercise 9 — Create and resolve a conflict

Create two branches that change the same line, merge them, resolve the conflict, and commit.

<details>
<summary>Show solution</summary>

```powershell
git switch -c feature/a
# edit the same line
git add .
git commit -m "feat: change a"

git switch main
# edit the same line differently
git add .
git commit -m "feat: change main"

git merge feature/a
# edit the file, remove <<<<<<< ======= >>>>>>>
git add <file>
git commit -m "merge: resolve conflict"
```

The merge commit records the resolution. The final file contains only the content you kept.

</details>

### Exercise 10 — Break and roll back

Break `/health`, deploy, roll back, and record your RTO.

<details>
<summary>Show solution</summary>

Follow Part G. Record:

- The commit hash of the bad change.
- The time the deploy started.
- The time `/health` returned `200` again.
- Whether you used a platform rollback, a Git revert, or both.

The elapsed time is your measured RTO for this exercise.

</details>

### Exercise 11 — Compare merge and rebase

Create a branch with two commits. Merge it into `main` with a merge commit. Then recreate the experiment with `git rebase main` and compare the logs.

<details>
<summary>Show solution</summary>

Merge:

```powershell
git switch main
git merge --no-ff feature/example -m "merge: feature example"
git log --oneline --graph --decorate
```

Rebase:

```powershell
git switch feature/example
git rebase main
git switch main
git merge --ff-only feature/example
git log --oneline --graph --decorate
```

Merge preserves the branch shape and adds a merge commit. Rebase produces a linear history and rewrites the branch commits.

</details>

### Exercise 12 — Add CI

Add `ruff` and a GitHub Actions workflow that runs `uv run ruff check .` on every push and pull request.

<details>
<summary>Show solution</summary>

```powershell
uv add --dev ruff
mkdir .github\workflows
```

`FILE: .github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v10.3.3
      - run: uv sync --frozen
      - run: uv run ruff check .
```

Commit, push, open a PR, and watch `gh pr checks`.

</details>

---

## Active recall

Answer with the book closed.

1. What is the difference between the working tree, the staging area, and the local repository?
2. What does a commit contain?
3. What is a branch, really?
4. What does `git push -u origin main` do?
5. What is the difference between `git fetch` and `git pull`?
6. Why is `main` kept deployable?
7. Why is `git revert` safer than `git reset --hard` on a shared branch?
8. What belongs in `.env.example`, and what must never be there?
9. Why must the start command bind to `0.0.0.0` and `$PORT` on a PaaS?
10. Why is `--reload` dangerous in production?
11. What is a health check, and why does it matter during deployment?
12. What is the difference between a tag and a release?

<details>
<summary>Show answers</summary>

1. The working tree is your files; the staging area is what will go into the next commit; the local repository is the committed history.
2. A snapshot of tracked files, parent commit, author/committer, timestamp, message, and hash.
3. A movable pointer to a commit. `HEAD` points to the current branch.
4. It pushes `main` to `origin` and sets `origin/main` as the upstream tracking branch.
5. `fetch` downloads remote changes without merging; `pull` fetches and then merges or rebases.
6. So you can ship at any time, roll back predictably, and avoid long-lived integration risk.
7. `revert` adds a new commit that undoes a change and preserves history; `reset --hard` rewrites history and can destroy others’ work.
8. Variable names and safe placeholders. Never real secrets.
9. `0.0.0.0` accepts connections from outside the container; `$PORT` is the port the platform assigned.
10. It watches files and restarts workers, causing downtime, duplicate processes, and unpredictable behavior.
11. An endpoint the platform probes to decide if the app is alive. A failing health check prevents a bad deploy from receiving traffic.
12. A tag is a Git label on a commit; a release is a tag plus notes and artifacts on GitHub.

</details>

---

## Spaced repetition

| Review | Prompt |
|---|---|
| Day 1 | Recreate the repo from scratch, commit, and push. |
| Day 3 | Explain the four Git areas and the three daily commands. |
| Day 7 | Practice a revert and a platform rollback. |
| Day 14 | Teach branching and PRs to a friend. |
| Day 30 | Add CI, make a release, and deploy from a clean clone. |

---

## Quick reference

### Daily Git

| Command | What it does |
|---|---|
| `git status` | Show working tree and staging state |
| `git diff` | Show unstaged changes |
| `git diff --staged` | Show staged changes |
| `git add .` | Stage all non-ignored changes |
| `git add <file>` | Stage one file |
| `git commit -m "..."` | Commit staged changes |
| `git log --oneline --graph --decorate` | Read history |
| `git switch <branch>` | Switch branches |
| `git switch -c <branch>` | Create and switch |
| `git merge <branch>` | Merge into current branch |
| `git pull --rebase` | Fetch and replay local commits |
| `git push` | Push current branch |
| `git push -u origin <branch>` | Push and set upstream |

### Undo toolkit

| Situation | Command |
|---|---|
| Unstage a file | `git restore --staged <file>` |
| Discard local changes | `git restore <file>` |
| Fix the last commit message | `git commit --amend` |
| Undo a pushed commit | `git revert <sha>` |
| Recover a file from a commit | `git checkout <sha> -- <file>` |
| See where `HEAD` has been | `git reflog` |
| Temporarily save work | `git stash push -m "..."` |
| Restore stashed work | `git stash pop` |
| Find who changed a line | `git blame <file>` |
| Find the commit that broke it | `git bisect` |

> **Never** run `git reset --hard` on work you have not backed up. **Never** force-push `main` on a shared repository.

### Branch and PR flow

```text
main → feature/xyz → commit → push → PR → checks → squash merge → pull main
```

### Conventional commits

| Type | Use |
|---|---|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation |
| `refactor` | Code change without behavior change |
| `test` | Tests |
| `chore` | Maintenance |
| `perf` | Performance |
| `ci` | CI configuration |
| `build` | Build system or dependencies |

Format: `type(scope): imperative summary`.

### GitHub CLI

| Command | What it does |
|---|---|
| `gh auth status` | Check login |
| `gh auth login` | Log in |
| `gh repo create` | Create a repository |
| `gh repo view --web` | Open the repo in a browser |
| `gh pr create --fill` | Open a PR from commits |
| `gh pr view --web` | Open the PR |
| `gh pr checks` | Show CI checks |
| `gh pr merge --squash --delete-branch` | Merge and clean up |
| `gh run list` | List workflow runs |
| `gh release create v0.1.0 --generate-notes` | Create a release |

### Deployment checklist

- [ ] App boots from a clean environment.
- [ ] Build command installs from the lockfile.
- [ ] Start command binds `0.0.0.0` and `$PORT`.
- [ ] `/health` returns `200`.
- [ ] Secrets come from the platform, not the repo.
- [ ] Logs are visible in the dashboard.
- [ ] Auto-deploy is on `main`.
- [ ] You know how to roll back.
- [ ] You have practiced a rollback.
- [ ] You know the free-tier sleep behavior.

### Render settings

| Setting | Value |
|---|---|
| Build Command | `uv sync --frozen --no-dev` |
| Start Command | `uv run --no-dev --frozen uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |
| Branch | `main` |

---

## What just happened

You turned a local folder into a real service:

- Git recorded snapshots of your work.
- A branch isolated a change.
- A pull request reviewed and merged it.
- GitHub stored the remote copy.
- Render built and deployed the app.
- A health check proved it was alive.
- A rollback brought it back.
- A tag marked the release.

You also learned the habits that keep this safe: small commits, clear messages, no secrets in the repo, deploy from `main`, verify health, and practice recovery.

## Next

Next chapter: `03-sql-and-database-design.md` (planned). You will design a schema, write SQL by hand, and connect a real database to the Task API.

## Resources

- [Pro Git (free book)](https://git-scm.com/book/en/v2)
- [GitHub Skills](https://skills.github.com/)
- [Conventional Commits](https://www.conventionalcommits.org/)
- [Oh Shit, Git!?!](https://ohshitgit.com/)
- [uv documentation](https://docs.astral.sh/uv/)
- [FastAPI — First Steps](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [Render — Deploy a FastAPI App](https://render.com/docs/deploy-fastapi)
- [Render — uv version](https://render.com/docs/uv-version)
- [The Twelve-Factor App](https://12factor.net/)
- [GitHub Actions documentation](https://docs.github.com/en/actions)
- [astral-sh/setup-uv](https://github.com/astral-sh/setup-uv)
