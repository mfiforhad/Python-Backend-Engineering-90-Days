# 08.8 — Practice and Reference

Consolidate authentication and application security with project milestones, troubleshooting, exercises, recall, flashcards, and reference material.

## When to use / when not to

| Use this chapter’s approach | Prefer something else |
|---|---|
| You own the identity store and need email/password | You want social login: add OAuth2/OIDC |
| You need a revocable API session | Pure stateless JWT with no refresh state (harder to revoke) |
| You have a small role model | A policy engine when rules become many-dimensional |
| You need a local mail catcher for development | A real transactional email provider in production |
| You need per-instance login throttling | A shared Redis limiter for multiple workers |
| You are a small team with a simple audit need | A SIEM and centralized audit pipeline at scale |

Do **not**:

- Build your own password hash or crypto.
- Use JWT for sessions in a server-rendered app when a session cookie is simpler.
- Put long-lived tokens in `localStorage`.
- Treat authentication as authorization.
- Roll your own OAuth2 provider for a side project.

## Project P2 — Secure E-commerce Backend (milestones)

Chapter 08 introduces the security foundation for [Project P2 — Secure E-commerce Backend](../projects/P2-secure-ecommerce.md). You do not need to finish the whole commerce domain in this chapter; the later chapters extend it.

Milestones:

1. **Identity:** reuse this chapter’s register, verify, login, refresh, reset, and audit flows.
2. **RBAC:** roles `customer`, `staff`, `admin`; permissions for catalog and orders.
3. **Catalog:** products and inventory with admin-only writes.
4. **Cart:** per-user cart; object-level checks on every line.
5. **Checkout:** one database transaction that creates the order, decrements inventory with a conditional update, and records payment intent.
6. **Payments:** a **stubbed** provider now; real webhooks in Chapter 11. Never store card numbers.
7. **Security tests:** IDOR, mass assignment, price tampering, negative quantity, replay of checkout.
8. **Email and rate limiting:** Mailpit or console outbox now; Redis and a real provider later.

Acceptance criteria:

- [ ] A customer cannot read or change another customer’s cart or order.
- [ ] Only staff/admin can change product price or inventory.
- [ ] Checkout is idempotent and cannot oversell inventory.
- [ ] No endpoint accepts `role`, `owner_id`, `price`, or `total` from an untrusted body.
- [ ] A password reset revokes existing sessions.
- [ ] Audit rows exist for login, role change, and checkout.

## Common errors and fixes

### 1. `TypeError: can't compare offset-naive and offset-aware datetimes`

**Symptom:** login fails with a 500 after adding lockout.

**Cause:** `locked_until` was created as `timestamp without time zone`, but the code writes `datetime.now(UTC)`.

**Fix:** use `DateTime(timezone=True)` for `locked_until` (and the new token tables), then migrate:

```python
locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
```

### 2. `422 Unprocessable Entity` when refreshing with only a cookie

**Symptom:** `POST /auth/refresh` without a JSON body returns `422`.

**Cause:** the handler declared a required `RefreshRequest` body.

**Fix:** make the body optional and fall back to the cookie:

```python
payload: RefreshRequest | None = None
raw_token = (payload.refresh_token if payload else None) or request.cookies.get(REFRESH_COOKIE)
```

### 3. Every task route returns `401`

**Symptom:** Chapter 07 curl commands stop working after the upgrade.

**Cause:** task routes now require `Authorization: Bearer <access-token>`.

**Fix:** log in, copy the access token, and add the header. The Chapter 06/07 tests still pass because the test client authenticates as an administrator.

### 4. `403` with `Email address is not verified`

**Symptom:** login works in the database but the API refuses.

**Cause:** registration created `is_verified = false` and the verification token was never consumed.

**Fix:** read the development outbox (or Mailpit), call `POST /auth/verify-email` with the token, then log in.

### 5. `423 Account locked`

**Symptom:** the correct password stops working after several mistakes.

**Cause:** five failed attempts triggered `locked_until`.

**Fix:** wait for `LOGIN_LOCK_MINUTES`, or reset it in development:

