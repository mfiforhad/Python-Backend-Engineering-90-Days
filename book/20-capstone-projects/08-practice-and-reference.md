# 20.8 — Practice and Reference

Consolidate capstone execution, troubleshooting, exercises, recall, and final project resources.

## When to use / when not to

**Use a capstone when:**

- You have finished the learning chapters and need production-shaped evidence.
- You are preparing for interviews that ask "walk me through a system you built".
- You want to discover the gaps that tutorials hide.

**Do not start a capstone when:**

- You have not finished the prerequisite chapters; you will copy without understanding.
- Docker and a real database are not available; you will build a toy.
- You cannot commit the time; a rushed capstone teaches the wrong habits.

## Production considerations

- **Constraints are the spec.** If the database cannot represent an illegal state, the app cannot create one.
- **Evidence beats claims.** A number from a load test outranks a paragraph saying "it is fast".
- **Operability is a feature.** If you cannot see it, alert on it, and restore it, it is not production-ready.
- **Scope is a decision.** A small, complete system is a stronger portfolio piece than a large, broken one.
- **Cost is real.** A managed replica and a dashboard have a bill; mention it in the docs.
- **Documentation is part of the deliverable**, not an afterthought.

## Security notes

- **Tenant isolation is the top risk** in a SaaS. Enforce it in the database (RLS + `FORCE`), the repository layer, and the auth token, and test it with two tenants.
- **Never put secrets in the repo.** Use environment variables or a secret manager; `.env.example` only.
- **Object-level authorization** on every resource; roles do not stop ID swaps.
- **Validate outbound URLs** in webhooks and shorteners to prevent SSRF.
- **Sanitize and parameterize** all SQL; never string-format queries.
- **Rate-limit and quota** per tenant; protects availability and the bill.
- **Least privilege** for database roles; the app role should not be a superuser.
- **Encrypt backups and enable object lock** so ransomware cannot delete your recovery.

## Common errors

**1. Isolation enforced only in application code**
- *Symptom:* an integration test with a crafted tenant id leaks another tenant's rows.
- *Cause:* scoping done in one repository but missing in a raw query or a new endpoint.
- *Fix:* add RLS with `FORCE ROW LEVEL SECURITY`, keep repository scoping, and test isolation on every read path.

**2. Read-your-writes broken by replica lag**
- *Symptom:* a user creates a record and immediately gets 404.
- *Cause:* the read went to a lagging replica.
- *Fix:* route recent writes to the primary, or wait for a replica at least as fresh as the write timestamp; document the staleness budget.

**3. Double charge on webhook replay**
- *Symptom:* the payment provider retries a webhook and the customer is charged twice.
- *Cause:* the handler is not idempotent.
- *Fix:* store the provider event id with a unique constraint; process each event once; make the charge itself idempotent with a key.

**4. Lost or duplicated event between DB and broker**
- *Symptom:* an order exists but no `OrderCreated` event was published (or two were).
- *Cause:* the database write and the broker publish are separate, non-atomic steps.
- *Fix:* the transactional outbox with a relay and an idempotent consumer.

**5. Distributed monolith**
- *Symptom:* extracting a service requires changing three others and reaching into the monolith's database.
- *Cause:* boundaries were drawn by layer, not by capability.
- *Fix:* define contracts first, give the service its own data, and extract one capability at a time behind a flag.

**6. No failure path in the demo**
- *Symptom:* the system looks fine until a dependency is down, then it hangs or leaks errors.
- *Cause:* only the happy path was built and tested.
- *Fix:* add timeouts, bounded retries, graceful degradation, and a failure-injection test.

## Practice

> Attempt each exercise for the time-box **before** opening a hint.

### Exercise 1 — Isolation test with two tenants (time-box: 30 minutes)
**Problem:** Write a pytest case that proves tenant B cannot read tenant A's project, and that a direct SQL query under tenant B's session returns zero rows. Acceptance: the test fails if you remove the RLS policy.

<details><summary>Hint 1 — direction</summary> Create two tenants and one project each; authenticate as B; call the read endpoint with A's project id; also run a raw `SELECT` after `SET LOCAL app.tenant_id` to B.</details>
<details><summary>Hint 2 — specific approach</summary> Use a fixture that seeds two tenants and sets the session variable inside a transaction. Assert the API returns 404 (not 403) for A's id when acting as B, and that the raw query returns no rows.</details>
<details><summary>Full solution</summary>

