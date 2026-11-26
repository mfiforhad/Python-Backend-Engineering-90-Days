# Optional toolchain primers: pytest, Ruff, mypy

> Moved out of the core reading path during the 2026-11-25 Template v2 audit. Keep for later integration; this file is optional and not part of the sequential course.

## Part F — Testing Primer — pytest

Testing ensures your code works and stays working. `pytest` is the standard Python test runner: fast, concise, and extensible.

### Why pytest?

| Tool | Purpose |
|---|---|
| `pytest` | Test discovery, running, and reporting |
| `pytest-cov` | Coverage reporting |
| `pytest-mock` | Mocking utilities (built on `unittest.mock`) |

**Analogy:** `pytest` is like a quality inspector on an assembly line — it automatically checks every unit (function) against specifications, flags defects, and produces a report.

### Install pytest

```powershell
uv add --dev pytest pytest-cov pytest-mock
```

**Verify:**

```powershell
uv run pytest --version
```

Expected: `pytest 8.x.x` (or newer).

### Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add pytest | `uv add --dev pytest pytest-cov pytest-mock` | `uv add --dev pytest pytest-cov pytest-mock` | `uv add --dev pytest pytest-cov pytest-mock` |
| Run tests | `uv run pytest` | `uv run pytest` | `uv run pytest` |
| Run with coverage | `uv run pytest --cov` | `uv run pytest --cov` | `uv run pytest --cov` |
| Run specific test | `uv run pytest tests/test_foo.py::test_bar` | `uv run pytest tests/test_foo.py::test_bar` | `uv run pytest tests/test_foo.py::test_bar` |

### Write your first test

Create `tests/test_sample.py`:

```python
def test_addition():
    assert 1 + 1 == 2
```

Run it:

```powershell
uv run pytest tests/test_sample.py -v
```

**Output:**

```
tests/test_sample.py::test_addition PASSED
```

### Pytest conventions (production pattern)

| Convention | Example | Why |
|---|---|---|
| File naming | `tests/test_*.py` or `tests/*_test.py` | Auto-discovery |
| Function naming | `def test_<what>_<expected>():` | Readable, searchable |
| Arrange-Act-Assert | Group setup, call, verify | Clear structure |
| Fixtures | `@pytest.fixture` for shared setup | Reusable, isolated |
| Parametrization | `@pytest.mark.parametrize` | Test multiple inputs |

### Run tests with coverage

```powershell
uv run pytest --cov=src --cov-report=term-missing
```

**Target:** Aim for **≥ 80% coverage** on business logic; 100% on pure functions.

### Mermaid: pytest test flow

```mermaid
flowchart TD
    A[Write test_*.py] --> B[uv run pytest]
    B --> C{All pass?}
    C -- Yes --> D[Commit / CI]
    C -- No --> E[Read failure output]
    E --> F[Fix code or test]
    F --> B
    D --> G[Coverage report]
    G --> H{≥ threshold?}
    H -- No --> I[Add missing tests]
    I --> B
```

### Production considerations

- Run tests in **CI on every push** (GitHub Actions, GitLab CI).
- Use `--cov-fail-under=80` to fail the build if coverage drops.
- Separate **unit** (`tests/unit`), **integration** (`tests/integration`), and **e2e** (`tests/e2e`) suites with markers.
- Keep tests **fast** (< 10 min total); move slow tests to a nightly suite.
- Use **testcontainers** or real DB for integration tests, not mocks.

### Security notes

- Never commit test files that contain real secrets (API keys, DB passwords).
- Use `.env.test` for test-specific config; add to `.gitignore`.
- Mock external HTTP calls with `pytest-mock` or `respx` — don't hit real APIs in CI.

### Exercises (Part F)

#### Exercise F1 — Add pytest and run a passing test  (time-box: 5 minutes)

Add pytest to your project, create a test file, and run it.