```sql
UPDATE users SET failed_login_count = 0, locked_until = NULL WHERE email = 'ada@example.com';
```

### 6. `429 rate_limited`

**Symptom:** login is refused before the password is checked.

**Cause:** the in-memory login limiter exceeded `LOGIN_RATE_LIMIT_PER_MINUTE`.

**Fix:** wait for `Retry-After`, or restart the dev server. In tests, the limiter is reset between cases.

### 7. `AttributeError: 'SecretStr' object has no attribute ...`

**Symptom:** `pyjwt` or a client rejects the key.

**Cause:** passing `settings.secret_key` (a `SecretStr`) instead of its value.

**Fix:** call `settings.secret_key.get_secret_value()` at the boundary where the key is used, and nowhere else.

### 8. Refresh reuse logs everyone out

**Symptom:** after a retry, both the old and new refresh tokens fail.

**Cause:** this is the intended behavior. Presenting a revoked token revokes the whole family.

**Fix:** make the client store only the latest refresh token and never retry with an old one. If this happens in production, treat it as a possible theft and audit the family.

## Practice

Each exercise has a time box, two hints, and a full solution. Try before opening the hints.

### Exercise 1 — Add API-key authentication (time-box: 25 minutes)

Add an `api_keys` table and allow machine clients to authenticate with `X-API-Key`. Requirements:

- Store only a SHA-256 hash of the key.
- Keys have a name, an optional expiry, and an `is_active` flag.
- An admin endpoint creates a key and returns the raw key **once**.
- A valid key authenticates `GET /api/v1/tasks` as its owner.
- A revoked or expired key returns `401`.

<details><summary>Hint 1 — direction</summary>
Reuse the opaque-token helpers. Add a dependency that checks the header, hashes the value, loads the key row, and returns the owning user. Then make the current-user dependency accept either a Bearer token or an API key.
</details>

<details><summary>Hint 2 — specific approach</summary>
Add `ApiKey(id, user_id, name, key_hash, prefix, is_active, expires_at, created_at)`. Generate `raw, hashed = new_opaque_token()`, store `hashed`, return `raw` once. In `get_current_user`, if `X-API-Key` is present, look it up by hash and check `is_active` and `expires_at`; otherwise fall back to the bearer scheme.
</details>

<details><summary>Full solution</summary>

Model:

```python
# app/models/api_key.py
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ApiKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    prefix: Mapped[str] = mapped_column(String(12), index=True, nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
```

Dependency:

```python
from fastapi import Header

def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DbSession,
    settings: SettingsDep,
    api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> User:
    if api_key:
        row = db.scalar(select(ApiKey).where(ApiKey.key_hash == hash_token(api_key)))
        if row is None or not row.is_active:
            raise UnauthorizedError("Invalid API key")
        if row.expires_at is not None and row.expires_at <= datetime.now(UTC):
            raise UnauthorizedError("Expired API key")
        user = db.get(User, row.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("User is not active")
        return user

    if credentials is None:
        raise UnauthorizedError("Missing bearer token", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = decode_token(credentials.credentials, settings, ACCESS_TOKEN)
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError(
            "Invalid or expired access token", headers={"WWW-Authenticate": "Bearer"}
        ) from exc

    try:
        user_id = UUID(claims["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise UnauthorizedError(
            "Invalid or expired access token", headers={"WWW-Authenticate": "Bearer"}
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User is not active", headers={"WWW-Authenticate": "Bearer"})
    return user
```

Add the imports this solution needs: `datetime`/`UTC`, `jwt`, `select`, `ApiKey`, `hash_token`, `decode_token`, and `ACCESS_TOKEN`.

Admin endpoint. Add the request schema next to the model:

```python
# app/schemas/api_key.py
class ApiKeyCreate(BaseModel):
    user_id: UUID
    name: str = Field(min_length=1, max_length=100)
    expires_at: datetime | None = None
```