```python
import pytest

@pytest.mark.asyncio
async def test_tenant_isolation(session, client):
    tenant_a, project_a = await seed_tenant_with_project(session, "a")
    tenant_b, _ = await seed_tenant_with_project(session, "b")
    token_b = await login_as(client, tenant_b.owner_email)

    resp = await client.get(
        f"/api/v1/projects/{project_a.id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert resp.status_code == 404

    await session.execute(text("SET LOCAL app.tenant_id = :t"), {"t": str(tenant_b.id)})
    rows = (await session.execute(text("SELECT id FROM projects"))).scalars().all()
    assert project_a.id not in rows
```

Expected: both assertions hold; deleting the `CREATE POLICY` line makes the raw query return `project_a.id` and the test fails. Common wrong turn: asserting 403 for a cross-tenant id — 404 avoids leaking existence.
</details>

### Exercise 2 — Read-your-writes (time-box: 40 minutes)
**Problem:** After `POST /projects`, an immediate `GET /projects/{id}` must not 404 even with replica lag. Acceptance: inject a fake replica delay of two seconds and the test still passes.

<details><summary>Hint 1 — direction</summary> Record the primary's current WAL position (or a commit timestamp) on write, and make the read wait until the replica is at least that fresh, or route that user's reads to the primary briefly.</details>
<details><summary>Hint 2 — specific approach</summary> Simplest defensible fix: for N seconds after a tenant's write, route that tenant's reads to the primary using a short Redis key `rw:{tenant_id}` with TTL.</details>
<details><summary>Full solution</summary>

```python
async def get_projects_db(tenant_id: str, *, replica_ok: bool):
    if replica_ok and not await redis.exists(f"rw:{tenant_id}"):
        return replica_session
    return primary_session

async def on_write(tenant_id: str):
    await redis.set(f"rw:{tenant_id}", "1", ex=5)  # 5s read-your-writes window
```

Expected: with a 2s injected replica lag, reads in the 5s window hit the primary and succeed; outside it they hit the replica. Document the window in `docs/architecture.md`. Common wrong turn: a global read-your-writes window for all tenants — it hammers the primary.
</details>

### Exercise 3 — Idempotent webhook (time-box: 40 minutes)
**Problem:** Handle a provider webhook that is delivered twice; charge once. Acceptance: two identical deliveries produce one charge and one processed event.

<details><summary>Hint 1 — direction</summary> Store the provider event id with a unique constraint, and make the charge call use an idempotency key.</details>
<details><summary>Hint 2 — specific approach</summary> Insert the event id in the same transaction as the state change; if the insert conflicts, return 200 without recharging.</details>
<details><summary>Full solution</summary>

```python
async def handle_event(session, event_id: str, order_id: str):
    try:
        await session.execute(
            text("INSERT INTO processed_events (provider_event_id) VALUES (:e)"),
            {"e": event_id},
        )
    except IntegrityError:
        await session.rollback()
        return {"status": "duplicate"}
    await charge(order_id, idempotency_key=f"order:{order_id}")
    # payment provider also dedupes on idempotency_key
    await session.commit()
    return {"status": "processed"}
```

Expected: first call processes, second returns `duplicate` and no second charge. Common wrong turn: checking existence with a `SELECT` first — a race lets both through; the unique constraint is the guard.
</details>

### Exercise 4 — Outbox relay with SKIP LOCKED (time-box: 45 minutes)
**Problem:** Build a relay that publishes unpublished outbox rows and marks them sent, safe to run as two instances. Acceptance: two concurrent relays never publish the same row twice.

<details><summary>Hint 1 — direction</summary> Claim rows with `FOR UPDATE SKIP LOCKED`, publish, then set `published_at` in the same transaction.</details>
<details><summary>Hint 2 — specific approach</summary> Select a batch, publish each, update `published_at` and `attempts`; on error leave the row unpublished for retry.</details>
<details><summary>Full solution</summary>

```python
async def relay_once(session, publisher, batch=100):
    rows = (await session.execute(text("""
        SELECT id, topic, payload FROM outbox
        WHERE published_at IS NULL
        ORDER BY id
        LIMIT :n
        FOR UPDATE SKIP LOCKED
    """), {"n": batch})).all()
    for row in rows:
        await publisher.publish(row.topic, row.payload)
        await session.execute(text(
            "UPDATE outbox SET published_at = now() WHERE id = :id"), {"id": row.id})
    await session.commit()
    return len(rows)
```