<details><summary>Hint 1 — direction</summary>Use `uv add --dev pytest`, then create `tests/test_demo.py` with a simple `assert`.</details>
<details><summary>Hint 2 — specific approach</summary>Run `uv run pytest tests/test_demo.py -v`.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev pytest
mkdir tests
```

`FILE: tests/test_demo.py`

```python
def test_true_is_true():
    assert True
```

```powershell
uv run pytest tests/test_demo.py -v
```

Expected: `PASSED`.

</details>

#### Exercise F2 — Write a parametrized test  (time-box: 5 minutes)

Test a function with multiple inputs using `@pytest.mark.parametrize`.

<details><summary>Hint 1 — direction</summary>Define a function `add(a, b)` and parametrize test cases.</details>
<details><summary>Hint 2 — specific approach</summary>Use `@pytest.mark.parametrize("a,b,expected", [(1,2,3), (0,0,0), (-1,1,0)])`.</details>
<details><summary>Full solution</summary>

`FILE: tests/test_math.py`

```python
import pytest

def add(a: int, b: int) -> int:
    return a + b

@pytest.mark.parametrize("a,b,expected", [
    (1, 2, 3),
    (0, 0, 0),
    (-1, 1, 0),
    (100, 200, 300),
])
def test_add(a, b, expected):
    assert add(a, b) == expected
```

```powershell
uv run pytest tests/test_math.py -v
```

</details>

#### Exercise F3 — Run with coverage and read the report  (time-box: 5 minutes)

Generate a coverage report and identify uncovered lines.

<details><summary>Hint 1 — direction</summary>Run `uv run pytest --cov=src --cov-report=term-missing`.</details>
<details><summary>Hint 2 — specific approach</summary>Look for "Missing" lines in the output.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev pytest-cov
uv run pytest --cov=src --cov-report=term-missing
```

The output shows each file with coverage % and line numbers not executed.

</details>

### Recall set (Part F)

| Interval | Question |
|---|---|
| 5 min | What command runs pytest with verbose output? |
| 5 hr | How do you parametrize a test with multiple inputs? |
| 5 day | What does `--cov-report=term-missing` show? |
| 5 week | Name two pytest conventions for test discovery. |
| 5 month | Why separate unit, integration, and e2e test suites? |

### Active recall — Part F

Answer with the book closed.

**Basic (5)**
1. What does `uv add --dev pytest` do?
2. What does `uv run pytest -v` do?
3. What does `@pytest.mark.parametrize` do?
4. What does `--cov=src` do?
5. What does `--cov-fail-under=80` do?

**Conceptual (5)**
6. Why use `uv run pytest` instead of `pytest` directly?
7. What is the difference between unit and integration tests?
8. Why use `pytest-mock`?
9. What does 80% coverage mean?
10. Why parametrize tests?

**Coding (3)**
11. Write a test function that checks `add(2, 3) == 5`.
12. Write a parametrized test for a `multiply` function.
13. Write the command to run tests with coverage and fail under 80%.

**Real-world scenario (2)**
14. A test fails intermittently. How do you debug?
15. Coverage is 75% but `--cov-fail-under=80`. What do you do?

**Explain it to a child (1)**
16. How would you explain automated testing to a 10-year-old?

---

## Part G — Code Quality — Ruff

Ruff is a fast Python linter and formatter (written in Rust). It replaces `flake8`, `black`, `isort`, `pylint`, and more — in one tool.

### Why Ruff?

| Tool it replaces | What Ruff does |
|---|---|
| `black` | Formatting (`ruff format`) |
| `isort` | Import sorting (built into format) |
| `flake8` | Linting (`ruff check`) |
| `pylint` | Linting + type hints (`ruff check`) |
| `pyupgrade` | Syntax upgrades (`ruff check --fix`) |

**Analogy:** Ruff is a Swiss Army knife for code quality — one tool, one config, one fast pass over your codebase.

### Install Ruff

```powershell
uv add --dev ruff
```

**Verify:**

```powershell
uv run ruff --version
```

Expected: `ruff 0.x.x` (or newer).

### Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add Ruff | `uv add --dev ruff` | `uv add --dev ruff` | `uv add --dev ruff` |
| Check (lint) | `uv run ruff check` | `uv run ruff check` | `uv run ruff check` |
| Auto-fix | `uv run ruff check --fix` | `uv run ruff check --fix` | `uv run ruff check --fix` |
| Format | `uv run ruff format` | `uv run ruff format` | `uv run ruff format` |
| Check + format | `uv run ruff check --fix && uv run ruff format` | `uv run ruff check --fix && uv run ruff format` | `uv run ruff check --fix && uv run ruff format` |

### Configure Ruff in `pyproject.toml`

Add this section:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"
extend-select = ["I", "UP", "ANN", "ARG", "B", "C4", "DTZ", "E", "EM", "F", "ISC", "N", "PD", "PGH", "PIE", "PL", "PT", "PTH", "PYI", "Q", "RSE", "RET", "S", "SIM", "T10", "T20", "TCH", "TRY", "TD", "W"]
ignore = ["E501", "ANN101", "ANN102", "ANN201", "ANN202", "ARG001", "ARG002", "B008", "C901", "DTZ001", "PD013", "PLR2004", "PTH118", "PTH123", "RUF012", "S101", "T201", "TRY003", "UP007"]
per-file-ignores = { "tests/*" = ["S101", "PTH118", "PTH123", "ARG001", "ARG002"] }

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
skip-magic-trailing-comma = true

[tool.ruff.lint.isort]
known-first-party = ["src"]
```

> **Note:** This config is opinionated for production. Adjust `ignore` as needed; the goal is zero warnings on `ruff check`.

### Run Ruff

```powershell
uv run ruff check
uv run ruff format
```

Or combined (CI pattern):

```powershell
uv run ruff check --fix && uv run ruff format --check
```

### Mermaid: Ruff workflow

```mermaid
flowchart TD
    A[Write code] --> B[uv run ruff check]
    B --> C{Errors?}
    C -- Yes --> D[uv run ruff check --fix]
    D --> E[Review auto-fixes]
    E --> B
    C -- No --> F[uv run ruff format --check]
    F --> G{Format OK?}
    G -- No --> H[uv run ruff format]
    H --> F
    G -- Yes --> I[Ready for commit]
```

### Production considerations

- Run `ruff check --fix && ruff format --check` in **pre-commit hooks** and **CI**.
- Pin Ruff version in `pyproject.toml` (`tool.ruff.version`) for reproducible builds.
- Use `ruff check --output-format=github` for CI annotations.
- Configure `per-file-ignores` for test files (e.g., allow `S101` assert in tests).

### Security notes

- Ruff does not execute your code — it only statically analyzes. Safe to run on untrusted code.
- Keep Ruff updated: `uv add --dev ruff@latest` periodically.
- Do not disable security rules (`S` codes) without justification; document exceptions.

### Exercises (Part G)

#### Exercise G1 — Add Ruff and run a clean check  (time-box: 5 minutes)

Add Ruff, run `ruff check`, and confirm zero errors.

<details><summary>Hint 1 — direction</summary>Run `uv add --dev ruff`, then `uv run ruff check`.</details>
<details><summary>Hint 2 — specific approach</summary>If errors appear, run `uv run ruff check --fix`.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev ruff
uv run ruff check
```

Expected: `All checks passed!` (or auto-fixable issues shown).

</details>

#### Exercise G2 — Format code with Ruff  (time-box: 3 minutes)

Run the formatter and verify no changes needed.

<details><summary>Hint 1 — direction</summary>Run `uv run ruff format`.</details>
<details><summary>Hint 2 — specific approach</summary>If files are reformatted, run again to confirm idempotency.</details>
<details><summary>Full solution</summary>

```powershell
uv run ruff format
uv run ruff format --check
```

Second run should show `0 files reformatted, 0 files would be reformatted`.

</details>

#### Exercise G3 — Add Ruff config to pyproject.toml  (time-box: 5 minutes)

Paste the recommended config, run check, and verify clean.

