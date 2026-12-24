# 02.9 — One-Command Workflows

Use Task or Make to standardize repeatable development and CI commands.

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

> **WSL2 note:** `make help` was verified in WSL2 Ubuntu with GNU Make 4.4.1. Targets that call `uv` need `uv` installed inside WSL2 (the Linux install path from [00 Setup](../00-setup.md)); otherwise WSL2 uses its own `PATH`, not the Windows one.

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

CI belongs in chapter 13, where you will run lint, tests, type checks, and deployment gates together. The task runner you just built is the local mirror of CI: `task check` and `task test` should be the same commands CI runs. The optional first-CI lab lives in [`book/optional/first-ci.md`](../optional/first-ci.md) so this chapter stays focused on Git and first deployment.
