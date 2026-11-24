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

## Recall Sets — Part A

### 5-Minute Recall
1. What are the four places code lives in Git? (Working tree, staging area, local repository, remote)
2. What command moves code from working tree to staging area? (`git add`)
3. What command moves code from staging area to local repository? (`git commit`)
4. What command moves code from local repository to remote? (`git push`)
5. What is a commit hash? (A unique cryptographic identifier for a commit)

### 5-Hour Recall
1. Explain the difference between a snapshot model and a diff model.
2. What does `HEAD` point to? (The current branch/commit)
3. Why is creating a branch cheap in Git? (It's just a pointer, not a copy)
4. What three things does a commit contain besides the file snapshot? (Parent pointer, author/committer info, timestamp, message)
5. Draw the four-area flow from memory.

### 5-Day Recall
1. How would you explain Git's staging area to a colleague who only knows SVN?
2. Why does Git use hashes instead of sequential numbers?
3. What happens to the working tree when you switch branches?
4. If you delete a branch pointer, are the commits gone? (No, they're reachable from other refs or reflog)
5. Describe a scenario where the four-area model breaks down (e.g., submodules, worktrees).

### 5-Week Recall
1. Compare Git's branching model to a feature-flag system in production.
2. How does the commit graph enable bisect debugging?
3. What are the security implications of unsigned commits in a supply chain?
4. Design a Git workflow for a team of 20 that minimizes merge conflicts.
5. How would you teach the four-area model using a physical analogy?

### 5-Month Recall
1. If you had to rebuild Git from scratch, what would you keep and what would you change?
2. How does Git's snapshot model affect storage growth compared to delta-based systems?
3. What would happen to your team's velocity if the staging area were removed?
4. Explain how Git's object model (blobs, trees, commits) enables distributed workflows.
5. Write a one-paragraph summary of Git's mental model for a new hire onboarding doc.

---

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

```powershell
echo "SECRET=123" > .env
git status
git check-ignore -v .env
```

</details>

---

## Recall Sets — Part B

### 5-Minute Recall
1. What does `uv init --bare` create? (Only `pyproject.toml`)
2. What does `uv.lock` contain? (Exact versions and hashes of all dependencies)
3. What command stages all changes? (`git add .`)
4. What command creates a commit? (`git commit -m "message"`)
5. What file must never be committed? (`.env`)

### 5-Hour Recall
1. Why use `--vcs none` with `uv init`? (To initialize Git manually and see each step)
2. What is the difference between `pyproject.toml` and `uv.lock`? (Ranges vs exact versions)
3. What does `git diff --staged` show? (Changes that will go into the next commit)
4. Why is `.env` in `.gitignore` but `.env.example` is not? (Secrets vs template)
5. What does a conventional commit message format look like? (`type(scope): description`)

### 5-Day Recall
1. How would you explain the purpose of a lockfile to a junior developer?
2. What happens if you delete `.venv/` and run `uv sync`?
3. Why is `git add` separate from `git commit`?
4. What are the risks of not pinning Python version in a team project?
5. Design a `.gitignore` for a Node.js project by analogy.

### 5-Week Recall
1. How does `uv` achieve faster installs than `pip`?
2. What would happen if you committed `.venv/` to a repository?
3. How do conventional commits enable automation in CI/CD?
4. Compare `uv`'s approach to dependency resolution with `pip-tools` or `poetry`.
5. Write a script that validates all `.env` files are ignored across a monorepo.

### 5-Month Recall
1. If you designed a package manager from scratch, what would you keep from `uv`?
2. How does the staging area enable partial commits, and when is that useful?
3. What are the supply-chain security implications of committing `uv.lock` without verification?
4. How would you migrate a large codebase from `requirements.txt` to `uv`?
5. Write a one-page guide: "Git and uv for new team members."

---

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

```powershell
uv run uvicorn app.main:app
# Test in another terminal
curl.exe -s http://127.0.0.1:8000/health
# Ctrl+C to stop
```

</details>

---

## Recall Sets — Part C

### 5-Minute Recall
1. What command starts the development server? (`uv run uvicorn app.main:app --reload`)
2. What does `--reload` do? (Watches files and restarts on changes)
3. What URL shows the interactive API docs? (`/docs`)
4. What URL shows the raw OpenAPI JSON? (`/openapi.json`)
5. How do you check the HTTP status code with curl? (`curl -s -o NUL -w "%{http_code}\n" URL`)

### 5-Hour Recall
1. Why must you bind to `0.0.0.0` in production but `127.0.0.1` locally?
2. What is the difference between `curl -s` and `curl -v`?
3. How do environment variables affect the `/config` endpoint?
4. Why is `--reload` dangerous in production?
5. What does `uv run` do? (Runs a command inside the project's virtual environment)

### 5-Day Recall
1. Explain the Twelve-Factor App principle "config in environment" using this chapter's example.
2. How would you modify the health check to verify database connectivity?
3. What are the trade-offs of auto-generated API docs vs. hand-written ones?
4. Design a `/ready` endpoint distinct from `/health` for Kubernetes readiness probes.
5. How does `uv run` find the correct Python interpreter?

### 5-Week Recall
1. Compare Uvicorn's `--reload` with `watchmedo` or `nodemon` in other ecosystems.
2. What happens to in-flight requests when `--reload` triggers a restart?
3. How would you implement structured logging that includes the request ID?
4. Design a local development setup that mirrors production (multiple workers, no reload).
5. Write a script that validates the OpenAPI schema against a contract test.

### 5-Month Recall
1. If you built a custom ASGI server, what would you learn from Uvicorn's architecture?
2. How does the OpenAPI schema enable client SDK generation?
3. What are the security implications of exposing `/docs` and `/openapi.json` publicly?
4. How would you design a configuration system that works across local, CI, staging, and production?
5. Write a one-page decision record: "When to use --reload and when not to."

---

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

```powershell
# Install gitleaks (one time)
# scoop install gitleaks  # or download from GitHub
gitleaks detect --source . --verbose
```

</details>

---

## Recall Sets — Part D

### 5-Minute Recall
1. What command checks GitHub CLI authentication? (`gh auth status`)
2. What command creates a repo and pushes in one step? (`gh repo create ... --push`)
3. What does `git remote -v` show? (Fetch and push URLs for each remote)
4. What does `git branch -vv` show? (Local branches and their upstream tracking)
5. Why should you not create a README on GitHub when you already have one locally? (Unrelated histories)

### 5-Hour Recall
1. What does `--source=.` do in `gh repo create`? (Uses current folder as source)
2. What does `--remote=origin` do? (Names the remote "origin")
3. What does `--push` do? (Pushes commits immediately after creating remote)
4. What is the difference between `git push` and `git push -u origin main`? (`-u` sets upstream tracking)
5. Why use `--private` instead of `--public` for proprietary code?

### 5-Day Recall
1. How would you automate repo creation for a new microservice in a team?
2. What are the risks of using a personal GitHub token in CI/CD?
3. How do deploy keys differ from personal access tokens?
4. Design a GitHub repository template for your organization's standard project structure.
5. What happens if you push to a repo that has branch protection requiring reviews?

### 5-Week Recall
1. Compare `gh repo create` with the GitHub REST API for repo creation.
2. How does Git's distributed model affect remote synchronization strategies?
3. What are the security implications of a public fork of a private repo?
4. How would you implement a "verify no secrets" gate in your CI pipeline?
5. Write a script that creates a repo, enables branch protection, and adds a deploy key.

### 5-Month Recall
1. If you designed a Git hosting platform, what would you change about the remote model?
2. How does the `git remote` abstraction enable workflows like triangular workflows?
3. What are the supply-chain risks of trusting GitHub's secret scanning alone?
4. How would you migrate 100 repositories from one Git host to another?
5. Write a one-page guide: "GitHub repository hygiene for new projects."

---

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
- **Checks**: none yet, unless you added CI.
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

## Recall Sets — Part E

### 5-Minute Recall
1. What command creates and switches to a new branch? (`git switch -c branch-name`)
2. What command pushes a branch and sets upstream? (`git push -u origin branch-name`)
3. What command creates a PR from the CLI? (`gh pr create --fill --base main`)
4. What does `--squash` do in `gh pr merge`? (Combines PR into one commit)
5. What does `git pull --rebase` do? (Fetches and replays local commits on top)

### 5-Hour Recall
1. Why keep `main` deployable at all times?
2. What is the difference between `git push` and `git push -u origin branch`?
3. What information should a good PR description contain?
4. Why prefer squash merge for small teams?
5. What does `git log --oneline --graph --decorate --all` show?

### 5-Day Recall
1. How would you explain the branch/PR/merge workflow to a new developer?
2. What are the trade-offs of squash merge vs. merge commit for history?
3. How does `git pull --rebase` differ from `git pull` (merge)?
4. Design a PR template for your team's workflow.
5. What happens if you forget `--delete-branch` when merging?

### 5-Week Recall
1. Compare trunk-based development with GitFlow using this chapter's workflow.
2. How does squash merge affect `git bisect` debugging?
3. What are the security implications of auto-merging PRs without review?
4. How would you implement a "merge queue" for high-traffic repos?
5. Write a script that finds all merged branches not deleted locally.

### 5-Month Recall
1. If you designed a Git workflow for a 50-person team, what would you change?
2. How does the PR model enable code ownership and knowledge sharing?
3. What would happen to velocity if you removed the PR requirement?
4. How do merge strategies affect release automation and semantic versioning?
5. Write a one-page ADR: "Why we use squash merge on main."

---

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

## Recall Sets — Part F

### 5-Minute Recall
1. What is the build command for Render? (`uv sync --frozen --no-dev`)
2. What is the start command? (`uv run --no-dev --frozen uvicorn app.main:app --host 0.0.0.0 --port $PORT`)
3. What does `--frozen` do? (Fail if lockfile is out of date)
4. Why use `--host 0.0.0.0`? (Listen on all interfaces for platform routing)
5. What does Render do if health check fails? (Keeps previous deploy live)

### 5-Hour Recall
1. Why not use `--reload` in production?
2. What three environment variables are required for this deployment?
3. How do you generate a secure `SECRET_KEY`?
4. What does `$PORT` expand to in Render?
5. What is the health check path and why must it be lightweight?

### 5-Day Recall
1. Explain the auto-deploy flow: `git push` → live service.
2. How does Render's "keep last successful deploy" work as a safety net?
3. What are the differences between Free and paid Render tiers for production?
4. How would you debug a build failure in Render logs?
5. Design a production-ready environment variable strategy for multiple environments.

### 5-Week Recall
1. Compare Render's PaaS model with deploying to a VM (e.g., EC2) or Kubernetes.
2. What are the security implications of GitHub App permissions for Render?
3. How would you implement blue-green deployments on Render?
4. What happens to in-flight requests during a deploy on Render?
5. Write a runbook: "Render deployment failure troubleshooting."

### 5-Month Recall
1. If you built a PaaS, what would you improve about the build/deploy model?
2. How does the lockfile (`uv.lock`) enable reproducible builds across environments?
3. What are the supply-chain risks of pulling dependencies at build time?
4. How would you implement zero-downtime deployments for a stateful service?
5. Write an ADR: "Why we chose Render (or another PaaS) for initial deployment."

---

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

## Recall Sets — Part G

### 5-Minute Recall
1. What is RTO? (Recovery Time Objective - time to restore service)
2. What command rolls back a bad commit in Git? (`git revert <hash> --no-edit`)
3. What does platform rollback do? (Redeploys previous successful deploy)
4. Why not `git reset --hard` on shared `main`? (Rewrites history, breaks others)
5. What is the difference between rollback and revert? (Rollback = platform, fast, no Git change; Revert = Git, keeps history)

### 5-Hour Recall
1. Why practice rollback before you need it?
2. What happens if Render's health check fails on a new deploy?
3. When would you use `git revert -m 1`?
4. What should you record during a rollback exercise?
5. How does `git revert` differ from `git reset`?

### 5-Day Recall
1. Design a runbook for rolling back a failed deployment on Render.
2. What are the limitations of platform-level rollback for database changes?
3. How would you automate rollback based on health check failures?
4. What is a blameless postmortem and why does it matter after rollback?
5. Compare RTO and RPO for a stateless API vs. a stateful database.

### 5-Week Recall
1. How would you implement blue-green deployment to reduce RTO to near-zero?
2. What are the security implications if a rolled-back commit exposed a secret?
3. How does the squash merge strategy affect `git revert` simplicity?
4. Design a CI gate that prevents merges if the last 3 deploys failed.
5. Write a one-page incident response checklist for deployment failures.

### 5-Month Recall
1. If you built a deployment platform, what rollback features would you include?
2. How does the CAP theorem apply to rollback strategies in distributed systems?
3. What would happen to your RTO if you had 10 microservices with dependencies?
4. How do feature flags interact with rollback strategies?
5. Write an ADR: "Rollback strategy for production deployments."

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

```powershell
git tag -a v0.1.1 -m "Patch: fix typo"
git tag -a v0.2.0 -m "Minor: add new endpoint"
git tag -a v1.0.0 -m "Major: breaking API change"
git tag --sort=-v:refname
```

</details>

---

## Recall Sets — Part H

### 5-Minute Recall
1. What command creates an annotated tag? (`git tag -a v0.1.0 -m "message"`)
2. How do you push a tag to GitHub? (`git push origin v0.1.0`)
3. What is the difference between a tag and a GitHub Release? (Tag = Git label; Release = tag + notes + artifacts)
4. What should a README include? (What, URL, requirements, run, endpoints, test, deploy, structure)
5. Why not use lightweight tags for releases? (No message, author, date — not auditable)

### 5-Hour Recall
1. Why tag every release?
2. What is semantic versioning and what do MAJOR/MINOR/PATCH mean?
3. How does `gh release create --generate-notes` work?
4. What should go in a CHANGELOG vs commit messages?
5. How can CI verify documentation matches the tagged version?

### 5-Day Recall
1. Design a release process for a team: who tags, who reviews, what gates?
2. How would you automate changelog generation from conventional commits?
3. What are the trade-offs of signing tags with GPG?
4. How do release tags interact with deployment pipelines?
5. Write a release checklist for a production service.

### 5-Week Recall
1. Compare Git tags, GitHub Releases, and package registry versions (PyPI, npm).
2. How would you implement "release please" automation for a monorepo?
3. What happens if you force-push a tag? How to prevent it?
4. How do feature flags reduce the need for release coordination?
5. Write an ADR: "Versioning and release strategy for our APIs."

### 5-Month Recall
1. If you designed a release tool, what would it do that existing tools don't?
2. How does the release process change when moving from solo to team to organization?
3. What are the regulatory/compliance requirements for release artifacts in your industry?
4. How would you handle a "bad release" that needs immediate recall?
5. Write a one-page guide: "Releases that don't require a rollback."

---

## Part I — Optional: first CI

CI runs checks automatically on every push. Start small: lint the code.

### Mermaid: CI flow

```mermaid
flowchart LR
    A[git push] --> B[GitHub Actions triggers]
    B --> C[Checkout code]
    C --> D[Setup uv]
    D --> E[uv sync --frozen]
    E --> F[uv run ruff check .]
    F -->|pass| G[Green checkmark on PR]
    F -->|fail| H[Red X on PR]
    G --> I[Merge allowed]
    H --> J[Fix and push again]
    J --> A
```

### I.1 Add ruff

Add the linter as a dev dependency and test locally:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add ruff | `uv add --dev ruff` | `uv add --dev ruff` | `uv add --dev ruff` |
| Run lint | `uv run ruff check .` | `uv run ruff check .` | `uv run ruff check .` |

`EXPECTED:`

```text
All checks passed!
```

If ruff reports issues, fix them before continuing.

> **Analogy:** `ruff` is a spell-checker for code. It runs before you "publish" (merge) to catch typos and style issues.

### I.2 Add the workflow

Create the workflow directory:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create dir | `mkdir .github\workflows` | `mkdir .github\workflows` | `mkdir -p .github/workflows` |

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

> **Analogy:** The workflow is a recipe. `on:` says when to cook. `jobs` is the menu. `steps` are the instructions. Each step runs in a fresh kitchen (runner).

### I.3 Push and watch

Create a branch, commit, push, open PR, and watch checks:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Create branch | `git switch -c ci/ruff` | `git switch -c ci/ruff` | `git switch -c ci/ruff` |
| Stage files | `git add .github/workflows/ci.yml pyproject.toml uv.lock` | `git add .github/workflows/ci.yml pyproject.toml uv.lock` | `git add .github/workflows/ci.yml pyproject.toml uv.lock` |
| Commit | `git commit -m "ci: add ruff checks"` | `git commit -m "ci: add ruff checks"` | `git commit -m "ci: add ruff checks"` |
| Push | `git push -u origin ci/ruff` | `git push -u origin ci/ruff` | `git push -u origin ci/ruff` |
| Create PR | `gh pr create --fill --base main` | `gh pr create --fill --base main` | `gh pr create --fill --base main` |

Watch the checks:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| View checks | `gh pr checks` | `gh pr checks` | `gh pr checks` |

Merge when green:

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Squash merge | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` | `gh pr merge --squash --delete-branch` |
| Update main | `git switch main` | `git switch main` | `git switch main` |
| Pull rebase | `git pull --rebase` | `git pull --rebase` | `git pull --rebase` |

> **Analogy:** `gh pr checks` is watching the test results come back. Green = the recipe worked. Red = adjust ingredients and try again.

### Checkpoint I

- [ ] `ruff` is a dev dependency.
- [ ] `uv run ruff check .` passes.
- [ ] The workflow file exists.
- [ ] The PR checks run on GitHub.
- [ ] The PR is merged after checks pass.

## Production considerations (Part I)

- **CI as gate, not just check:** Require CI to pass before merge (branch protection). `gh pr merge` will fail if checks are required and not passing.
- **Parallel jobs:** Split lint, test, type-check into parallel jobs for speed. `ruff check` is fast; `pytest` and `mypy` can run concurrently.
- **Cache dependencies:** Use `actions/cache` for `~/.cache/uv` to speed up `uv sync`. The setup-uv action has built-in caching.
- **Fail fast:** Set `fail-fast: true` on the job matrix so one failure stops others.
- **Matrix testing:** Test multiple Python versions (`3.11`, `3.12`, `3.13`) and OS (`ubuntu-latest`, `windows-latest`, `macos-latest`).
- **Artifact upload:** Upload test reports (JUnit XML), coverage (Cobertura), and build artifacts for review.

## Security notes (Part I)

- **Minimal permissions:** `permissions: contents: read` is the least privilege. Add `security-events: write` only if uploading SARIF for code scanning.
- **Pinned actions:** Pin GitHub Actions to commit SHAs, not tags. Tags are mutable; SHAs are immutable.
  - Example: `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683` (v4.2.2)
- **Secrets in CI:** Never hardcode secrets in workflow files. Use GitHub Environments and encrypted secrets.
- **Dependabot:** Enable Dependabot alerts and security updates for the repo. It opens PRs for vulnerable dependencies.
- **Supply chain:** `uv sync --frozen` with a lockfile is your first defense. Add `pip-audit` or `snyk` as a CI step for vulnerability scanning.

---

## Hint-Ladder Exercises (Part I)

### Exercise I.1 — Add CI locally and verify
**Task:** Add ruff, run it locally, create workflow, push, watch PR checks.

**Hint 1:** `uv add --dev ruff` then `uv run ruff check .`
**Hint 2:** Create `.github/workflows/ci.yml` with the YAML above.
**Hint 3:** `git switch -c ci/ruff`, add, commit, push, `gh pr create --fill --base main`
**Hint 4:** `gh pr checks` to watch. Wait for green.
**Hint 5:** `gh pr merge --squash --delete-branch`, then `git switch main && git pull --rebase`

<details>
<summary>Solution</summary>

```powershell
uv add --dev ruff
uv run ruff check .
# Create .github/workflows/ci.yml
git switch -c ci/ruff
git add .github/workflows/ci.yml pyproject.toml uv.lock
git commit -m "ci: add ruff checks"
git push -u origin ci/ruff
gh pr create --fill --base main
gh pr checks
# Wait for green
gh pr merge --squash --delete-branch
git switch main
git pull --rebase
```

</details>

### Exercise I.2 — Add type checking to CI
**Task:** Add `mypy` to dev dependencies and a CI step.

**Hint 1:** `uv add --dev mypy`
**Hint 2:** Add `- run: uv run mypy app` to the workflow steps.
**Hint 3:** Run locally first: `uv run mypy app`
**Hint 4:** Fix any type errors, then push and watch CI.

<details>
<summary>Solution</summary>

```powershell
uv add --dev mypy
uv run mypy app
# Add to ci.yml:
#   - run: uv run mypy app
git add .github/workflows/ci.yml pyproject.toml uv.lock
git commit -m "ci: add mypy type checking"
git push
```

</details>

### Exercise I.3 — Add tests to CI
**Task:** Add `pytest` and a simple test, run in CI.

**Hint 1:** `uv add --dev pytest httpx`
**Hint 2:** Create `tests/test_health.py` with a test for `/health`.
**Hint 3:** Add `- run: uv run pytest -v` to CI.
**Hint 4:** Run locally, then push.

<details>
<summary>Solution</summary>

```powershell
uv add --dev pytest httpx
# Create tests/test_health.py
# Add to ci.yml: - run: uv run pytest -v
git add .github/workflows/ci.yml pyproject.toml uv.lock tests/
git commit -m "ci: add pytest tests"
git push
```

</details>

---

## Recall Sets — Part I

### 5-Minute Recall
1. What command adds a dev dependency with uv? (`uv add --dev <package>`)
2. What file defines the GitHub Actions workflow? (`.github/workflows/ci.yml`)
3. What does `actions/checkout@v4` do? (Downloads the repository code)
4. What does `uv sync --frozen` do in CI? (Installs exact lockfile versions)
5. How do you watch PR checks from CLI? (`gh pr checks`)

### 5-Hour Recall
1. Why pin GitHub Actions to commit SHAs instead of tags?
2. What does `permissions: contents: read` do?
3. How does `uv` caching work in GitHub Actions?
4. What is the difference between `on: push` and `on: pull_request`?
5. Why run lint locally before pushing?

### 5-Day Recall
1. Design a CI pipeline with parallel lint, test, and type-check jobs.
2. How would you add code coverage reporting to CI?
3. What are the trade-offs of `fail-fast: true` vs `false`?
4. How do you handle flaky tests in CI?
5. Write a workflow that tests against Python 3.11, 3.12, 3.13 on Ubuntu and Windows.

### 5-Week Recall
1. Compare GitHub Actions with GitLab CI, CircleCI, and Jenkins for a small team.
2. How would you implement "required status checks" branch protection via API?
3. What are the security implications of self-hosted runners?
4. How does CI/CD change when you have multiple environments (dev, staging, prod)?
5. Write an ADR: "CI platform selection and configuration standards."

### 5-Month Recall
1. If you built a CI system, what would you optimize for?
2. How does the "shift left" philosophy apply to CI pipeline design?
3. What would happen to developer velocity if CI took 30 minutes vs 2 minutes?
4. How do you measure and improve CI reliability (flake rate, queue time)?
5. Write a one-page guide: "CI that developers trust and don't bypass."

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
**Task:** Add `ruff` and a GitHub Actions workflow that runs `uv run ruff check .` on every push and pull request.

**Hint 1:** `uv add --dev ruff`
**Hint 2:** `mkdir .github\workflows`
**Hint 3:** Create `.github/workflows/ci.yml` with the workflow
**Hint 4:** Commit, push, open PR, watch `gh pr checks`

<details>
<summary>Solution</summary>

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

## Active recall — Per-part recall sets

### Part A (Git mental model) — 5/5/3/2/1 Recall

**5-Minute:** What are the four Git areas? What is HEAD? What is a commit hash?
**5-Hour:** Explain the relationship between working tree, staging area, and local repository. What does a commit contain?
**5-Day:** How does Git's content-addressable storage enable distributed workflows? What is the difference between a branch and a tag?
**5-Week:** Design a Git mental model diagram showing all areas, commands, and data flow. How would you teach this to a new developer?
**5-Month:** If you built a version control system from scratch, what would you keep and what would you change about Git's model?

### Part B (Create project & first commit) — 5/5/3/2/1 Recall

**5-Minute:** What command creates a new uv project? What does `uv add` do? How do you stage and commit?
**5-Hour:** Explain the difference between `pyproject.toml` and `uv.lock`. Why commit the lockfile?
**5-Day:** How would you set up a project template for your team with standard structure, dependencies, and Git config?
**5-Week:** Compare uv with pip/venv, Poetry, and PDM. What are the trade-offs for a team?
**5-Month:** Write an ADR: "Why we standardized on uv for Python dependency management."

### Part C (Run & verify locally) — 5/5/3/2/1 Recall

**5-Minute:** What command starts the FastAPI server? What does `--reload` do? How do you test `/health`?
**5-Hour:** Why bind to `127.0.0.1` locally vs `0.0.0.0` in production? What does `$PORT` mean on Render?
**5-Day:** Design a local development setup with hot reload, debugger, and test runner. How does it differ from CI?
**5-Week:** What are the security implications of `--reload` in production? How would you enforce "no reload" in CI?
**5-Month:** Write a developer onboarding guide: "From clone to running test suite in 5 minutes."

### Part D (Push to GitHub) — 5/5/3/2/1 Recall

**5-Minute:** What command checks gh auth? What creates a repo and pushes? What does `git remote -v` show?
**5-Hour:** Explain the difference between `git push` and `git push -u origin main`. Why use `--private`?
**5-Day:** How would you automate repo creation for new microservices? What GitHub App permissions are needed?
**5-Week:** What are the supply-chain risks of GitHub tokens in CI? How do deploy keys differ?
**5-Month:** Write a policy: "Repository creation and hygiene standards for the organization."

### Part E (Branch, commit, PR, merge) — 5/5/3/2/1 Recall

**5-Minute:** What creates a branch? What pushes with upstream? What creates a PR? What does squash merge do?
**5-Hour:** Why keep main deployable? What should a good PR description contain? Why prefer squash for small teams?
**5-Day:** Compare trunk-based development with GitFlow using this workflow. How does squash affect `git bisect`?
**5-Week:** How would you implement a merge queue for high-traffic repos? What are the security implications of auto-merge?
**5-Month:** Write an ADR: "Why we use squash merge on main and our branching strategy."

### Part F (Deploy to Render) — 5/5/3/2/1 Recall

**5-Minute:** What are the build and start commands? What does `--frozen` do? What does health check do?
**5-Hour:** Why not use `--reload` in production? How do you generate a SECRET_KEY? What does `$PORT` expand to?
**5-Day:** Compare Render Free vs paid tiers. How does "keep last successful deploy" work as a safety net?
**5-Week:** How would you implement blue-green on Render? What happens to in-flight requests during deploy?
**5-Month:** Write an ADR: "Why we chose Render for initial deployment and our migration path."

### Part G (Practice rollback) — 5/5/3/2/1 Recall

**5-Minute:** What is RTO? What command reverts a commit? What does platform rollback do? Why not reset --hard?
**5-Hour:** Why practice rollback before you need it? What happens if health check fails? When use `revert -m 1`?
**5-Day:** Design a rollback runbook for Render. What are limitations of platform rollback for database changes?
**5-Week:** How would you automate rollback on health check failure? What is a blameless postmortem?
**5-Month:** Write an ADR: "Rollback strategy for production deployments across environments."

### Part H (Finish release) — 5/5/3/2/1 Recall

**5-Minute:** What creates an annotated tag? How do you push a tag? What is the difference between tag and release?
**5-Hour:** Why tag every release? What is semantic versioning? How does `gh release create --generate-notes` work?
**5-Day:** Design a release process for a team. How would you automate changelog from conventional commits?
**5-Week:** Compare Git tags, GitHub Releases, and package registry versions. How do feature flags reduce release coordination?
**5-Month:** Write an ADR: "Versioning and release strategy for our APIs."

### Part I (Optional CI) — 5/5/3/2/1 Recall

**5-Minute:** What adds a dev dependency? What file defines the workflow? What does actions/checkout do? How watch checks?
**5-Hour:** Why pin actions to SHA? What does permissions: contents: read do? How does uv caching work? Why run lint locally first?
**5-Day:** Design CI with parallel lint/test/type-check. How add code coverage? What are fail-fast trade-offs?
**5-Week:** Compare GitHub Actions with GitLab CI, CircleCI, Jenkins. How implement required status checks via API?
**5-Month:** Write an ADR: "CI platform selection and configuration standards for the organization."

---

## Spaced repetition — Chapter-wide

| Review | Prompt |
|---|---|
| Day 1 | Recreate the repo from scratch, commit, and push. |
| Day 3 | Explain the four Git areas and the three daily commands. |
| Day 7 | Practice a revert and a platform rollback. |
| Day 14 | Teach branching and PRs to a friend. |
| Day 30 | Add CI, make a release, and deploy from a clean clone. |

---

## Flashcards

Deck export: [`book/revision/00-03-foundations.tsv`](revision/00-03-foundations.tsv), cards `02-001` to `02-012`.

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
| 11 | CI vs CD? | CI runs automated checks on every change; CD deploys automatically after those checks pass. |
| 12 | What is a health check? | An endpoint the platform probes to decide whether the app is alive and ready. |
| 13 | What does `git push -u origin main` do? | Pushes `main` to `origin` and sets `origin/main` as the upstream tracking branch. |
| 14 | What does `--frozen` do in `uv sync`? | Fails if the lockfile is out of date; guarantees reproducible installs. |
| 15 | Why bind `0.0.0.0` on PaaS? | Accepts connections from outside the container. |
| 16 | What is RTO? | Recovery Time Objective — time to restore service after an incident. |
| 17 | Why is `git revert` safer than `git reset --hard`? | Revert preserves history; reset rewrites it and can destroy teammates' work. |
| 18 | What belongs in `.env.example`? | Variable names and safe placeholders. Never real secrets. |
| 19 | What does `--reload` do? | Watches files and restarts workers. Dangerous in production. |
| 20 | What is a squash merge? | Combines all PR commits into one commit on the target branch. |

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
| `ci` | CI configuration |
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

Next chapter: [03 SQL and Database Design](03-sql-and-database-design.md). You will design a schema, write SQL by hand, and connect a real database to the Task API.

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
| [The Twelve-Factor App](https://12factor.net/) | Config, logs, and deployable services | Intermediate |
| [GitHub Actions documentation](https://docs.github.com/en/actions) | CI workflows and checks | Intermediate–Advanced |
| [astral-sh/setup-uv](https://github.com/astral-sh/setup-uv) | Caching and installing uv in CI | Intermediate |
