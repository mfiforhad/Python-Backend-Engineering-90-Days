# 08.3 — MFA, Re-authentication, and OIDC

Add TOTP MFA, sensitive-action re-authentication, and an OAuth2/OIDC client integration with secure state handling.

### A.8 Sessions, JWT, API keys, OAuth2, and MFA

There is no single “best” authentication. Pick by client and threat model:

| Mechanism | Best for | Strength | Watch out for |
|---|---|---|---|
| **Server session + cookie** | Server-rendered web apps | Easy revocation, small cookie | CSRF, session store scaling |
| **JWT access + refresh** | APIs and SPAs | Stateless access, mobile-friendly | Revocation needs refresh state; XSS if stored in `localStorage` |
| **API key** | Machine-to-machine | Simple, easy rotation per client | Long-lived; never ship in a browser |
| **OAuth2 / OIDC** | “Sign in with Google/GitHub” | Delegated identity, scopes | Redirect validation, PKCE, token storage |
| **Passkeys / WebAuthn** | Phishing-resistant login | No shared secret to steal | Recovery flows, browser support |

**OAuth2 and OIDC awareness.** In the authorization-code flow, the browser is redirected to the provider, the provider returns a short-lived code, and your backend exchanges it for tokens. Public clients must use **PKCE** so an intercepted code cannot be redeemed. OIDC adds an ID token (a JWT) that describes the user. Do not implement your own provider; use a library and validate `state`, `nonce`, redirect URIs, and scopes.

**TOTP and MFA awareness.** A time-based one-time password is `HMAC-SHA1(secret, floor(unix_time / 30))` encoded as six digits. The server stores the shared secret (encrypted), accepts the current and adjacent windows, and burns each code. MFA should include recovery codes and rate limiting; a second factor that can be brute-forced is not a factor. Libraries such as `pyotp` implement TOTP. Passkeys are stronger because they are bound to the origin and resist phishing.

**API keys** are covered as an exercise. The pattern is: store only a hash, prefix the key so it can be found (`tk_live_...`), allow per-key scopes and expiry, show the raw key once, and rotate it.

### A.9 TOTP MFA lab

A second factor must be something the user has, not another password. TOTP is the simplest interoperable option: an authenticator app stores a shared secret and derives a six-digit code every 30 seconds. This lab enforces three separate one-use rules: the TOTP time step, the recovery code, and the five-minute password-authenticated MFA challenge.

Add the library:

RUN IN: Git Bash (from `task-api`)

```bash
uv add pyotp cryptography
```

`EXPECTED:` `pyotp` in `pyproject.toml` and `uv.lock`.

Add the schema with a migration:

`FILE: alembic/versions/<new>_add_totp_mfa.py`

```python
def upgrade() -> None:
    op.add_column("users", sa.Column("totp_secret_ciphertext", sa.Text(), nullable=True))
    op.add_column(
        "users",
        sa.Column("totp_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users",
        sa.Column("totp_last_used_step", sa.Integer(), nullable=True),
    )
    op.create_table(
        "mfa_recovery_codes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code_hash", sa.Text(), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_mfa_recovery_codes_user_id", "mfa_recovery_codes", ["user_id"])
    op.create_table(
        "mfa_challenges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_jti", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_mfa_challenges_user_id", "mfa_challenges", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_mfa_challenges_user_id", table_name="mfa_challenges")
    op.drop_table("mfa_challenges")
    op.drop_index("ix_mfa_recovery_codes_user_id", table_name="mfa_recovery_codes")
    op.drop_table("mfa_recovery_codes")
    op.drop_column("users", "totp_last_used_step")
    op.drop_column("users", "totp_enabled")
    op.drop_column("users", "totp_secret_ciphertext")
```

Add the matching mapped attributes to `User` (`totp_secret_ciphertext`, `totp_enabled`, `totp_last_used_step`) and `MfaRecoveryCode` and `MfaChallenge` models for the new tables. The challenge table makes the short-lived MFA token one-use as well as making each TOTP step/recovery code one-use.

The TOTP seed is a long-lived authentication secret. `SecretStr` only masks a value in representations; it does **not** encrypt a database column or protect a database dump. This lab encrypts the seed before persistence with AES-256-GCM and stores a versioned `v1` envelope containing nonce+ciphertext. Generate a random 32-byte key for local practice, Base64URL-encode it into `TOTP_ENCRYPTION_KEY`, and keep it outside the database. Production should use envelope encryption (a data-encryption key protected by KMS), restrict decrypt permission to the auth service, maintain a key-version registry, rotate keys, and re-encrypt existing values. The KMS integration is a design step, not a verified live integration. Never log the seed, key, ciphertext, or provisioning URI.

