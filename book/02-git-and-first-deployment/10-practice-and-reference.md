# 02.10 — Practice and Reference

Consolidate Git, collaboration, deployment, rollback, troubleshooting, and release skills.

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

Deck export: [`book/revision/00-03-foundations.tsv`](../revision/00-03-foundations.tsv), cards `02-001` to `02-020`.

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
| 10 | What is a merge conflict? | Git cannot combine overlapping changes automatically; you resolve the markers and commit the result. |
| 11 | What is a health check? | An endpoint the platform probes to decide whether the app is alive and ready. |
| 12 | What does `--frozen` do in `uv sync`? | Fails if the lockfile is out of date; guarantees reproducible installs. |
| 13 | What is RTO? | Recovery Time Objective — time to restore service after an incident. |
| 14 | Why is `git revert` safer than `git reset --hard`? | Revert preserves history; reset rewrites it and can destroy teammates' work. |
| 15 | What belongs in `.env.example`? | Variable names and safe placeholders. Never real secrets. |
| 16 | What is a squash merge? | Combines all PR commits into one commit on the target branch. |
| 17 | What is a task runner? | A tool that names and runs multi-step project commands from one file. |
| 18 | Taskfile vs Makefile? | A Taskfile is YAML with space indentation; a Makefile uses tab-indented recipes and needs `make` plus `sh`. |
| 19 | Why does `task test` exit with code 5 before you add tests? | pytest exits 5 when it collects no tests; add a test or point it at a test path. |
| 20 | Why does `make` say "missing separator"? | Makefile recipe lines must start with a tab; spaces cause this error. |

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

Next chapter: [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md). You will harden your Linux environment, work with processes and permissions, and automate the database connection. Then continue to [03 SQL and Database Design](../03-sql-and-database-design/README.md).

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
