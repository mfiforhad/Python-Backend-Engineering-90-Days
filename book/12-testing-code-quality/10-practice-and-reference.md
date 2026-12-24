# 12.10 — Practice and Reference

Consolidate testing and code-quality practices with decision guidance, troubleshooting, exercises, recall, flashcards, and further resources.

## When to use / when not to

**Use unit tests when:**
- the rule is pure (money, cursors, parsers), or
- you want a precise failure location and a millisecond loop.

**Use integration tests when:**
- a constraint, transaction, session, or dependency override is part of the risk.

**Use contract tests when:**
- a client (mobile, partner, another service) depends on shape and status codes.

**Use property-based tests when:**
- you can state an invariant and the input space is large.

**Use Schemathesis when:**
- you have an OpenAPI schema and want to find unhandled inputs cheaply.

**Use Playwright when:**
- the risk is in the browser: navigation, cookies, JS, file inputs.

**Review code when:**
- correctness, security, and maintainability matter — which is every change that reaches `main`.

**Do not:**
- mock the thing you are trying to test;
- use E2E for a validation message;
- chase 100% coverage as a goal;
- treat a green suite as proof of correctness;
- merge AI output because it looks plausible;
- leave a flaky test unowned.

## Production considerations

- **CI is the contract.** If a check is not in CI, it is a suggestion. Branch protection makes it real.
- **Fast feedback loops.** Separate the unit loop (seconds) from integration (tens of seconds) and E2E (minutes). Give each its own command and, if needed, its own job.
- **Test data hygiene.** Factories and fixtures must never touch production. Namespace test databases; guard destructive setup with an environment check.
- **Secrets in tests.** Use throwaway values and CI secrets; never commit real keys. A test that needs a real provider should be opt-in and skipped by default.
- **Migration testing.** `create_all` is not a migration test. Run Alembic on a scratch database in CI.
- **Coverage trends.** Track the direction per module; a flat total can hide a collapsing critical module.
- **Review latency.** A PR that waits two days for review is a PR that grows. Small PRs and a rotation keep review honest.
- **Test runtime budget.** If the suite takes longer than a coffee break, people stop running it locally. Move slow layers behind markers and jobs.
- **Artifacts.** Keep traces, screenshots, and coverage reports from failures; delete them on a schedule.

## Security notes

- **Test what an attacker would try**: another tenant's id, a forged token, an expired refresh, an oversized body, a crafted CSV.
- **Authorization matrix tests** belong in the suite; a single happy path is not a security test.
- **Never log secrets** in tests or application code; request headers include credentials.
- **Coverage does not equal security.** Explicit negative tests do.
- **Fuzzing is a security tool.** Schemathesis and Hypothesis find parsing and boundary bugs; run them against disposable data.
- **Pin dependencies and scan them** (`pip-audit` / Dependabot). A green test suite on a vulnerable library is still vulnerable.
- **Do not let AI-generated code bypass review**; it is unreviewed code with confident prose.
- **Quarantine, do not silence.** A skipped security test is a control that has been removed.

## Common errors and fixes

### 1. `RuntimeError: Task ... attached to a different loop`

**Symptom:** async tests pass alone, then fail with "attached to a different loop" in the full run.

**Cause:** an async engine or client was created against one event loop and reused under another (for example, a module-level `AsyncClient` and `asyncio.run` per test).

**Fix:** create engines/clients inside the fixture's loop, dispose them at teardown, and avoid module-level async singletons. If you adopt `pytest-asyncio`, choose one loop scope and keep it consistent.

### 2. Tests pass alone and fail together

**Symptom:** `pytest tests/test_x.py` passes; `pytest` fails with duplicate keys or wrong counts.

**Cause:** shared state: a row not truncated, a rate limiter not reset, a fake cache reused, or a mutable session-scoped fixture.

**Fix:** derive the truncate list from `Base.metadata.sorted_tables`, reset global limiters in an autouse fixture, and never store mutable test data at session scope.

### 3. The suite is green but a migration fails

**Symptom:** tests pass; `alembic upgrade head` fails on a fresh database.

**Cause:** tests build tables with `Base.metadata.create_all`, which bypasses the migration chain.

**Fix:** add a CI step that runs `alembic upgrade head` on a scratch database, and a test that downgrades one revision and upgrades again.

### 4. Coverage is 90% but the bug shipped