Generate a local development key (do not commit the output):

```bash
python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
```

Add `totp_encryption_key: SecretStr` to `Settings`, loaded from `TOTP_ENCRYPTION_KEY`. The helper's `v1.` prefix is an explicit format/key-version boundary; a production rotation adds a `v2` key and decrypts each envelope with the matching version before re-encrypting it.

`FILE: app/services/totp.py`

```python
import base64
import os
import secrets
from datetime import datetime, timezone

import pyotp
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import SecretStr

from app.models.user import User


def _totp_key(key_setting: SecretStr) -> bytes:
    encoded = key_setting.get_secret_value()
    key = base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
    if len(key) != 32:
        raise ValueError("TOTP_ENCRYPTION_KEY must decode to exactly 32 bytes")
    return key


def encrypt_totp_secret(secret: str, key_setting: SecretStr) -> str:
    key = _totp_key(key_setting)
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, secret.encode("utf-8"), b"task-api:totp:v1")
    return "v1." + base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii").rstrip("=")


def decrypt_totp_secret(envelope: str, key_setting: SecretStr) -> str:
    version, encoded = envelope.split(".", maxsplit=1)
    if version != "v1":
        raise ValueError("Unsupported TOTP encryption key version")
    raw = base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True)
    if len(raw) <= 12:
        raise ValueError("Invalid encrypted TOTP secret")
    nonce, ciphertext = raw[:12], raw[12:]
    plaintext = AESGCM(_totp_key(key_setting)).decrypt(nonce, ciphertext, b"task-api:totp:v1")
    return plaintext.decode("utf-8")


def new_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(user: User, secret: str, issuer: str = "Task API") -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=issuer)


def matching_step(secret: str, code: str) -> int | None:
    """Return the 30-second time step the code belongs to, or None."""
    totp = pyotp.TOTP(secret)
    current = int(datetime.now(timezone.utc).timestamp() // 30)
    for step in (current - 1, current, current + 1):
        if totp.at(step * 30) == code:
            return step
    return None


def new_recovery_codes(count: int = 10) -> list[str]:
    return [secrets.token_urlsafe(8) for _ in range(count)]
```

The replay check must compare the **submitted code's** step, not the current time. `matching_step` returns that step; store it in `users.totp_last_used_step` and reject any step that is not greater than the stored one.

Request schema:

`FILE: app/schemas/mfa.py`

```python
from pydantic import BaseModel, Field


class MfaVerify(BaseModel):
    mfa_token: str = Field(min_length=20, max_length=4096)
    code: str = Field(min_length=6, max_length=64)


class MfaEnable(BaseModel):
    code: str = Field(min_length=6, max_length=6)


```

Create `app/models/mfa.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MfaRecoveryCode(Base):
    __tablename__ = "mfa_recovery_codes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MfaChallenge(Base):
    __tablename__ = "mfa_challenges"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_jti: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
```

The matching `User` fields are nullable `totp_secret_ciphertext`, non-null `totp_enabled` defaulting to false, and nullable `totp_last_used_step`.

Minimal endpoints:

`FILE: app/api/routes/mfa.py`

