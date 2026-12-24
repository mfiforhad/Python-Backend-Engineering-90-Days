# 12.6 — Browser End-to-end Testing

Use Playwright for a small number of high-value browser journeys and keep setup deterministic.

## Part F — Browser end-to-end with Playwright

### F.1 When E2E earns its cost

Use a browser test when the risk lives in the **browser**: rendering, navigation, cookies, redirects, JavaScript, file inputs. Do **not** use it to re-test a 422 response that an integration test already proves.

A reasonable E2E set for this project:

1. Register → verify → log in.
2. Create a task → see it in the list.
3. Upload a small CSV and see the import summary.
4. Log out → protected page redirects.

Four flows. Not forty.

### F.2 Setup

```bash
# RUN IN: Any shell
uv add --dev pytest-playwright
uv run playwright install chromium
```

`pytest-playwright` provides a `page` fixture and a `base_url` option. Put the setting in `pyproject.toml`:

```toml
# FILE: pyproject.toml
[tool.pytest.ini_options]
base_url = "http://127.0.0.1:8012"
```

A smoke test:

```python
# FILE: tests/e2e/test_task_flow.py
from playwright.sync_api import Page, expect


def test_login_page_renders(page: Page) -> None:
    page.goto("/login")
    expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
    page.get_by_label("Email").fill("admin@example.com")
    page.get_by_label("Password").fill("correct-horse-battery-1")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("heading", name="Tasks")).to_be_visible()
```

Rules that prevent a flaky browser suite:

- **Use accessible selectors** (`get_by_role`, `get_by_label`), not CSS chains or XPath tied to layout.
- **Let Playwright auto-wait.** Do not `time.sleep()`. `expect(...)` retries until a timeout.
- **Assert the user-visible outcome**, not an internal request. For API calls, use a route interceptor only when you must control a third party.
- **Reset state per test.** A browser test that depends on test 3's cookies is a future outage.
- **Capture artifacts on failure**: `--tracing retain-on-failure --screenshot only-on-failure`. A trace is worth a thousand log lines.

```bash
# RUN IN: Any shell (server running)
uv run pytest tests/e2e -q --tracing retain-on-failure --screenshot only-on-failure
```

**Captured in the authoring lab:** this project is JSON-only (its only HTML is the email action template), so there is no `/login` page to drive. The probe under `labs/ch12/test_browser.py` uses Playwright's `page` fixture against a static `data:` page and `APIRequestContext` to hit the running API's health endpoint: `1 passed, 1 skipped in 18.27s` (the API test skips unless `TASK_API_BASE_URL` is set). Chromium's headless shell v1259 was installed with `uv run playwright install chromium`. The `tests/e2e/test_task_flow.py` example above assumes a UI this project does not have; it remains **NOT YET RUN** here. Run browser tests separately — a leftover `chrome.exe`/headless-shell process can hang the whole suite. CI should run E2E as a **separate job**; do not block the fast unit/integration feedback on a Chromium download.

### F.3 Checkpoint

- [ ] E2E covers a journey, not an API detail.
- [ ] Selectors are accessible and resilient.
- [ ] A failure leaves a trace and a screenshot.

---