```python
@router.post("/admin/api-keys", status_code=201)
def create_api_key(
    payload: ApiKeyCreate,
    db: DbSession,
    admin: AdminUser,
) -> dict[str, str]:
    raw, hashed = new_opaque_token()
    db.add(
        ApiKey(
            user_id=payload.user_id,
            name=payload.name,
            prefix=raw[:8],
            key_hash=hashed,
            expires_at=payload.expires_at,
        )
    )
    db.commit()
    return {"api_key": raw, "prefix": raw[:8]}
```

Migration:

```python
def upgrade() -> None:
    op.create_table(
        "api_keys",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("prefix", sa.String(length=12), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_api_keys_user_id"), "api_keys", ["user_id"])
    op.create_index(op.f("ix_api_keys_prefix"), "api_keys", ["prefix"])
    op.create_index(op.f("ix_api_keys_key_hash"), "api_keys", ["key_hash"], unique=True)


def downgrade() -> None:
    op.drop_table("api_keys")
```

Test that a valid key can list tasks, and that revoking it returns `401`. Never log the raw key. Common wrong turn: storing the raw key or returning it from a list endpoint.
</details>

### Exercise 2 — List and revoke active sessions (time-box: 25 minutes)

Add `GET /api/v1/auth/sessions` and `DELETE /api/v1/auth/sessions/{jti}`.

- A user sees only their own non-revoked, non-expired refresh tokens.
- Revoking one token does not revoke the others.
- Revoking an unknown token returns `404`.
- Both routes require an access token.

<details><summary>Hint 1 — direction</summary>
Query `RefreshToken` by `user_id`, `revoked_at IS NULL`, and `expires_at > now`. Return safe fields only: `jti`, `ip`, `user_agent`, `created_at`, `expires_at`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `CurrentUser` for the owner. For delete, load by `jti` and `user_id`; if missing, raise `NotFoundError`. Set `revoked_at = datetime.now(UTC)` and commit.
</details>

<details><summary>Full solution</summary>

```python
@router.get("/sessions", response_model=list[SessionRead])
def list_sessions(current_user: CurrentUser, db: DbSession) -> list[RefreshToken]:
    now = datetime.now(UTC)
    return list(
        db.scalars(
            select(RefreshToken)
            .where(
                RefreshToken.user_id == current_user.id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
            .order_by(RefreshToken.created_at.desc())
        )
    )


@router.delete("/sessions/{jti}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(jti: str, current_user: CurrentUser, db: DbSession) -> Response:
    token = db.scalar(
        select(RefreshToken).where(
            RefreshToken.jti == jti,
            RefreshToken.user_id == current_user.id,
        )
    )
    if token is None or token.revoked_at is not None:
        raise NotFoundError("Session not found")
    token.revoked_at = datetime.now(UTC)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

`SessionRead` should include `jti`, `ip`, `user_agent`, `created_at`, and `expires_at`; never include `token_hash`:

```python
class SessionRead(BaseModel):
    jti: str
    ip: str | None
    user_agent: str | None
    created_at: datetime
    expires_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

Test that Alice cannot revoke Bob’s session (the `user_id` filter returns `404`).
</details>

### Exercise 3 — Permission-based admin gate (time-box: 15 minutes)

Replace the hard-coded admin check on one route with a reusable `require_permission("users:read")` dependency.

- `admin` has `*`.
- `member` does not have `users:read`.
- The dependency returns `403` for a missing permission.

<details><summary>Hint 1 — direction</summary>
Write a dependency factory that closes over the permission name and returns a function taking `CurrentUser`.
</details>

<details><summary>Hint 2 — specific approach</summary>
Use `has_permission(current_user.role, permission)`. FastAPI can depend on the returned inner function.
</details>

<details><summary>Full solution</summary>

```python
def require_permission(permission: str):
    def dependency(current_user: CurrentUser) -> User:
        if not has_permission(current_user.role, permission):
            raise ForbiddenError(f"Missing permission: {permission}")
        return current_user

    return dependency


@router.get("", response_model=Page[UserRead])
def list_users(
    pagination: PaginationDep,
    db: DbSession,
    _: Annotated[User, Depends(require_permission("users:read"))],
) -> Page[UserRead]:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    users = db.scalars(
        select(User)
        .order_by(User.created_at.desc())
        .limit(pagination.limit)
        .offset(pagination.offset)
    ).all()
    return Page[UserRead](
        items=[UserRead.model_validate(user) for user in users],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
```