<details><summary>Hint 1 — direction</summary>Edit `pyproject.toml`, add `[tool.ruff]` section, save, then re-run.</details>
<details><summary>Hint 2 — specific approach</summary>Use the config block from this Part; adjust ignores if needed.</details>
<details><summary>Full solution</summary>

Add the `[tool.ruff]` block to `pyproject.toml`, then:

```powershell
uv run ruff check
uv run ruff format --check
```

</details>

### Recall set (Part G)

| Interval | Question |
|---|---|
| 5 min | What command auto-fixes lint errors? |
| 5 hr | Which config key sets line length? |
| 5 day | What does `ruff format --check` do? |
| 5 week | Name three tools Ruff replaces. |
| 5 month | Why pin Ruff version in pyproject.toml? |

### Active recall — Part G

Answer with the book closed.

**Basic (5)**
1. What does `uv add --dev ruff` do?
2. What does `uv run ruff check` do?
3. What does `uv run ruff check --fix` do?
4. What does `uv run ruff format` do?
5. What does `ruff format --check` do?

**Conceptual (5)**
6. Why use Ruff instead of separate tools?
7. What is the difference between linting and formatting?
8. Why pin Ruff version in `pyproject.toml`?
9. Why run Ruff in pre-commit and CI?
10. What does `per-file-ignores` do?

**Coding (3)**
11. Write the command to add Ruff and run a clean check.
12. Write the `pyproject.toml` config to set line length to 100.
13. Write the command to check and format in one pipeline.

**Real-world scenario (2)**
14. Ruff suggests a fix you disagree with. What do you do?
15. A legacy file has 200 lint errors. Strategy?

**Explain it to a child (1)**
16. How would you explain a linter to a 10-year-old?

---

## Part H — Static Typing — mypy

`mypy` is a static type checker for Python. It catches bugs before runtime by analyzing type annotations.

### Why mypy?

| Benefit | Example |
|---|---|
| Catch `None` errors | `def foo(x: int) -> int: ...; foo(None)` → error |
| Refactor safely | Change a function signature; mypy finds all call sites |
| Document intent | Types serve as executable documentation |
| IDE support | VS Code + Pylance uses mypy for inline errors |

**Analogy:** mypy is a spell-checker for types — it reads your code without running it and flags mismatches between what you declared and what you used.

### Install mypy

```powershell
uv add --dev mypy
```

**Verify:**

```powershell
uv run mypy --version
```

Expected: `mypy 1.x.x` (or newer).

### Shell variants

| Action | PowerShell | CMD | Git Bash |
|---|---|---|---|
| Add mypy | `uv add --dev mypy` | `uv add --dev mypy` | `uv add --dev mypy` |
| Check all | `uv run mypy .` | `uv run mypy .` | `uv run mypy .` |
| Check specific | `uv run mypy src/module.py` | `uv run mypy src/module.py` | `uv run mypy src/module.py` |
| Strict mode | `uv run mypy --strict .` | `uv run mypy --strict .` | `uv run mypy --strict .` |
| Install stubs | `uv add --dev types-requests` | `uv add --dev types-requests` | `uv add --dev types-requests` |

### Configure mypy in `pyproject.toml`

Add this section:

```toml
[tool.mypy]
python_version = "3.12"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
no_implicit_optional = true
strict_optional = true
show_error_codes = true
pretty = true

[[tool.mypy.overrides]]
module = ["tests.*"]
disallow_untyped_defs = false
check_untyped_defs = false
```

### Run mypy

```powershell
uv run mypy .
```

**Start lenient:** Remove `disallow_untyped_defs = true` initially; add it after the codebase is typed.

### Mermaid: mypy workflow

```mermaid
flowchart TD
    A[Add type hints] --> B[uv run mypy .]
    B --> C{Errors?}
    C -- Yes --> D[Read error codes]
    D --> E[Fix types or add ignores]
    E --> B
    C -- No --> F[Clean!]
    F --> G[Enable stricter flags]
    G --> B
```

