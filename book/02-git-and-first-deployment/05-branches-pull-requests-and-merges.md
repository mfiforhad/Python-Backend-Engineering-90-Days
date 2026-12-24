# 02.5 — Branches, Pull Requests, and Merges

Use branches and pull requests to review, merge, and synchronize changes safely.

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