**Symptom:** high coverage, missing behaviour.

**Cause:** tests execute code without asserting the relevant outcome, or the bug is in an untested branch that happens to be covered by another path.

**Fix:** assert outcomes and failure paths; use branch coverage; add a regression test that fails before the fix. Coverage is a flashlight, not a certificate.

### 5. `fixture 'client' not found`

**Symptom:** pytest cannot resolve a fixture that exists in another file.

**Cause:** fixtures are discovered from `conftest.py` upward, not from sibling test modules.

**Fix:** move the fixture to a `conftest.py` at or above both tests, import via a plugin only when justified, and keep the name identical.

### 6. Playwright times out on a visible element

**Symptom:** `TimeoutError` even though the element is on screen.

**Cause:** the selector matches a hidden duplicate, the app never finished hydrating, or a test used `time.sleep` instead of letting Playwright wait.

**Fix:** use role/label selectors, assert the specific visible element with `expect(...).to_be_visible()`, and check the trace (`playwright show-trace`) before changing the timeout.

### 7. Schemathesis reports a 500

**Symptom:** the fuzzer finds a request that returns `500`.

**Cause:** unexpected input reached an unhandled path (for example, a missing `None` branch or a float into a `Decimal` field).

**Fix:** reproduce the generated request, add a regression test, and return a validated `422` or a handled `4xx` instead of a stack trace. Ignore, do not silence, cases that are genuinely out of contract.

### 8. `uv sync --frozen` fails in CI

**Symptom:** CI cannot install because the lockfile is out of date.

**Cause:** someone changed `pyproject.toml` and did not regenerate `uv.lock`.

**Fix:** run `uv lock`, commit `uv.lock` with the change, and keep `--frozen` in CI. The failure is the guard working.

## Practice

Attempt each exercise for the time-box **before** opening any hint.

### Exercise 1 — A parametrized pricing table (time-box: 30 minutes)

Write `apply_discount` and a parametrized test table covering 0%, 25%, 10% on `19.99`, a 1-cent amount at 50%, 100%, and both invalid boundaries. Add one test that shows why `float` is the wrong type for money.

<details><summary>Hint 1 — direction</summary>
Keep the function pure and use `Decimal`. Put the rounding rule in the function, not in the test. Add the invalid cases in a second parametrized test with `pytest.raises`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. For the float demonstration, compute `0.1 + 0.2 == 0.3` and show it is `False`; then show the `Decimal` equivalent is `True`.
</details>

<details><summary>Full solution</summary>

```python
# FILE: app/services/pricing.py
from decimal import ROUND_HALF_UP, Decimal


def apply_discount(amount: Decimal, percent: int) -> Decimal:
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    factor = (Decimal(100) - Decimal(percent)) / Decimal(100)
    return (amount * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

```python
# FILE: tests/unit/test_pricing.py
from decimal import Decimal

import pytest

from app.services.pricing import apply_discount


@pytest.mark.parametrize(
    ("amount", "percent", "expected"),
    [
        ("100.00", 0, "100.00"),
        ("100.00", 25, "75.00"),
        ("19.99", 10, "17.99"),
        ("0.01", 50, "0.01"),
        ("100.00", 100, "0.00"),
    ],
)
def test_discount_table(amount: str, percent: int, expected: str) -> None:
    assert apply_discount(Decimal(amount), percent) == Decimal(expected)


@pytest.mark.parametrize("percent", [-1, 101])
def test_rejects_out_of_range(percent: int) -> None:
    with pytest.raises(ValueError):
        apply_discount(Decimal("10.00"), percent)


def test_float_is_the_wrong_type_for_money() -> None:
    assert 0.1 + 0.2 != 0.3
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
```

**Expected output:** `6 passed` for this file.

**Common wrong turns:** rounding inside the test instead of the function (then production and tests disagree), asserting `0.005` rounds to `0.00` under `ROUND_HALF_UP` (it does not), and testing the message string so a copy edit breaks the suite.
</details>

### Exercise 2 — A property for the pagination cursor (time-box: 40 minutes)

Write `encode_cursor(created_at, id) -> str` and `decode_cursor(cursor) -> (datetime, UUID)`. Use Hypothesis to prove decode(encode(x)) reconstructs the same pair for valid inputs, and that a truncated cursor raises a `ValueError`.

<details><summary>Hint 1 — direction</summary>
Encode as URL-safe base64 of a compact JSON or a `timestamp:id` string. Generate timezone-aware datetimes with `st.datetimes(timezones=st.just(timezone.utc))` and UUIDs with `st.uuids()`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Round-trip properties are the easiest high-value Hypothesis tests. Also assert the cursor is printable/URL-safe (`set(cursor) <= set(string.ascii_letters + string.digits + "-_=")`), and that decoding random garbage never crashes with something other than `ValueError`.
</details>

<details><summary>Full solution</summary>

```python
# FILE: app/services/cursor.py
import base64
import json
from datetime import datetime, timezone
from uuid import UUID


