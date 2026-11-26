# Optional first CI lab (moved from chapter 02)

> Moved out of the core reading path during the 2026-11-25 Template v2 audit. Keep for later integration; this file is optional and not part of the sequential course.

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


