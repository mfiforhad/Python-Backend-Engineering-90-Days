# 02.4 — Push to GitHub

Create the remote repository, authenticate, push, and verify the remote connection.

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