Add `"users:read"` to the admin set if you do not rely on `*`. Test both roles. Common wrong turn: checking the permission after the query has already run.
</details>

### Exercise 4 — Admin audit-log query (time-box: 20 minutes)

Add `GET /api/v1/admin/audit-logs` with filters `action`, `outcome`, and `user_id`, plus `limit`/`offset`.

- Admin only.
- Newest first.
- Never return secrets or raw tokens.
- Include a total count.

<details><summary>Hint 1 — direction</summary>
Reuse the `Page` schema and `PaginationDep`. Build a list of conditions, then count and select.
</details>

<details><summary>Hint 2 — specific approach</summary>
Filter `AuditLog.action == action` when provided, `AuditLog.outcome == outcome`, and `AuditLog.user_id == user_id`. Order by `created_at.desc()`.
</details>

<details><summary>Full solution</summary>

```python
@router.get("/admin/audit-logs", response_model=Page[AuditLogRead])
def list_audit_logs(
    pagination: PaginationDep,
    db: DbSession,
    admin: AdminUser,
    action: str | None = None,
    outcome: str | None = None,
    user_id: UUID | None = None,
) -> Page[AuditLogRead]:
    conditions = []
    if action:
        conditions.append(AuditLog.action == action)
    if outcome:
        conditions.append(AuditLog.outcome == outcome)
    if user_id:
        conditions.append(AuditLog.user_id == user_id)

    total = db.scalar(select(func.count()).select_from(AuditLog).where(*conditions)) or 0
    rows = db.scalars(
        select(AuditLog)
        .where(*conditions)
        .order_by(AuditLog.created_at.desc())
        .limit(pagination.limit)
        .offset(pagination.offset)
    ).all()
    return Page[AuditLogRead](
        items=[AuditLogRead.model_validate(row) for row in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
```

`AuditLogRead` should expose `id`, `user_id`, `action`, `outcome`, `ip`, `created_at`, and a **sanitized** detail. Test that a member gets `403` and that the count matches the filters.
</details>

### Exercise 5 — Prove IDOR and mass assignment are closed (time-box: 20 minutes)

Write tests that would fail on an insecure implementation:

1. Alice cannot read Bob’s task (`404`).
2. Alice cannot create a task for Bob (`403`).
3. `PATCH /tasks/{id}` with `{"owner_id": ...}` returns `422`.
4. `PATCH /users/{id}` cannot set `role` or `is_verified` (there is no such route; document why).

<details><summary>Hint 1 — direction</summary>
Use the authenticated `client` fixture, register and verify two members, and swap the `Authorization` header.
</details>

<details><summary>Hint 2 — specific approach</summary>
Create Bob’s task as an admin, then call it as Alice. For mass assignment, assert the `422` from `TaskUpdate` because it uses `extra="forbid"`.
</details>

<details><summary>Full solution</summary>

```python
def test_member_cannot_read_or_reassign_another_users_task(client, outbox):
    register_verified(client, outbox, "alice@example.com")
    register_verified(client, outbox, "bob@example.com")

    alice = login(client, "alice@example.com").json()["access_token"]
    bob = login(client, "bob@example.com").json()["access_token"]
    bob_id = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bob}"}).json()["id"]

    created = client.post(
        "/api/v1/tasks",
        headers={"Authorization": f"Bearer {bob}"},
        json={"owner_id": bob_id, "title": "Bob's task"},
    ).json()

    with bearer(client, alice):
        assert client.get(f"/api/v1/tasks/{created['id']}").status_code == 404
        assert client.post(
            "/api/v1/tasks",
            json={"owner_id": bob_id, "title": "Not mine"},
        ).status_code == 403
        assert client.patch(
            f"/api/v1/tasks/{created['id']}",
            json={"owner_id": bob_id},
        ).status_code == 422
```

The last assertion is `422`, not `403`, because Pydantic rejects the unknown field before authorization runs. That is fine: the field never reaches the model. Add a test that a member cannot change their own `role` through any user-update route.
</details>

