# 18.9 — Architecture Tests

Turn dependency and layering rules into automated tests.

## Part I — 🟡 Architecture tests

### I.1 Rules as tests

Boundary checks are tests. Besides `import-linter`, write targeted tests for the rules that matter:

```python
# FILE: tests/test_architecture.py
import ast
from pathlib import Path

FORBIDDEN = {"sqlalchemy", "fastapi", "redis"}


def test_domain_has_no_infrastructure_imports() -> None:
    domain = Path("app/domain")
    offenders: list[str] = []
    for path in domain.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [(node.module or "").split(".")[0]]
            else:
                continue
            for name in names:
                if name in FORBIDDEN:
                    offenders.append(f"{path}: imports {name}")
    assert offenders == [], offenders
```

Run it like any test:

```bash
# RUN IN: Any shell
uv run pytest tests/test_architecture.py -q
```

### I.2 What to test

- Domain independence (no framework imports).
- No cross-module internal imports.
- Services do not import `app.api`.
- Repositories do not import `app.api`.
- The composition root is the only file importing both ports and adapters.

These rules are cheap to check and expensive to fix after they rot.

### I.3 Checkpoint

- [ ] Architecture rules run in CI.
- [ ] A deliberate violation fails the build.
- [ ] The tests are fast (no database).
- [ ] The rules are documented next to the code.

---