```python
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, Response, status
from sqlalchemy import delete, func, or_, select, update

from app.api.deps import DbSession, RecentReauthenticatedUser, SettingsDep
from app.api.v1.auth import _set_refresh_cookie, _token_response, login_limiter
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, hash_token, verify_password
from app.models.mfa import MfaChallenge, MfaRecoveryCode
from app.models.token import RefreshToken
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.schemas.mfa import MfaEnable, MfaVerify
from app.services.audit import record_audit
from app.services.totp import (
    decrypt_totp_secret,
    encrypt_totp_secret,
    matching_step,
    new_recovery_codes,
    new_secret,
    provisioning_uri,
)

router = APIRouter(prefix="/api/v1/auth/mfa", tags=["auth"])
mfa_limiter = login_limiter  # separate key namespace; replace with shared Redis in multi-worker deployments


def _consume_recovery_code(db: DbSession, user: User, code: str) -> bool:
    # Hash verification is intentionally done in Python. Consumption is a
    # separate conditional UPDATE, so concurrent requests cannot both win.
    rows = db.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.user_id == user.id,
            MfaRecoveryCode.used_at.is_(None),
        )
    ).all()
    for row in rows:
        if verify_password(code, row.code_hash):
            consumed_id = db.scalar(
                update(MfaRecoveryCode)
                .where(
                    MfaRecoveryCode.id == row.id,
                    MfaRecoveryCode.user_id == user.id,
                    MfaRecoveryCode.used_at.is_(None),
                )
                .values(used_at=func.now())
                .returning(MfaRecoveryCode.id)
            )
            return consumed_id is not None
    return False


@router.post("/setup")
def setup(current_user: RecentReauthenticatedUser, db: DbSession, settings: SettingsDep):
    if current_user.totp_enabled:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="MFA already enabled")
    secret = new_secret()
    current_user.totp_secret_ciphertext = encrypt_totp_secret(secret, settings.totp_encryption_key)
    current_user.totp_enabled = False
    current_user.totp_last_used_step = None
    db.commit()
    return {"otpauth_url": provisioning_uri(current_user, secret)}


@router.post("/enable")
def enable(payload: MfaEnable, request: Request, current_user: RecentReauthenticatedUser, db: DbSession, settings: SettingsDep):
    ip = request.client.host if request.client else "unknown"
    retry_after = mfa_limiter.hit(f"mfa-enable:{ip}:{current_user.id}", settings.totp_rate_limit_per_minute, window_seconds=60)
    if retry_after is not None:
        raise HTTPException(status_code=429, detail="Too many MFA enrollment attempts.", headers={"Retry-After": str(retry_after)})
    secret = (
        decrypt_totp_secret(current_user.totp_secret_ciphertext, settings.totp_encryption_key)
        if current_user.totp_secret_ciphertext else None
    )
    step = matching_step(secret, payload.code) if secret else None
    if step is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid code")
    # Enrollment consumes the first step too; use the same atomic compare-and-set.
    enabled_id = db.scalar(
        update(User)
        .where(
            User.id == current_user.id,
            User.totp_enabled.is_(False),
            User.totp_secret_ciphertext == current_user.totp_secret_ciphertext,
            or_(User.totp_last_used_step.is_(None), User.totp_last_used_step < step),
        )
        .values(totp_enabled=True, totp_last_used_step=step)
        .returning(User.id)
    )
    if enabled_id is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="MFA enrollment changed; start setup again")
    raw_codes = new_recovery_codes()
    db.execute(delete(MfaRecoveryCode).where(MfaRecoveryCode.user_id == current_user.id))
    db.add_all(
        [MfaRecoveryCode(user_id=current_user.id, code_hash=hash_password(c)) for c in raw_codes]
    )
    db.commit()
    return {"enabled": True, "recovery_codes": raw_codes}


@router.post("/verify", response_model=TokenResponse)
def verify(payload: MfaVerify, request: Request, response: Response, db: DbSession, settings: SettingsDep):
    ip = request.client.host if request.client else "unknown"
    retry_after = mfa_limiter.hit(f"mfa:ip:{ip}", settings.totp_rate_limit_per_minute * 3, window_seconds=60)
    if retry_after is not None:
        raise HTTPException(status_code=429, detail="Too many MFA attempts. Try again later.", headers={"Retry-After": str(retry_after)})
    claims = decode_token(payload.mfa_token, settings, "mfa")
    user_retry_after = mfa_limiter.hit("mfa:user:" + claims["sub"], settings.totp_rate_limit_per_minute, window_seconds=60)
    if user_retry_after is not None:
        raise HTTPException(status_code=429, detail="Too many MFA attempts. Try again later.", headers={"Retry-After": str(user_retry_after)})
    user = db.get(User, claims["sub"])
    if user is None or not user.is_active or not user.is_verified or not user.totp_enabled or not user.totp_secret_ciphertext:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="MFA not enabled")

    secret = decrypt_totp_secret(user.totp_secret_ciphertext, settings.totp_encryption_key)
    step = matching_step(secret, payload.code)
    if step is not None:
        # Atomic compare-and-set: only one concurrent request can consume a step.
        accepted = db.scalar(
            update(User)
            .where(
                User.id == user.id,
                or_(
                    User.totp_last_used_step.is_(None),
                    User.totp_last_used_step < step,
                ),
            )
            .values(totp_last_used_step=step)
            .returning(User.id)
        )
        if accepted is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or reused code")
    elif not _consume_recovery_code(db, user, payload.code):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or reused code")

    # Consume the short-lived password-authenticated challenge in the SAME
    # transaction as the factor and refresh-token writes. Concurrent reuse
    # therefore has exactly one committed winner.
    challenge_id = db.scalar(
        update(MfaChallenge)
        .where(
            MfaChallenge.token_jti == claims["jti"],
            MfaChallenge.user_id == user.id,
            MfaChallenge.consumed_at.is_(None),
            MfaChallenge.expires_at > func.now(),
        )
        .values(consumed_at=func.now())
        .returning(MfaChallenge.id)
    )
    if challenge_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="MFA challenge expired or already used")

    user.failed_login_count = 0
    user.locked_until = None
    access_token, expires_at = create_access_token(str(user.id), user.role, settings)
    refresh_token, refresh_jti, refresh_expires = create_refresh_token(str(user.id), settings)
    db.add(RefreshToken(user_id=user.id, jti=refresh_jti, token_hash=hash_token(refresh_token), family_id=refresh_jti, expires_at=refresh_expires, ip=request.client.host if request.client else None, user_agent=(request.headers.get("user-agent") or "")[:255] or None))
    record_audit(db, action="auth.login", outcome="success_mfa", user_id=user.id, request=request)
    db.commit()
    _set_refresh_cookie(response, refresh_token, settings)
    return _token_response(user, access_token, settings)
```