### Production considerations

- Run mypy in **CI on every PR**; fail the build on errors.
- Use `--strict` for new projects; migrate existing code incrementally.
- Install stub packages for dependencies: `types-requests`, `types-pyyaml`, `types-toml`, etc.
- Use `# type: ignore[code]` with specific error codes, not bare ignores.
- Configure `mypy-daemon` (`dmypy`) for faster incremental checks in large codebases.

### Security notes

- mypy does not execute code — safe on untrusted input.
- Type hints do not enforce runtime behavior; use `pydantic` for runtime validation.
- Do not silence security-relevant errors (e.g., `arg-type` on untrusted input) without review.

### Exercises (Part H)

#### Exercise H1 — Add mypy and run a clean check  (time-box: 5 minutes)

Add mypy, run it, and confirm zero errors.

<details><summary>Hint 1 — direction</summary>Run `uv add --dev mypy`, then `uv run mypy .`.</details>
<details><summary>Hint 2 — specific approach</summary>If errors appear, add type hints or use `# type: ignore[code]`.</details>
<details><summary>Full solution</summary>

```powershell
uv add --dev mypy
uv run mypy .
```

Expected: `Success: no issues found in X source files`.

</details>

#### Exercise H2 — Fix a type error  (time-box: 5 minutes)

Create a function with a type error, run mypy, fix it.

<details><summary>Hint 1 — direction</summary>Write `def greet(name: str) -> str: return "Hello, " + 123`, run mypy, fix the return.</details>
<details><summary>Hint 2 — specific approach</summary>Change `123` to `str(123)` or fix the logic.</details>
<details><summary>Full solution</summary>

`FILE: tests/test_types.py`

```python
def greet(name: str) -> str:
    return "Hello, " + name  # Fixed: was + 123
```

```powershell
uv run mypy tests/test_types.py
```

</details>

#### Exercise H3 — Enable strict mode  (time-box: 5 minutes)

Add `strict = true` to mypy config and see what breaks.

<details><summary>Hint 1 — direction</summary>Edit `pyproject.toml`, add `strict = true` under `[tool.mypy]`, re-run.</details>
<details><summary>Hint 2 — specific approach</summary>Fix each error; use `# type: ignore[code]` sparingly.</details>
<details><summary>Full solution</summary>

```toml
[tool.mypy]
strict = true
```

```powershell
uv run mypy .
```

</details>

### Recall set (Part H)

| Interval | Question |
|---|---|
| 5 min | What command runs mypy on the whole project? |
| 5 hr | What does `disallow_untyped_defs = true` do? |
| 5 day | How do you install stubs for a third-party library? |
| 5 week | What is the difference between mypy and Pydantic? |
| 5 month | Why use `# type: ignore[code]` instead of bare ignore? |

### Active recall — Part H

Answer with the book closed.

**Basic (5)**
1. What does `uv add --dev mypy` do?
2. What does `uv run mypy .` do?
3. What does `uv run mypy --strict .` do?
4. What does `uv add --dev types-requests` do?
5. What does `# type: ignore[code]` do?

**Conceptual (5)**
6. What is the difference between mypy and Pydantic?
7. Why use `--strict` for new projects?
8. What are stub packages?
9. Why use specific error codes in `# type: ignore`?
10. What is `dmypy`?

**Coding (3)**
11. Write a function with type hints that mypy would accept.
12. Write the `pyproject.toml` config to enable strict mode.
13. Write the command to install stubs for `requests`.

**Real-world scenario (2)**
14. Mypy reports an error on third-party code. Fix?
15. You're adding types to a large legacy codebase. Strategy?

**Explain it to a child (1)**
16. How would you explain static typing to a 10-year-old?

---

## Exercises

Do each exercise before opening any hint. The hint ladder guides you step by step; the full solution is at the end.

### Exercise 1 — Find your location  (time-box: 2 minutes)

Open PowerShell and print your current folder.

