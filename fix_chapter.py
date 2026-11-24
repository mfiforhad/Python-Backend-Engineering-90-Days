with open('F:/Backend Development with Fast API/book/01-web-fundamentals.md', 'r', encoding='utf-8') as f:
    content = f.read()

old = """### Checkpoint D

- [ ] `task-api-design.md` exists in `web-lab`.
- [ ] Every endpoint has a method, path, purpose, and success status.
- [ ] Every error has a stable code.
- [ ] At least one request and response example exists per endpoint.

---

## Part E \u2014 Read the browser\u2019s network tab"""

new = """### Checkpoint D

- [ ] `task-api-design.md` exists in `web-lab`.
- [ ] Every endpoint has a method, path, purpose, and success status.
- [ ] Every error has a stable code.
- [ ] At least one request and response example exists per endpoint.

---

## Production Considerations (Part D)

- **Contract-first development:** Share the design doc with frontend/mobile teams before implementation.
- **OpenAPI/Swagger:** Generate from the contract for client SDKs and testing.
- **Breaking changes:** Only in new versions; use deprecation headers (`Sunset`, `Deprecation`).
- **Examples as tests:** Use request/response examples as contract tests in CI.

## Security Notes (Part D)

- **Scope the contract:** Only document what clients need; hide internal fields.
- **Authentication scheme:** Document Bearer token format; specify token lifetime and refresh.
- **Error codes:** Use stable, non-enumerable codes; don't leak internal state.

---

## Hint-Ladder Exercises (Part D)

### Exercise D.1 \u2014 Complete the Task API contract
**Task:** Fill in the template with all endpoints, error codes, and at least one request/response example per endpoint.

**Hint 1:** Use the examples from Part C as a reference.
**Hint 2:** Include pagination for the list endpoint.
**Hint 3:** Define error codes for each possible failure case.

<details>
<summary>Solution</summary>

See the complete example in the chapter (expand the "Show a complete example" section).

</details>

### Exercise D.2 \u2014 Add filtering and sorting
**Task:** Extend the list endpoint to support filtering by `done` status and sorting by `created_at`.

**Hint 1:** Add query parameters `done` (boolean) and `sort` (string with `-` for desc).
**Hint 2:** Document the default sort order.
**Hint 3:** Validate allowed sort fields to prevent injection.

<details>
<summary>Solution</summary>

```
GET /tasks?done=false&sort=-created_at&limit=20&offset=0
```

Response includes pagination metadata.

</details>

---

## Recall Sets \u2014 Part D

### 5-Minute Recall
1. What is contract-first development? (Design doc before code)
2. What four things must every endpoint have? (Method, path, purpose, success status)
3. What makes an error code "stable"? (Same code for same error across versions)
4. Why include request/response examples? (Clarity for consumers, basis for tests)
5. Where does the contract file live? (`web-lab/task-api-design.md`)

### 5-Hour Recall
1. Explain the difference between the template and the complete example.
2. What authentication scheme does the Task API use? (Bearer token)
3. Which endpoints require pagination metadata? (List endpoints)
4. What error code for "not the owner"? (`forbidden` / 403)

### 5-Day Recall
1. How would you extend the contract for a new `priority` field on tasks?
2. What happens to the contract when you release v2?
3. Why are examples valuable as contract tests?

### 5-Week Recall
1. Compare contract-first vs code-first API development.
2. How do you handle backward-compatible additions to the contract?
3. What tooling generates client SDKs from the contract?

### 5-Month Recall
1. Design a process for API contract review and approval.
2. How would you automate contract validation in CI/CD?
3. Explain the relationship between the contract, OpenAPI spec, and implementation.

---

## Part E \u2014 Read the browser\u2019s network tab"""

if old in content:
    content = content.replace(old, new)
    with open('F:/Backend Development with Fast API/book/01-web-fundamentals.md', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Replacement successful')
else:
    print('Old string not found')
    # Find the actual content
    idx = content.find('### Checkpoint D')
    if idx >= 0:
        print(repr(content[idx:idx+500]))