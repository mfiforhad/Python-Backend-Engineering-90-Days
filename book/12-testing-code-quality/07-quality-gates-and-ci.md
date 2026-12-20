# 12.7 — Quality Gates and CI

Set meaningful coverage gates, lint and type-check code, manage pre-commit hooks, and align CI with local commands.

## Part G — Quality gates: coverage, lint, types, hooks, CI

### G.1 Coverage that means something

```bash
# RUN IN: Any shell
uv run pytest -q --cov=app --cov-report=term-missing --cov-branch
```

**Captured in the authoring lab:** a table per module with `Stmts`, `Miss`, `Cover`, `Missing`, and a `TOTAL` line; the captured `TOTAL` is **77%** with branch coverage across the 94-test baseline (96 tests after Exercise 5). Do not chase `100%`. A sane policy:

1. **A floor, not a target**: fail under a floor so a regression is visible. The 85% in the config snippet below is an example policy — the lab currently sits at 77%, so set the floor at or just under the current total and ratchet it up as tests are added.
2. **Diff coverage**: new/changed lines must be covered (a PR gate), because total coverage always lags new code.
3. **Exclusions are explicit**: `# pragma: no cover` for truly unreachable platform branches, with a reason in the PR.
4. **Assertions over execution**: a covered line that no test asserts is decoration.

Add the config:

```toml
# FILE: pyproject.toml
[tool.pytest.ini_options]
addopts = "-ra --strict-markers"
testpaths = ["tests"]
markers = [
    "e2e: browser tests; excluded from the fast run",
    "slow: takes more than two seconds",
]

[tool.coverage.run]
branch = true
source = ["app"]
omit = ["app/worker_entry.py"]

[tool.coverage.report]
# Example policy floor; the captured lab total is 77% — set just below it and ratchet up.
fail_under = 85
skip_covered = true
```

`--strict-markers` turns a typo (`@pytest.mark.e2ee`) into an error instead of a silent no-op. Mark the browser tests and exclude them from the default loop:

```bash
# RUN IN: Any shell
uv run pytest -q -m "not e2e"
```

### G.2 Ruff and mypy

```toml
# FILE: pyproject.toml
[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
python_version = "3.12"
strict = true
plugins = ["pydantic.mypy"]

[[tool.mypy.overrides]]
module = ["tests.*"]
disallow_untyped_defs = false
```

```bash
# RUN IN: Any shell
uv run ruff check app tests
uv run ruff format --check app tests
uv run mypy app
```

**Captured in the authoring lab:** `All checks passed!` and `88 files already formatted` from Ruff, and `Success: no issues found in 73 source files` from mypy. The first format check before the chapter's clean-up was not clean: 26 files needed formatting, fixed once with `uv run ruff format app tests`. Keep the gate; run the formatter once instead of loosening the check. Exact counts change as the app grows; do not hard-code them in CI output checks.

Ruff and mypy see different worlds: Ruff finds style and likely bugs, mypy finds type contradictions. A green Ruff run says nothing about the type of `owner: User | None` when you dereference it.

### G.3 Pre-commit hooks

```yaml
# FILE: .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.6
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: end-of-file-fixer
      - id: trailing-whitespace
      - id: check-yaml
      - id: check-added-large-files

  - repo: local
    hooks:
      - id: mypy
        name: mypy
        entry: uv run mypy app
        language: system
        pass_filenames: false
        types: [python]
```

```bash
# RUN IN: Any shell
uv add --dev pre-commit
uv run pre-commit install
uv run pre-commit run --all-files
```

Keep hooks **fast**. A 90-second commit hook gets bypassed with `--no-verify` within a week. Put the full suite in CI; keep formatting, lint, and a type check on the changed package locally.

### G.4 CI that runs the same commands

```yaml
# FILE: .github/workflows/quality.yml
name: quality

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      db:
        image: postgres:19
        env:
          POSTGRES_DB: ch12_test
          POSTGRES_USER: app
          POSTGRES_PASSWORD: app
        ports: ["5433:5432"]
        options: >-
          --health-cmd "pg_isready -U app -d ch12_test"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 20
      redis:
        image: redis:7-alpine
        ports: ["6379:6379"]
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 20

    env:
      DATABASE_URL: postgresql+psycopg://app:app@localhost:5433/ch12_test
      TEST_DATABASE_URL: postgresql+psycopg://app:app@localhost:5433/ch12_test
      REDIS_URL: redis://localhost:6379/0
      SECRET_KEY: ci-only-not-a-real-secret-change-me-0123456789
      ENVIRONMENT: test

    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: uv sync --frozen
      - run: uv run ruff check app tests
      - run: uv run ruff format --check app tests
      - run: uv run mypy app
      - run: uv run alembic upgrade head
      - run: uv run pytest -q -m "not e2e" --cov=app --cov-branch --cov-report=term-missing
```

**NOT YET RUN** in the authoring environment: Docker was available and every command in the job was run locally against PostgreSQL 19.0 and Redis, but there was no GitHub Actions runner, so the workflow itself is unexecuted. Validate the YAML locally before pushing. Points that bite:

- The service publishes `5433:5432`; `DATABASE_URL` must use **5433** on the runner. Inside a job container the name resolves differently; the URL above is for steps running directly on the runner.
- The project's setting is `SECRET_KEY` (`app/core/config.py`), not `JWT_SECRET`. It must satisfy the 32-character minimum and be a throwaway value in CI. Never reuse production secrets; prefer repository/environment secrets for anything real.
- `uv sync --frozen` fails unless `uv.lock` is committed and matches `pyproject.toml`; the lab commits its lockfile.
- `alembic upgrade head` must target the CI database (`ch12_test`), not the default `app` database; the `DATABASE_URL` env var above overrides the default.
- `uv sync --frozen` fails if `pyproject.toml` and `uv.lock` disagree. That is the point: commit both.
- Migrations run **before** tests because the suite drops/creates metadata; the separate migration test proves the chain on a scratch DB.
- Add branch protection so a red `quality` check cannot be merged.

### G.5 Flaky tests

A flaky test is worse than a missing one: it teaches the team to ignore red. Find the cause before quarantining:

| Cause | Evidence | Fix |
|---|---|---|
| Wall-clock/timezone | fails near midnight/UTC edges | inject a clock; freeze time |
| Shared state | passes alone, fails in suite | isolate; reset globals |
| Async race | intermittent timeout | await the condition; avoid sleeps |
| Ordering | set/dict order assumed | sort or compare sets |
| External network | slow CI only | fake the boundary |
| Random data | different data each run | seed when asserting |
| Resource leak | grows over a run | dispose engines, close clients |

Policy: quarantine with an owner and a ticket, run it in a separate non-blocking job, and fix within a week. A quarantine with no owner is a silent deletion.

### G.6 Checkpoint

- [ ] Coverage has a floor and a diff-coverage rule.
- [ ] Ruff, format check, and mypy run in CI, not just locally.
- [ ] Pre-commit is fast enough that nobody bypasses it.
- [ ] CI uses throwaway secrets and a disposable database.
- [ ] Flaky tests have owners, not excuses.

---