<details><summary>Hint 1 — direction</summary>Use a command that prints the working directory.</details>
<details><summary>Hint 2 — specific approach</summary>In PowerShell, the command is `pwd`.</details>
<details><summary>Full solution</summary>

```powershell
pwd
```

You should see a path such as `C:\Users\<your-name>`.

</details>

### Exercise 2 — Create and navigate a folder  (time-box: 3 minutes)

Create a folder named `practice`, enter it, list its contents, then go back up one level.

<details><summary>Hint 1 — direction</summary>You need `mkdir`, `cd`, `ls`, and `cd ..`.</details>
<details><summary>Hint 2 — specific approach</summary>Create the folder in your user profile, `cd` into it, list, then go up.</details>
<details><summary>Full solution</summary>

```powershell
cd C:\Users\<your-name>
mkdir practice
cd practice
ls
cd ..
pwd
```

`ls` will be empty because the folder is new. `pwd` should show the parent folder.

</details>

### Exercise 3 — Check your versions  (time-box: 2 minutes)

Show the versions of Python, uv, and Git.

<details><summary>Hint 1 — direction</summary>Each tool has a `--version` flag.</details>
<details><summary>Hint 2 — specific approach</summary>Run `py --version`, `uv --version`, and `git --version`.</details>
<details><summary>Full solution</summary>

```powershell
py --version
uv --version
git --version
```

Expected: Python 3.12+, a uv version, and a Git version.

</details>

### Exercise 4 — Show your Git identity  (time-box: 2 minutes)

Show the name and email Git will use for commits.

<details><summary>Hint 1 — direction</summary>Use `git config --global` to read the values.</details>
<details><summary>Hint 2 — specific approach</summary>Run `git config --global user.name` and `git config --global user.email`.</details>
<details><summary>Full solution</summary>

```powershell
git config --global user.name
git config --global user.email
```

If either is empty, set it:

```powershell
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

</details>

### Exercise 5 — Verify VS Code extensions  (time-box: 2 minutes)

List your installed VS Code extensions and confirm the Python extension is present.

<details><summary>Hint 1 — direction</summary>Use `code --list-extensions`.</details>
<details><summary>Hint 2 — specific approach</summary>Filter the output for `python` using `Select-String`.</details>
<details><summary>Full solution</summary>

```powershell
code --list-extensions
```

Look for `ms-python.python`. You can filter with:

```powershell
code --list-extensions | Select-String python
```

</details>

### Exercise 6 — Explain image vs container  (time-box: 3 minutes)

Run the Docker hello-world example and explain the difference between the image and the container.

<details><summary>Hint 1 — direction</summary>Run `docker run hello-world` and observe what happens.</details>
<details><summary>Hint 2 — specific approach</summary>The image is downloaded first; then a container is created from it and runs.</details>
<details><summary>Full solution</summary>

```powershell
docker run hello-world
```

- The **image** is the downloaded recipe: `hello-world`.
- The **container** is the running instance created from that image. It printed the message and exited.

</details>

### Exercise 7 — Query PostgreSQL  (time-box: 5 minutes)

Start the database, connect with `psql`, and run `SELECT current_database();`.

<details><summary>Hint 1 — direction</summary>You need the `docker-compose.yml` file, then `docker compose up -d`, then `psql`.</details>
<details><summary>Hint 2 — specific approach</summary>Change to the `backend-journey` folder, start the database, then connect with `docker compose exec db psql -U app -d app`.</details>
<details><summary>Full solution</summary>

```powershell
cd C:\Users\<your-name>\projects\backend-journey
docker compose up -d
docker compose exec db psql -U app -d app
```

Inside `psql`:

```sql
SELECT current_database();
\q
```

Expected output includes `app`.

</details>

### Exercise 8 — Run a Python file with uv  (time-box: 3 minutes)

Create `hello.py` that prints your name, then run it with `uv`.

<details><summary>Hint 1 — direction</summary>Create a `.py` file with a `print()` statement, then run it with `uv run python`.</details>
<details><summary>Hint 2 — specific approach</summary>Write `print("Hello, my name is <your-name>.")` to `hello.py`, then run `uv run python hello.py`.</details>
<details><summary>Full solution</summary>

`FILE: hello.py`

```python
print("Hello, my name is <your-name>.")
```

Run:

```powershell
uv run python hello.py
```

Expected: `Hello, my name is <your-name>.`

</details>

### Exercise 9 — Serve a folder  (time-box: 3 minutes)

Start a local web server on port 8001 and open it in the browser.

<details><summary>Hint 1 — direction</summary>Use Python’s built-in `http.server` module.</details>
<details><summary>Hint 2 — specific approach</summary>Run `uv run python -m http.server 8001`, then open `http://127.0.0.1:8001/` in the browser.</details>
<details><summary>Full solution</summary>