## Active recall

Answer with the book closed.

1. Authentication vs authorization in one sentence.
2. Why Argon2 rather than SHA-256 for passwords?
3. What is a salt, and what problem does it solve?
4. What does the `type` claim prevent?
5. Why rotate refresh tokens?
6. What happens when a revoked refresh token is reused?
7. Why store a hash of a refresh token instead of the token?
8. What is the difference between 401, 403, and 404 in this API?
9. What is IDOR, and where is it prevented?
10. Why can a member not widen a list with `?owner_id=`?
11. Which OWASP category covers broken access control?
12. How does SQLAlchemy prevent SQL injection?
13. Why is `SameSite=Strict` useful, and what does it not cover?
14. Why is CORS not CSRF protection?
15. What does `Cache-Control: no-store` protect?
16. Encoding vs hashing vs encryption.
17. What does a KMS add over an environment variable?
18. What should you do first after committing a secret?
19. Name three audit events this chapter records.
20. Run STRIDE on the password-reset flow in four sentences.

## Spaced repetition

| Day | Review |
|---|---|
| Day 1 | Re-read Part A; explain access vs refresh tokens aloud |
| Day 3 | Re-run the auth tests; explain rotation and reuse detection |
| Day 7 | Re-do Exercise 1; draw the login/refresh sequence from memory |
| Day 14 | Re-do Exercise 5; run STRIDE on registration |
| Day 30 | Review Parts C and D; audit a small API you have written |
| Day 60 | Rebuild the auth flow from an empty file, then compare with this chapter |

## Flashcards

| ID | Front | Back |
|---|---|---|
| 08-001 | Authentication vs authorization? | Authentication proves identity; authorization decides what that identity may do. |
| 08-002 | Why hash passwords? | Hashing is one-way; a leak does not reveal the password. Encryption is reversible. |
| 08-003 | What is Argon2? | A slow, memory-hard password hash recommended for password storage. |
| 08-004 | What is a salt? | A unique random value added before hashing so identical passwords produce different hashes. |
| 08-005 | What is a JWT? | A signed, self-contained token carrying claims such as `sub`, `role`, and `exp`. |
| 08-006 | Access vs refresh token? | Access tokens are short-lived and authorize calls; refresh tokens are longer-lived and only mint new access tokens. |
| 08-007 | What is refresh-token rotation? | Replacing the refresh token on every use and revoking the old one. |
| 08-008 | What is reuse detection? | Revoking an entire token family when a revoked refresh token is presented again. |
| 08-009 | Why store token hashes? | A database leak should not hand an attacker usable refresh or action tokens. |
| 08-010 | What does the `type` claim do? | Stops an access token from being accepted as a refresh token, and vice versa. |
| 08-011 | What is RBAC? | Role-based access control: permissions attached to roles such as member or admin. |
| 08-012 | What is IDOR? | Insecure direct object reference: changing an ID to access another user's record. |
| 08-013 | Why return 404 for another user's task? | It avoids confirming that the record exists. |
| 08-014 | What is mass assignment? | Letting a client set fields it should not control, such as `role` or `owner_id`. |
| 08-015 | What is CSRF? | A cross-site request that abuses a logged-in browser's cookies. |
| 08-016 | Why is CORS not CSRF protection? | CORS controls reading responses across origins; it does not stop a form POST. |
| 08-017 | What is SSRF? | Making the server fetch an attacker-chosen URL, often to reach internal services. |
| 08-018 | Encoding vs hashing vs encryption? | Encoding is reversible representation, hashing is one-way, encryption is reversible with a key. |
| 08-019 | What does a KMS provide? | Managed key storage, access control, rotation, and audit for encryption keys. |
| 08-020 | What is STRIDE? | A threat-model checklist: Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege. |

Also exported as `book/revision/08-auth-authorization-security.tsv` (20 cards).

## Quick reference

### Commands

```bash
# RUN IN: Git Bash / WSL2 Bash
uv sync
uv run alembic upgrade head
uv run pytest -q
uv run ruff check app tests
uv run mypy app tests
uv run uvicorn app.main:app --reload
```

