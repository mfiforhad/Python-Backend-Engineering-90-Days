# 02 — Git, GitHub, and Your First Deployment

> **You are here:** Stage 1 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → **02 Git & First Deployment** → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md)
>
> **Roadmap reference:** [Part 2 — Git, GitHub, and Your First Deployment](../../archive/Python-Backend-Engineering-90-Days.md#part-2-git-github-and-your-first-deployment)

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

- Completed [00 Setup](../00-setup.md) and [01 Web Fundamentals](../01-web-fundamentals/README.md).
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


## Learning path

Read the lessons in order. The first nine lessons follow the original chapter's Parts A–I; the final lesson contains the chapter-wide practice, troubleshooting, recall, flashcards, quick reference, and resources.

| Order | Lesson | Purpose |
|---|---|---|
| 1 | [Git mental model](01-git-mental-model.md) | Understand Git snapshots, the working tree, staging, commits, and branches. |
| 2 | [Project scaffold and first commit](02-project-scaffold-and-first-commit.md) | Create the starter API project, configure dependencies, and make a clean first commit. |
| 3 | [Run and verify locally](03-run-and-verify-locally.md) | Run the starter service, inspect its HTTP behavior, and verify configuration locally. |
| 4 | [Push to GitHub](04-push-to-github.md) | Create the remote repository, authenticate, push, and verify the remote connection. |
| 5 | [Branches, pull requests, and merges](05-branches-pull-requests-and-merges.md) | Use branches and pull requests to review, merge, and synchronize changes safely. |
| 6 | [First cloud deployment](06-first-cloud-deployment.md) | Deploy the starter API to Render and verify health, configuration, and logs. |
| 7 | [Deployment rollback and recovery](07-deployment-rollback-and-recovery.md) | Practice a failed release, roll back safely, and measure recovery time. |
| 8 | [Finish the release](08-finish-the-release.md) | Update project documentation, changelog, and semantic version tags. |
| 9 | [One-command workflows](09-one-command-workflows.md) | Use Task or Make to standardize repeatable development and CI commands. |
| 10 | [Practice and reference](10-practice-and-reference.md) | Consolidate Git, collaboration, deployment, rollback, troubleshooting, and release skills. |

## Chapter outcome

You will create and deploy a small API, collaborate through GitHub pull requests, practice rollback, tag a release, and automate common workflows.

## Next

Continue to [Chapter 02a — Linux, WSL2, and Shells](../02a-linux-wsl2-and-shells.md), then [Chapter 03 — SQL and Database Design](../03-sql-and-database-design/README.md).

See the [curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the topic-based authoring rules.