```powershell
uv run python -m http.server 8001
```

Open `http://127.0.0.1:8001/` in the browser. Stop the server with `Ctrl+C`.

</details>

### Exercise 10 — Explain PATH  (time-box: 3 minutes)

In your own words, explain what PATH is and why a command can be "not recognized" even after installation.

<details><summary>Hint 1 — direction</summary>Think about how Windows finds executables when you type a command.</details>
<details><summary>Hint 2 — specific approach</summary>PATH is an environment variable containing a list of directories. Windows searches them in order.</details>
<details><summary>Full solution</summary>

PATH is a list of folders Windows searches when you type a command. If the folder containing the program is not in PATH, Windows cannot find it. Closing and reopening the terminal refreshes PATH. You can also add the folder manually.

</details>

---

## Active recall

Answer from memory before opening each answer.

<details>
<summary>1. What is the difference between `python` and `py`?</summary>

`py` is the Windows Python launcher. It finds installed Python versions. `python` is the interpreter that is first on PATH, and on Windows it can be intercepted by the Microsoft Store alias.

</details>

<details>
<summary>2. What does `uv run` do?</summary>

It runs a command inside the project’s virtual environment. It creates or syncs `.venv` first, so the command uses the project’s Python and dependencies.

</details>

<details>
<summary>3. What is a virtual environment?</summary>

A private folder of Python packages for one project. It prevents dependency conflicts between projects.

</details>

<details>
<summary>4. What is the difference between a Docker image and a container?</summary>

An image is a read-only recipe. A container is a running instance of that image.

</details>

<details>
<summary>5. What does `"5433:5432"` mean in Docker Compose?</summary>

It maps port `5433` on your computer (the host) to port `5432` inside the container. We use `5433` on the host to avoid conflicting with a native PostgreSQL server.

</details>

<details>
<summary>6. What is `psql`?</summary>

The command-line client for PostgreSQL. You use it to connect to a database and run SQL or `psql` meta-commands such as `\dt`.

</details>

<details>
<summary>7. Why use `curl.exe` instead of `curl` in PowerShell?</summary>

PowerShell aliases `curl` to `Invoke-WebRequest`, which has different syntax and output. `curl.exe` runs the real curl program.

</details>

<details>
<summary>8. Why should you not commit `.venv` or `.env`?</summary>

`.venv` is a local, machine-specific environment and is large. `.env` contains secrets. Both should be ignored by Git. Part 2 adds a `.gitignore` that ignores `.venv` and `.env`.

</details>

<details>
<summary>9. What does `uv run pytest --cov=src` do?</summary>

Runs all tests and reports code coverage for the `src` package, showing which lines are executed and which are missed.

</details>

<details>
<summary>10. What does `ruff check --fix` do?</summary>

Automatically fixes lint errors that Ruff can safely correct (e.g., unused imports, formatting issues).

</details>

<details>
<summary>11. What does `mypy --strict` enable?</summary>

Enables all strict type-checking flags: disallows untyped definitions, requires return types, checks `Optional` handling, and more.

</details>

<details>
<summary>12. Why install `types-requests` for mypy?</summary>

Third-party libraries often lack inline type hints. Stub packages provide those hints so mypy can check your usage of them.

</details>