### Recent password/MFA re-authentication for sensitive account changes

The OAuth account-link endpoint must not trust an old access token as proof of recent control. Add a short-lived re-authentication endpoint. It verifies the current password and, if MFA is enabled, consumes a fresh TOTP step or one recovery code before setting a five-minute session timestamp.

Request schema in `app/schemas/auth.py`:

```python
class ReauthenticateRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    mfa_code: str | None = Field(default=None, min_length=6, max_length=64)
```

Endpoint in `app/api/v1/auth.py`:

```python
from datetime import UTC, datetime

from fastapi import HTTPException, Request
from sqlalchemy import func, or_, select, update

from app.api.deps import CurrentUser, DbSession, SettingsDep
from app.core.exceptions import TooManyRequestsError, UnauthorizedError
from app.core.security import verify_password
from app.models.mfa import MfaRecoveryCode
from app.models.user import User
from app.services.audit import record_audit
from app.services.totp import decrypt_totp_secret, matching_step


@router.post("/reauthenticate")
def reauthenticate(
    payload: ReauthenticateRequest,
    request: Request,
    current_user: CurrentUser,
    db: DbSession,
    settings: SettingsDep,
):
    ip = request.client.host if request.client else "unknown"
    for key, limit in (
        (f"reauth:ip:{ip}", settings.login_rate_limit_per_minute),
        (f"reauth:user:{current_user.id}", settings.totp_rate_limit_per_minute),
    ):
        retry_after = login_limiter.hit(key, limit, window_seconds=60)
        if retry_after is not None:
            raise TooManyRequestsError(
                "Too many re-authentication attempts.",
                headers={"Retry-After": str(retry_after)},
            )

    if not current_user.is_active or not verify_password(payload.password, current_user.hashed_password):
        raise UnauthorizedError("Re-authentication failed")

    if current_user.totp_enabled:
        if not payload.mfa_code or not current_user.totp_secret_ciphertext:
            raise UnauthorizedError("A current MFA code is required")
        secret = decrypt_totp_secret(current_user.totp_secret_ciphertext, settings.totp_encryption_key)
        step = matching_step(secret, payload.mfa_code)
        if step is not None:
            consumed = db.scalar(
                update(User)
                .where(
                    User.id == current_user.id,
                    or_(
                        User.totp_last_used_step.is_(None),
                        User.totp_last_used_step < step,
                    ),
                )
                .values(totp_last_used_step=step)
                .returning(User.id)
            )
            if consumed is None:
                raise UnauthorizedError("MFA code was already used")
        else:
            recovery_rows = db.scalars(
                select(MfaRecoveryCode).where(
                    MfaRecoveryCode.user_id == current_user.id,
                    MfaRecoveryCode.used_at.is_(None),
                )
            ).all()
            recovery_id = None
            for row in recovery_rows:
                if verify_password(payload.mfa_code, row.code_hash):
                    recovery_id = db.scalar(
                        update(MfaRecoveryCode)
                        .where(
                            MfaRecoveryCode.id == row.id,
                            MfaRecoveryCode.user_id == current_user.id,
                            MfaRecoveryCode.used_at.is_(None),
                        )
                        .values(used_at=func.now())
                        .returning(MfaRecoveryCode.id)
                    )
                    break
            if recovery_id is None:
                raise UnauthorizedError("MFA code is invalid or already used")
    elif payload.mfa_code is not None:
        raise HTTPException(status_code=400, detail="MFA is not enabled for this account")

    record_audit(db, action="auth.reauthenticate", outcome="success", user_id=current_user.id, request=request)
    db.commit()
    request.session["reauthenticated_at"] = int(datetime.now(UTC).timestamp())
    return {"reauthenticated": True, "expires_in": 300}
```

Only this successful password-plus-MFA path (or password-only path for accounts without MFA) may set `reauthenticated_at`. The OAuth linking dependency checks that timestamp and expires it after five minutes. Clear it on logout and after successful linking.