Expected: with two relay loops, each row is published exactly once because `SKIP LOCKED` hands different rows to different workers. Common wrong turn: publishing outside the transaction, then marking—crash between them can double-publish, so consumers must still be idempotent (at-least-once).
</details>

### Exercise 5 — Saga compensation (time-box: 45 minutes)
**Problem:** Implement charge → reserve; if reserve returns `OutOfStock`, refund and move the order to `cancelled`. Acceptance: an injected `OutOfStock` produces a refund and a terminal state; a duplicate compensation does not refund twice.

<details><summary>Hint 1 — direction</summary> Model the order as a state machine; each step records its completion; compensation is itself idempotent (refund keyed by order id).</details>
<details><summary>Hint 2 — specific approach</summary> Keep a `saga_steps` table with `(order_id, step, status)`; only compensate a step marked `succeeded` and not already `compensated`.</details>
<details><summary>Full solution</summary>

```python
async def run_saga(session, order_id):
    if await step_succeeded(session, order_id, "charge"):
        try:
            await reserve_stock(order_id)
            await mark(session, order_id, "reserve", "succeeded")
            await complete(order_id)
        except OutOfStock:
            if not await step_compensated(session, order_id, "charge"):
                await refund(order_id, idempotency_key=f"refund:{order_id}")
                await mark(session, order_id, "charge", "compensated")
            await cancel(order_id)
```

Expected: `OutOfStock` → refund once → order `cancelled`; replaying the saga sees the `compensated` marker and skips the second refund. Common wrong turn: refunding regardless of whether the charge succeeded — never compensate a step that did not complete.
</details>

### Exercise 6 — Write ADRs and an architecture doc (time-box: 40 minutes)
**Problem:** Write `docs/architecture.md` (one Mermaid diagram) and two ADRs: (a) RLS vs app-only isolation, (b) outbox vs direct publish. Acceptance: each ADR has context, decision, consequences, and at least one rejected alternative.

<details><summary>Hint 1 — direction</summary> Use the ADR template: Title, Status, Context, Decision, Consequences, Alternatives. Keep each under one page.</details>
<details><summary>Hint 2 — specific approach</summary> State the rejected alternative and why it lost; that is the part reviewers actually read.</details>
<details><summary>Full solution</summary>

```markdown
# ADR-001: Enforce tenant isolation with RLS plus repository scoping

## Status
Accepted

## Context
One deployment serves many tenants. App-only scoping has leaked in raw queries before.

## Decision
Scope every query by tenant in the repository layer AND enable RLS with FORCE on tenant tables.

## Consequences
+ Defense in depth; a missed filter cannot leak data.
- RLS adds policy maintenance; some admin operations need a privileged role.

## Alternatives
- App-only scoping: rejected, a single missed WHERE leaks another tenant.
- Separate database per tenant: rejected, operationally heavy for this scale.
```

Expected: two ADRs and one diagram that a reviewer can read standalone. Common wrong turn: an ADR that only says "we chose X" with no consequences or alternatives.
</details>

### Exercise 7 — Load report and demo script (time-box: 60 minutes)
**Problem:** Run a load test against your read path, then add a cache and re-run. Produce `docs/load-test-report.md` with a before/after table and a ten-minute demo script. Acceptance: the report has p50/p95/p99, RPS, and error rate for both runs.

<details><summary>Hint 1 — direction</summary> Use k6 or Locust with a fixed scenario; keep the dataset and duration identical across runs.</details>
<details><summary>Hint 2 — specific approach</summary> Read the p95 and error rate from the tool's summary; change exactly one variable (add caching) so the comparison is honest.</details>
<details><summary>Full solution</summary>

```markdown
## Load test — GET /projects/{id}

| Run | RPS | p50 | p95 | p99 | errors |
|---|---|---|---|---|---|
| Before cache | 420 | 40ms | 180ms | 420ms | 0.2% |
| After cache  | 900 | 12ms | 55ms  | 120ms | 0.0% |

Scenario: 100 VUs, 5 minutes, same seed data. Change: cache-aside with 60s TTL + jitter.
```

Expected: a table with both runs and a one-line explanation of the change. Common wrong turn: changing dataset, duration, and caching at once — you cannot attribute the win.
</details>

## Active recall