def encode_cursor(created_at: datetime, id: UUID) -> str:
    raw = json.dumps([created_at.isoformat(), str(id)]).encode()
    return base64.urlsafe_b64encode(raw).decode()


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode())
        created, id_text = json.loads(raw)
        created_at = datetime.fromisoformat(created)
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("invalid cursor") from exc
    if created_at.tzinfo is None:
        raise ValueError("cursor must be timezone-aware")
    return created_at, UUID(id_text)
```

```python
# FILE: tests/unit/test_cursor.py
import string
from datetime import timezone

import pytest
from hypothesis import given, strategies as st

from app.services.cursor import decode_cursor, encode_cursor


@given(
    created_at=st.datetimes(timezones=st.just(timezone.utc)),
    id=st.uuids(),
)
def test_round_trip(created_at, id) -> None:
    decoded_at, decoded_id = decode_cursor(encode_cursor(created_at, id))
    assert decoded_at == created_at
    assert decoded_id == id


@given(text=st.text(min_size=1))
def test_garbage_raises_value_error(text: str) -> None:
    try:
        decode_cursor(text)
    except ValueError:
        return
    raise AssertionError("garbage decoded without a ValueError")


@given(
    created_at=st.datetimes(timezones=st.just(timezone.utc)),
    id=st.uuids(),
)
def test_cursor_is_url_safe(created_at, id) -> None:
    cursor = encode_cursor(created_at, id)
    assert set(cursor) <= set(string.ascii_letters + string.digits + "-_=")
```

**Expected output:** all round-trip and garbage cases pass; Hypothesis will find no counterexample.

**Common wrong turns:** using naive datetimes (ISO strings lose the timezone), raising `binascii.Error` instead of `ValueError` (the API layer expects one error type), and asserting a specific cursor string (it encodes time, so it is not stable).
</details>

### Exercise 3 — Isolate a test against the database without leaking rows (time-box: 50 minutes)

Add a `tests/test_isolation.py` proving that two tests cannot see each other's tasks, using the existing `client` fixture and a factory. Then break it on purpose by adding a table to the metadata and confirm the derived truncate list still cleans it.

<details><summary>Hint 1 — direction</summary>
The existing `clean_tables` fixture truncates a hard-coded list. First write the two leaking tests, then replace the list with one derived from `Base.metadata.sorted_tables`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `reversed(Base.metadata.sorted_tables)` to satisfy foreign keys, quote identifiers with `"` to be safe, and append `RESTART IDENTITY CASCADE`. Skip Alembic's `alembic_version` table if it is in metadata (it usually is not).
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/conftest.py (replacement for the truncate block)
@pytest.fixture(autouse=True)
def clean_tables() -> Generator[None, None, None]:
    login_limiter.reset()
    yield
    tables = ", ".join(
        f'"{table.name}"' for table in reversed(Base.metadata.sorted_tables)
    )
    with test_engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    login_limiter.reset()
```

```python
# FILE: tests/test_isolation.py
from decimal import Decimal

from sqlalchemy import text

from tests.conftest import sync_session_factory
from tests.factories import make_task, make_user


def test_first_test_creates_a_task() -> None:
    with sync_session_factory() as db:
        user = make_user(db)
        make_task(db, owner=user)
        count = db.execute(text("SELECT count(*) FROM tasks")).scalar_one()
        assert count == 1


def test_second_test_starts_empty() -> None:
    with sync_session_factory() as db:
        count = db.execute(text("SELECT count(*) FROM tasks")).scalar_one()
        assert count == 0