Login flow:

1. Verify the password.
2. If `totp_enabled`, return `{"mfa_required": true, "mfa_token": "..."}` instead of access tokens. The `mfa_token` is a short-lived JWT with `type: "mfa"` and a 5-minute expiry; only `/mfa/verify` accepts it.
3. The client posts the TOTP code (or a recovery code) and the `mfa_token` to `/api/v1/auth/mfa/verify`.
4. Only then issue access and refresh tokens.

Recovery codes:

- Generate at least 10, show them once, store only a hash.
- Mark a code used in the same transaction that accepts it.
- Invalidate all recovery codes when MFA is disabled or the secret is rotated.
- Rate-limit verification attempts per user and per IP.

The PostgreSQL 19 atomicity fixture is in `sql/08-mfa-atomicity.sql`, with concurrent database tests in `tests/test_mfa_atomicity.py`. The `security-atomicity` workflow runs these tests on every push and pull request. This proves the conditional SQL update semantics; it does not replace FastAPI-level tests for JWT validation, rate limits, cookie issuance, recovery-code hashing, or the re-authentication endpoint.

Tests to add:

- A valid current code enables MFA. Concurrent requests using the same step result in exactly one successful conditional update.
- A code from two windows ago is rejected.
- Reusing the same code, including two concurrent requests, is rejected after the first atomic step update.
- A recovery code works once; a conditional `UPDATE ... WHERE used_at IS NULL RETURNING id` allows only one concurrent consumer.
- A user without MFA cannot call `/api/v1/auth/mfa/verify` successfully.

> **If you cannot run an authenticator app:** use `pyotp.TOTP(secret).now()` in a test to generate the current code. Do not weaken the verification window to make a test pass.

### A.10 OAuth2/OIDC client integration (guided)

Use a library; do not implement the provider. This lab uses an **OIDC** provider (Google, Okta, or Auth0) because the code validates an ID token and `email_verified`. GitHub is OAuth2-only — it has no OIDC discovery document, ID token, or nonce — so treat it as a separate OAuth2 variant and skip the ID-token checks. If you have no provider credentials, complete the mocked test path and record the live run as waived.

Add the client. Authlib's Starlette integration keeps `state` and `nonce` in `request.session`, so it also needs `SessionMiddleware` and `itsdangerous`:

RUN IN: Git Bash (from `task-api`)

```bash
uv add authlib itsdangerous
```

Add these fields to `Settings`:

```dotenv
TOTP_ENCRYPTION_KEY=BASE64URL_ENCODED_32_BYTE_RANDOM_KEY
SESSION_SECRET=replace-with-a-random-secret-of-at-least-32-characters
OAUTH_CLIENT_ID=
OAUTH_CLIENT_SECRET=
OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/auth/oauth/callback
OAUTH_DISCOVERY_URL=https://accounts.google.com/.well-known/openid-configuration
OAUTH_ISSUER=https://accounts.google.com
```

