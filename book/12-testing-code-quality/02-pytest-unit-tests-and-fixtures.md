# 12.2 — pytest Unit Tests and Fixtures

Write focused unit tests with arrange/act/assert, parametrization, and composable fixtures.

## Part B — pytest depth with a pure example

### B.1 Arrange, act, assert

A good test tells a story in three beats. Here is a pure, production-shaped rule: discount an amount of money without using floats.

```python
# FILE: app/services/pricing.py
from decimal import ROUND_HALF_UP, Decimal


def apply_discount(amount: Decimal, percent: int) -> Decimal:
    """Return `amount` reduced by `percent`, rounded to cents."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    factor = (Decimal(100) - Decimal(percent)) / Decimal(100)
    return (amount * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

Why `Decimal` and not `float`? Money is exact; `0.1 + 0.2` is not `0.3` in binary floating point. The course has used `NUMERIC` for money since Chapter 03; this function mirrors that rule in Python.

The test:

```python
# FILE: tests/unit/test_pricing.py
from decimal import Decimal

import pytest

from app.services.pricing import apply_discount


def test_discount_reduces_the_amount():
    # Arrange
    amount = Decimal("100.00")
    # Act
    result = apply_discount(amount, 25)
    # Assert
    assert result == Decimal("75.00")
```

### B.2 Parametrize instead of copying tests

One test body, many rows. Each row gets its own failure and its own readable id.

```python
# FILE: tests/unit/test_pricing.py (continued)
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
```

Two rows deserve explanation. `19.99` at 10% is `17.991`, which rounds to `17.99` — a rounding rule, not an accident. `0.01` at 50% is `0.005`; with `ROUND_HALF_UP` it becomes `0.01`. If your business rule says "free at 50%?", this is exactly the boundary where the rule must be decided **before** a customer decides it for you.

Boundaries belong in the table too:

```python
@pytest.mark.parametrize("percent", [-1, 101])
def test_rejects_out_of_range(percent: int) -> None:
    with pytest.raises(ValueError):
        apply_discount(Decimal("10.00"), percent)
```

`pytest.raises` asserts the **type**, not the message. Assert the message only when the message is part of a contract (for example, a user-visible error code), and then keep it short enough that refactoring does not break the test for no reason.

### B.3 Fixtures: scope and composition

A fixture is setup that pytest injects by name. Prefer composition over a giant fixture:

```python
# FILE: tests/conftest.py (illustrative)
import pytest
from decimal import Decimal

@pytest.fixture
def cart() -> list[dict]:
    return [{"sku": "A-1", "price": Decimal("19.99"), "qty": 2}]

@pytest.fixture
def total(cart: list[dict]) -> Decimal:
    return sum((item["price"] * item["qty"] for item in cart), Decimal("0"))
```

`total` depends on `cart`; pytest resolves the graph. Scope rules:

| Scope | Created | Use for |
|---|---|---|
| `function` (default) | once per test | almost everything; isolation is cheap |
| `class` | once per class | related tests sharing read-only data |
| `module` | once per file | expensive read-only setup |
| `session` | once per run | database schema, containers, app instance |

The dangerous scope is `session` **with mutable state**. A session-scoped dictionary that tests mutate is a global variable with extra steps, and it will couple tests in ways that only fail when someone runs the file in a different order.

### B.4 Run the pure layer

```bash
# RUN IN: Any shell
uv run pytest tests/unit -q
```

**EXPECTED (captured in an isolated probe environment with pytest 9.2.0):**

```text
........                                                                 [100%]
8 passed in 11.14s
```

The time is dominated by Hypothesis's first-run health check and strategy generation in this small probe; on the full project the pure tests are millisecond-scale. If `tests/unit` does not exist yet, create it with an empty `__init__.py` only if your import layout needs one; pytest does not require it with rootdir-based imports.

### B.5 Checkpoint

- [ ] A pure function has a parametrized table and a boundary test.
- [ ] You can explain why money is `Decimal`, not `float`.
- [ ] You know the four fixture scopes and the risk of a mutable session fixture.

---