```

**Expected output:** both pass in either order; the count is `1` then `0`. Add a temporary model to `app/models` and confirm the derived list truncates it too (then remove it).

**Common wrong turns:** truncating in `Base.metadata.sorted_tables` order and hitting a foreign key (use reversed + `CASCADE`), forgetting `RESTART IDENTITY` so id-based assertions drift, and relying on the fixture **ordering** instead of isolation.
</details>

### Exercise 4 — Fake the boundary for an upload test (time-box: 40 minutes)

Write a test that uploads a valid 1×1 PNG and asserts: `201`, the response has no bytes, the object exists in storage, and a second upload with a renamed executable gets `400`. Use the storage fake already wired into `app.state`.

<details><summary>Hint 1 — direction</summary>
Use the existing `client` fixture and `tmp_path`. The file must be `multipart/form-data`, and the content type must match the magic bytes. Read the stored object through the storage abstraction (`path_for` for the local test storage), not by guessing a filesystem path.
</details>

<details><summary>Hint 2 — specific approach</summary>
Send `files={"file": ("tiny.png", png_bytes, "image/png")}`. For the spoof, send the same headers with `b"MZ"` bytes (an executable) and assert `400`. Assert that the JSON response contains metadata only, and then `storage.open(key)` returns the same bytes.
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/test_uploads_fake.py
import base64

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def test_small_png_is_stored_without_bytes_in_the_response(client) -> None:
    response = client.post(
        "/api/v1/attachments",
        files={"file": ("tiny.png", PNG, "image/png")},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert "content" not in body
    stored = client.app.state.storage.path_for(body["key"]).read_bytes()
    assert stored == PNG


def test_renamed_executable_is_rejected(client) -> None:
    response = client.post(
        "/api/v1/attachments",
        files={"file": ("photo.png", b"MZ\x90\x00fake", "image/png")},
    )
    assert response.status_code == 400
```

**Expected output:** two passing tests; the stored bytes equal the uploaded PNG. **NOT YET RUN** here (needs the database and test app). If your storage API names the method `open`/`get`, use that name; the assertion is about bytes, not the method.

**Common wrong turns:** asserting the file exists on disk when the test fakes object storage, trusting the declared content type (the second test exists to catch that), and using a real 5 MB fixture where 70 bytes prove the same rule.
</details>

### Exercise 5 — Add a contract test and fuzz the app (time-box: 50 minutes)

Add a contract test for the problem-details error shape. Then run Schemathesis against a disposable instance and add one regression test for the first `500` you find.

<details><summary>Hint 1 — direction</summary>
The problem-details handler is installed in `app/api/errors.py`. Assert the content type and the required keys for a `404`. For Schemathesis, start Uvicorn on a spare port and run it against `/openapi.json`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Run `uv run schemathesis run http://127.0.0.1:8012/openapi.json --checks all` (or `st run` on newer CLIs). Exclude destructive endpoints or use a disposable database. Turn the first `500` into a minimal `client` test with the generated method/path/body.
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/contract/test_contract.py
from fastapi.testclient import TestClient