Add the session middleware where the app is created (chapter 07's app factory):

```python
from starlette.middleware.sessions import SessionMiddleware

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret.get_secret_value(),
    https_only=settings.secure_cookies,  # False only for local HTTP
    same_site="lax",
    max_age=300,
)
```

Store the OIDC issuer and subject as a pair. A subject is only unique within its issuer:

```python
def upgrade() -> None:
    op.add_column("users", sa.Column("oauth_issuer", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("oauth_subject", sa.Text(), nullable=True))
    op.create_unique_constraint(
        "uq_users_oauth_identity", "users", ["oauth_issuer", "oauth_subject"]
    )
```

Add nullable `oauth_issuer` and `oauth_subject` columns and the same composite unique constraint to `User`. Do not backfill an issuer by guessing. The User model also needs nullable `totp_secret_ciphertext: Mapped[str | None]`, `oauth_issuer: Mapped[str | None]`, and `oauth_subject: Mapped[str | None]` attributes; `Settings` needs `totp_encryption_key: SecretStr` and `oauth_issuer: str`.

Routes and account linking:

Register the provider in the application factory so secrets come from the same validated Settings object used by the rest of the app:

```python
from datetime import UTC, datetime
from typing import Annotated

from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.api.deps import RecentReauthenticatedUser, SettingsDep
from app.core.config import Settings
from app.core.security import create_access_token, hash_password
from app.models.user import User

def configure_oauth(settings: Settings) -> OAuth:
    if not all((settings.oauth_client_id, settings.oauth_client_secret, settings.oauth_discovery_url, settings.oauth_redirect_uri, settings.oauth_issuer)):
        raise RuntimeError("OIDC client settings are incomplete")
    assert settings.oauth_client_id is not None
    assert settings.oauth_client_secret is not None
    assert settings.oauth_discovery_url is not None
    assert settings.oauth_redirect_uri is not None
    assert settings.oauth_issuer is not None
    client = OAuth()
    client.register(
        name="provider",
        client_id=settings.oauth_client_id,
        client_secret=settings.oauth_client_secret.get_secret_value(),
        server_metadata_url=str(settings.oauth_discovery_url),
        client_kwargs={"scope": "openid email profile"},
    )
    return client

app.state.oauth = configure_oauth(settings)
oauth_router = APIRouter(prefix="/api/v1/auth/oauth", tags=["auth", "oauth"])


@oauth_router.get("/login")
async def oauth_login(request: Request, settings: SettingsDep):
    if settings.oauth_redirect_uri is None:
        raise HTTPException(status_code=503, detail="OIDC is not configured")
    return await request.app.state.oauth.provider.authorize_redirect(
        request, str(settings.oauth_redirect_uri)
    )


@oauth_router.post("/link")
async def oauth_link_start(
    request: Request,
    current_user: RecentReauthenticatedUser,
    settings: SettingsDep,
):
    # This dependency must require a password/MFA re-authentication within
    # the last five minutes, not merely an old access token.
    request.session["oauth_link_user_id"] = str(current_user.id)
    request.session["oauth_link_started_at"] = int(datetime.now(UTC).timestamp())
    if settings.oauth_redirect_uri is None:
        raise HTTPException(status_code=503, detail="OIDC is not configured")
    return await request.app.state.oauth.provider.authorize_redirect(
        request, str(settings.oauth_redirect_uri)
    )


@oauth_router.get("/callback")
async def oauth_callback(request: Request, settings: SettingsDep):
    token = await request.app.state.oauth.provider.authorize_access_token(request)
    userinfo = token["userinfo"]  # Authlib validates state, nonce, signature, audience and expiry.
    issuer = settings.oauth_issuer
    if not issuer or userinfo.get("iss") != issuer or not userinfo.get("sub"):
        raise HTTPException(status_code=401, detail="Unexpected or incomplete OIDC identity")

    link_user_id = request.session.pop("oauth_link_user_id", None)
    link_started_at = request.session.pop("oauth_link_started_at", None)
    if link_user_id:
        now = int(datetime.now(UTC).timestamp())
        if link_started_at is None or now - int(link_started_at) > 300:
            raise HTTPException(status_code=401, detail="Account-link authorization expired")

    # A synchronous Session is created, used and closed in one worker thread.
    result = await run_in_threadpool(
        link_or_create_user_with_factory,
        request.app.state.session_factory,
        settings,
        issuer,
        userinfo,
        link_user_id,
    )
    if link_user_id:
        request.session.pop("reauthenticated_at", None)
    return result


# Include oauth_router separately from the MFA router.
```

Implement the helper in a synchronous service module:

```python
import secrets

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError


def link_or_create_user(
    db: Session,
    settings: Settings,
    issuer: str,
    userinfo: dict,
    link_user_id: str | None = None,
) -> dict:
    subject = userinfo["sub"]
    linked = db.scalar(
        select(User).where(User.oauth_issuer == issuer, User.oauth_subject == subject)
    )

    if link_user_id is not None:
        target = db.get(User, link_user_id)
        if target is None or not target.is_active:
            raise HTTPException(status_code=401, detail="Account is not available")
        if linked is not None and linked.id != target.id:
            raise HTTPException(status_code=409, detail="Provider identity belongs to another account")
        if target.oauth_issuer is not None and (target.oauth_issuer != issuer or target.oauth_subject != subject):
            raise HTTPException(status_code=409, detail="This starter model supports one provider identity per user")
        if linked is None:
            target.oauth_issuer = issuer
            target.oauth_subject = subject
            db.commit()
        return {"linked": True}

    if linked is not None and (not linked.is_active or not linked.is_verified):
        raise HTTPException(status_code=401, detail="Account is not available")

    if linked is None:
        email = userinfo.get("email")
        if not email or not userinfo.get("email_verified"):
            raise HTTPException(status_code=400, detail="Verified provider email is required for a new account")
        email_owner = db.scalar(select(User).where(func.lower(User.email) == email.lower()))
        if email_owner is not None:
            raise HTTPException(
                status_code=409,
                detail="Account exists; sign in first and use the authenticated account-linking flow",
            )
        linked = User(
            email=email,
            display_name=userinfo.get("name") or email.split("@", maxsplit=1)[0],
            hashed_password=hash_password(secrets.token_urlsafe(48)),
            oauth_issuer=issuer,
            oauth_subject=subject,
            is_active=True,
            is_verified=True,
        )
        db.add(linked)
        db.flush()

    access_token, _ = create_access_token(str(linked.id), linked.role, settings)
    db.commit()
    return {"access_token": access_token, "token_type": "bearer"}


def link_or_create_user_with_factory(
    factory, settings: Settings, issuer: str, userinfo: dict, link_user_id: str | None
) -> dict:
    db = factory()
    try:
        return link_or_create_user(db, settings, issuer, userinfo, link_user_id)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Provider identity or email is already registered") from None
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
```

The random password hash on a new OIDC-only account is not disclosed and cannot be used for password login. A user who later wants password login must use the normal password-setup flow. The unique constraint on (oauth_issuer, oauth_subject) remains the final concurrency guard.

The `User` model must map nullable `totp_secret_ciphertext`, `oauth_issuer`, and `oauth_subject` fields, plus the composite OAuth unique constraint shown in the migration. `Settings` must expose `totp_encryption_key: SecretStr` and `oauth_issuer: str`. `Settings.oauth_issuer` must match the issuer from the trusted discovery document. The callback compares the validated ID-token issuer to that configured value before using the `(issuer, sub)` pair.

The recent-reauthentication dependency must reject a missing, malformed, or expired session timestamp. The password re-authentication endpoint sets this timestamp only after verifying the password and, when MFA is enabled, successfully consuming a fresh MFA factor:

```python
def require_recent_reauthentication(
    request: Request,
    current_user: CurrentUser,
) -> User:
    authenticated_at = request.session.get("reauthenticated_at")
    now = int(datetime.now(UTC).timestamp())
    if not isinstance(authenticated_at, int) or now < authenticated_at or now - authenticated_at > 300:
        raise HTTPException(status_code=403, detail="Recent re-authentication required")
    return current_user


RecentReauthenticatedUser = Annotated[
    User, Depends(require_recent_reauthentication)
]
```

Clear the timestamp on logout and after a successful account link. Never set it merely because an access token was presented.

Rules:

- Validate `state` and `nonce`; Authlib stores them in `request.session` and checks them during the callback, which is why `SessionMiddleware` and a stable `SESSION_SECRET` are required.
- Use PKCE for public clients. The authorization-code flow without PKCE is not enough for SPAs and mobile apps.
- Validate the ID token signature, issuer, audience, expiry, and `email_verified`.
- Identify a provider account by `(issuer, sub)`, not by email. Link an existing local account only after the user has authenticated to that account and explicitly confirmed linking.
- Include both `oauth_router` and the MFA router separately in the application router. The OAuth callback uses a synchronous DB helper in a worker thread; do not execute blocking SQLAlchemy calls on the event loop.
- Store provider tokens only if you need them; encrypt them at rest and scope them minimally.
- Never accept a redirect URI from the request. Allowlist it in configuration.

Mocked test path:

```python
def test_existing_local_email_is_not_silently_linked(db, settings):
    existing = User(
        email="existing@example.com",
        display_name="Ada",
        hashed_password=hash_password("local-password-123"),
        is_verified=True,
    )
    db.add(existing)
    db.commit()

    with pytest.raises(HTTPException) as exc:
        link_or_create_user(
            db, settings, settings.oauth_issuer,
            {"sub": "provider-user-1", "email": "existing@example.com", "email_verified": True},
        )
    assert exc.value.status_code == 409
    db.refresh(existing)
    assert existing.oauth_issuer is None
    assert existing.oauth_subject is None


def test_provider_identity_cannot_be_linked_to_two_users(db, settings, user, other_user):
    user.oauth_issuer = settings.oauth_issuer
    user.oauth_subject = "provider-subject-1"
    db.commit()

    with pytest.raises(HTTPException) as exc:
        link_or_create_user(
            db, settings, settings.oauth_issuer,
            {"sub": "provider-subject-1"},
            link_user_id=str(other_user.id),
        )
    assert exc.value.status_code == 409


def test_oauth_only_account_is_created_with_verified_email(db, settings):
    result = link_or_create_user(
        db, settings, settings.oauth_issuer,
        {"sub": "provider-subject-2", "email": "new@example.com", "email_verified": True},
    )
    user = db.scalar(select(User).where(User.oauth_subject == "provider-subject-2"))
    assert result["token_type"] == "bearer"
    assert user is not None and user.is_verified and user.is_active


def test_unverified_provider_email_cannot_create_account(db, settings):
    with pytest.raises(HTTPException) as exc:
        link_or_create_user(
            db, settings, settings.oauth_issuer,
            {"sub": "provider-subject-3", "email": "new@example.com", "email_verified": False},
        )
    assert exc.value.status_code == 400
```

`EXPECTED:` an email collision returns `409` without attaching the provider identity; a provider subject already bound to another user returns `409`; new accounts require a verified provider email; an unverified email returns `400`. Also test the callback with Authlib's state/nonce session populated and with missing/mismatched state (both rejected). Test `/oauth/link` without a fresh re-authentication timestamp (403), with a valid timestamp (redirect), and with a provider identity owned by a different account (409).
Record the live provider run separately. If credentials are unavailable, write: “OAuth2/OIDC live provider run waived; mocked callback test passed.”

### Checkpoint A

- [ ] `POST /auth/register` creates an unverified user and logs a verification link.
- [ ] Login before verification returns `403`.
- [ ] A valid verification token works once; a second use returns `400`.
- [ ] Login returns an access token and sets an `HttpOnly` refresh cookie.
- [ ] `GET /auth/me` works with `Authorization: Bearer ...`.
- [ ] Refreshing rotates the cookie; reusing the old token returns `401` and revokes the family.
- [ ] Five bad passwords lock the account; a sixth attempt returns `423`.
- [ ] MFA setup returns a provisioning URI; enabling requires a valid TOTP code.
- [ ] A reused TOTP code is rejected, and recovery codes work once.
- [ ] The OAuth2/OIDC callback validates `state` and `nonce`; the mocked callback test passes, or the live run is explicitly waived.

### Active recall — Part A

**Basic (5)**
1. Why is a password hash better than encryption for storing passwords?
2. What is the difference between an access token and a refresh token?
3. Why does the access token include a `type` claim?
4. What problem does refresh-token rotation solve?
5. Why does the login handler verify a dummy hash when the email is unknown?

**Conceptual (5)**
6. Why is the refresh token stored in an `HttpOnly` cookie rather than `localStorage`?
7. What does `WWW-Authenticate: Bearer` tell the client?
8. When would you choose a server session over a JWT?
9. What does PKCE protect in an OAuth2 flow?
10. Why is TOTP alone not enough without rate limiting and recovery codes?

**Coding (3)**
11. Write the Argon2 verify function and explain why it catches `PwdlibError`.
12. Write the JWT claims dictionary for an access token; include `sub`, `type`, `jti`, `iat`, `exp`, `iss`, and `aud`.
13. Write the cookie call for a refresh token: `HttpOnly`, `SameSite=Strict`, scoped path, and a `Secure` switch.

**Real-world scenario (2)**
14. A refresh token is stolen and replayed after the legitimate client rotated it. What does the API return, and what happens to every session in that family?
15. An attacker measures login response times for known and unknown emails. Which code path leaks, and how does the dummy hash reduce it?

**Explain it to a child (1)**
16. How would you explain a password hash to a 10-year-old?

### Production considerations — Part A

- Keep access tokens short (5–15 minutes) and refresh tokens bounded (days, not months).
- Store only hashes of refresh and action tokens; a database leak should not hand out sessions.
- Rotate `SECRET_KEY` with a key id (`kid`) and an overlap window; changing it invalidates every JWT.
- Use a shared store (Redis) for rate limits and lockouts across workers; the in-memory limiter is per process.
- Lockouts are a denial-of-service lever: prefer exponential backoff plus CAPTCHA and alerting over permanent lockouts.
- Send email asynchronously (a queue), not inside the request, once volume grows.
- Monitor `auth.login` outcomes, refresh reuse, and reset volume. A spike is a signal.
- Require MFA for administrators and for sensitive actions such as key rotation.
- Use a real mail provider with SPF, DKIM, and DMARC (Chapter 11).

### Security notes — Part A

- Never log passwords, raw tokens, authorization headers, or reset links in production.
- Return the same message for “unknown email” and “wrong password” to avoid enumeration.
- Do not reveal whether an account exists in `forgot-password`; always return `202`. The current handler still does more work when the account exists (it creates a token and sends mail), so a timing observer can infer existence; enqueue the mail asynchronously or add a fixed delay before production if that timing matters.
- Use `SameSite=Strict` or `Lax` for cookies and set `Secure` in production.
- Do not put secrets in JWT claims; JWTs are signed, not encrypted. Anyone can read the payload.
- Reject `alg: none` and pin the algorithm. `pyjwt` does this when you pass `algorithms=[...]`.
- Validate `iss` and `aud` so a token from another service is not accepted.
- Treat the `role` claim as a cache, not the source of truth for destructive actions; load the user when it matters.
