# 02.7 — Deployment Rollback and Recovery

Practice a failed release, roll back safely, and measure recovery time.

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
