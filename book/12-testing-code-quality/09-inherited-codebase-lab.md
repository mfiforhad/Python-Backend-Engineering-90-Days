# 12.9 — Inherited Codebase Lab

Characterize legacy behavior with tests, then refactor safely behind those tests.

## Part I — Project M7: the inherited-codebase lab

You inherit code. Nobody hands you a clean test suite; that is usually why you were hired. The skill is to **make it safe before you make it pretty.**

### I.1 The starting point

Create `labs/inherited-service/legacy.py` with this deliberately awkward module (it is small enough to reason about and bad enough to need tests):

```python
# FILE: labs/inherited-service/legacy.py
import json
from datetime import datetime

TASKS = {}


def add_task(raw):
    data = json.loads(raw)
    task_id = str(len(TASKS) + 1)
    TASKS[task_id] = {
        "id": task_id,
        "title": data["title"],
        "done": data.get("done", False),
        "created": datetime.utcnow().isoformat(),
    }
    return task_id


def complete_task(task_id):
    TASKS[task_id]["done"] = True
    return TASKS[task_id]


def report(prefix=""):
    lines = []
    for task in TASKS.values():
        mark = "x" if task["done"] else " "
        lines.append(f"{prefix}[{mark}] {task['id']} {task['title']}")
    return "\n".join(lines)
```

### I.2 Characterisation tests, not aspiration tests

A characterization test records **what the code does now**, including bugs. You are building a harness, not approving the behaviour.

```python
# FILE: labs/inherited-service/test_legacy.py
import pytest

from legacy import TASKS, add_task, complete_task, report


@pytest.fixture(autouse=True)
def reset_store() -> None:
    TASKS.clear()


def test_add_task_returns_sequential_ids() -> None:
    assert add_task('{"title": "one"}') == "1"
    assert add_task('{"title": "two"}') == "2"


def test_report_format_is_pinned() -> None:
    add_task('{"title": "one"}')
    task_id = add_task('{"title": "two"}')
    complete_task(task_id)
    assert report(prefix="> ") == "> [ ] 1 one\n> [x] 2 two"


def test_missing_title_raises_keyerror() -> None:
    with pytest.raises(KeyError):
        add_task('{"done": true}')
```

**NOT YET RUN** in the authoring environment for this lab path (the directory does not exist yet in the repository); run it after creating the files:

```bash
# RUN IN: Any shell
cd labs/inherited-service
uv run --with pytest pytest -q
```

### I.3 Then refactor behind the tests

Only now change the code. Safe moves, in order:

1. **Extract** the store into a class so the global `TASKS` disappears.
2. **Inject** a clock so timestamps are testable.
3. **Validate** input with a schema, and keep a test that documents the old `KeyError` becoming a `ValidationError` (a deliberate behaviour change, called out in the PR).
4. **Fix** `datetime.utcnow()` (deprecated) to timezone-aware `datetime.now(timezone.utc)`; update the pinned format test.
5. **Keep** the report format byte-for-byte unless a stakeholder approves a change; it is a golden master.

### I.4 Acceptance criteria for M7

- [ ] Characterization tests cover: add, complete, report format, invalid JSON, missing title, unknown id.
- [ ] The suite passes **before** any production-file change.
- [ ] Refactors are small, and each step keeps the suite green.
- [ ] Any intentional behaviour change has its own test and a note in the PR.
- [ ] The final module has no global mutable state; the store is injected.
- [ ] A short `REVIEW.md` explains what you changed, why, and what you deliberately left alone.

### I.5 Checkpoint

- [ ] You wrote tests against unchanged behaviour.
- [ ] You distinguished a refactor from a behaviour change.
- [ ] The legacy report format is pinned or its change is approved.

---