1. What is a capstone, and why is it different from a chapter lab?
2. What are the three kinds of evidence a capstone must produce?
3. What is multi-tenancy, and what is tenant isolation?
4. Why enforce isolation in the database and not only in code?
5. What is RLS, and what does `FORCE ROW LEVEL SECURITY` change?
6. What is a noisy neighbor, and how do rate limits and quotas help?
7. What is the outbox pattern, and what failure does it prevent?
8. Why must a relay use `FOR UPDATE SKIP LOCKED`?
9. What is a saga, and what is a compensating action?
10. Why must consumers be idempotent under at-least-once delivery?
11. What is the difference between at-least-once and exactly-once effects?
12. What is a distributed monolith, and why is it dangerous?
13. What does a contract test pin down?
14. What is a DLQ, and what do you do with its messages?
15. What belongs in a runbook?
16. What are the six sections of the day-90 demo?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Capstone | An end-to-end project judged as a whole |
| 2 | Portfolio | The curated set of projects and evidence you show |
| 3 | Multi-tenancy | One deployment serving many isolated customers |
| 4 | Tenant isolation | Guarantee tenant A cannot read or affect tenant B |
| 5 | RLS | Database-enforced row filtering by tenant/user |
| 6 | `FORCE ROW LEVEL SECURITY` | Makes RLS apply even to the table owner |
| 7 | Noisy neighbor | One tenant's load degrading others |
| 8 | Metering | Recording usage per tenant for billing/limits |
| 9 | Outbox | Events written in the same transaction as data |
| 10 | `SKIP LOCKED` | Lets relay workers claim disjoint rows |
| 11 | Saga | Multi-step workflow with compensating actions |
| 12 | Compensation | The undo step for a completed saga step |
| 13 | Idempotent consumer | Same message twice yields the same effect once |
| 14 | Exactly-once effects | At-least-once delivery plus idempotent handles |
| 15 | DLQ | Holding area for repeatedly failing messages |
| 16 | Contract test | Pins the shape two components agree on |
| 17 | Distributed monolith | Separately deployed but tightly coupled |
| 18 | Strangler extraction | Move one capability out behind a contract |
| 19 | Runbook | Steps to handle one operational event |
| 20 | Evidence | Measured proof, not a claim |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Re-read the capstone rubric and write your project goal in one paragraph. |
| 3 | Re-explain your architecture out loud without notes for five minutes. |
| 7 | Re-run one test suite and one load test; compare to your report. |
| 14 | Review the two ADRs; would you still make the same decision? |
| 30 | Re-run the restore drill; confirm the measured RTO still holds. |
| 60 | Revisit the project and ship one improvement, then update the retro. |

## Further resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [System Design Primer](https://github.com/donnemartin/system-design-primer) | End-to-end design | The classic interview companion | Medium |
| [microservices.io patterns](https://microservices.io/patterns/) | Outbox, saga, gateway | Canonical pattern catalog | Medium |
| [The Twelve-Factor App](https://12factor.net/) | Operable services | Config, logs, disposability | Easy |
| [Google SRE Book](https://sre.google/sre-book/table-of-contents/) | SLOs, error budgets | Defines what "production" means | Medium |
| [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/) | Security defaults | Authz, tenancy, secrets | Medium |
| [PostgreSQL RLS docs](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) | Row-level security | The isolation safety net | Medium |
| [Locust](https://locust.io/) / [k6](https://k6.io/docs/) | Load testing | Produce real before/after numbers | Easy |

## Quick reference

| Decision | Recommended default |
|---|---|
| Microservices vs monolith | Modular monolith first; extract one capability when proven |
| Tenant isolation | RLS + repository scoping + token claim, tested with two tenants |
| Replica reads | Document a staleness budget; protect read-your-writes |
| Database → broker consistency | Transactional outbox + idempotent consumer |
| Distributed workflow | Saga with explicit, idempotent compensation |
| Failed messages | DLQ + replay tooling + alert |
| Service extraction | Contract first, own the data, extract behind a flag |
| Evidence | Test output, load report, measured RTO/RPO, traces |
| Portfolio | 5–7 repos, sixty-second README, ten-minute demo |
| Done | A stranger can clone, run, and understand it |

## Next

You have reached the end of the guided course. For the full index, project files, and appendix links, return to the [book index](../README.md).

If you want to keep going:

- Take the optional specialization chapters that match your next job.
- Run a **game day** from Chapter 17 against a deployed capstone and write the postmortem.
- Re-read Appendix B (glossary) and let the terms you still cannot explain define your next study block.

> 🏁 **The real finish line is not "I read the book". It is "a stranger can use, trust, and operate what I built".** Ship the capstone, write the evidence, and tell the story.
