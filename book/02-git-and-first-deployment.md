# 02 — Git, GitHub, and Your First Deployment

> **You are here:** Phase 1 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → **02 Git & First Deployment** → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md)
>
> **Roadmap reference:** [Part 2 — Git, GitHub, and Your First Deployment](../Python-Backend-Engineering-90-Days.md#part-2-git-github-and-your-first-deployment)

## What you will build

You will create a real repository, make a real pull request, and deploy a real public API:

```text
task-api/
├── app/
│   ├── __init__.py
│   └── main.py               # FastAPI Hello API
├── .env.example              # names of required variables, no secrets
├── .gitignore
├── .python-version
├── CHANGELOG.md
├── README.md
├── Taskfile.yml              # one-command development tasks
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
- A `Taskfile.yml` (and optional `Makefile`) that runs the daily commands.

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
| **Task runner** | A tool that names and runs project commands from one file. | `task lint` |
| **Taskfile** | The YAML file Task reads. | `Taskfile.yml` |
| **Makefile** | The file GNU Make reads; recipes start with a tab. | `make lint` |
| **Target / task** | One named command inside the runner. | `test:`, `lint:` |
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

RUN IN: PowerShell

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

> **Analogy:** A commit is like a photograph of your entire project at a moment in time. `git add` puts a photo in the stack to be developed. `git commit` develops it and files it in the archive. `git push` sends a copy to the off-site backup.

### A.2 The four places your code lives

| Place | What it is | Command that moves code there |
|---|---|---|
| **Working tree** | Your actual files | Edit in VS Code |
| **Staging area** | Changes selected for the next commit | `git add` |
| **Local repository** | Commits on your machine | `git commit` |
| **Remote** | GitHub's copy | `git push` |

A change travels:

```text
working tree → staging area → local repository → remote
             git add        git commit         git push
```

> **Analogy:** The working tree is your desk. The staging area is a tray of papers you've decided to file. The local repository is your filing cabinet. The remote is the off-site backup in a fireproof vault.

### A.3 What a commit contains

A commit contains:

- A snapshot of the tracked files.
- A pointer to the parent commit.
- The author and committer.
- A timestamp.
- A message.
- A unique hash such as `a1b2c3d`.

The hash is how Git names the commit. You will use short hashes in commands.

> **Analogy:** A commit is a sealed envelope containing a complete project photo, a note saying which envelope came before it, your signature, the date, a message, and a tamper-proof ID number.

### A.4 The commit graph and branches

```mermaid
flowchart LR
    A["commit A"] --> B["commit B"] --> C["commit C"]
    C --> D["feature/version"]
    C --> E["main"]
    D --> F["merge"]
    E --> F
```

```mermaid
graph TD
    Commit["Commit\n(snapshot + parent + metadata)"]
    Branch["Branch\n(movable pointer to commit)"]
    HEAD["HEAD\n(points to current branch)"]
    Remote["Remote\n(GitHub's copy)"]

    Commit --> Branch
    Branch --> HEAD
    Branch --> Remote

    style Commit fill:#e1f5ff
    style Branch fill:#fff4e1
    style HEAD fill:#f0e1ff
    style Remote fill:#e1ffe1
```

A branch is just a movable pointer to a commit. Creating a branch is cheap. Switching branches changes which snapshot is in your working tree.

`HEAD` points to your current branch and commit. `HEAD -> main` means you are on `main`.

> **Analogy:** A branch is like a bookmark in a book. Moving the bookmark doesn't copy pages; it just marks a different place. `HEAD` is your finger on the current page.

### Checkpoint A

- [ ] I can explain the working tree, staging area, local repository, and remote.
- [ ] I can explain what a commit contains.
- [ ] I can explain what a branch is.
- [ ] I know what `HEAD` means.

## Production considerations (Part A)

- The four-area mental model (working tree, staging area, local repo, remote) maps directly to CI/CD pipelines: source → build → artifact registry → deployment target.
- In production systems, the "remote" is often an artifact repository (Docker registry, PyPI, npm) rather than a Git host.
- Branch strategies (GitFlow, trunk-based) are the production expression of the branch pointer concept.

## Security notes (Part A)

- Never commit secrets. The staging area is a safety net—review `git diff --staged` before committing.
- Signed commits (`git commit -S`) provide non-repudiation in regulated environments.
- The commit hash is a cryptographic fingerprint; tampering with history changes all subsequent hashes.

---

## Hint-Ladder Exercises (Part A)

### Exercise A.1 — Visualize the four areas
**Task:** Create a temporary folder, initialize Git, create a file, and trace it through all four areas.

**Hint 1:** `mkdir git-demo && cd git-demo && git init`
**Hint 2:** Create a file, run `git status`, then `git add`, then `git status` again.
**Hint 3:** Commit, then run `git status` and `git log --oneline`.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
mkdir git-demo
cd git-demo
git init
echo "hello" > file.txt
git status
git add file.txt
git status
git commit -m "initial"
git status
git log --oneline
```

</details>

### Exercise A.2 — Inspect a commit
**Task:** Look at the raw content of the commit you just created.

**Hint 1:** Use `git show --stat HEAD` to see metadata and files.
**Hint 2:** Use `git cat-file -p HEAD` to see the raw commit object.
**Hint 3:** Notice the tree, parent, author, committer, and message fields.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git show --stat HEAD
git cat-file -p HEAD
```

</details>

### Exercise A.3 — Branch and switch
**Task:** Create a branch, make a change, switch back, and observe the working tree change.

**Hint 1:** `git switch -c feature/test`
**Hint 2:** Edit a file, commit, then `git switch main`.
**Hint 3:** Check the file content—it reverts to the main version.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git switch -c feature/test
echo "feature" > file.txt
git add file.txt
git commit -m "feature change"
git switch main
type file.txt
```

</details>

---

## Active recall — Part A

**Basic (5):** What are the four Git areas? What is a commit hash? What does `HEAD` point to? What is the difference between `git add` and `git commit`? Why is a branch cheap?
**Conceptual (5):** Snapshot vs diff model? Why content-addressable hashes? What happens to the working tree when you switch branches? Branch vs tag? Merge vs rebase?
**Coding (3):** Run `git status`; stage and commit a change; create and switch to a branch; show the graph; inspect one commit.
**Real-world scenario (2):** A colleague only knows SVN; explain the staging area. You are in a detached HEAD; how do you recover?
**Explain it to a child (1):** Explain the four-area model with a physical analogy.

## Part B — Create the project and first commit

### B.1 Create the project

Create a workspace folder and initialize the project with `uv`.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Change to workspace | `cd C:\Users\<your-name>\projects\backend-journey` | `cd C:\Users\<your-name>\projects\backend-journey` | `cd ~/projects/backend-journey` |
| Initialize project | `uv init --bare --vcs none task-api` | `uv init --bare --vcs none task-api` | `uv init --bare --vcs none task-api` |
| Enter project | `cd task-api` | `cd task-api` | `cd task-api` |

`EXPECTED:`

```text
Initialized project `task-api` at `C:\Users\<your-name>\projects\backend-journey\task-api`
```

> **Analogy:** `uv init` is like laying the foundation of a house. `--bare` means "just the foundation, no framing yet." `--vcs none` means "don't call the surveyor (Git) until I'm ready."

`--bare` creates only `pyproject.toml`. We will create the app structure ourselves. `--vcs none` stops uv from creating a Git repository before you are ready; you will run `git init` yourself so you can see each step.

### B.2 Pin Python and add dependencies

Pin the Python version and add FastAPI with Uvicorn.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Pin Python | `uv python pin 3.12` | `uv python pin 3.12` | `uv python pin 3.12` |
| Add dependencies | `uv add fastapi "uvicorn[standard]"` | `uv add fastapi "uvicorn[standard]"` | `uv add fastapi "uvicorn[standard]"` |
| Verify Python | `uv run python --version` | `uv run python --version` | `uv run python --version` |
| Verify packages | `uv run python -c "import fastapi, uvicorn; print(fastapi.__version__, uvicorn.__version__)"` | `uv run python -c "import fastapi, uvicorn; print(fastapi.__version__, uvicorn.__version__)"` | `uv run python -c "import fastapi, uvicorn; print(fastapi.__version__, uvicorn.__version__)"` |

`EXPECTED:` uv writes `.python-version`, creates `uv.lock`, creates `.venv`, and installs FastAPI and Uvicorn. Then a Python 3.12 version and two package versions.

> **Analogy:** `uv python pin` is like specifying "this house requires 2x4 lumber of grade X." `uv add` is like ordering the lumber and having it delivered to the site. `uv.lock` is the signed delivery receipt showing exactly what arrived.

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

> **Analogy:** The `FastAPI` object is the building. Each `@app.get` is a door with a sign. The function behind the door is the room. `os.getenv` reads the building's configuration from the environment.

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

> **Analogy:** `.gitignore` is the "do not pack" list for your moving truck. `.venv/` is the furniture that stays. `.env` is the safe with your jewelry—never on the truck.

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

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Generate secret | `python -c "import secrets; print(secrets.token_urlsafe(32))"` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` |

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

> **Analogy:** The README is the "for sale" sign with the address and features. The CHANGELOG is the renovation history—what was added, fixed, or removed and when.

### B.7 Initialize Git

Initialize the Git repository and configure your identity.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Initialize repo | `git init -b main` | `git init -b main` | `git init -b main` |
| Set default branch | `git config --global init.defaultBranch main` | `git config --global init.defaultBranch main` | `git config --global init.defaultBranch main` |
| Check name | `git config --global user.name` | `git config --global user.name` | `git config --global user.name` |
| Check email | `git config --global user.email` | `git config --global user.email` | `git config --global user.email` |
| Set name (if needed) | `git config --global user.name "Your Name"` | `git config --global user.name "Your Name"` | `git config --global user.name "Your Name"` |
| Set email (if needed) | `git config --global user.email "you@example.com"` | `git config --global user.email "you@example.com"` | `git config --global user.email "you@example.com"` |

`EXPECTED:` `Initialized empty Git repository in C:/Users/<your-name>/projects/backend-journey/task-api/.git/`

> **Analogy:** `git init` is like installing a security camera system in your house. Every change is now recorded. `git config` is putting your name on the deed.

### B.8 Stage and inspect

See what Git sees, stage everything, and inspect the staged changes.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Check status | `git status` | `git status` | `git status` |
| Stage all | `git add .` | `git add .` | `git add .` |
| Check status | `git status` | `git status` | `git status` |
| Inspect staged | `git diff --staged` | `git diff --staged` | `git diff --staged` |

`EXPECTED:` First `git status` shows untracked files. After `git add .`, shows "Changes to be committed" with all 9 files. `git diff --staged` shows the full content of each new file.

Notice what is **missing**: `.venv/` and `.env` do not appear. `.gitignore` is working.

> **Analogy:** `git status` is walking through the house with a clipboard. `git add .` is putting a "pack this" sticker on everything. `git diff --staged` is reading the labels before sealing the boxes.

> **`git add` does not save a commit.** It only selects changes for the next commit. You can still unstage with `git restore --staged <file>`.

### B.9 Commit

RUN IN: PowerShell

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

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Check status | `git status` | `git status` | `git status` |

`EXPECTED:`

```text
On branch main
nothing to commit, working tree clean
```

> **Analogy:** `git commit` is sealing the boxes and putting them in the warehouse. The hash `a1b2c3d` is the warehouse receipt number.

### B.10 Read the history

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| View log | `git log --oneline --graph --decorate` | `git log --oneline --graph --decorate` | `git log --oneline --graph --decorate` |
| Show last commit | `git show --stat HEAD` | `git show --stat HEAD` | `git show --stat HEAD` |

`EXPECTED:`

```text
* a1b2c3d (HEAD -> main) chore: scaffold task-api
```

> **Windows line-ending warning:** Git may warn "LF will be replaced by CRLF". That is normal on Windows. Do not panic. A `.gitattributes` file can standardize line endings later.

### Checkpoint B

- [ ] `task-api` exists with `app/main.py`.
- [ ] `.venv/` and `.env` are ignored.
- [ ] `.env.example` is tracked.
- [ ] `uv.lock` is tracked.
- [ ] The first commit exists.
- [ ] `git status` says the working tree is clean.

## Production considerations (Part B)

- The `uv.lock` file is your supply-chain anchor. In production, use `uv sync --frozen` to guarantee bit-for-bit identical dependencies.
- Pinning Python with `.python-version` ensures the same interpreter everywhere. Consider also pinning in Docker with `FROM python:3.12-slim`.
- The `.gitignore` pattern `.env*` prevents accidental secret leaks. In production, use a secrets manager (AWS Secrets Manager, HashiCorp Vault, Azure Key Vault) instead of `.env` files.
- Conventional commit messages (`chore:`, `feat:`, `fix:`) enable automated changelog generation and semantic versioning in CI/CD.

## Security notes (Part B)

- Never commit `.env` or any file matching `.env*`. The `!.env.example` exception is intentional—it allows the template while blocking secrets.
- `uv.lock` contains hashes of all dependencies. Verify it matches the official registry before deploying.
- The `SECRET_KEY` in `.env.example` is a placeholder. Generate a cryptographically secure value for each environment.
- Git commits are immutable. If a secret is committed, rotate it immediately and consider using `git filter-repo` or BFG Repo-Cleaner to purge history.

---

## Hint-Ladder Exercises (Part B)

### Exercise B.1 — Create and verify a project
**Task:** Create a new project folder, initialize with `uv`, add a dependency, and verify the lockfile exists.

**Hint 1:** Use `uv init --bare test-project` then `cd test-project`.
**Hint 2:** Add a package with `uv add requests`.
**Hint 3:** Check that `uv.lock` and `.python-version` were created.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
uv init --bare test-project
cd test-project
uv add requests
ls uv.lock .python-version
```

</details>

### Exercise B.2 — Inspect the lockfile
**Task:** Open `uv.lock` and find the exact version and hash for `fastapi`.

**Hint 1:** The lockfile is TOML format. Look for `[[package]]` sections.
**Hint 2:** Each package has `name`, `version`, and `hashes` fields.
**Hint 3:** The hashes are SHA-256. They verify download integrity.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
type uv.lock | findstr /A:0E "fastapi" -A 5
# Or open in VS Code and search for "fastapi"
```

</details>

### Exercise B.3 — Stage and unstage
**Task:** Create a file, stage it, inspect the staged diff, then unstage it.

**Hint 1:** `echo "test" > test.txt` then `git add test.txt`.
**Hint 2:** `git diff --staged` shows what will be committed.
**Hint 3:** `git restore --staged test.txt` unstages it.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
echo "test" > test.txt
git add test.txt
git diff --staged
git restore --staged test.txt
git status
```

</details>

### Exercise B.4 — Write a conventional commit
**Task:** Make a change, stage it, and commit with a proper conventional commit message.

**Hint 1:** Use format `type(scope): description`. Types: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`.
**Hint 2:** The scope is optional but helpful (e.g., `feat(api): add health endpoint`).
**Hint 3:** The description is imperative: "add" not "added" or "adds".

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
echo "# Test" > docs.md
git add docs.md
git commit -m "docs: add test documentation"
```

</details>

### Exercise B.5 — Verify .gitignore
**Task:** Create a file that should be ignored, verify it doesn't appear in `git status`.

**Hint 1:** Create `.env` with `echo "SECRET=123" > .env`.
**Hint 2:** Run `git status`—it should not appear.
**Hint 3:** Run `git check-ignore -v .env` to see which rule ignores it.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
echo "SECRET=123" > .env
git status
git check-ignore -v .env
```

</details>

---

## Active recall — Part B

**Basic (5):** What does `uv init` create? What does `uv add` do? What is `uv.lock`? What belongs in `.gitignore`? What is the first commit?
**Conceptual (5):** `pyproject.toml` vs `uv.lock`? Why commit the lockfile? `.env` vs `.env.example`? Why conventional commits? Why README and CHANGELOG?
**Coding (3):** Create a uv project; add a dependency; write `.gitignore`; stage and commit; show the log.
**Real-world scenario (2):** A lockfile conflicts during merge; how do you resolve it? You committed `.env`; what now?
**Explain it to a child (1):** Explain a lockfile to a 10-year-old.

## Part C — Run and verify locally

### C.1 Start the development server

Start the FastAPI development server with auto-reload.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Start server | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` |

`EXPECTED:`

```text
INFO:     Will watch for changes in these directories: ['...\task-api']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [...]
INFO:     Started server process [...]
INFO:     Application startup complete.
```

> **Analogy:** `uv run uvicorn ... --reload` is like starting a watchman who rebuilds the house instantly whenever you move a wall. The `--reload` flag is the watchman.

Leave this terminal running.

### C.2 Test the endpoints

Test each endpoint with curl.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Test root | `curl.exe -s http://127.0.0.1:8000/` | `curl.exe -s http://127.0.0.1:8000/` | `curl -s http://127.0.0.1:8000/` |
| Test health | `curl.exe -s http://127.0.0.1:8000/health` | `curl.exe -s http://127.0.0.1:8000/health` | `curl -s http://127.0.0.1:8000/health` |
| Test config | `curl.exe -s http://127.0.0.1:8000/config` | `curl.exe -s http://127.0.0.1:8000/config` | `curl -s http://127.0.0.1:8000/config` |
| Check status | `curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:8000/health` | `curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:8000/health` | `curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/health` |

`EXPECTED:`

```text
{"message":"Hello, backend!","status":"ok"}
{"status":"healthy"}
{"environment":"development","log_level":"info"}
```

Status code check:

```text
200
```

> **Analogy:** `curl` is a messenger you send to the house. `-s` means "don't tell me about the journey." `-o NUL` (or `/dev/null`) means "throw away the response body." `-w "%{http_code}\n"` means "just tell me the number on the door."

### C.3 Test environment variables

Stop the server with **Ctrl+C**, then set variables and restart.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Set ENVIRONMENT | `$env:ENVIRONMENT = "production"` | `set ENVIRONMENT=production` | `export ENVIRONMENT=production` |
| Set LOG_LEVEL | `$env:LOG_LEVEL = "debug"` | `set LOG_LEVEL=debug` | `export LOG_LEVEL=debug` |
| Start server | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` |
| Test config | `curl.exe -s http://127.0.0.1:8000/config` | `curl.exe -s http://127.0.0.1:8000/config` | `curl -s http://127.0.0.1:8000/config` |
| Clear ENVIRONMENT | `Remove-Item Env:ENVIRONMENT` | `set ENVIRONMENT=` | `unset ENVIRONMENT` |
| Clear LOG_LEVEL | `Remove-Item Env:LOG_LEVEL` | `set LOG_LEVEL=` | `unset LOG_LEVEL` |

`EXPECTED:`

```text
{"environment":"production","log_level":"debug"}
```

> **Why this matters:** Production configuration comes from environment variables, not from code. The same code runs locally and in the cloud with different values.

> **Analogy:** Environment variables are like the building's utility connections. The same building (code) works differently when connected to city water vs. a well (different environments). You don't rebuild the building to change the water source.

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

> **Analogy:** `/docs` is the building's directory sign. `/openapi.json` is the machine-readable blueprint. Both are generated automatically from the room labels (route decorators).

### C.5 Stop the server

Press **Ctrl+C** in the terminal running Uvicorn.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Stop server | `Ctrl+C` | `Ctrl+C` | `Ctrl+C` |

### Checkpoint C

- [ ] The server starts without errors.
- [ ] `/` returns the hello JSON.
- [ ] `/health` returns `200`.
- [ ] `/config` reflects environment variables.
- [ ] `/docs` opens.
- [ ] I can stop the server cleanly.

## Production considerations (Part C)

- Never use `--reload` in production. It consumes extra memory, adds latency, and can cause duplicate request processing.
- In production, run multiple worker processes: `uvicorn app.main:app --workers 4` (adjust for CPU cores).
- Bind to `0.0.0.0` in containers, not `127.0.0.1`, so traffic from the load balancer reaches the app.
- Health checks must be lightweight. `/health` should not query databases or external services.
- The `/config` endpoint is a debugging aid. Remove or restrict it in production to prevent information leakage.

## Security notes (Part C)

- Environment variables are visible in process listings (`ps aux e` on Linux, Process Explorer on Windows). Do not put secrets in them if avoidable; use a secrets manager.
- The `/config` endpoint exposes non-sensitive config. Ensure it never returns secrets, tokens, or internal IPs.
- `curl -v` shows request/response headers. In production, use `--no-verbose` or structured logging instead of ad-hoc curl debugging.
- The `--reload` watcher uses file system events. In shared environments, this could theoretically expose file access patterns.

---

## Hint-Ladder Exercises (Part C)

### Exercise C.1 — Start and verify the server
**Task:** Start the server, verify all three endpoints return expected JSON, and check the health status code.

**Hint 1:** Run `uv run uvicorn app.main:app --reload` in one terminal.
**Hint 2:** In another terminal, test each endpoint with `curl.exe -s`.
**Hint 3:** Use `curl.exe -s -o NUL -w "%{http_code}\n"` for the status code.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Terminal 1
uv run uvicorn app.main:app --reload

# Terminal 2
curl.exe -s http://127.0.0.1:8000/
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s http://127.0.0.1:8000/config
curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:8000/health
```

</details>

### Exercise C.2 — Environment variable override
**Task:** Stop the server, set `ENVIRONMENT=staging` and `LOG_LEVEL=warning`, restart, and verify `/config` reflects the changes.

**Hint 1:** Use `$env:VAR = "value"` in PowerShell to set variables for the current session.
**Hint 2:** The variables only affect the current terminal session.
**Hint 3:** Clear them with `Remove-Item Env:VAR` when done.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Stop server with Ctrl+C
$env:ENVIRONMENT = "staging"
$env:LOG_LEVEL = "warning"
uv run uvicorn app.main:app --reload

# In another terminal
curl.exe -s http://127.0.0.1:8000/config

# Cleanup
Remove-Item Env:ENVIRONMENT
Remove-Item Env:LOG_LEVEL
```

</details>

### Exercise C.3 — Inspect OpenAPI schema
**Task:** Fetch `http://127.0.0.1:8000/openapi.json` and find the `/health` operation definition.

**Hint 1:** Use `curl -s http://127.0.0.1:8000/openapi.json | python -m json.tool` for pretty output.
**Hint 2:** Look under `paths -> /health -> get`.
**Hint 3:** Notice the `responses` object describes the 200 response schema.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
curl.exe -s http://127.0.0.1:8000/openapi.json | python -m json.tool
```

</details>

### Exercise C.4 — Test without reload
**Task:** Start the server without `--reload`, make a request, then stop it. Compare startup time.

**Hint 1:** `uv run uvicorn app.main:app` (no `--reload`).
**Hint 2:** Notice faster startup and no reloader process.
**Hint 3:** This is how production starts.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
uv run uvicorn app.main:app
# Test in another terminal
curl.exe -s http://127.0.0.1:8000/health
# Ctrl+C to stop
```

</details>

---

## Active recall — Part C

**Basic (5):** What starts the FastAPI server? What does `--reload` do? What does `/health` return? Where are the docs? How do you stop the server?
**Conceptual (5):** `127.0.0.1` vs `0.0.0.0`? What does `$PORT` mean? Why no `--reload` in production? How do environment variables reach the app? What does OpenAPI describe?
**Coding (3):** Start uvicorn; curl `/health`; override an environment variable; open `/docs`; run without reload.
**Real-world scenario (2):** Port 8000 is already in use; how do you diagnose it? The app works locally but not on Render; what do you check?
**Explain it to a child (1):** Explain a development server to a 10-year-old.

## Part D — Push to GitHub

### D.1 Verify GitHub CLI auth

Check that you're authenticated with GitHub CLI.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Check auth | `gh auth status` | `gh auth status` | `gh auth status` |
| Login (if needed) | `gh auth login` | `gh auth login` | `gh auth login` |

`EXPECTED:` something like:

```text
github.com
  ✓ Logged in to github.com account <your-username>
```

> **Analogy:** `gh auth status` is checking if you have the key to the storage facility. `gh auth login` is getting the key made.

### D.2 Create the remote repository

Create the GitHub repository and push your local commits.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create repo & push | `gh repo create task-api --public --source=. --remote=origin --push` | `gh repo create task-api --public --source=. --remote=origin --push` | `gh repo create task-api --public --source=. --remote=origin --push` |
| Alternative name | `gh repo create task-api-<your-initials> --public --source=. --remote=origin --push` | `gh repo create task-api-<your-initials> --public --source=. --remote=origin --push` | `gh repo create task-api-<your-initials> --public --source=. --remote=origin --push` |

`EXPECTED:` something like:

```text
✓ Created repository <your-username>/task-api on GitHub
✓ Added remote origin
✓ Pushed commits to https://github.com/<your-username>/task-api.git
```

> **Public vs private:** A public repo is fine for learning and helps you share your work. Never put secrets in either kind of repo. If you prefer privacy, use `--private`.

> **Analogy:** `gh repo create` is renting a storage unit. `--source=.` says "put what's in this room in there." `--remote=origin` names the unit "origin." `--push` moves the boxes in immediately.

### D.3 Verify the remote

Confirm the remote is configured correctly.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| List remotes | `git remote -v` | `git remote -v` | `git remote -v` |
| Check tracking | `git branch -vv` | `git branch -vv` | `git branch -vv` |

`EXPECTED:`

```text
origin  https://github.com/<your-username>/task-api.git (fetch)
origin  https://github.com/<your-username>/task-api.git (push)
```

`EXPECTED:` `main` tracks `origin/main`.

> **Analogy:** `git remote -v` reads the address on the storage unit contract. `git branch -vv` confirms your local "main" folder syncs with the "main" folder in the unit.

### D.4 Browser alternative

If you prefer the GitHub website:

1. Open `https://github.com/new`.
2. Name the repository `task-api`.
3. Choose **Public** or **Private**.
4. Do **not** add a README, `.gitignore`, or license. You already have them.
5. Click **Create repository**.
6. Copy the repository URL.
7. Run:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add remote | `git remote add origin https://github.com/<your-username>/task-api.git` | `git remote add origin https://github.com/<your-username>/task-api.git` | `git remote add origin https://github.com/<your-username>/task-api.git` |
| Push with upstream | `git push -u origin main` | `git push -u origin main` | `git push -u origin main` |

> **Why no README on GitHub?** Creating one remotely would make the remote and local histories unrelated. Starting empty avoids a confusing first pull.

### Checkpoint D

- [ ] The repository exists on GitHub.
- [ ] `git remote -v` shows `origin`.
- [ ] `git branch -vv` shows `main` tracking `origin/main`.
- [ ] The code is visible on GitHub.
- [ ] No `.env` or `.venv` is on GitHub.

## Production considerations (Part D)

- Use `--private` for any repository containing proprietary code, even during learning. Public repos are scraped by bots within minutes.
- The `gh repo create` command with `--source=.` creates a "bare" remote that mirrors your local state. In production, you might use `git push --mirror` for full replication.
- Branch protection rules (require PR reviews, status checks, signed commits) should be enabled on `main` for any team repository.
- Consider using GitHub's "Deploy keys" for CI/CD access instead of personal tokens.

## Security notes (Part D)

- `gh auth login` stores a token in your system keychain. On shared machines, log out with `gh auth logout` when done.
- Never use a Personal Access Token (PAT) with broader scopes than needed. `gh` requests minimal scopes by default.
- The `--public` flag makes the repo visible to everyone. Verify no secrets, internal URLs, or PII are in the commit history before pushing.
- GitHub's secret scanning will alert you if you accidentally commit a known secret pattern (AWS keys, GitHub tokens, etc.).

---

## Hint-Ladder Exercises (Part D)

### Exercise D.1 — Create and verify a remote
**Task:** Create a new GitHub repository from the CLI, push to it, and verify the remote.

**Hint 1:** Use `gh repo create test-repo --public --source=. --remote=origin --push`.
**Hint 2:** Run `git remote -v` to see the URLs.
**Hint 3:** Run `git branch -vv` to confirm tracking.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
gh repo create test-repo --public --source=. --remote=origin --push
git remote -v
git branch -vv
```

</details>

### Exercise D.2 — Manual remote setup
**Task:** Create a repo on GitHub.com, then connect your local repo using `git remote add` and `git push -u`.

**Hint 1:** On GitHub.com, create a new repo without README/.gitignore/license.
**Hint 2:** Copy the HTTPS URL.
**Hint 3:** `git remote add origin <url>` then `git push -u origin main`.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# After creating on GitHub.com
git remote add origin https://github.com/<your-username>/test-repo.git
git push -u origin main
```

</details>

### Exercise D.3 — Check for secrets
**Task:** Run a secret scan on your repository before pushing.

**Hint 1:** Use `gh secret scanning` or install `gitleaks`.
**Hint 2:** `gitleaks detect --source . --verbose` scans local history.
**Hint 3:** Fix any findings before pushing to a public remote.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Install gitleaks (one time)
# scoop install gitleaks  # or download from GitHub
gitleaks detect --source . --verbose
```

</details>

---

## Active recall — Part D

**Basic (5):** What checks `gh` auth? What creates and pushes a repo? What does `git remote -v` show? What does `git push -u origin main` do? Why `--private`?
**Conceptual (5):** `origin` vs upstream? HTTPS vs SSH remotes? Risks of personal tokens? How do deploy keys differ? When is a remote private?
**Coding (3):** Create a repo and push; add a remote manually; verify the remote; push a branch; check for secrets before pushing.
**Real-world scenario (2):** `git push` is rejected as non-fast-forward; what do you do? A token leaked; what is your response?
**Explain it to a child (1):** Explain a remote repository to a 10-year-old.

## Part E — Branch, commit, PR, merge

### E.1 Create a branch

Create a feature branch for the new endpoint.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create & switch | `git switch -c feature/version` | `git switch -c feature/version` | `git switch -c feature/version` |

`EXPECTED:`

```text
Switched to a new branch 'feature/version'
```

> **Why branch:** `main` stays deployable. You do new work on a short-lived branch, then merge it through a pull request.

> **Analogy:** A branch is like a blueprint copy. You mark up the copy (`feature/version`) while the master blueprint (`main`) stays clean for the builders. When the changes are approved, you merge the copy back.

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

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Start server | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` | `uv run uvicorn app.main:app --reload` |
| Test version | `curl.exe -s http://127.0.0.1:8000/version` | `curl.exe -s http://127.0.0.1:8000/version` | `curl -s http://127.0.0.1:8000/version` |

`EXPECTED:`

```text
{"version":"0.1.0"}
```

Stop the server with **Ctrl+C**.

### E.3 Commit and push

Stage, commit, and push the feature branch.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Check status | `git status` | `git status` | `git status` |
| Show diff | `git diff` | `git diff` | `git diff` |
| Stage file | `git add app/main.py` | `git add app/main.py` | `git add app/main.py` |
| Commit | `git commit -m "feat: add version endpoint"` | `git commit -m "feat: add version endpoint"` | `git commit -m "feat: add version endpoint"` |
| Push with upstream | `git push -u origin feature/version` | `git push -u origin feature/version` | `git push -u origin feature/version` |

`EXPECTED:` the push prints a URL for creating a pull request.

Check the log:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| View graph | `git log --oneline --graph --decorate --all` | `git log --oneline --graph --decorate --all` | `git log --oneline --graph --decorate --all` |

`EXPECTED:` two commits and two branch labels.

> **Analogy:** `git push -u` is like sending the blueprint copy to the review board and saying "this copy tracks the master."

### E.4 Open a pull request

Create a PR for review.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create PR | `gh pr create --fill --base main` | `gh pr create --fill --base main` | `gh pr create --fill --base main` |

`EXPECTED:` a URL such as:

```text
https://github.com/<your-username>/task-api/pull/1
```

> **Analogy:** A PR is a formal change request. `--fill` uses your commit message as the cover letter. For a real team, write a better body:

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

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| View PR | `gh pr view --web` | `gh pr view --web` | `gh pr view --web` |

Review:

- **Files changed**: only what you intended.
- **Commits**: clear messages.
- **Reviewers**: require at least one approval before merge.
- **Secrets**: none.
- **Generated files**: none.

Self-review is a real skill. Read your own diff as if a stranger wrote it.

> **Analogy:** Reviewing your own PR is like proofreading an email before sending. You catch the "sent from my phone" typos that the recipient would see.

### E.6 Merge and clean up

Merge the PR with squash and delete the branch.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Squash merge | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` |

`EXPECTED:` the PR is merged, the remote branch is deleted, and you are switched back to `main`.

> **Why squash:** one clean commit per PR on `main`. It keeps history readable for a solo developer and small teams.

### E.7 Pull main

Update local `main` with the squashed commit.

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Switch to main | `git switch main` | `git switch main` | `git switch main` |
| Pull with rebase | `git pull --rebase` | `git pull --rebase` | `git pull --rebase` |
| View log | `git log --oneline --graph --decorate` | `git log --oneline --graph --decorate` | `git log --oneline --graph --decorate` |

`EXPECTED:` `main` contains the squashed feature commit.

> **Merge vs rebase vs squash:**
> - **Merge commit** preserves branch history and adds a merge commit.
> - **Rebase** replays commits for a linear history and rewrites commit hashes.
> - **Squash merge** combines a PR into one commit on `main`.
>
> Rebase your own local branch. Never rebase shared `main`.

> **Analogy:** `git pull --rebase` is like taking the updated master blueprint and sliding your local changes on top, keeping the history straight.

### Checkpoint E

- [ ] The feature branch exists.
- [ ] The `/version` endpoint works locally.
- [ ] The branch is pushed.
- [ ] A pull request exists.
- [ ] The PR is merged with squash.
- [ ] The remote branch is deleted.
- [ ] Local `main` is up to date.

## Production considerations (Part E)

- Short-lived branches (hours, not days) reduce merge conflicts and integration risk. This is trunk-based development.
- Squash merges keep `main` linear and bisectable. Each commit on `main` represents a complete, tested feature.
- PR templates and required reviewers enforce process. In production, require at least one approval and passing CI.
- The `--delete-branch` flag prevents branch proliferation. Clean up is part of the merge, not a separate step.
- `git pull --rebase` keeps your local history linear. Configure `git config --global pull.rebase true` to make it default.

## Security notes (Part E)

- Review the PR diff for secrets before merging. `gh pr view --web` makes this easy.
- Never merge a PR that adds or modifies `.env` files. The `.gitignore` should prevent this, but verify.
- Signed commits (`git commit -S`) in the PR provide audit trail. Require them in branch protection for sensitive repos.
- The `--delete-branch` flag removes the remote branch but not local. Run `git fetch --prune` to clean local tracking branches.

---

## Hint-Ladder Exercises (Part E)

### Exercise E.1 — Branch, commit, PR flow
**Task:** Create a branch, add a small change, commit, push, open PR, and merge.

**Hint 1:** `git switch -c feature/test` creates the branch.
**Hint 2:** Make a change, `git add`, `git commit -m "feat: test change"`.
**Hint 3:** `git push -u origin feature/test` then `gh pr create --fill --base main`.
**Hint 4:** `gh pr merge --squash --delete-branch` then `git switch main && git pull --rebase`.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git switch -c feature/test
echo "# Test" > test.md
git add test.md
git commit -m "feat: add test doc"
git push -u origin feature/test
gh pr create --fill --base main
gh pr merge --squash --delete-branch
git switch main
git pull --rebase
```

</details>

### Exercise E.2 — Inspect PR diff locally
**Task:** View the diff of a PR locally before creating it.

**Hint 1:** `git diff main...feature/version` shows changes between branches.
**Hint 2:** `git log main..feature/version --oneline` shows commits on the feature branch.
**Hint 3:** Compare with `gh pr diff` after creating the PR.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git diff main...feature/version
git log main..feature/version --oneline
```

</details>

### Exercise E.3 — Squash vs merge commit
**Task:** Create two branches, merge one with squash and one with merge commit, compare logs.

**Hint 1:** Create `feature/squash`, commit, `gh pr merge --squash`.
**Hint 2:** Create `feature/merge`, commit, `gh pr merge --merge` (default).
**Hint 3:** `git log --oneline --graph` shows the difference.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Squash
git switch -c feature/squash
echo "squash" > squash.txt
git add squash.txt
git commit -m "feat: squash test"
git push -u origin feature/squash
gh pr create --fill --base main
gh pr merge --squash --delete-branch
git switch main
git pull --rebase

# Merge commit
git switch -c feature/merge
echo "merge" > merge.txt
git add merge.txt
git commit -m "feat: merge test"
git push -u origin feature/merge
gh pr create --fill --base main
gh pr merge --merge --delete-branch
git switch main
git pull --rebase

# Compare
git log --oneline --graph -10
```

</details>

---

## Active recall — Part E

**Basic (5):** What creates a branch? What commits a change? What pushes with upstream? What creates a PR? What does squash merge do?
**Conceptual (5):** Why keep `main` deployable? What belongs in a PR description? Squash vs merge commit? What is a merge queue? What are the risks of auto-merge?
**Coding (3):** Create a branch, commit, push, and open a PR; review the diff; merge and clean up.
**Real-world scenario (2):** You hit a merge conflict; walk through the resolution. PR checks fail; how do you debug without force-pushing?
**Explain it to a child (1):** Explain a pull request to a 10-year-old.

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

## Part G — Practice a rollback

A rollback you have never practiced is a hope, not a plan.

> **Safety:** Do this in your learning repo, not in a production system with real users. You will intentionally break `/health`, then recover.

### Mermaid: Rollback flow

```mermaid
flowchart TD
    A[Bad commit on main] --> B[Auto-deploy triggers]
    B --> C{Health check passes?}
    C -->|No| D[Platform keeps previous deploy]
    C -->|Yes| E[Bad version goes live]
    D --> F[Manual: Rollback in Render]
    E --> F
    F --> G[Service healthy again]
    G --> H[Git revert bad commit]
    H --> I[Auto-deploy revert]
    I --> J[main is clean]
```

### G.1 Record the current state

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Switch to main | `git switch main` | `git switch main` | `git switch main` |
| Pull latest | `git pull --rebase` | `git pull --rebase` | `git pull --rebase` |
| View recent commits | `git log --oneline -3` | `git log --oneline -3` | `git log --oneline -3` |

Write down the current commit hash, the deployed URL, and the time.

> **Analogy:** This is noting the "last known good" position before you intentionally break something. Like a pilot noting altitude before a test maneuver.

### G.2 Break health on a branch

Create an experiment branch:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create branch | `git switch -c experiment/break-health` | `git switch -c experiment/break-health` | `git switch -c experiment/break-health` |

`FILE: app/main.py`

Change the health function to:

```python
@app.get("/health")
def health():
    raise RuntimeError("intentional health failure")
```

Commit and push:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Stage | `git add app/main.py` | `git add app/main.py` | `git add app/main.py` |
| Commit | `git commit -m "test: intentionally break health check"` | `git commit -m "test: intentionally break health check"` | `git commit -m "test: intentionally break health check"` |
| Push | `git push -u origin experiment/break-health` | `git push -u origin experiment/break-health` | `git push -u origin experiment/break-health` |

> **Analogy:** You're putting a "broken" label on a product in the staging area before sending it down the conveyor belt.

### G.3 Merge and watch the deploy

Open and merge the PR:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create PR | `gh pr create --fill --base main` | `gh pr create --fill --base main` | `gh pr create --fill --base main` |
| Squash merge | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` |

Render starts deploying `main`.

Watch the **Logs** and **Events** tabs. You should see the health check fail, or the service become unhealthy.

Test the public URL:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Health status | `curl.exe -s -o NUL -w "%{http_code}\n" https://<your-service>.onrender.com/health` | `curl.exe -s -o NUL -w "%{http_code}\n" https://<your-service>.onrender.com/health` | `curl -s -o /dev/null -w "%{http_code}\n" https://<your-service>.onrender.com/health` |

Depending on the platform behavior, you may see:

- `500` if the bad deploy went live.
- `200` if Render kept the previous healthy deploy.

Both are useful lessons. The platform is trying to protect you.

> **Analogy:** The health check is the quality gate. If the product fails, the gate either stops it (keeps old) or lets it through (you see the failure).

### G.4 Roll back

In Render dashboard:

1. Open the service.
2. Go to **Deploys** (or **Events**).
3. Find the last healthy deploy.
4. Click **Rollback** or **Redeploy**.
5. Wait for the health check to pass.

Verify:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Health check | `curl.exe -s https://<your-service>.onrender.com/health` | `curl.exe -s https://<your-service>.onrender.com/health` | `curl -s https://<your-service>.onrender.com/health` |

`EXPECTED:`

```text
{"status":"healthy"}
```

> **Analogy:** Platform rollback is hitting the "emergency stop" on the conveyor belt and putting the last good product back on the shelf. Fast, but doesn't fix the blueprint.

### G.5 Fix with Git

A platform rollback fixes production, but `main` still contains the bad code. Fix the source:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Switch to main | `git switch main` | `git switch main` | `git switch main` |
| Pull latest | `git pull --rebase` | `git pull --rebase` | `git pull --rebase` |
| View recent commits | `git log --oneline -3` | `git log --oneline -3` | `git log --oneline -3` |

Find the bad commit hash, then:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Revert bad commit | `git revert <bad-commit-hash> --no-edit` | `git revert <bad-commit-hash> --no-edit` | `git revert <bad-commit-hash> --no-edit` |
| Push revert | `git push` | `git push` | `git push` |

Render deploys the revert automatically.

Verify again:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Health status | `curl.exe -s -o NUL -w "%{http_code}\n" https://<your-service>.onrender.com/health` | `curl.exe -s -o NUL -w "%{http_code}\n" https://<your-service>.onrender.com/health` | `curl -s -o /dev/null -w "%{http_code}\n" https://<your-service>.onrender.com/health` |

`EXPECTED:`

```text
200
```

> **Analogy:** `git revert` is correcting the blueprint. You add a new page that says "ignore the previous page." The history stays honest.

> **Rollback vs revert:**
> - **Platform rollback** is fast and does not change Git history.
> - **Git revert** creates a new commit that undoes the bad change and keeps history honest.
> - **`git reset --hard`** rewrites history. Never use it on shared `main`.
>
> A squash merge creates a normal commit, so `git revert <sha>` works. If you revert a merge commit, add `-m 1`: `git revert -m 1 <sha>`.

### G.6 Record your RTO

Write down:

- Time the bad deploy started.
- Time `/health` returned `200` again.
- What you did.

The difference is your **RTO** (Recovery Time Objective) for this exercise. The goal is not zero; the goal is known and small.

> **Analogy:** RTO is "how long until the store is open again." In production, you need this number for your SLA.

### Checkpoint G

- [ ] I intentionally broke `/health`.
- [ ] I watched the deploy or health check fail.
- [ ] I rolled back to a healthy deploy.
- [ ] I reverted the bad commit in Git.
- [ ] `/health` returns `200`.
- [ ] I recorded my RTO.

## Production considerations (Part G)

- **RTO vs RPO:** RTO (Recovery Time Objective) = how fast you restore service. RPO (Recovery Point Objective) = how much data you can lose. For stateless APIs, RPO ≈ 0; for databases, RPO depends on backup frequency.
- **Platform rollback limitations:** Render's rollback redeploys a previous image. It doesn't fix database migrations that already ran. Plan for schema rollbacks separately.
- **Automated rollback:** Consider tools that auto-rollback on health check failure (e.g., Argo Rollouts, Flagger). Manual rollback is a learning exercise; production needs automation.
- **Runbooks:** Document the rollback procedure with screenshots. In an outage, you don't want to improvise.
- **Post-incident review:** After every rollback, conduct a blameless postmortem. What failed? How was it detected? How long to recover? How to prevent?

## Security notes (Part G)

- **Revert vs reset:** `git revert` is safe for shared branches. `git reset --hard` rewrites history and forces pushes. Never force-push to `main`.
- **Secrets in revert:** If the bad commit exposed a secret, reverting doesn't remove it from Git history. You must rotate the secret and use `git filter-repo` or BFG Repo-Cleaner to purge history.
- **Deploy key rotation:** If you used deploy keys for CI, rotate them after any incident where credentials might have been exposed.
- **Audit trail:** Both platform rollback and `git revert` create audit trails. Keep them for compliance.

---

## Hint-Ladder Exercises (Part G)

### Exercise G.1 — Practice rollback end-to-end
**Task:** Break health, merge, watch deploy fail, rollback in Render, revert in Git.

**Hint 1:** Create branch, break health, commit, push, `gh pr create --fill --base main`, `gh pr merge --squash --delete-branch`.
**Hint 2:** Watch Render logs/events. Test `/health` - may return 500 or 200 (platform protection).
**Hint 3:** In Render dashboard, go to Deploys, click Rollback on previous healthy deploy.
**Hint 4:** Verify `/health` returns 200. Then `git switch main`, `git pull --rebase`, `git revert <bad-sha> --no-edit`, `git push`.
**Hint 5:** Watch auto-deploy of revert, verify health again.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git switch -c experiment/break-health
# Edit app/main.py: raise RuntimeError in health()
git add app/main.py
git commit -m "test: intentionally break health check"
git push -u origin experiment/break-health
gh pr create --fill --base main
gh pr merge --squash --delete-branch
# Watch Render, then rollback in dashboard
# After rollback:
git switch main
git pull --rebase
git log --oneline -3
git revert <bad-commit-hash> --no-edit
git push
# Verify
curl.exe -s https://<your-service>.onrender.com/health
```

</details>

### Exercise G.2 — Measure RTO
**Task:** Time the full rollback cycle from bad deploy to healthy service.

**Hint 1:** Note timestamp when `gh pr merge` completes.
**Hint 2:** Note timestamp when Render shows deploy failed or health check fails.
**Hint 3:** Note timestamp when you click Rollback in Render.
**Hint 4:** Note timestamp when `/health` returns 200 again.
**Hint 5:** Calculate: total time = (healthy again) - (merge completed).

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Use Get-Date or note timestamps manually
# Example calculation:
# Merge: 10:00:00
# Deploy failed: 10:02:30
# Rollback clicked: 10:03:15
# Health 200: 10:04:45
# RTO = 4 min 45 sec
```

</details>

### Exercise G.3 — Revert a merge commit
**Task:** Practice `git revert -m 1` on a merge commit (not squash).

**Hint 1:** Create a branch, commit, push, `gh pr create`, `gh pr merge --merge --delete-branch` (not squash).
**Hint 2:** `git log --oneline -3` shows a merge commit.
**Hint 3:** `git revert -m 1 <merge-commit-hash> --no-edit` reverts the merge.
**Hint 4:** Push and verify.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git switch -c test/merge-commit
echo "test" > test.txt
git add test.txt
git commit -m "test: for merge commit"
git push -u origin test/merge-commit
gh pr create --fill --base main
gh pr merge --merge --delete-branch
git switch main
git pull --rebase
git log --oneline -3
git revert -m 1 <merge-commit-hash> --no-edit
git push
```

</details>

---

## Active recall — Part G

**Basic (5):** What is RTO? What does `git revert` do? What does platform rollback do? Why not `git reset --hard`? When use `revert -m 1`?
**Conceptual (5):** Why practice rollback before you need it? What happens when health checks fail? What are platform rollback limits? How do database migrations complicate rollback? What is a blameless postmortem?
**Coding (3):** Break health on a branch; merge; roll back; revert the bad commit; measure RTO.
**Real-world scenario (2):** A bad deploy lands at 2 a.m.; what is your sequence? A migration cannot be rolled back; what do you do?
**Explain it to a child (1):** Explain rollback to a 10-year-old.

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

> **Analogy:** The README is the front door of your repository. Recruiters and teammates read it before they read your code. A locked door with no sign gets no visitors.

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

> **Analogy:** A CHANGELOG is the project's diary. It answers "what changed?" without reading every commit.

### H.3 Tag v0.1.0

Create an annotated tag for the release:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Stage docs | `git add README.md CHANGELOG.md` | `git add README.md CHANGELOG.md` | `git add README.md CHANGELOG.md` |
| Commit | `git commit -m "docs: document v0.1.0"` | `git commit -m "docs: document v0.1.0"` | `git commit -m "docs: document v0.1.0"` |
| Create tag | `git tag -a v0.1.0 -m "Hello API v0.1.0"` | `git tag -a v0.1.0 -m "Hello API v0.1.0"` | `git tag -a v0.1.0 -m "Hello API v0.1.0"` |

Check:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| List tags | `git tag` | `git tag` | `git tag` |
| Show tag | `git show v0.1.0 --stat` | `git show v0.1.0 --stat` | `git show v0.1.0 --stat` |

`EXPECTED:` the tag exists and points to the documentation commit.

> **Analogy:** A tag is a bookmark in history. `-a` makes it annotated (with a message, author, date). Lightweight tags (`git tag v0.1.0`) are just pointers; annotated tags are signed records.

### H.4 Push the tag

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Push commits | `git push` | `git push` | `git push` |
| Push tag | `git push origin v0.1.0` | `git push origin v0.1.0` | `git push origin v0.1.0` |

Tags are not pushed by a normal `git push` unless you configure it. Push the tag explicitly.

> **Tag vs release:** A tag is a Git label. A GitHub Release is a tag plus notes and downloadable artifacts. You can create a release from the tag later:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create release | `gh release create v0.1.0 --generate-notes` | `gh release create v0.1.0 --generate-notes` | `gh release create v0.1.0 --generate-notes` |

> **Analogy:** Pushing the tag is putting the bookmark in the library catalog. Creating a release is printing the book jacket with the tag on it.

### Checkpoint H

- [ ] README is complete.
- [ ] CHANGELOG has `0.1.0`.
- [ ] `v0.1.0` tag exists locally.
- [ ] `v0.1.0` tag exists on GitHub.
- [ ] The deployed app still returns `200` on `/health`.

## Production considerations (Part H)

- **Semantic versioning:** Use `MAJOR.MINOR.PATCH` (e.g., `v1.2.3`). Tag every release. Automate with `semantic-release` or `changesets` when scaling.
- **Changelog maintenance:** Keep it updated per PR. Tools like `auto-changelog` or `conventional-changelog` generate it from commit messages.
- **Release artifacts:** For libraries, publish to PyPI/npm. For services, the container image or deploy is the artifact. GitHub Releases are for human consumption.
- **Rollback tags:** Tagging before deploy (`v0.1.0-pre-deploy`) enables instant `git checkout` rollback. Consider a `deploy/<env>/<timestamp>` tag pattern.
- **Documentation sync:** README and CHANGELOG must match the tagged version. CI can verify links and version references.

## Security notes (Part H)

- **Tag signing:** Use signed tags (`git tag -s`) for release integrity. Verify with `git tag -v`.
- **Release artifacts:** Never include secrets in release notes or assets. `gh release create --generate-notes` pulls from commit messages — ensure they're clean.
- **Supply chain:** Pin GitHub Action versions to SHA (e.g., `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683`) for immutable references.
- **Access control:** Only maintainers should create tags and releases. Use GitHub Environments with required reviewers for production deployments.

---

## Hint-Ladder Exercises (Part H)

### Exercise H.1 — Complete release flow
**Task:** Update README, CHANGELOG, create annotated tag, push tag, create GitHub release.

**Hint 1:** Edit README.md and CHANGELOG.md with current info.
**Hint 2:** `git add README.md CHANGELOG.md && git commit -m "docs: document v0.1.0"`
**Hint 3:** `git tag -a v0.1.0 -m "Hello API v0.1.0"`
**Hint 4:** `git push && git push origin v0.1.0`
**Hint 5:** `gh release create v0.1.0 --generate-notes`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
# Edit README.md and CHANGELOG.md first
git add README.md CHANGELOG.md
git commit -m "docs: document v0.1.0"
git tag -a v0.1.0 -m "Hello API v0.1.0"
git push
git push origin v0.1.0
gh release create v0.1.0 --generate-notes
```

</details>

### Exercise H.2 — Verify tag and release
**Task:** Confirm the tag points to the right commit and release appears on GitHub.

**Hint 1:** `git tag` lists all tags.
**Hint 2:** `git show v0.1.0 --stat` shows the tagged commit.
**Hint 3:** Visit `https://github.com/<user>/task-api/releases` to see the release.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git tag
git show v0.1.0 --stat
# Open browser to verify release page
```

</details>

### Exercise H.3 — Semantic versioning practice
**Task:** Simulate a patch, minor, and major release with tags.

**Hint 1:** `git tag -a v0.1.1 -m "Patch: fix typo"` (bug fix)
**Hint 2:** `git tag -a v0.2.0 -m "Minor: add new endpoint"` (new feature, backward compatible)
**Hint 3:** `git tag -a v1.0.0 -m "Major: breaking API change"` (breaking change)
**Hint 4:** `git tag --sort=-v:refname` lists tags in version order.

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git tag -a v0.1.1 -m "Patch: fix typo"
git tag -a v0.2.0 -m "Minor: add new endpoint"
git tag -a v1.0.0 -m "Major: breaking API change"
git tag --sort=-v:refname
```

</details>

---

## Active recall — Part H

**Basic (5):** What creates an annotated tag? How do you push a tag? Tag vs release? What is semantic versioning? What belongs in a changelog?
**Conceptual (5):** Why tag every release? How does semver signal compatibility? What does `gh release create --generate-notes` do? How can releases be automated? How do feature flags reduce release coordination?
**Coding (3):** Update the changelog; create an annotated tag; push it; create a GitHub release; verify the tag.
**Real-world scenario (2):** You tagged the wrong commit; how do you fix it safely? You need a hotfix release; what version bump do you choose?
**Explain it to a child (1):** Explain a release to a 10-year-old.

## Part I — One-command workflows with Makefile and Taskfile

By now you have typed the same commands dozens of times: install dependencies, lint, type-check, run tests, start the server. A **task runner** gives each workflow a name, so you type `task lint` instead of remembering flags. It also gives teammates and CI one documented entry point.

> **Analogy:** A task runner is a labeled switchboard. The wires (commands) still exist, but nobody has to remember which wire goes where.

### I.1 Install a task runner

Two common choices:

| Tool | File | Best on | Install |
|---|---|---|---|
| **Task** | `Taskfile.yml` | Windows, macOS, Linux | `winget install --id Task.Task -e` (Windows) or see [taskfile.dev](https://taskfile.dev/installation/) |
| **GNU Make** | `Makefile` | WSL2, Linux, macOS, Git Bash | `winget install --id ezwinports.make -e` (Windows) or `sudo apt install make` (Debian/Ubuntu) / `brew install make` (macOS) |

On Windows, start with **Task**. It is one native executable, needs no `sh.exe`, and the YAML file uses spaces (not tabs). Use **Make** when you work in WSL2 or join a team that already uses it.

RUN IN: CMD

```bat
winget install --id Task.Task -e
```

EXPECTED (verified on a repeat run; a first install ends with `Successfully installed`):

```text
Found an existing package already installed. Trying to upgrade the installed package...
No available upgrade found.
No newer package versions are available from the configured sources.
```

Close and reopen your terminal so the new `task` command is on `PATH`. Then check:

RUN IN: CMD or Git Bash

```text
task --version
```

EXPECTED:

```text
3.54.0
```

> **If `task` is not found:** the installer updated `PATH`, but the current terminal still has the old value. Open a new terminal (or sign out and back in on older Windows builds).

> **Shell support:** Task and Make were verified in **CMD**, **Git Bash**, and **WSL2 Bash** (Make only) on this machine. PowerShell is marked `NOT YET RUN` here because the authoring environment blocked third-party executables. The commands are the same; run `task --version` in your shell to confirm before continuing.

### I.2 Create a Taskfile

`FILE: Taskfile.yml` (project root, next to `pyproject.toml`)

```yaml
version: "3"

vars:
  APP: app.main:app

tasks:
  default:
    desc: List available tasks
    cmds:
      - task --list

  sync:
    desc: Install dependencies from the lockfile
    cmds:
      - uv sync --frozen

  run:
    desc: Start the development server
    cmds:
      - uv run uvicorn {{.APP}} --reload

  lint:
    desc: Lint with Ruff
    cmds:
      - uv run ruff check .

  format:
    desc: Format with Ruff
    cmds:
      - uv run ruff format .

  typecheck:
    desc: Type-check with mypy
    cmds:
      - uv run mypy .

  test:
    desc: Run tests
    cmds:
      - uv run python -m pytest

  check:
    desc: Lint and type-check
    deps: [lint, typecheck]
```

What each part means:

| Piece | Meaning |
|---|---|
| `version: "3"` | Taskfile schema version. |
| `vars` | Reusable values; `{{.APP}}` inserts one. |
| `tasks` | The named commands. |
| `default` | The task that runs for bare `task`. |
| `desc` | The one-line help text shown by `task --list`. |
| `cmds` | Shell commands, run top to bottom. |
| `deps` | Tasks that must succeed first; Task runs them in parallel. |

> **YAML uses spaces, not tabs.** If you indent with a tab, Task reports a YAML parse error. This is the opposite of a `Makefile`, where recipe lines must start with a tab.

### I.3 List and run tasks

RUN IN: CMD or Git Bash

```text
task --list
```

EXPECTED (verified):

```text
task: Available tasks for this project:
* check:           Lint and type-check
* default:         List available tasks
* format:          Format with Ruff
* lint:            Lint with Ruff
* run:             Start the development server
* sync:            Install dependencies from the lockfile
* test:            Run tests
* typecheck:       Type-check with mypy
```

Now run the daily workflow:

RUN IN: CMD or Git Bash

```text
task sync
task lint
task typecheck
```

EXPECTED (verified; your timings and package count may differ):

```text
task: [sync] uv sync --frozen
Checked 34 packages in 603ms
task: [lint] uv run ruff check .
All checks passed!
task: [typecheck] uv run mypy .
Success: no issues found in 2 source files
```

`task check` runs lint and type-check together:

RUN IN: CMD or Git Bash

```text
task check
```

EXPECTED (verified; `deps` run in parallel, so the order can vary):

```text
task: [typecheck] uv run mypy .
task: [lint] uv run ruff check .
All checks passed!
Success: no issues found in 2 source files
```

### I.4 The same workflow with Make

If you are in WSL2, Linux, macOS, or Git Bash, you can express the same tasks in a `Makefile`.

`FILE: Makefile` (project root)

```make
APP := app.main:app

.DEFAULT_GOAL := help
.PHONY: help sync run lint format typecheck test check

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-12s %s\n", $$1, $$2}'

sync: ## Install dependencies from the lockfile
	uv sync --frozen

run: ## Start the development server
	uv run uvicorn $(APP) --reload

lint: ## Lint with Ruff
	uv run ruff check .

format: ## Format with Ruff
	uv run ruff format .

typecheck: ## Type-check with mypy
	uv run mypy .

test: ## Run tests
	uv run python -m pytest

check: lint typecheck ## Lint and type-check
```

> **Tabs matter.** Every recipe line under a target starts with a **Tab**, not spaces. If you see `missing separator`, you used spaces. Configure your editor to keep tabs in `Makefile`.

RUN IN: CMD, Git Bash, or WSL2 Bash

```bash
make help
```

EXPECTED (verified in CMD and Git Bash with GNU Make 4.4.1):

```text
help         Show this help
sync         Install dependencies from the lockfile
run          Start the development server
lint         Lint with Ruff
format       Format with Ruff
typecheck    Type-check with mypy
test         Run tests
check        Lint and type-check
```

RUN IN: CMD or Git Bash

```text
make lint
make typecheck
```

EXPECTED (verified):

```text
uv run ruff check .
All checks passed!
uv run mypy .
Success: no issues found in 2 source files
```

> **Windows note:** GNU Make runs recipes with `sh`. Git Bash supplies `sh.exe`; WSL2 has its own. If `make` fails with `sh: command not found`, add `C:\Program Files\Git\usr\bin` to `PATH` or use WSL2. Task avoids this because it calls Windows programs directly.

> **WSL2 note:** `make help` was verified in WSL2 Ubuntu with GNU Make 4.4.1. Targets that call `uv` need `uv` installed inside WSL2 (the Linux install path from [00 Setup](00-setup.md)); otherwise WSL2 uses its own `PATH`, not the Windows one.

### I.5 Which one should you use?

| Question | Task | Make |
|---|---|---|
| Windows-first team? | Yes, default choice | Needs GNU Make + `sh`; use WSL2 or Git Bash |
| File format | YAML (spaces) | Make syntax (tabs) |
| Cross-platform install | One binary, easy | Usually preinstalled on Unix, extra on Windows |
| Existing team uses Make? | You can keep both | Keep Make |
| Best for learners | Clear YAML, explicit tasks | Teaches a classic Unix tool |

Pick one as the team standard and commit it. Do not commit both unless you have a reason; two sources of truth drift.

### Checkpoint I

- [ ] `task --version` prints a version.
- [ ] `Taskfile.yml` exists at the project root.
- [ ] `task --list` shows `sync`, `lint`, `typecheck`, `test`, and `check`.
- [ ] `task sync` installs from the lockfile.
- [ ] `task lint` passes.
- [ ] `task typecheck` passes.
- [ ] You can explain why `task test` exits non-zero before any tests exist.
- [ ] If you installed Make, `make help` lists the targets.
- [ ] `Taskfile.yml` (and `Makefile`, if used) is committed.

## Production considerations (Part I)

- **Task runners are for development, not runtime.** Production still runs one explicit start command. Do not make the platform run `task run`; keep the start command visible in the platform settings.
- **One source of truth.** CI should call the same tasks (`task check`, `task test`) or the same underlying commands. If CI runs a different set, local success stops predicting CI success.
- **Pin the runner.** Record the Task or Make version in the README or CI image. A YAML schema change or a Make feature difference can break the workflow.
- **Fail loudly.** Never hide failures with `|| true` or `; exit 0` inside a task. A green task that swallows errors is worse than a red one.
- **Keep tasks small.** Compose `check` from `lint` and `typecheck` instead of duplicating command lines. Small tasks are easy to run alone and easy to debug.
- **Separate dev and prod dependencies.** `uv sync --frozen` is fine locally; production installs may use `--no-dev`. Do not let a dev tool leak into the runtime image.
- **Respect line endings.** A `Makefile` saved with Windows CRLF can still work, but tabs are mandatory. Add an `.editorconfig` with `Makefile` `indent_style = tab` if your team edits on mixed platforms.
- **Document the entry points.** Add a short "Development tasks" section to `README.md` so a new teammate does not have to read the Taskfile to get started.

## Security notes (Part I)

- **A Taskfile is executable code.** Treat changes to it like changes to source. Review tasks that download, delete, or deploy.
- **Do not fetch untrusted Taskfiles.** Task supports remote includes; a remote file can run commands with your user permissions. Vendor or review any include.
- **Never put secrets in task variables.** Use environment variables and `.env` files that stay untracked. A committed `Taskfile.yml` is public the moment you push.
- **Avoid `curl | sh` inside tasks.** Pin a version and verify a checksum, or use the package manager.
- **Least privilege.** Tasks run as your user. Do not run a task runner as an administrator or root just to avoid a permission error.
- **`uv sync --frozen` is a safety feature.** It refuses to silently resolve new versions, which reduces supply-chain surprise.

---

## Hint-Ladder Exercises (Part I)

### Exercise I.1 — Add a `test` task and fix the empty-test exit code
**Task:** Add a `test` task that runs pytest. Run it before any tests exist, explain the failure, then add one smoke test and make it pass.

**Hint 1:** Use `uv run python -m pytest`, not `uv run pytest`, so the project root is on `sys.path`.
**Hint 2:** Run `task test`. pytest exits with code 5 when it collects no tests.
**Hint 3:** Create `tests/test_smoke.py` with one test that imports `app.main`.
**Hint 4:** Run `task test` again.
**Hint 5:** If you see `ModuleNotFoundError: No module named 'app'`, you used `uv run pytest` directly; switch to `python -m pytest` or set `pythonpath = ["."]` in `[tool.pytest.ini_options]`.

<details>
<summary>Solution</summary>

`FILE: Taskfile.yml` (excerpt)

```yaml
  test:
    desc: Run tests
    cmds:
      - uv run python -m pytest
```

`FILE: tests/test_smoke.py`

```python
from app.main import app


def test_app_title():
    assert app.title == "Hello API"
```

RUN IN: CMD or Git Bash

```text
task test
```

Before the test exists, EXPECTED (verified; your Python version and timings may differ):

```text
task: [test] uv run python -m pytest
============================= test session starts =============================
...
collected 0 items

============================ no tests ran in 0.11s ============================
task: Failed to run task "test": exit status 5
```

After adding the test, EXPECTED (verified; your Python version and timings may differ):

```text
task: [test] uv run python -m pytest
============================= test session starts =============================
...
collected 1 item

tests\test_smoke.py .                                                    [100%]

============================== 1 passed in 1.05s ==============================
```

</details>

### Exercise I.2 — Add a check that mirrors CI
**Task:** Add a `check` task that runs lint, type-check, and tests. Explain the difference between `deps` (parallel, order not guaranteed) and `cmds` (sequential).

**Hint 1:** List tasks under `deps` to run them in parallel.
**Hint 2:** List them under `cmds` to run them in order and stop at the first failure.
**Hint 3:** Which behavior do you want for a local pre-push check? Why?
**Hint 4:** Run `task check` twice; notice the output order can change with `deps`.
**Hint 5:** For CI, sequential `cmds` usually gives clearer failure logs.

<details>
<summary>Solution</summary>

Parallel (fast, order varies):

```yaml
  check:
    desc: Lint and type-check
    deps: [lint, typecheck]
```

Sequential (predictable, stops at first failure):

```yaml
  ci:
    desc: Run every check in CI order
    cmds:
      - task lint
      - task typecheck
      - task test
```

RUN IN: CMD or Git Bash

```text
task ci
```

`deps` starts all dependencies and waits for all of them; `cmds` runs one command at a time and stops when one fails. Use `deps` for speed locally, `cmds` for readable CI logs.

</details>

### Exercise I.3 — Document and commit the workflow
**Task:** Add a "Development tasks" section to `README.md`, commit `Taskfile.yml` (and `Makefile` if you use it), and verify the working tree is clean.

**Hint 1:** Document the install command, `task --list`, and the daily tasks.
**Hint 2:** `git add Taskfile.yml README.md`
**Hint 3:** `git commit -m "build: add task runner"`
**Hint 4:** `git status`
**Hint 5:** A clean tree means no leftover files from the exercise.

<details>
<summary>Solution</summary>

`FILE: README.md` (excerpt)

```markdown
## Development tasks

Install Task once: `winget install --id Task.Task -e`.

| Command | Does |
|---|---|
| `task sync` | Install dependencies from `uv.lock`. |
| `task run` | Start the API with reload. |
| `task lint` | Run Ruff. |
| `task typecheck` | Run mypy. |
| `task test` | Run pytest. |
| `task check` | Lint and type-check. |
```

RUN IN: PowerShell

```powershell
git add Taskfile.yml README.md
git commit -m "build: add task runner"
git status
```

</details>

---

## Active recall — Part I

**Basic (5):** What is a task runner? What file does Task read? What file does Make read? What does `task --list` show? What is a target or task?

**Conceptual (5):** Why is `deps` order not guaranteed? Why must Make recipes use tabs? Why is YAML friendlier on Windows? Why should CI call the same tasks? Why is a task runner not a production runtime?

**Coding (3):** Write a `lint` task that runs Ruff; write a `check` task that depends on lint and typecheck; write the command to run it.

**Real-world scenario (2):** A teammate's `make lint` fails with `missing separator`; what happened? Your `task test` exits with code 5 on a fresh clone; what do you check?

**Explain it to a child (1):** Explain a task runner to a 10-year-old.

---

## CI preview

CI belongs in chapter 13, where you will run lint, tests, type checks, and deployment gates together. The task runner you just built is the local mirror of CI: `task check` and `task test` should be the same commands CI runs. The optional first-CI lab lives in [`book/optional/first-ci.md`](optional/first-ci.md) so this chapter stays focused on Git and first deployment.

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
| **Task runner (Task)** | You retype multi-step commands, especially on Windows | A single one-off command |
| **Makefile** | Your team or OS already standardizes on `make` | A Windows-only team without GNU Make and `sh` |
| **Public repo** | Learning, portfolio, open source | The code or data is sensitive |
| **Private repo** | Client work, internal tools | You want to share and showcase the code |

---

## Common errors and fixes — Shell variants

| Error | Likely cause | Fix (PowerShell / CMD / Git Bash) |
|---|---|---|
| `git: command not found` | Git not installed or PATH not refreshed | Reopen shell; reinstall Git (`winget install Git.Git`) |
| `Author identity unknown` | `user.name` or `user.email` missing | `git config --global user.name "Name"` / `git config --global user.email "email"` |
| `fatal: not a git repository` | You are in the wrong folder | `cd` into the project; check `git status` |
| `src refspec main does not match any` | No commit yet, or wrong branch name | Commit first; check `git branch --show-current` |
| `remote origin already exists` | A remote is already configured | `git remote -v`, then `git remote set-url origin <url>` |
| `failed to push some refs` | Remote has commits you do not have | `git pull --rebase`, resolve, then push |
| `Updates were rejected because the remote contains work` | Same as above | Pull before pushing |
| `Permission denied (publickey)` | SSH key not configured | Use `gh auth login` with HTTPS, or add an SSH key |
| `Repository not found` | Wrong URL or no access | Check the URL and GitHub permissions |
| `CONFLICT (content)` | Two branches changed the same lines | Edit the conflict markers, `git add`, `git commit` |
| Detached HEAD | You checked out a commit, not a branch | `git switch main` or create a branch |
| `gh: command not found` | GitHub CLI not installed or PATH stale | Reopen shell; reinstall `gh` (`winget install GitHub.cli`) |
| `gh auth status` says not logged in | No token | `gh auth login` |
| Render build fails: `No module named fastapi` | Dependencies not installed | Check `pyproject.toml`, `uv.lock`, build command |
| Render: `No open ports detected` | Wrong host or port | Bind `0.0.0.0` and `$PORT` |
| Render: health check fails | `/health` not `200` or wrong path | Fix the endpoint; set Health Check Path to `/health` |
| Render: first request is slow | Free tier spun down | Wait for the cold start; upgrade if needed |
| `.env` was committed | `.gitignore` missing or file added before ignore | Remove it from tracking, rotate secrets, then fix `.gitignore` |
| `uv.lock` conflict | Two branches changed dependencies | Resolve, run `uv lock`, commit the result |
| `git revert` says "is a merge but no -m option was given" | You are reverting a merge commit | `git revert -m 1 <sha>` |
| `task: command not found` | Task not installed or `PATH` stale | Reopen the shell; reinstall (`winget install --id Task.Task -e`) |
| `make: command not found` | GNU Make not installed | Install it (`winget install --id ezwinports.make -e` or `sudo apt install make`) |
| `make: *** missing separator` | Recipe lines use spaces instead of tabs | Replace the indentation with real tabs |
| `sh: command not found` while running `make` | Windows `make` cannot find `sh.exe` | Add `C:\Program Files\Git\usr\bin` to `PATH`, use WSL2, or use Task |
| `task: Failed to run task "test": exit status 5` | pytest collected no tests | Add a test, or point pytest at a test path |
| `ModuleNotFoundError: No module named 'app'` with `uv run pytest` | The project root is not on `sys.path` | Use `uv run python -m pytest` or set `pythonpath = ["."]` |
| `task: Task "lint" not found` | Typo or wrong Taskfile | Run `task --list`; check the task name and folder |
| Taskfile YAML parse error | Tabs used for indentation | Reindent with spaces; YAML forbids tabs |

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

VS Code's merge editor makes this easier. Use it.

---

## Practice — Hint-Ladder Exercises

Do the exercises before opening the solutions. Each exercise has progressive hints.

### Exercise 1 — Read the three states
**Task:** Create a small change in `README.md`. Run `git status`, `git diff`, `git add README.md`, `git status`, and `git diff --staged`. Explain what changed at each step.

**Hint 1:** Make a change: `echo "# Test" >> README.md`
**Hint 2:** Run the commands in order: status → diff → add → status → diff --staged
**Hint 3:** Observe how the file moves from "modified" to "staged"

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
echo "# Test" >> README.md
git status
git diff
git add README.md
git status
git diff --staged
```

- `git status` shows the file as modified in the working tree.
- `git diff` shows unstaged changes.
- `git add` moves the change to the staging area.
- `git status` shows it under "Changes to be committed."
- `git diff --staged` shows exactly what will go into the next commit.

</details>

### Exercise 2 — Write five commit messages
**Task:** Write five Conventional Commit messages for changes you might make this week.

**Hint 1:** Use types: feat, fix, docs, test, chore
**Hint 2:** Format: `type(scope): imperative summary`
**Hint 3:** Include a body explaining "why" for at least one

<details>
<summary>Solution</summary>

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
**Task:** Create a branch, make two commits, open a PR, squash merge it, and explain what happened to the two commits.

**Hint 1:** `git switch -c feature/docs`
**Hint 2:** Make two changes, commit each
**Hint 3:** `git push -u origin feature/docs`
**Hint 4:** `gh pr create --fill --base main`
**Hint 5:** `gh pr merge --squash --delete-branch`, then `git switch main && git pull --rebase`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git switch -c feature/docs
# make two changes and commit each
git push -u origin feature/docs
gh pr create --fill --base main
gh pr merge --squash --delete-branch
git switch main
git pull --rebase
```

The two branch commits become one squashed commit on `main`. The branch history remains on the PR page but not in `main`'s linear history.

</details>

### Exercise 4 — Unstage and discard
**Task:** Stage a change, unstage it, then discard it.

**Hint 1:** `git add README.md`
**Hint 2:** `git restore --staged README.md`
**Hint 3:** `git restore README.md`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git add README.md
git restore --staged README.md
git restore README.md
```

`git restore --staged` moves the change back to the working tree. `git restore` discards the working-tree change.

</details>

### Exercise 5 — Recover a deleted file
**Task:** Delete `README.md`, commit the deletion, then restore it from the previous commit.

**Hint 1:** `Remove-Item README.md` (or `del README.md` / `rm README.md`)
**Hint 2:** `git add README.md && git commit -m "docs: remove readme"`
**Hint 3:** `git log --oneline -3`
**Hint 4:** `git checkout HEAD~1 -- README.md`
**Hint 5:** `git add README.md && git commit -m "docs: restore readme"`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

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
**Task:** Explain why `git revert` is safer than `git reset --hard` on a shared branch.

**Hint 1:** What does `git revert` create?
**Hint 2:** What does `git reset --hard` do to history?
**Hint 3:** What happens to teammates' work?

<details>
<summary>Solution</summary>

`git revert` creates a new commit that undoes an earlier change. History is preserved, so teammates are not surprised.

`git reset --hard` moves the branch pointer and discards commits. On a shared branch, this rewrites history and can destroy others' work. Use it only on local, unshared work.

</details>

### Exercise 7 — Confirm `.env` is ignored
**Task:** Create `.env`, run `git status`, and confirm it does not appear. Then confirm `.env.example` is tracked.

**Hint 1:** `Set-Content .env "SECRET_KEY=dev-only"` (or `echo SECRET_KEY=dev-only > .env`)
**Hint 2:** `git status`
**Hint 3:** `git check-ignore -v .env`
**Hint 4:** `git ls-files .env.example`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
Set-Content .env "SECRET_KEY=dev-only"
git status
git check-ignore -v .env
git ls-files .env.example
```

`.env` should be ignored. `.env.example` should be listed as tracked.

</details>

### Exercise 8 — Create and push a tag
**Task:** Create an annotated tag `v0.1.0`, verify it, and push it.

**Hint 1:** `git tag -a v0.1.0 -m "Hello API v0.1.0"`
**Hint 2:** `git tag`
**Hint 3:** `git show v0.1.0 --stat`
**Hint 4:** `git push origin v0.1.0`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

```powershell
git tag -a v0.1.0 -m "Hello API v0.1.0"
git tag
git show v0.1.0 --stat
git push origin v0.1.0
```

A normal `git push` does not push tags unless configured, so push the tag explicitly.

</details>

### Exercise 9 — Create and resolve a conflict
**Task:** Create two branches that change the same line, merge them, resolve the conflict, and commit.

**Hint 1:** `git switch -c feature/a`, edit line, commit
**Hint 2:** `git switch main`, edit same line differently, commit
**Hint 3:** `git merge feature/a`
**Hint 4:** Edit file, remove conflict markers
**Hint 5:** `git add <file> && git commit -m "merge: resolve conflict"`

<details>
<summary>Solution</summary>

RUN IN: PowerShell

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
**Task:** Break `/health`, deploy, roll back, and record your RTO.

**Hint 1:** Follow Part G steps
**Hint 2:** Record: bad commit hash, deploy start time, health recovery time
**Hint 3:** Note whether you used platform rollback, Git revert, or both
**Hint 4:** Calculate elapsed time = your RTO

<details>
<summary>Solution</summary>

Follow Part G. Record:

- The commit hash of the bad change.
- The time the deploy started.
- The time `/health` returned `200` again.
- Whether you used a platform rollback, a Git revert, or both.

The elapsed time is your measured RTO for this exercise.

</details>

### Exercise 11 — Compare merge and rebase
**Task:** Create a branch with two commits. Merge it into `main` with a merge commit. Then recreate the experiment with `git rebase main` and compare the logs.

**Hint 1:** `git switch main && git merge --no-ff feature/example -m "merge: feature example"`
**Hint 2:** `git log --oneline --graph --decorate`
**Hint 3:** Recreate: `git switch feature/example && git rebase main`
**Hint 4:** `git switch main && git merge --ff-only feature/example`
**Hint 5:** Compare logs: merge preserves branch shape, rebase linearizes

<details>
<summary>Solution</summary>

Merge:

RUN IN: PowerShell

```powershell
git switch main
git merge --no-ff feature/example -m "merge: feature example"
git log --oneline --graph --decorate
```

Rebase:

RUN IN: PowerShell

```powershell
git switch feature/example
git rebase main
git switch main
git merge --ff-only feature/example
git log --oneline --graph --decorate
```

Merge preserves the branch shape and adds a merge commit. Rebase produces a linear history and rewrites the branch commits.

</details>

### Exercise 12 — Add a task runner
**Task:** Create a `Taskfile.yml` with `sync`, `lint`, `typecheck`, `test`, and `check`. Run `task --list`, `task lint`, and `task typecheck`. Add one smoke test so `task test` passes, then commit the Taskfile.

**Hint 1:** Copy the Taskfile from Part I.
**Hint 2:** `task --list` should show each task and its description.
**Hint 3:** `task lint` and `task typecheck` run Ruff and mypy.
**Hint 4:** Add `tests/test_smoke.py` that imports `app.main`.
**Hint 5:** `git add Taskfile.yml tests/test_smoke.py && git commit -m "build: add task runner"`

<details>
<summary>Solution</summary>

`FILE: Taskfile.yml`

```yaml
version: "3"

vars:
  APP: app.main:app

tasks:
  default:
    desc: List available tasks
    cmds:
      - task --list

  sync:
    desc: Install dependencies from the lockfile
    cmds:
      - uv sync --frozen

  run:
    desc: Start the development server
    cmds:
      - uv run uvicorn {{.APP}} --reload

  lint:
    desc: Lint with Ruff
    cmds:
      - uv run ruff check .

  typecheck:
    desc: Type-check with mypy
    cmds:
      - uv run mypy .

  test:
    desc: Run tests
    cmds:
      - uv run python -m pytest

  check:
    desc: Lint and type-check
    deps: [lint, typecheck]
```

`FILE: tests/test_smoke.py`

```python
from app.main import app


def test_app_title():
    assert app.title == "Hello API"
```

RUN IN: CMD or Git Bash

```text
task --list
task lint
task typecheck
task test
```

EXPECTED: `task --list` prints the task table, `task lint` prints `All checks passed!`, `task typecheck` prints `Success: no issues found`, and `task test` prints `1 passed`.

RUN IN: PowerShell

```powershell
git add Taskfile.yml tests/test_smoke.py
git commit -m "build: add task runner"
```

</details>

---

## Active recall — Chapter

Answer with the book closed.

**Basic (5)**
1. What are the four places code lives in Git?
2. What does a commit contain besides the file snapshot?
3. What is the difference between a branch and a tag?
4. What does `git push -u origin main` do?
5. What is a task runner, and what problem does it solve?

**Conceptual (5)**
6. Merge vs rebase: what changes, and when would you choose each?
7. Why commit `uv.lock` alongside `pyproject.toml`?
8. Why is `git revert` safer than `git reset --hard` on a shared branch?
9. What does a platform health check prove, and what does it not prove?
10. Taskfile vs Makefile: what are two differences that affect Windows users?

**Coding (3)**
11. Write the commands to stage all changes and create a conventional commit.
12. Write the commands to create a branch, push it with upstream, and open a PR with `gh`.
13. Write a Taskfile task that runs lint, type-check, and tests.

**Real-world scenario (3)**
14. A deploy passes its health check but users see errors. What do you check next?
15. A release broke production. Describe the rollback sequence and the follow-up commit.
16. A teammate's `make lint` fails with `missing separator`. What is the cause and the fix?

<details>
<summary>Show answers</summary>

1. Working tree, staging area, local repository, and remote.
2. Parent pointer, author/committer metadata, timestamp, and message.
3. A branch moves as you commit; a tag is a fixed label on one commit.
4. Pushes `main` and sets `origin/main` as its upstream tracking branch.
5. A tool that names and runs multi-step project commands from one file, so you do not memorize flags and CI and teammates share one entry point.
6. Merge preserves both histories with a merge commit; rebase replays commits for a linear history and rewrites hashes.
7. The lockfile pins exact versions so local, CI, and production installs match.
8. Revert adds a new commit and preserves shared history; reset rewrites history and can destroy teammates' work.
9. It proves the process is alive and can answer; it does not prove every dependency or user flow works.
10. A Taskfile is YAML indented with spaces and runs from one cross-platform binary; a Makefile uses tab-indented recipes and needs `make` plus `sh`, which is extra work on Windows.
11. `git add .` then `git commit -m "feat: add task endpoint"`.
12. `git switch -c feat/tasks`, `git push -u origin feat/tasks`, `gh pr create --fill`.
13. Add `lint` and `typecheck` tasks, then a `ci` task with `cmds: [task lint, task typecheck, task test]` (or a `check` task with `deps: [lint, typecheck]`).
14. Check logs, error rates, dependency health, and a real user flow; a health check can be too shallow.
15. Use the platform rollback or `git revert` the bad commit, deploy the revert, verify health and user flow, then write a blameless follow-up.
16. The recipe line is indented with spaces; Make requires a tab. Reindent the line with a real tab.

</details>

---

## Spaced repetition — Chapter-wide

| Review | Prompt |
|---|---|
| Day 1 | Recreate the repo from scratch, commit, and push. |
| Day 3 | Explain the four Git areas and the three daily commands. |
| Day 7 | Practice a revert and a platform rollback. |
| Day 14 | Teach branching and PRs to a friend. |
| Day 21 | Recreate the Taskfile from memory and explain when you would use Make instead. |
| Day 30 | Make a release and deploy from a clean clone. |
| Day 60 | Recreate the repository, branch, PR, merge, tag, and rollback flow from memory, then explain the Git graph you produced. |

---

## Flashcards

Deck export: [`book/revision/00-03-foundations.tsv`](revision/00-03-foundations.tsv), cards `02-001` to `02-024`.

| # | Front | Back |
|---|---|---|
| 1 | What is a Git commit? | A snapshot of the project plus metadata such as author, time, and parent commit. |
| 2 | Working tree vs staging area? | The working tree holds your edits; the staging area holds the changes selected for the next commit. |
| 3 | What is `HEAD`? | A pointer to the commit you are currently on. |
| 4 | What is a branch? | A movable line of work that points to a commit. |
| 5 | Merge vs rebase? | Merge combines histories with a merge commit; rebase replays commits onto a new base. |
| 6 | What are remote, `origin`, and upstream? | A remote is another copy; `origin` is the default remote name; upstream is the remote branch you track. |
| 7 | What is a pull request? | A request to review, discuss, and merge a branch into another. |
| 8 | Tag vs release? | A tag is a label on a commit; a release adds notes and artifacts to that tag. |
| 9 | What is semantic versioning? | Version numbers in `MAJOR.MINOR.PATCH` form, where each part signals compatibility. |
| 10 | Revert vs reset? | Revert creates a new commit that undoes an old one; reset moves history and is dangerous on shared branches. |
| 11 | What is a merge conflict? | Git cannot combine overlapping changes automatically; you resolve the markers and commit the result. |
| 12 | What is a health check? | An endpoint the platform probes to decide whether the app is alive and ready. |
| 13 | What does `git push -u origin main` do? | Pushes `main` to `origin` and sets `origin/main` as the upstream tracking branch. |
| 14 | What does `--frozen` do in `uv sync`? | Fails if the lockfile is out of date; guarantees reproducible installs. |
| 15 | Why bind `0.0.0.0` on PaaS? | Accepts connections from outside the container. |
| 16 | What is RTO? | Recovery Time Objective — time to restore service after an incident. |
| 17 | Why is `git revert` safer than `git reset --hard`? | Revert preserves history; reset rewrites it and can destroy teammates' work. |
| 18 | What belongs in `.env.example`? | Variable names and safe placeholders. Never real secrets. |
| 19 | What does `--reload` do? | Watches files and restarts workers. Dangerous in production. |
| 20 | What is a squash merge? | Combines all PR commits into one commit on the target branch. |
| 21 | What is a task runner? | A tool that names and runs multi-step project commands from one file. |
| 22 | Taskfile vs Makefile? | A Taskfile is YAML with space indentation; a Makefile uses tab-indented recipes and needs `make` plus `sh`. |
| 23 | Why does `task test` exit with code 5 before you add tests? | pytest exits 5 when it collects no tests; add a test or point it at a test path. |
| 24 | Why does `make` say "missing separator"? | Makefile recipe lines must start with a tab; spaces cause this error. |

## Quick reference

### Daily Git — Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Status | `git status` | `git status` | `git status` |
| Diff unstaged | `git diff` | `git diff` | `git diff` |
| Diff staged | `git diff --staged` | `git diff --staged` | `git diff --staged` |
| Stage all | `git add .` | `git add .` | `git add .` |
| Stage one | `git add <file>` | `git add <file>` | `git add <file>` |
| Commit | `git commit -m "..."` | `git commit -m "..."` | `git commit -m "..."` |
| Log graph | `git log --oneline --graph --decorate` | `git log --oneline --graph --decorate` | `git log --oneline --graph --decorate` |
| Switch branch | `git switch <branch>` | `git switch <branch>` | `git switch <branch>` |
| Create & switch | `git switch -c <branch>` | `git switch -c <branch>` | `git switch -c <branch>` |
| Merge | `git merge <branch>` | `git merge <branch>` | `git merge <branch>` |
| Pull rebase | `git pull --rebase` | `git pull --rebase` | `git pull --rebase` |
| Push | `git push` | `git push` | `git push` |
| Push with upstream | `git push -u origin <branch>` | `git push -u origin <branch>` | `git push -u origin <branch>` |

### Undo toolkit — Shell variants

| Situation | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Unstage file | `git restore --staged <file>` | `git restore --staged <file>` | `git restore --staged <file>` |
| Discard changes | `git restore <file>` | `git restore <file>` | `git restore <file>` |
| Fix last message | `git commit --amend` | `git commit --amend` | `git commit --amend` |
| Undo pushed commit | `git revert <sha>` | `git revert <sha>` | `git revert <sha>` |
| Recover file | `git checkout <sha> -- <file>` | `git checkout <sha> -- <file>` | `git checkout <sha> -- <file>` |
| Show HEAD history | `git reflog` | `git reflog` | `git reflog` |
| Stash work | `git stash push -m "..."` | `git stash push -m "..."` | `git stash push -m "..."` |
| Restore stash | `git stash pop` | `git stash pop` | `git stash pop` |
| Blame line | `git blame <file>` | `git blame <file>` | `git blame <file>` |
| Bisect broken | `git bisect` | `git bisect` | `git bisect` |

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
| `build` | Build system or dependencies |

Format: `type(scope): imperative summary`.

### GitHub CLI — Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Check login | `gh auth status` | `gh auth status` | `gh auth status` |
| Log in | `gh auth login` | `gh auth login` | `gh auth login` |
| Create repo | `gh repo create` | `gh repo create` | `gh repo create` |
| Open repo | `gh repo view --web` | `gh repo view --web` | `gh repo view --web` |
| Create PR | `gh pr create --fill` | `gh pr create --fill` | `gh pr create --fill` |
| Open PR | `gh pr view --web` | `gh pr view --web` | `gh pr view --web` |
| Show checks | `gh pr checks` | `gh pr checks` | `gh pr checks` |
| Squash merge | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` |
| List runs | `gh run list` | `gh run list` | `gh run list` |
| Create release | `gh release create v0.1.0 --generate-notes` | `gh release create v0.1.0 --generate-notes` | `gh release create v0.1.0 --generate-notes` |

### Task runner — one-command workflows

| Action | Task | Make |
|---|---|---|
| List tasks | `task --list` | `make help` |
| Install dependencies | `task sync` | `make sync` |
| Run lint | `task lint` | `make lint` |
| Type-check | `task typecheck` | `make typecheck` |
| Run tests | `task test` | `make test` |
| Lint and type-check | `task check` | `make check` |
| Start dev server | `task run` | `make run` |

| Install | Command |
|---|---|
| Task (Windows) | `winget install --id Task.Task -e` |
| Make (Windows) | `winget install --id ezwinports.make -e` |
| Make (Ubuntu/WSL2) | `sudo apt install make` |

> Makefile recipe lines start with a **tab**; Taskfile YAML uses **spaces**.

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
- A task runner gave the daily commands one short name.

You also learned the habits that keep this safe: small commits, clear messages, no secrets in the repo, deploy from `main`, verify health, and practice recovery.

## Next

Next chapter: [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md). You will harden your Linux environment, work with processes and permissions, and automate the database connection. Then continue to [03 SQL and Database Design](03-sql-and-database-design.md).

## Resources

| Resource | What it teaches | Difficulty |
|---|---|---|
| [Pro Git (free book)](https://git-scm.com/book/en/v2) | Git internals, branching, remotes, and workflows | Beginner–Advanced |
| [GitHub Skills](https://skills.github.com/) | Hands-on Git and GitHub exercises | Beginner |
| [Conventional Commits](https://www.conventionalcommits.org/) | Commit message format and semantics | Beginner |
| [Oh Shit, Git!?!](https://ohshitgit.com/) | Practical recovery from common Git mistakes | Beginner |
| [uv documentation](https://docs.astral.sh/uv/) | Projects, lockfiles, and reproducible installs | Beginner–Intermediate |
| [FastAPI — First Steps](https://fastapi.tiangolo.com/tutorial/first-steps/) | The minimal API you deploy | Beginner |
| [Render — Deploy a FastAPI App](https://render.com/docs/deploy-fastapi) | Build, start, and health-check settings | Intermediate |
| [Render — uv version](https://render.com/docs/uv-version) | Pinning uv in a Render build | Intermediate |
| [Task documentation](https://taskfile.dev/) | Taskfile syntax, dependencies, and includes | Beginner |
| [GNU Make manual](https://www.gnu.org/software/make/manual/) | Targets, prerequisites, recipes, and variables | Intermediate |
| [Makefile Tutorial](https://makefiletutorial.com/) | Practical Make examples with explanations | Beginner–Intermediate |
| [The Twelve-Factor App](https://12factor.net/) | Config, logs, and deployable services | Intermediate |