### Status codes used here

| Code | Meaning in this API |
|---|---|
| `200` | Success |
| `201` | Created (register, task) |
| `202` | Accepted (forgot-password) |
| `204` | No content (logout, delete) |
| `400` | Bad or expired action token |
| `401` | Missing/invalid token or bad credentials |
| `403` | Authenticated but not allowed |
| `404` | Not found, or hidden from this caller |
| `409` | Duplicate email or idempotency conflict |
| `422` | Validation failed, including mass assignment |
| `423` | Account locked |
| `429` | Rate limited |

### Endpoint security summary

| Route | Auth | Notes |
|---|---|---|
| `/`, `/version`, `/api/v1/health` | public | no PII |
| `/auth/register`, `/auth/verify-email`, `/auth/login`, `/auth/refresh`, `/auth/forgot-password`, `/auth/reset-password` | public | rate limit login; no account enumeration |
| `/auth/me`, `/auth/sessions` | access token | own data only |
| `/auth/mfa/setup`, `/auth/mfa/enable` | access token | own account only; rate limit |
| `/auth/mfa/verify` | short-lived MFA token | verify TOTP or recovery code; rate limit |
| `/auth/oauth/login`, `/auth/oauth/callback` | public | validate state/nonce; allowlisted redirect |
| `/auth/logout` | refresh cookie | idempotent |
| `/users` | admin | list/create |
| `/tasks*` | access token | members own-only; admins any |
| `/jobs/{id}` | access token | own jobs; admins any |

### Security checklist

- [ ] Argon2 passwords; no plaintext or reversible storage.
- [ ] Short access tokens; rotated, revocable refresh tokens.
- [ ] Verification and reset tokens stored as hashes, single-use, expiring.
- [ ] RBAC plus object-level checks on every record.
- [ ] `extra="forbid"` on update models.
- [ ] Login rate limit and lockout with `Retry-After`.
- [ ] Security headers and `Cache-Control: no-store` on auth.
- [ ] `HttpOnly; Secure; SameSite=Strict` cookies in production.
- [ ] No secrets in Git, logs, images, or URLs.
- [ ] TOTP secrets encrypted at rest; each time step is burned once; recovery codes are hashed and single-use.
- [ ] OAuth `state`/`nonce` validated; ID token issuer, audience, and expiry checked; accounts linked by `sub`.
- [ ] `SESSION_SECRET` is strong and `SessionMiddleware` uses `https_only` in production.
- [ ] Audit log for auth and admin actions.
- [ ] Dependency and secret scanning in CI.
- [ ] STRIDE notes for each new feature.

### Environment settings added

| Setting | Default | Purpose |
|---|---|---|
| `JWT_ISSUER` | `task-api` | `iss` claim |
| `JWT_AUDIENCE` | `task-api-users` | `aud` claim |
| `ACCESS_TOKEN_MINUTES` | `15` | access token TTL |
| `REFRESH_TOKEN_DAYS` | `7` | refresh token TTL |
| `EMAIL_TOKEN_MINUTES` | `60` | verification token TTL |
| `PASSWORD_RESET_MINUTES` | `30` | reset token TTL |
| `MAX_LOGIN_ATTEMPTS` | `5` | failures before lockout |
| `LOGIN_LOCK_MINUTES` | `15` | lockout duration |
| `LOGIN_RATE_LIMIT_PER_MINUTE` | `10` | login limiter |
| `SECURE_COOKIES` | `false` | must be true in production |
| `SMTP_HOST` | empty | empty means console outbox |
| `EMAIL_LINKS_BASE_URL` | `http://localhost:8000` | link prefix |
| `OAUTH_CLIENT_ID` | empty | OIDC client id |
| `OAUTH_CLIENT_SECRET` | empty | OIDC client secret |
| `OAUTH_REDIRECT_URI` | `http://localhost:8000/api/v1/auth/oauth/callback` | allowlisted callback |
| `OAUTH_DISCOVERY_URL` | empty | provider OIDC metadata |
| `OAUTH_ISSUER` | provider-specific | exact issuer URL from trusted discovery metadata |
| `SESSION_SECRET` | empty | signs OAuth `state`/`nonce` session cookies; required by `SessionMiddleware` |
| `TOTP_ENCRYPTION_KEY` | empty | Base64URL encoding of a random 32-byte local AES-GCM key; production should use envelope encryption/KMS |

