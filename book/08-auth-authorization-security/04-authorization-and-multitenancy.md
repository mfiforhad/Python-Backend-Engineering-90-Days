# 08.4 — Authorization and Multi-tenancy

Enforce role/attribute permissions, object-level access, ownership checks, and tenant isolation.

## Part B — Authorization

### B.1 RBAC, ABAC, permissions, and ownership

Authorization has four common shapes, and real systems combine them:

| Model | Question it answers | Example |
|---|---|---|
| **RBAC** | What may this role do? | admins may list users |
| **Permission-based** | Does this principal hold this named action? | `users:read` |
| **ABAC** | Do attributes satisfy the policy? | owner, tenant, region, time |
| **Object-level** | Does this specific record belong to the caller? | `task.owner_id == user.id` |

The Task API uses RBAC for the admin area, a permission map as a teaching seam, and object-level ownership for tasks.

`app/core/rbac.py`:

```python
MEMBER: Final = "member"
ADMIN: Final = "admin"

ROLE_PERMISSIONS: Final[dict[str, set[str]]] = {
    MEMBER: {
        "profile:read",
        "tasks:read:own",
        "tasks:write:own",
    },
    ADMIN: {
        "*",
    },
}


def has_permission(role: str, permission: str) -> bool:
    permissions = ROLE_PERMISSIONS.get(role, set())
    return "*" in permissions or permission in permissions
```

`app/api/deps.py` (already added in A.4; repeated here because this is where the rule becomes explicit):

```python
def require_admin(current_user: CurrentUser) -> User:
    if not is_admin(current_user.role):
        raise ForbiddenError("Administrator role required")
    return current_user


AdminUser = Annotated[User, Depends(require_admin)]
```

`GET /api/v1/users` now declares `admin: AdminUser`. A member token gets `403`.

### B.2 Object-level authorization: the IDOR trap

Broken access control is the top OWASP risk because it is easy to write:

```python
@router.get("/tasks/{task_id}")
def get_task(task_id: UUID, db: DbSession) -> Task:
    return db.get(Task, task_id)   # any authenticated user can read any task
```

The fix is to make ownership part of the dependency that loads the record:

```python
def get_task_or_404(task_id: UUID, db: DbSession, current_user: CurrentUser) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.deleted_at is not None:
        raise NotFoundError("Task not found")
    if not is_admin(current_user.role) and task.owner_id != current_user.id:
        raise NotFoundError("Task not found")
    return task
```

Returning `404` instead of `403` is intentional: it does not confirm that someone else’s task exists.

Writes need the same rule. A member may name only themselves as `owner_id`:

```python
def _effective_owner(current_user: User, owner_id: UUID | None) -> UUID | None:
    """Admins may act on any owner; members are pinned to themselves."""
    if is_admin(current_user.role):
        return owner_id
    if owner_id is not None and owner_id != current_user.id:
        raise ForbiddenError("You may only access your own tasks")
    return current_user.id
```

Listing has a subtler version: a member could pass `?owner_id=<someone-else>` and enumerate. `_effective_owner` forces the filter back to the caller. Administrators keep the filter they asked for.

Object-level checks belong **close to the data**, not in a comment. If you add an endpoint later, the dependency should make the safe path the easy path.

Chapter 07's job-status route was open. Close it the same way:

```python
# app/api/v1/jobs.py
@router.get("/{job_id}", response_model=JobRead, summary="Get job status")
def get_job(job_id: UUID, db: DbSession, current_user: CurrentUser) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise NotFoundError("Job not found")
    if not is_admin(current_user.role) and job.owner_id != current_user.id:
        raise NotFoundError("Job not found")
    return job
```

### B.3 Multi-tenant authorization

Multi-tenancy adds a second dimension: even an admin may be scoped to one tenant. The rule is:

```text
allowed = user.is_admin
       or (record.tenant_id == user.tenant_id and record.owner_id == user.id)
```

Never trust a `tenant_id` from the request body. Derive it from the authenticated principal (or a verified membership row), and put it in every query. PostgreSQL Row-Level Security can enforce this in the database (Chapter 04), which is a strong second line of defense:

```sql
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

CREATE POLICY tasks_tenant_isolation ON tasks
  USING (tenant_id = current_setting('app.tenant_id')::uuid);
```

Then the application sets `app.tenant_id` per request. RLS is not a replacement for application checks; it is defense in depth.

### B.4 Broken access control checklist

- [ ] Every non-public route requires authentication.
- [ ] Every record read or write checks ownership or membership.
- [ ] Admin routes check a server-side role, not a client-supplied field.
- [ ] List endpoints cannot be widened with a query parameter.
- [ ] Bulk and import endpoints apply the same owner rule as single creates.
- [ ] Export and background jobs re-check scope; they often bypass the normal route.
- [ ] Pydantic models use `extra="forbid"` for updates so `role`, `owner_id`, or `is_verified` cannot be mass-assigned.
- [ ] Tests cover “member A cannot read member B’s task.”

### Checkpoint B

- [ ] A member calling `GET /api/v1/users` gets `403`.
- [ ] An admin gets `200`.
- [ ] A member reading another user’s task gets `404`.
- [ ] A member creating a task for another owner gets `403`.
- [ ] A member’s task list contains only their tasks even with `?owner_id=<other>`.
- [ ] The same rules apply to bulk create, import, and CSV export.

### Active recall — Part B

**Basic (5)**
1. What is the difference between 401, 403, and a deliberate 404?
2. What is IDOR, and where did this chapter fix it?
3. What is the difference between RBAC and ABAC?
4. What is mass assignment, and which Pydantic setting helps prevent it?
5. Why must list filters be derived from the token rather than the query string?

**Conceptual (5)**
6. Why is returning 404 sometimes safer than 403?
7. Why is RLS defense in depth rather than a replacement for application checks?
8. Why must background jobs re-check authorization?
9. Why should authorization live in a dependency instead of scattered `if` checks?
10. Why is the `role` claim a cache and not the source of truth for destructive actions?

**Coding (3)**
11. Write `require_admin` as a dependency that raises `403` for a member.
12. Write `_effective_owner` so a member cannot widen a list with `?owner_id=`.
13. Write the ownership-aware `get_task_or_404` dependency and explain the `404`.

**Real-world scenario (2)**
14. Member A guesses Member B’s task UUID. What response should A receive, and why not `403`?
15. An admin belongs to tenant 1 but asks for tenant 2 data. Which two checks must both fail closed?

**Explain it to a child (1)**
16. How would you explain authorization to a 10-year-old?

### Production considerations — Part B

- Centralize authorization in dependencies or a policy module; do not scatter `if user.role == ...` checks.
- Audit every role change and every admin action.
- Use least privilege for the database user too; the app does not need `SUPERUSER`.
- Consider a policy engine (OPA, Casbin) only after the rules outgrow a small map.
- Test authorization at the boundary with real tokens, not by unit-testing helpers only.

### Security notes — Part B

- Never trust `role`, `owner_id`, `is_admin`, or `tenant_id` from the request body.
- Do not expose sequential IDs if enumeration is sensitive; UUIDs help but are not authorization.
- Do not return full objects from admin-only queries to non-admins “for convenience.”
- Rate-limit expensive authorized endpoints too; authorization does not prevent abuse.
