# 12.8 — Code Review Practice

Review against specifications, distinguish blocking findings from nits, and evaluate AI-generated code.

## Part H — Code review practice

### H.1 Review is a test of the specification

Tests ask "does the code do what it says?" Review asks **"is this the right thing, safely, and can the next person change it?"** A green suite cannot catch a feature that implements the wrong requirement, leaks another tenant's data, or is unreadable.

### H.2 Four axes

Review in this order; stop at the first blocking problem.

| Axis | Questions | Blocking examples |
|---|---|---|
| **Correctness & requirements** | Does it do what the issue asked, including edge cases? Off-by-one? Empty list? Timezone? | wrong total, missing pagination, breaking status code |
| **Readability & maintainability** | Are names honest? Is structure clear? Is duplication meaningful? Do comments explain *why*? | 200-line function, copy-pasted rules that will drift |
| **Error handling & security** | Input validated? Authorization checked? Secrets logged? Injection? Unsafe deserialization? | SQL injection, IDOR, token in logs, CSV injection |
| **Test coverage** | Do tests assert behaviour, failure paths, and the regression? | only `assert response.status_code == 200` |

### H.3 Blocking comments vs nits

Label the severity. A review that mixes "this leaks data" with "I prefer `tasks` to `data`" trains the author to skim.

```text
BLOCKING: /tasks/export does not filter by owner_id. A member can export
another member's tasks. Add the owner predicate and a test that logs in as
two users.

NIT: Rename `data` to `tasks` for readability. Non-blocking.

QUESTION: Should `limit` default to 50 or 100? The API doc says 50, the code
uses 100. Which is the contract?
```

A good comment is **specific**, **kind**, and **actionable**: point at the line, explain the consequence, and suggest the fix. "This is wrong" is not a review; it is a mood.

### H.4 Responding to feedback

- **Ask** when the comment is unclear: "Do you mean the route or the service?"
- **Clarify** your reasoning with evidence: a spec link, a failing test, a benchmark.
- **Push back with data**, not preference. "The docs require 404 for foreign rows; here is the test" beats "I think 403 is nicer".
- **Resolve** a thread only after the change or an explicit agreement. Do not resolve to make the red dot go away.
- **Thank the reviewer** for the catch that would have shipped; review is unpaid risk reduction.

### H.5 Reviewing AI-generated code

AI-generated patches fail in predictable ways. Checklist:

- [ ] **Claims are verified**: does the code actually call the API it says it calls? Run it.
- [ ] **Secrets**: no keys, tokens, or real credentials in the diff or tests.
- [ ] **Licence/provenance**: copied code is compatible; generated dependencies are appropriate.
- [ ] **Hallucinated APIs**: the function exists in the pinned version, not only in a blog post.
- [ ] **Tests assert behaviour**: generated tests often assert the implementation they just wrote, including its bugs.
- [ ] **Security**: injection, authorization, unsafe deserialization, permissive CORS, debug flags.
- [ ] **Scope**: the patch does what was asked and nothing surprising.
- [ ] **Error paths**: the happy path is polished; failures are often unhandled.

Never merge unreviewed AI output because it "looks right". Looking right is exactly what it is optimised for.

### H.6 The flawed PR (guided exercise)

Review this pull request titled **"Add task export endpoint"**. There are at least eight blocking defects. Write the review before reading the key at the end of this section.

```diff
diff --git a/app/api/v1/tasks.py b/app/api/v1/tasks.py
@@
+import csv
+import io
+import logging
+
+from fastapi import APIRouter, Depends
+from sqlalchemy import text
+from sqlalchemy.orm import Session
+
+from app.api.deps import get_db
+
+router = APIRouter(prefix="/tasks", tags=["tasks"])
+logger = logging.getLogger(__name__)
+
+
+@router.get("/export")
+async def export_tasks(
+    status: str = "all",
+    db: Session = Depends(get_db),
+):
+    logger.info("export requested headers=%s", dict(request.headers))  # noqa
+    query = f"SELECT * FROM tasks WHERE status = '{status}'"
+    try:
+        rows = db.execute(text(query)).fetchall()
+        output = io.StringIO()
+        writer = csv.writer(output)
+        writer.writerow(["id", "title", "owner_email", "status"])
+        for row in rows:
+            writer.writerow([row.id, row.title, row.owner.email, row.status])
+        return {"filename": "tasks.csv", "data": output.getvalue()}
+    except Exception:
+        return {"filename": "tasks.csv", "data": ""}
diff --git a/tests/test_export.py b/tests/test_export.py
@@
+def test_export(client):
+    response = client.get("/api/v1/tasks/export")
+    assert response.status_code == 200
```

Review report format:

```text
Summary: <one paragraph: what the PR does and whether it is safe to merge>
Blocking:
1. <file:line> — <problem> — <consequence> — <fix>
...
Nits:
- ...
Questions:
- ...
Tests I would require before merge:
- ...
Verdict: Request changes / Approve with nits / Approve
```

<details><summary>Review key — do not read before writing your own</summary>

1. **Authorization missing.** Any authenticated member can export **all** tasks, including other tenants' data. Add `owner_id == current_user.id` (or an admin branch) in SQL and a two-user test.
2. **SQL injection.** `status` is interpolated with an f-string into `text()`. Use a bound parameter: `WHERE status = :status` with `{"status": status}`.
3. **No validation of `status`.** `"all"` is not a status; the query will silently return nothing or inject. Validate against the enum and treat `all` explicitly.
4. **Unbounded query.** No limit, no streaming; a large tenant exhausts memory. Stream with a server-side cursor or cap/export asynchronously.
5. **`row.owner.email` triggers N+1** (and may fail if `owner` is unloaded/lazy). Join and select only needed columns.
6. **Broad `except Exception` returns success with empty data.** A database error becomes a silent empty file. Let it raise; handle only expected errors, and return problem details.
7. **Logs request headers**, which include `Authorization` / cookies. Never log credentials. Also `request` is not defined in the signature — this would be a `NameError` (and the `# noqa` hides the linter's objection).
8. **PII in export without a policy.** `owner_email` may be unnecessary; exporting personal data needs a documented purpose and authorization. At minimum, scope and justify it.
9. **CSV injection risk** if titles begin with `=`, `+`, `-`, `@` (covered in Chapter 11). Neutralise on export.
10. **Wrong content type/shape.** A JSON envelope containing CSV is not a file download; use a streaming response with `text/csv` and `Content-Disposition`.
11. **The test asserts only `200`.** It cannot fail for injection, authorization, empty data, or the broad except. Add: a member cannot see another's tasks, a quote in `status` is rejected, a DB error returns 5xx, and a title `=1+1` is neutralised.
12. **Sync `Session` in an `async def` route** blocks the event loop. Use the async session dependency (Chapter 09) or make the route `def`.

Verdict: **Request changes.** The feature may be reasonable; this implementation is not safe.
</details>

### H.7 Checkpoint

- [ ] You reviewed the PR before reading the key.
- [ ] Every blocking comment names the consequence and the fix.
- [ ] Your review separates blocking findings from nits.
- [ ] You can explain why a green test suite does not make this PR safe.

---