## What just happened

You added the front desk to the Task API:

- Registration creates an unverified account and a hashed, single-use verification token.
- Login verifies Argon2, tracks failures, locks abusive accounts, and issues a short access token plus a rotating refresh cookie.
- Refresh rotation detects theft and revokes the token family.
- Reset and verification tokens are hashed, expiring, and single-use.
- TOTP MFA adds a second factor, replay protection, and single-use recovery codes.
- An OAuth2/OIDC client validates state, nonce, and the ID token before linking an account.
- RBAC gates the admin area; ownership checks gate tasks; list filters cannot be widened.
- Security headers, rate limits, secure cookies, and `no-store` reduce browser and credential attacks.
- Audit rows record the security story; the threat model names what could go wrong next.

The test suite grew from 21 to 39 tests. The live server was verified with a real register → verify → login → me → create task → refresh → reuse-detection flow.

## Next

Chapter 09 upgrades the Task API to `async def`, `AsyncSession`, and `asyncpg`. The security rules do not change; the same dependencies and authorization checks must survive the async conversion. In particular, do not run blocking password hashing or SMTP inside the event loop without a thread pool.

## Resources

| Resource | What it teaches | Why it helps | Difficulty |
|---|---|---|---|
| [OWASP Top 10](https://owasp.org/www-project-top-ten/) | The ten most critical web risks | The canonical checklist this chapter maps to | 🟢 |
| [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) | Verifiable security requirements | A deeper checklist for reviews | 🟡 |
| [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/) | Focused recipes | Password storage, sessions, CSRF, JWT | 🟢 |
| [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/) | FastAPI’s security utilities | Official patterns and examples | 🟢 |
| [PyJWT docs](https://pyjwt.readthedocs.io/) | JWT encode/decode | Claims, algorithms, validation | 🟢 |
| [pwdlib docs](https://frankie567.github.io/pwdlib/) | Modern password hashing | Argon2 and migration | 🟢 |
| [RFC 6749 — OAuth 2.0](https://datatracker.ietf.org/doc/html/rfc6749) | OAuth2 | The spec behind “sign in with …” | 🟡 |
| [RFC 7636 — PKCE](https://datatracker.ietf.org/doc/html/rfc7636) | Proof Key for Code Exchange | Protects public OAuth clients | 🟡 |
| [RFC 6238 — TOTP](https://datatracker.ietf.org/doc/html/rfc6238) | Time-based one-time passwords | How authenticator apps work | 🟡 |
| [NIST SP 800-63B](https://pages.nist.gov/800-63-3/sp800-63b.html) | Digital identity guidance | Password and MFA policy | 🟡 |
| [STRIDE](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats) | Threat modeling | A practical checklist | 🟢 |
| [pip-audit](https://pypi.org/project/pip-audit/) | Dependency scanning | Find known vulnerabilities | 🟢 |
| [MDN — Secure cookies](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies) | Cookie attributes | `HttpOnly`, `Secure`, `SameSite` | 🟢 |
| [MDN — CSP](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP) | Content Security Policy | Reducing XSS impact | 🟡 |
| [Have I Been Pwned](https://haveibeenpwned.com/Passwords) | Breached-password checks | Block known-compromised passwords | 🟡 |

> **Live verification (2026-12-03):** Mailpit SMTP delivery and token verification, `pip-audit` (`No known vulnerabilities found`), a local HashiCorp Vault dev server (`kv put`/`kv get`), the bcrypt → Argon2 lazy upgrade (`tests/test_security.py`), and the JWT/refresh/RBAC/lockout/reset/audit flow. **Still not run:** Dependabot and a cloud KMS (no AWS/GCP/Azure credentials or CLI in this environment); the local Vault path is the verified secrets-manager substitute.
