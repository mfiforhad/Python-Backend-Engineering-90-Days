# 12.5 — Property-based Testing

Use Hypothesis to define invariants, interpret shrunk failures, and write durable properties.

## Part E — Property-based testing with Hypothesis

### E.1 Example-based vs property-based

An example-based test says: "for this input, expect this output." A property-based test says: "for **every** input matching this description, this rule must hold." You state the rule; Hypothesis generates inputs and **shrinks** a failing case to the smallest one that still fails.

For the pricing rule, the properties are:

1. The result is never negative.
2. The result is never greater than the original amount.
3. A 0% discount returns the same amount.
4. A 100% discount returns zero.
5. Out-of-range percentages raise `ValueError`.

```python
# FILE: tests/unit/test_pricing.py (continued)
from hypothesis import given, strategies as st


@given(
    amount=st.decimals(min_value=Decimal("0"), max_value=Decimal("1000000"), places=2),
    percent=st.integers(min_value=0, max_value=100),
)
def test_invariants(amount: Decimal, percent: int) -> None:
    result = apply_discount(amount, percent)
    assert Decimal("0") <= result <= amount
```

```bash
# RUN IN: Any shell
uv run --with hypothesis pytest tests/unit/test_pricing.py -q
```

**EXPECTED (captured):** the parametrized cases plus the property pass:

```text
........                                                                 [100%]
8 passed in 11.14s
```

### E.2 Read a shrink

Suppose the implementation mistakenly did `amount - percent` instead of a percentage calculation. Hypothesis might first fail on `amount=91827.44, percent=3`, then shrink to something like `amount=Decimal('0.01'), percent=1` — a tiny case you can debug in seconds. **That is the value**: not more tests, but smaller counterexamples.

### E.3 Rules for properties that stay useful

- **State a rule, not an implementation.** "Discount never increases the price" survives a refactor from multiplication to a table lookup.
- **Generate valid domains.** `percent` is bounded; generating `-10**9` only tests the validator over and over.
- **Pin expensive settings.** Hypothesis defaults to a deadline; a slow CI machine can trip it. Set `deadline=None` or a realistic value in `pyproject.toml`, and keep property tests out of the hot unit loop if they take seconds.
- **Keep `derandomize` off in CI** (you want new cases), but **on** when you need a reproducible run. `HYPOTHESIS_PROFILE` or `@settings(derandomize=True)`.
- **Do not use Hypothesis for I/O.** It is for pure logic: money, pagination cursors, parsers, state machines. A property test that hits a real database is slow and hard to shrink.

Good candidates in this project: cursor encode/decode round-trips, CSV escaping, `apply_discount`, rate-limiter token arithmetic, and webhook signature verification (property: any tampered byte fails).

### E.4 Checkpoint

- [ ] One rule is tested for all valid inputs, not three hand-picked rows.
- [ ] You can explain shrinking.
- [ ] Property tests target pure logic, not network or disk.

---