def test_missing_task_returns_problem_details(client: TestClient) -> None:
    response = client.get(
        "/api/v1/tasks/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404
    assert response.headers["content-type"].startswith(
        "application/problem+json"
    )
    body = response.json()
    assert {"type", "title", "status", "detail"} <= body.keys()
```

```bash
# RUN IN: Any shell (disposable database)
uv run uvicorn app.main:app --port 8012
# second terminal
uv run schemathesis run http://127.0.0.1:8012/openapi.json --checks all
```

**Expected output:** Schemathesis prints generated cases and a summary; zero failures means no unhandled input was found in that run. Any `500` becomes a new test:

```python
def test_generated_bad_body_returns_422(client: TestClient) -> None:
    response = client.post("/api/v1/tasks", json={"title": None})
    assert response.status_code == 422
```

**Common wrong turns:** fuzzing production (never), treating a `4xx` as a failure (it is the app correctly rejecting input), and pasting flags from an old Schemathesis version without checking `--help`.
</details>

### Exercise 6 — One Playwright journey (time-box: 60 minutes)

Add a browser test for register → login → create task → see it in the list. Use role/label selectors and capture a trace on failure.

<details><summary>Hint 1 — direction</summary>
Start the app, set `base_url`, and use the `page` fixture. Use a unique email per run so the test is repeatable. Do not `sleep`; use `expect` to wait for the task row.
</details>

<details><summary>Hint 2 — specific approach</summary>
`page.get_by_label("Email")`, `page.get_by_role("button", name="Create task")`, and `expect(page.get_by_text(title)).to_be_visible()`. Run with `--tracing retain-on-failure`.
</details>

<details><summary>Full solution</summary>

```python
# FILE: tests/e2e/test_task_flow.py
from uuid import uuid4

from playwright.sync_api import Page, expect


def test_register_login_and_create_task(page: Page) -> None:
    email = f"e2e-{uuid4().hex}@example.com"
    page.goto("/register")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Display name").fill("E2E User")
    page.get_by_label("Password").fill("correct-horse-battery-1")
    page.get_by_role("button", name="Register").click()

    page.goto("/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill("correct-horse-battery-1")
    page.get_by_role("button", name="Sign in").click()

    page.get_by_role("link", name="Tasks").click()
    title = f"E2E task {uuid4().hex[:8]}"
    page.get_by_label("Title").fill(title)
    page.get_by_role("button", name="Create task").click()
    expect(page.get_by_text(title)).to_be_visible()
```

```bash
# RUN IN: Any shell (server running)
uv run pytest tests/e2e -q --tracing retain-on-failure --screenshot only-on-failure
```

**Expected output:** `1 passed`. On failure, open `playwright show-trace <trace.zip>` and read the DOM snapshot at the failing step. **NOT YET RUN** in the authoring environment.

**Common wrong turns:** reusing a fixed email (fails on the second run), asserting a CSS class instead of visible text, and increasing the timeout instead of fixing the wait.
</details>

### Exercise 7 — Review a deliberately flawed PR (time-box: 45 minutes)

Write the full review report for the flawed export PR in Part H.6. Use the four axes and label blocking findings versus nits.

<details><summary>Hint 1 — direction</summary>
Start with the security boundary: who is allowed to export what? Then read the query construction and the error handling. Finally read the test and ask what it would fail for.
</details>

<details><summary>Hint 2 — specific approach</summary>
Look for: missing owner filter, f-string SQL, undefined `request`, broad `except`, header logging, N+1, unbounded result, CSV injection, wrong response type, and a test that asserts only `200`.
</details>

<details><summary>Full solution</summary>
Use the review key in Part H.6 as the model. A passing report:

- States a one-paragraph summary and a **Request changes** verdict.
- Lists at least eight blocking findings with file/line, consequence, and a concrete fix.
- Separates nits (naming, formatting) from blockers.
- Includes required tests: two-user authorization, injection rejection, failure-path status, CSV neutralisation.
- Avoids personal language; critiques the code, not the author.

**Expected output:** a review document a maintainer could act on without asking a follow-up question.

**Common wrong turns:** only listing style nits, saying "use parameterized queries" without naming the line, and approving because the test is green.
</details>

## Active recall

Answer before opening the details.

<details><summary>1. What does each layer of the test pyramid prove?</summary>
Unit proves one rule cheaply; integration proves components agree (API, DB, wiring); contract proves the promised interface; E2E proves a user journey; smoke proves a deployment answers. Use the cheapest layer that can fail for the risk.
</details>

<details><summary>2. Why is `Decimal` used for money instead of `float`?</summary>
Binary floating point cannot represent most decimal fractions exactly, so sums and rounding drift. `Decimal` matches the exact `NUMERIC` semantics used in the database.
</details>

<details><summary>3. What is the difference between a fixture and a factory?</summary>
A fixture is dependency-injected setup for a test. A factory is a helper called inside a test to build a valid object with targeted overrides. Factories scale better when many tests need slightly different rows.
</details>

<details><summary>4. Why does the lab truncate instead of wrapping tests in a rollback?</summary>
The code under test commits, and the suite mixes a sync `TestClient` with async sessions. Truncation is predictable and simple. Rollback is faster but needs careful transaction/savepoint handling.
</details>

<details><summary>5. What is the maintenance trap in a hard-coded truncate list?</summary>
A new table can be forgotten, so rows leak between tests and produce order-dependent failures. Derive the list from metadata or add a test that verifies it.
</details>

<details><summary>6. Why is `Base.metadata.create_all` not a migration test?</summary>
It builds the schema from the current models, bypassing the Alembic revision chain. A broken migration can still leave a green suite. Run `alembic upgrade head` separately.
</details>

<details><summary>7. When should you use a fake instead of a mock?</summary>
When the dependency is small and stateful (Redis, storage). A fake exercises real logic; a mock only records calls and can make a broken interaction look fine.
</details>

<details><summary>8. What does a contract test protect?</summary>
The observable interface clients depend on: paths, methods, status codes, required fields, and error shape. It does not protect internal implementation details.
</details>

<details><summary>9. What is a property-based test?</summary>
A test that asserts an invariant over a generated input space. Hypothesis searches for counterexamples and shrinks a failure to a minimal case.
</details>

<details><summary>10. What does shrinking give you?</summary>
A smaller, easier-to-debug failing input. It shortens the distance between "something is wrong" and "here is the smallest input that proves it".
</details>

<details><summary>11. Why not chase 100% coverage?</summary>
Coverage measures execution, not assertions or correctness. The last few percent are often unreachable branches; effort is better spent on failure-path and negative tests.
</details>

<details><summary>12. What is diff coverage and why use it?</summary>
Coverage of the lines changed in a PR. It stops new, untested code from hiding behind a high historical total.
</details>

<details><summary>13. Name three causes of flaky tests and a fix for each.</summary>
Time (inject/freeze a clock), shared state (isolate and reset), async races (await conditions, no sleeps), random ordering (sort or compare sets), external network (fake the boundary).
</details>

<details><summary>14. What makes a review comment actionable?</summary>
It names the location, the problem and its consequence, and a concrete fix; it separates blocking findings from nits and critiques the code, not the author.
</details>

<details><summary>15. What extra checks apply to AI-generated code?</summary>
Verify the APIs exist, check secrets and licences, confirm tests assert behaviour rather than the implementation's bugs, review security and scope, and never merge unreviewed.
</details>

<details><summary>16. Explain testing to a child <span aria-hidden="true">🧸</span></summary>
Before you ride a bike down a new hill, you practice on the flat part and have someone watch. The small checks are like training wheels: they catch you quickly. A grown-up watching is the code review: another pair of eyes for the thing you did not notice. The goal is to have fun without breaking anything.
</details>

## Spaced repetition

| Day | Task |
|---|---|
| **Day 1** | Run the pure pricing suite; explain parametrize and the rounding boundary aloud. |
| **Day 3** | Write one integration test with a factory; break the truncate list and observe the failure. |
| **Day 7** | Add a contract test for problem details; run Schemathesis once on a disposable app. |
| **Day 14** | Write a Hypothesis property for a parser or cursor; read a shrink example. |
| **Day 30** | Review a real PR in your repository using the four axes; label every comment blocking or nit. |
| **Day 60** | Do M7 end to end: characterize, refactor, and write `REVIEW.md` explaining the changes. |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 12-001 | Test pyramid | Many fast unit tests, fewer integration, very few E2E |
| 12-002 | Fixture | pytest-injected setup/teardown for a test |
| 12-003 | Fixture scope | How often a fixture is created: function/class/module/session |
| 12-004 | Parametrize | Run one test body over a table of inputs |
| 12-005 | Arrange–Act–Assert | The three phases of a clear test |
| 12-006 | Test double | A stand-in for a real dependency; a fake is a small working one |
| 12-007 | Four review axes | Correctness/requirements, readability/maintainability, error handling/security, test coverage |
| 12-008 | Factory | Helper that builds valid objects with overrides |
| 12-009 | Characterization test / golden master | Records current behaviour; a golden master compares saved real output byte-for-byte |
| 12-010 | Blocking comment vs nit | Blocking must be fixed before merge (e.g. injection); a nit is optional |
| 12-011 | Property-based test | Asserts an invariant over generated inputs |
| 12-012 | Shrinking | Reducing a failing input to a minimal case |
| 12-013 | Flaky test | Passes and fails without a code change |
| 12-014 | Coverage | Which lines/branches tests executed |
| 12-015 | Diff coverage | Coverage of lines changed in a PR |
| 12-016 | Contract test | Guards the interface clients rely on |
| 12-017 | Schemathesis | Generates requests from an OpenAPI schema |
| 12-018 | Playwright | Browser automation for real user flows |
| 12-019 | SQL injection | Untrusted input changing the shape of a query |
| 12-020 | IDOR | Reading another user's object by guessing its id |

Deck export: [`book/revision/12-testing-code-quality.tsv`](../revision/12-testing-code-quality.tsv).

## Quick reference

### Commands

```bash
# RUN IN: Any shell
cd projects/backend-journey/task-api
docker compose up -d db redis
uv run pytest -q -m "not e2e"
uv run pytest tests/unit -q
uv run pytest -q --cov=app --cov-report=term-missing --cov-branch
uv run pytest tests/e2e -q --tracing retain-on-failure
uv run ruff check app tests
uv run ruff format --check app tests
uv run mypy app
uv run alembic upgrade head
uv run alembic check
uv run pre-commit run --all-files
```

### Choosing a layer

| Risk | Cheapest layer |
|---|---|
| rounding or cursor math | unit |
| missing `NOT NULL`, row ownership | integration |
| status code/error shape for clients | contract |
| dependency failure (Redis, SMTP) | integration with a fake at the seam |
| browser flow, cookies, file input | E2E |
| deployment answers and reaches the DB | smoke |

### Review checklist

- [ ] Implements the issue, including edge cases.
- [ ] Names and structure are clear; duplication is justified.
- [ ] Inputs validated; authorization checked; no injection or secret logging.
- [ ] Tests assert behaviour, failure paths, and the regression.
- [ ] Blocking vs nit is labelled.
- [ ] For AI output: verified APIs, secrets, licences, scope, error paths.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [pytest — Fixtures](https://docs.pytest.org/en/stable/explanation/fixtures.html) | Fixture scope and composition | The core of the suite | 🟢 |
| [pytest — Parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html) | Table-driven tests | One body, many cases | 🟢 |
| [FastAPI — Testing](https://fastapi.tiangolo.com/tutorial/testing/) | `TestClient` basics | The API layer | 🟢 |
| [Starlette — TestClient](https://starlette.dev/testclient/) | Lifespan and client behaviour | Why `with` matters | 🟢 |
| [SQLAlchemy — Transactions](https://docs.sqlalchemy.org/en/20/orm/session_transaction.html) | Session/transaction control | Test-database strategies | 🟡 |
| [Hypothesis](https://hypothesis.readthedocs.io/) | Property-based testing | Invariants and shrinking | 🟡 |
| [Schemathesis](https://schemathesis.readthedocs.io/) | OpenAPI fuzzing | Finds unhandled input | 🟡 |
| [Playwright for Python](https://playwright.dev/python/) | Browser automation | The E2E layer | 🟢 |
| [pytest-playwright](https://pytest-playwright.readthedocs.io/) | The pytest integration | `page` and artifacts | 🟢 |
| [Coverage.py](https://coverage.readthedocs.io/) | Branch coverage and reports | Reading a report honestly | 🟢 |
| [Ruff](https://docs.astral.sh/ruff/) | Lint and format | Fast quality gate | 🟢 |
| [mypy](https://mypy.readthedocs.io/) | Static typing | Contract checking in code | 🟡 |
| [pre-commit](https://pre-commit.com/) | Local hooks | Fast feedback | 🟢 |
| [GitHub Actions — Services](https://docs.github.com/en/actions/using-containerized-services) | Postgres/Redis service containers | CI integration tests | 🟡 |
| [OWASP — SQL Injection](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) | Injection and parameterisation | The review key | 🟢 |
| [OWASP — Code Review Guide](https://owasp.org/www-project-code-review-guide/) | Security-focused review | The four axes | 🟡 |
| [Google — Code Review](https://google.github.io/eng-practices/review/) | Review culture and comments | Constructive feedback | 🟢 |
| [testcontainers-python](https://testcontainers-python.readthedocs.io/) | Disposable databases in tests | The strongest isolation | 🟡 |
| [pytest-asyncio](https://pytest-asyncio.readthedocs.io/) | Async fixtures and tests | When `asyncio.run` is not enough | 🟡 |
| [testdriven.io — Testing FastAPI](https://testdriven.io/blog/fastapi-crud/) | A worked example | Another perspective | 🟢 |

## Next

Chapter 13 takes the tested code to production: multi-stage Docker builds, Nginx and HTTPS, GitHub Actions from test to deploy, expand/contract migrations with zero downtime, graceful shutdown, feature flags, and blue-green/rolling releases. Every gate you built here becomes the thing that decides whether a deploy is allowed.
