# 08 — Auth, Authorization & Security

> **You are here:** Stage 3 → [00 Setup](00-setup.md) → [01 Web Fundamentals](01-web-fundamentals.md) → [02 Git & First Deployment](02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](03-sql-and-database-design.md) → [04 PostgreSQL Engineering](04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](05-python-sqlalchemy-alembic.md) → [06 FastAPI Fundamentals](06-fastapi-fundamentals.md) → [07 Professional FastAPI](07-professional-fastapi.md) → **08 Auth, Authorization & Security** → 09 Async Python & Concurrency
>
> **Roadmap reference:** [Part 8 — Authentication, Authorization, and Security](../archive/Python-Backend-Engineering-90-Days.md#part-8-authentication-authorization-and-security)
>
> **Tier:** 🟢 Core · **Time:** 6–8 hours · **Prerequisite chapters:** `05`, `06`, `07`

## What you will build

You will keep the Task API from Chapters 06 and 07 and turn it from an open demo into a service that knows **who** is calling and **what** they may do:

```text
task-api/
├── app/
│   ├── api/
│   │   ├── deps.py                  # current user, admin gate, ownership-aware task lookup
│   │   └── v1/
│   │       ├── auth.py              # register, verify, login, refresh, logout, reset
│   │       ├── mfa.py               # TOTP setup, enable, verify, recovery codes
│   │       ├── oauth.py             # OAuth2/OIDC client callback
│   │       ├── tasks.py             # every task route now requires a token
│   │       └── users.py             # admin-only user management
│   ├── core/
│   │   ├── config.py                # token TTLs, lockout, SMTP, secure-cookie switch
│   │   ├── email.py                 # SMTP sender + development console outbox
│   │   ├── middleware.py            # security headers + no-store on auth routes
│   │   ├── rate_limit.py            # in-process sliding-window login limiter
│   │   ├── rbac.py                  # roles and permissions
│   │   └── security.py              # Argon2, JWT, opaque token hashing
│   ├── models/
│   │   ├── audit_log.py             # append-only security events
│   │   ├── token.py                 # refresh tokens + action tokens
│   │   └── user.py                  # role, verification, lockout fields
│   ├── schemas/
│   │   └── auth.py
│   └── services/
│       ├── audit.py
│       └── totp.py                  # secret, provisioning URI, code verification
├── migrations/versions/
│   └── b7f1e2a9c4d0_add_auth_and_audit_tables.py
└── tests/
    ├── conftest.py                  # authenticated admin client
    ├── test_auth.py                 # 17 new security tests
    └── test_security.py             # bcrypt → Argon2 compatibility test
```

The finished API exposes these new routes:

| Method | Path | Purpose | Success |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Create an unverified account and send a verification link | `201` |
| `POST` | `/api/v1/auth/verify-email` | Consume a single-use verification token | `200` |
| `POST` | `/api/v1/auth/login` | Exchange email + password for tokens | `200` |
| `POST` | `/api/v1/auth/refresh` | Rotate the refresh token | `200` |
| `POST` | `/api/v1/auth/logout` | Revoke the refresh token | `204` |
| `GET` | `/api/v1/auth/me` | Read the current user | `200` |
| `POST` | `/api/v1/auth/forgot-password` | Start a reset without revealing accounts | `202` |
| `POST` | `/api/v1/auth/reset-password` | Consume a reset token and revoke sessions | `200` |
| `POST` | `/api/v1/auth/mfa/setup` | Start TOTP enrollment | `200` |
| `POST` | `/api/v1/auth/mfa/enable` | Verify a TOTP code and enable MFA | `200` |
| `POST` | `/api/v1/auth/mfa/verify` | Complete login with a TOTP or recovery code | `200` |
| `GET` | `/api/v1/auth/oauth/login` | Redirect to the OIDC provider | `302` |
| `GET` | `/api/v1/auth/oauth/callback` | Exchange the code and link the user | `302` |
| `GET` | `/api/v1/users` | List users (admin only) | `200` |
| `POST` | `/api/v1/users` | Create a pre-verified user (admin only) | `201` |

Every task route from Chapter 07 now requires `Authorization: Bearer <access-token>`. Members see and change only their own tasks; administrators may act on any owner.

By the end you will:

- Store passwords with Argon2 and never with reversible encryption.
- Register, verify email, log in, refresh, rotate, revoke, and reset.
- Explain access tokens vs refresh tokens and why rotation detects theft.
- Implement RBAC, permission checks, and object-level authorization.
- Add TOTP MFA with recovery codes, and integrate an OAuth2/OIDC client.
- Map the OWASP Top 10 onto a FastAPI codebase.
- Add security headers, secure cookies, rate limiting, and brute-force lockout.
- Separate encoding, hashing, and encryption, and manage secrets safely.
- Write an audit trail and reason about PII, retention, and card data.
- Threat-model a feature with STRIDE.
- Practice with five hint-ladder exercises and a full test suite.

## Why it matters

A hotel with no front desk is not a hotel. Anyone can walk to any room, take any key, and use any service. A hotel with only a front desk is not safe either: if the clerk hands out keys to anyone who asks, checks no guest list, and writes nothing down, the building is still open.

Chapter 06 built the rooms. Chapter 07 built the operating system. Chapter 08 builds the front desk:

- **Authentication** answers *who are you?* — the ID check at check-in.
- **Authorization** answers *what may you do?* — the guest list, the room key, and the “staff only” door.
- **Security** is everything that keeps the building safe when someone lies, guesses, replays, or steals.

The three are different, and confusing them causes real breaches:

- A valid login does not mean the user may delete another user’s task. That is **broken access control**, the #1 item on the OWASP Top 10.
- A password stored with “encryption” is a password you can decrypt. Passwords must be **hashed**, not encrypted.
- A JWT is not automatically safe because it is signed. If it never expires, if it is stored in `localStorage` next to an XSS bug, or if it carries a role the client can edit, the signature buys you little.
- A “remember me” refresh token that never changes is a stolen key that never expires. Rotation turns a theft into a detectable event.

> **Security is a set of defaults, not a feature you add at the end.** The safe default is: deny by default, verify at every boundary, log the decision, and keep secrets out of code, logs, and Git.

## New terms

| Term | Plain-English meaning | Example |
|---|---|---|
| **Authentication** | Proving an identity | email + password |
| **Authorization** | Deciding what an identity may do | member vs admin |
| **Hashing** | One-way transformation; cannot be reversed | Argon2 password hash |
| **Salting** | Adding a unique random value before hashing | handled by Argon2 |
| **Argon2** | A deliberately slow, memory-hard password hash | `pwdlib[argon2]` |
| **Access token** | A short-lived credential that authorizes API calls | 15-minute JWT |
| **Refresh token** | A longer-lived credential used only to get new access tokens | 7-day signed JWT with a stored `jti` hash |
| **JWT** | A signed, self-contained token with claims | `header.payload.signature` |
| **Claim** | A field inside a JWT | `sub`, `role`, `exp` |
| **Token rotation** | Replacing a refresh token on every use | new `jti` each refresh |
| **Revocation** | Marking a token unusable before it expires | `revoked_at` |
| **Reuse detection** | Revoking a token family when an old refresh token returns | stolen-token alarm |
| **Session** | Server-side state keyed by a cookie | classic web login |
| **API key** | A long-lived secret for machine clients | `X-API-Key` |
| **TOTP** | Time-based one-time password from a shared secret | six digits every 30 seconds |
| **MFA** | Two or more independent authentication factors | password + authenticator app |
| **OIDC** | Identity layer on OAuth2 that returns an ID token | “Sign in with Google” |
| **PKCE** | Proof Key for Code Exchange; protects public OAuth clients | code verifier + challenge |
| **RBAC** | Role-based access control | `admin`, `member` |
| **ABAC** | Attribute-based access control | owner, tenant, time, region |
| **Permission** | A named action a role may perform | `users:read` |
| **Object-level authorization** | Checking the specific record belongs to the caller | `task.owner_id == user.id` |
| **Multi-tenancy** | Many customers share one deployment, isolated by tenant | `tenant_id` |
| **IDOR** | Insecure direct object reference: changing an ID to read another record | `/tasks/<someone-else>` |
| **CSRF** | Forcing a logged-in browser to make a request | cross-site form POST |
| **XSS** | Injecting script into a page another user views | reflected/stored script |
| **SSRF** | Making the server fetch an attacker-chosen URL | `url=http://169.254.169.254` |
| **Mass assignment** | Accepting fields the client should not set | posting `"role": "admin"` |
| **Security header** | A response header that restricts browser behavior | `X-Frame-Options: DENY` |
| **Secure cookie** | A cookie limited to HTTPS, HTTP-only, and a same-site policy | `HttpOnly; Secure; SameSite=Strict` |
| **Rate limiting** | Refusing requests above a threshold | 10 logins/minute |
| **Brute force** | Guessing credentials repeatedly | password spraying |
| **Audit log** | An append-only record of security-relevant actions | login, reset, role change |
| **PII** | Personally identifiable information | email, phone, address |
| **STRIDE** | A threat-modeling checklist | Spoofing, Tampering, … |
| **Encoding** | Reversible representation, not protection | Base64 |
| **Encryption** | Reversible with a key | AES-GCM, TLS |
| **KMS** | Key Management Service | cloud key store |
| **Secret** | A value that grants access | `SECRET_KEY`, DB password |

## Analogies

| Technical idea | Real-world analogy |
|---|---|
| Authentication vs authorization | Showing an ID at the door vs checking the guest list for the VIP room |
| Password hashing | A meat grinder: you can verify a piece went in, but you cannot rebuild the cow |
| Salting | Adding a unique spice to each burger so identical patties never look identical |
| Access token | A short-stay visitor badge that expires at lunch |
| Refresh token | A coat-check ticket you exchange for a new badge |
| Token rotation | A new ticket every time you reclaim your coat; an old ticket is reported stolen |
| Reuse detection | Security notices the same coat ticket used twice and locks the whole rack |
| RBAC | Job titles that come with a fixed set of door keys |
| Object-level authorization | Your room key opens your room, not every room on the floor |
| Multi-tenancy | Separate floors in one building with keys that never cross floors |
| Rate limiting | A bouncer who lets only ten people per minute through the door |
| Audit log | A security camera plus a written logbook |
| CSRF | Someone mails you a form that spends your money while you are logged in |
| XSS | A stranger writing instructions on your whiteboard that your colleagues follow |
| SSRF | Asking the receptionist to call an internal extension for you |
| Secrets in `.env` | A spare key under the doormat: convenient, not safe |

## Before you start

You need:

- The `task-api` project from Chapter 07.
- PostgreSQL 19 running on `localhost:5433`.
- Python 3.12+, uv, and Git Bash or a POSIX shell.
- The Chapter 06/07 tests passing.

Start PostgreSQL if it is not running:

```bash
docker compose up -d db
docker compose ps
```

Expected:

```text
NAME                IMAGE                COMMAND                  SERVICE   CREATED       STATUS                 PORTS
backend-journey-db  postgres:19          "docker-entrypoint.s…"   db        2 hours ago   Up 2 hours (healthy)   0.0.0.0:5433->5432/tcp
```

Move into the project, sync, and confirm the baseline:

```bash
cd projects/backend-journey/task-api
uv sync
uv run pytest -q
```

Expected:

```text
.....................                                                    [100%]
21 passed, 1 warning in 13.89s
```

Create a local environment file from the template:

```bash
cp .env.example .env
```

Add a real development secret and leave `SECURE_COOKIES=false` only for local HTTP:

```dotenv
SECRET_KEY=dev-only-change-me-0123456789abcdef
ENVIRONMENT=development
SECURE_COOKIES=false
SMTP_HOST=
EMAIL_LINKS_BASE_URL=http://localhost:8000
```

`SECRET_KEY` must be at least 32 characters. The production validator rejects the development default, `DEBUG=true`, and `SECURE_COOKIES=false`.

Chapter 08 adds `pyjwt`, `pyotp`, and `authlib`. Password hashing already uses `pwdlib[argon2]` from Chapter 06.

### Shell audit

| Action | Git Bash / WSL | PowerShell |
|---|---|---|
| Copy env file | `cp .env.example .env` | `Copy-Item .env.example .env` |
| Run migration | `uv run alembic upgrade head` | `uv run alembic upgrade head` |
| Run tests | `uv run pytest -q` | `uv run pytest -q` |
| Show a file | `cat .env.example` | `Get-Content .env.example` |
| Call an endpoint | `curl -s ...` | `curl.exe -s ...` |

`RUN IN: Git Bash` is the verified path in this chapter. PowerShell external `.exe` execution was blocked in the authoring environment, so the PowerShell column is **NOT YET RUN** where it differs.

**Command convention:** every command block in this chapter is `RUN IN: Git Bash` unless it is labeled otherwise or shown in the shell-audit table.

> **Version baseline:** the same as Chapter 07 — Python 3.12+, FastAPI 0.165.0, Pydantic 2.14.4, SQLAlchemy 2.1.9, Alembic 1.20.1, PostgreSQL 19. This chapter adds `pyjwt`, `pyotp`, and `authlib` (and optionally `pwdlib[bcrypt]` if you need legacy bcrypt verification).

## Part A — Authentication

### A.1 Authentication is not authorization

A single request crosses two independent gates:

```mermaid
flowchart TD
    A[Request] --> B{Valid access token?}
    B -- no --> C[401 Unauthorized]
    B -- yes --> D{Role allows this action?}
    D -- no --> E[403 Forbidden]
    D -- yes --> F{Does the caller own this record?}
    F -- no --> G[404 Not Found]
    F -- yes --> H[200 / 201 / 204]
```

*A request must pass authentication, then role checks, then object-level checks.*

- **401** means “I do not know who you are.”
- **403** means “I know who you are, but this action is not allowed.”
- **404** can be a deliberate authorization answer: “I will not confirm that this record exists.”

Authentication alone is never enough. A valid member token must not read another member’s task.

### A.2 The data model, schemas, and migration

Authentication needs more than a route: it needs columns on `users`, two token tables, one audit table, request/response schemas, settings, and a migration. Build those first; the routes in A.5–A.7 then read naturally.

**Settings.** Add these fields to `app/core/config.py`:

```python
# app/core/config.py (authentication additions)
from pydantic import AnyUrl, SecretStr

jwt_issuer: str = "task-api"
jwt_audience: str = "task-api-users"
access_token_minutes: int = 15
refresh_token_days: int = 7
email_token_minutes: int = 60
password_reset_minutes: int = 30
max_login_attempts: int = 5
login_lock_minutes: int = 15
login_rate_limit_per_minute: int = 10
secure_cookies: bool = False
smtp_host: str | None = None
smtp_port: int = 1025
smtp_from: str = "no-reply@taskapi.local"
email_links_base_url: str = "http://localhost:8000"
totp_encryption_key: SecretStr
totp_rate_limit_per_minute: int = 5
session_secret: SecretStr
oauth_client_id: str | None = None
oauth_client_secret: SecretStr | None = None
oauth_redirect_uri: AnyUrl | None = None
oauth_discovery_url: AnyUrl | None = None
oauth_issuer: str | None = None
```

The production guard from Chapter 07 should also reject `secure_cookies=False` when `environment == "production"`.

**The user model.** Replace `app/models/user.py` with the Chapter 06 model plus the role, verification, and lockout fields:

```python
# app/models/user.py
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Index, Integer, String, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.task import Task
    from app.models.token import ActionToken, RefreshToken


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("uq_users_email_lower", text("lower(email)"), unique=True),
        UniqueConstraint("oauth_issuer", "oauth_subject", name="uq_users_oauth_identity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(100))
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    role: Mapped[str] = mapped_column(
        String(20), default="member", server_default=text("'member'"), nullable=False
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false"), nullable=False
    )
    failed_login_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0"), nullable=False
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    totp_secret_ciphertext: Mapped[str | None] = mapped_column(Text, nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"), nullable=False)
    totp_last_used_step: Mapped[int | None] = mapped_column(Integer, nullable=True)
    oauth_issuer: Mapped[str | None] = mapped_column(Text, nullable=True)
    oauth_subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)

    tasks: Mapped[list["Task"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    action_tokens: Mapped[list["ActionToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"
```

The unique index on `lower(email)` is what makes "Ada@Example.com" and "ada@example.com" the same account. The plain `unique=True` on `email` is not enough.

Update `app/schemas/user.py` so the response model exposes the new non-secret fields:

```python
# app/schemas/user.py (UserRead)
class UserRead(UserBase):
    id: UUID
    is_active: bool
    role: str
    is_verified: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

Never add `hashed_password`, `failed_login_count`, or `locked_until` to this schema; they are server-side state, not profile data.

**Token and audit models.** Create `app/models/token.py`:

```python
# app/models/token.py
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User

PURPOSE_VERIFY_EMAIL = "verify_email"
PURPOSE_RESET_PASSWORD = "reset_password"


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    jti: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    family_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_jti: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="refresh_tokens")


class ActionToken(Base):
    __tablename__ = "action_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    purpose: Mapped[str] = mapped_column(String(30), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="action_tokens")
```

The refresh-token row stores a **hash** of the JWT, not the JWT itself. The JWT is still signed and readable; "opaque" applies to the action tokens, which are random bytes plus a SHA-256 hash.

Create `app/models/audit_log.py` with `request_id` included:

```python
# app/models/audit_log.py
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_action_created_at", "action", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    outcome: Mapped[str] = mapped_column(String(20), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User | None"] = relationship(back_populates="audit_logs")
```

Export the new models from `app/models/__init__.py`:

```python
# app/models/__init__.py
from app.models.audit_log import AuditLog
from app.models.comment import Comment
from app.models.idempotency import IdempotencyRecord
from app.models.job import Job
from app.models.task import Task
from app.models.token import ActionToken, RefreshToken
from app.models.user import User

__all__ = [
    "ActionToken",
    "AuditLog",
    "Comment",
    "IdempotencyRecord",
    "Job",
    "RefreshToken",
    "Task",
    "User",
]
```

**Auth schemas.** Create `app/schemas/auth.py`. Note the minimum password length rises from 8 (Chapter 06 preview) to 12:

```python
# app/schemas/auth.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

MIN_PASSWORD_LENGTH = 12


def _require_letter_and_digit(value: str) -> str:
    if not any(char.isalpha() for char in value):
        raise ValueError("password must contain at least one letter")
    if not any(char.isdigit() for char in value):
        raise ValueError("password must contain at least one digit")
    return value


class RegisterRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=100)
    full_name: str | None = Field(default=None, max_length=100)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)

    @field_validator("display_name")
    @classmethod
    def display_name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("display_name cannot be blank")
        return value

    @field_validator("password")
    @classmethod
    def password_must_have_letters_and_numbers(cls, value: str) -> str:
        return _require_letter_and_digit(value)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class MfaChallengeResponse(BaseModel):
    mfa_required: bool = True
    mfa_token: str
    expires_in: int = 300


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    email_verified: bool = False


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_must_have_letters_and_numbers(cls, value: str) -> str:
        return _require_letter_and_digit(value)


class MessageResponse(BaseModel):
    message: str


class MeResponse(BaseModel):
    id: UUID
    email: EmailStr
    display_name: str
    full_name: str | None
    role: str
    is_verified: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
```

**The migration.** With the models in place, generate the revision and inspect it before applying:

```bash
uv run alembic revision --autogenerate -m "add auth and audit tables"
```

The generated file must do the following; if autogenerate misses the functional index, add it by hand:

```python
# migrations/versions/b7f1e2a9c4d0_add_auth_and_audit_tables.py
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b7f1e2a9c4d0"
down_revision: str | Sequence[str] | None = "8c40747324ff"


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("role", sa.String(length=20), server_default=sa.text("'member'"), nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("is_verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column(
        "users",
        sa.Column("failed_login_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.add_column("users", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))

    # Accounts created before this chapter predate email verification.
    op.execute("UPDATE users SET is_verified = true")
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)

    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("family_id", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_jti", sa.String(length=64), nullable=True),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_refresh_tokens_user_id"), "refresh_tokens", ["user_id"])
    op.create_index(op.f("ix_refresh_tokens_jti"), "refresh_tokens", ["jti"], unique=True)
    op.create_index(op.f("ix_refresh_tokens_family_id"), "refresh_tokens", ["family_id"])

    op.create_table(
        "action_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("purpose", sa.String(length=30), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_action_tokens_user_id"), "action_tokens", ["user_id"])
    op.create_index(op.f("ix_action_tokens_token_hash"), "action_tokens", ["token_hash"], unique=True)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("outcome", sa.String(length=20), nullable=False),
        sa.Column("request_id", sa.String(length=128), nullable=True),
        sa.Column("ip", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("detail", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_logs_user_id"), "audit_logs", ["user_id"])
    op.create_index(op.f("ix_audit_logs_request_id"), "audit_logs", ["request_id"])
    op.create_index("ix_audit_logs_action_created_at", "audit_logs", ["action", "created_at"])
```

Autogenerate chooses its own revision id; the reference project uses `b7f1e2a9c4d0`. The `downgrade()` mirrors `upgrade()` in reverse: drop the indexes, drop the three tables, drop the lower-email index, and drop the four `users` columns. Do not leave `downgrade()` empty.

Apply it and confirm:

```bash
uv run alembic upgrade head
uv run alembic current
```

The expected `current` line ends in `(head)`. Use `alembic downgrade -1` and upgrade again on a scratch database before trusting the migration.

### A.3 Passwords: hash, never encrypt

A password is not data you need to read back. You only need to check whether a submitted password matches the stored one. That makes a **one-way password hash** the correct tool:

1. The user chooses a password.
2. The server adds a random **salt** and runs a deliberately slow function (Argon2id).
3. The stored value contains the algorithm, parameters, salt, and hash.
4. On login, the server hashes the submitted password with the same parameters and compares in constant time.

Argon2 is memory-hard: an attacker with a GPU gains much less than against a fast hash such as SHA-256. `pwdlib` chooses sensible parameters and upgrades them over time.

`app/core/security.py`:

```python
from pwdlib import PasswordHash
from pwdlib.exceptions import PwdlibError

password_hash = PasswordHash.recommended()

DUMMY_HASH = password_hash.hash("dummy-password-for-timing-equalisation")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(password, hashed_password)
    except (PwdlibError, ValueError):
        return False


def verify_dummy_password(password: str) -> None:
    """Spend similar work when the account does not exist, to blunt timing leaks."""
    password_hash.verify(password, DUMMY_HASH)
```

Why the dummy hash? If an unknown email returns instantly and a known email takes 50 ms, an attacker can enumerate accounts by timing. Verifying against a fixed dummy hash makes the “no such user” path do comparable work.

**bcrypt and migration.** Argon2id is the default here, but many existing systems use bcrypt. Add the optional extra with `uv add "pwdlib[bcrypt]"`, then support both verifiers and upgrade on login:

```python
# app/core/security.py (optional compatibility path)
from pwdlib import PasswordHash
from pwdlib.exceptions import PwdlibError
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

argon2 = PasswordHash([Argon2Hasher()])
bcrypt = PasswordHash([BcryptHasher()])


def verify_and_upgrade(password: str, stored: str) -> tuple[bool, str | None]:
    """Return (valid, replacement_hash). Rehash legacy bcrypt on success."""
    hasher = bcrypt if stored.startswith("$2") else argon2
    try:
        valid, updated = hasher.verify_and_update(password, stored)
    except (PwdlibError, ValueError):
        return False, None
    if not valid:
        return False, None
    if stored.startswith("$2"):
        return True, argon2.hash(password)
    return True, updated
```

On a successful login, replace the old hash with the returned Argon2 hash. bcrypt only considers 72 bytes; older releases truncated silently, while bcrypt 5.x raises. The reference path fails closed on that error, so a bcrypt-era password longer than 72 bytes needs a reset instead of a silent upgrade. Do not rehash in bulk during a migration window; rehash lazily and watch the login error rate.

The reference project commits this compatibility path and a regression test (`tests/test_security.py`): it verifies a real `$2b$` hash, upgrades it to `$argon2`, accepts the upgraded hash, and rejects the wrong password. Live run on 2026-12-03: `1 passed`.

Rules that never change:

- Never store a password in plaintext.
- Never “encrypt” a password; encryption is reversible.
- Never email a password.
- Never log a password or a hash.
- Never compare hashes with `==`; use the library’s constant-time verifier.
- Hash on the server, never in the browser as the only protection.

### A.4 The authentication dependency

Every protected route needs one dependency that turns a bearer token into a `User`. Put the role rules in `app/core/rbac.py`:

```python
# app/core/rbac.py
from typing import Final

MEMBER: Final = "member"
ADMIN: Final = "admin"

ROLE_PERMISSIONS: Final[dict[str, set[str]]] = {
    MEMBER: {"profile:read", "tasks:read:own", "tasks:write:own"},
    ADMIN: {"*"},
}


def has_permission(role: str, permission: str) -> bool:
    permissions = ROLE_PERMISSIONS.get(role, set())
    return "*" in permissions or permission in permissions


def is_admin(role: str) -> bool:
    return role == ADMIN
```

Extend `app/api/deps.py` with the bearer scheme, the current-user dependency, the admin gate, and the ownership-aware task lookup:

```python
# app/api/deps.py (additions)
from collections.abc import Generator
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.rbac import is_admin
from app.core.security import ACCESS_TOKEN, decode_token
from app.models import Task, User


def get_db(request: Request) -> Generator[Session, None, None]:
    factory: sessionmaker[Session] = request.app.state.session_factory
    db = factory()
    try:
        yield db
    finally:
        db.close()


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


DbSession = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DbSession,
    settings: SettingsDep,
) -> User:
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


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(current_user: CurrentUser) -> User:
    if not is_admin(current_user.role):
        raise ForbiddenError("Administrator role required")
    return current_user


AdminUser = Annotated[User, Depends(require_admin)]


class Pagination:
    def __init__(
        self,
        limit: Annotated[int, Query(ge=1, le=100, description="Page size")] = 20,
        offset: Annotated[int, Query(ge=0, description="Rows to skip")] = 0,
    ) -> None:
        self.limit = limit
        self.offset = offset


PaginationDep = Annotated[Pagination, Depends()]


def get_task_or_404(task_id: UUID, db: DbSession, current_user: CurrentUser) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.deleted_at is not None:
        raise NotFoundError("Task not found")
    if not is_admin(current_user.role) and task.owner_id != current_user.id:
        raise NotFoundError("Task not found")
    return task


TaskDep = Annotated[Task, Depends(get_task_or_404)]
```

`HTTPBearer(auto_error=False)` is deliberate: FastAPI must not return its own `403` before your handler runs. The dependency returns `401` with the `WWW-Authenticate` header, and the Chapter 07 handler now forwards that header.

`get_task_or_404` returns `404` for another member's task on purpose. Returning `403` would confirm that the record exists.

### A.5 Registration and email verification

Registration creates an **unverified** account and a single-use verification token. Only the SHA-256 hash of the token is stored. The raw token travels in a link and is never written to the database.

`app/api/v1/auth.py` (registration):

```python
@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest, request: Request, db: DbSession, settings: SettingsDep
) -> User:
    email = str(payload.email)
    existing = db.scalar(select(User).where(func.lower(User.email) == email.lower()))
    if existing is not None:
        raise ConflictError("A user with this email already exists")

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        display_name=payload.display_name,
        full_name=payload.full_name,
        role="member",
        is_verified=False,
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise ConflictError("A user with this email already exists") from None

    _issue_action_token(
        db,
        user=user,
        purpose=PURPOSE_VERIFY_EMAIL,
        ttl_minutes=settings.email_token_minutes,
        settings=settings,
    )
    record_audit(db, action="user.register", outcome="success", user_id=user.id, request=request)
    db.commit()
    db.refresh(user)
    return user
```

The token helpers in `app/core/security.py` store only a hash:

```python
def new_opaque_token() -> tuple[str, str]:
    """Return (raw_token, sha256_hex). Only the hash is stored."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
```

The email sender has two modes:

- If `SMTP_HOST` is set, it sends through SMTP (for example Mailpit on `localhost:1025`).
- If not, it logs a **development outbox** line so you can copy the link without any mail server.

`app/core/email.py`:

```python
def send_email(settings: Settings, to: str, subject: str, body: str) -> None:
    if not settings.smtp_host:
        if settings.environment == "production":
            logger.error("SMTP is not configured; refusing to log message body")
        else:
            logger.info(
                "development email outbox",
                extra={"to": to, "subject": subject, "body": body},
            )
        return

    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as server:
            server.send_message(message)
    except OSError as exc:
        logger.warning("email delivery failed", extra={"to": to, "error": str(exc)})
```

> **Production note:** logging the body is a development convenience. In production the token must never appear in logs. That is why the production branch refuses to log the body and logs an error instead.

To use Mailpit instead of the console, add this service to `docker-compose.yml` and start it. **Verified 2026-12-03** with Mailpit v1.34.1: after `docker compose -p taskapi-mailpit up -d mailpit` and `SMTP_HOST=localhost`, registration returned `201`, the message arrived in Mailpit's API, the token was extracted from the body, and `POST /auth/verify-email` returned `200`.

```yaml
services:
  mailpit:
    image: axllent/mailpit:v1.34.1
    ports:
      - "1025:1025"
      - "8025:8025"
```

Then set `SMTP_HOST=localhost`, `SMTP_PORT=1025`, and open `http://localhost:8025` to read the message.

The token helpers connect the pieces. `_issue_action_token` creates the random token, stores only its hash, and asks the mailer to send the link:

```python
# app/api/v1/auth.py (helpers)
def _send_action_link(settings: Settings, user: User, purpose: str, raw_token: str) -> None:
    if purpose == PURPOSE_VERIFY_EMAIL:
        path = "verify-email"
        subject = "Verify your Task API email"
        action = "Verify"
    else:
        path = "reset-password"
        subject = "Reset your Task API password"
        action = "Reset"

    link = f"{settings.email_links_base_url}/{path}?token={raw_token}"
    body = (
        f"Hi {user.display_name},\n\n"
        f"{action} your account by opening this link:\n{link}\n\n"
        "If you did not request this, you can ignore the message.\n"
    )
    send_email(settings, user.email, subject, body)


def _issue_action_token(
    db: Session,
    *,
    user: User,
    purpose: str,
    ttl_minutes: int,
    settings: Settings,
) -> str:
    raw, token_hash = new_opaque_token()
    db.add(
        ActionToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(minutes=ttl_minutes),
        )
    )
    _send_action_link(settings, user, purpose, raw)
    return raw
```

Register a user and copy the token from the log or Mailpit:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","display_name":"Ada","password":"correct-horse-battery-1"}'
```

Expected (real run):

```json
{"email":"ada@example.com","display_name":"Ada","full_name":null,"id":"f44a8b5b-1687-402c-8533-41776bca2b73","is_active":true,"role":"member","is_verified":false,"created_at":"2026-12-01T23:51:57.296651"}
```

The development outbox log line contains the link:

```json
{"message":"development email outbox","to":"ada@example.com","subject":"Verify your Task API email","body":"Hi Ada,\n\nVerify your account by opening this link:\nhttp://localhost:8000/verify-email?token=Jhfzr30mJUzAWmym62z55G8dyRmL2EdEbmLCFEZbZMU\n\nIf you did not request this, you can ignore the message.\n"}
```

Verify:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/verify-email \
  -H "Content-Type: application/json" \
  -d '{"token":"Jhfzr30mJUzAWmym62z55G8dyRmL2EdEbmLCFEZbZMU"}'
```

Expected:

```json
{"message":"Email verified. You can sign in now."}
```

The verification token is single-use. Sending it twice returns `400` with a problem+json body.

**Why verify email?** It proves the address belongs to the person registering, stops typo accounts, and gives you a safe channel for password resets. Many products still allow login before verification but restrict sensitive actions. This lab blocks login until verification so the flow is explicit.

### A.6 Login and access tokens

On success, login returns a short-lived **access token** and sets a **refresh token** in an `HttpOnly` cookie:

```python
from app.models.mfa import MfaChallenge
from app.schemas.auth import MfaChallengeResponse
from app.core.security import create_mfa_challenge


@router.post("/login", response_model=TokenResponse | MfaChallengeResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DbSession,
    settings: SettingsDep,
) -> TokenResponse | MfaChallengeResponse:
    email = str(payload.email)
    ip = request.client.host if request.client else "unknown"
    retry_after = login_limiter.hit(
        f"login:{ip}:{email.lower()}",
        settings.login_rate_limit_per_minute,
        window_seconds=60,
    )
    if retry_after is not None:
        raise TooManyRequestsError(
            "Too many login attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.scalar(select(User).where(func.lower(User.email) == email.lower()))
    now = _now()

    if user is None:
        verify_dummy_password(payload.password)
        record_audit(db, action="auth.login", outcome="unknown_email", request=request)
        db.commit()
        raise UnauthorizedError("Invalid email or password")

    if user.locked_until is not None and user.locked_until > now:
        seconds = int((user.locked_until - now).total_seconds()) + 1
        raise LockedError(
            "Account is temporarily locked after repeated failures.",
            headers={"Retry-After": str(seconds)},
        )

    if not verify_password(payload.password, user.hashed_password):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.max_login_attempts:
            user.locked_until = now + timedelta(minutes=settings.login_lock_minutes)
            outcome = "locked"
        else:
            outcome = "bad_password"
        record_audit(db, action="auth.login", outcome=outcome, user_id=user.id, request=request)
        db.commit()
        raise UnauthorizedError("Invalid email or password")

    if not user.is_active:
        record_audit(db, action="auth.login", outcome="inactive", user_id=user.id, request=request)
        db.commit()
        raise UnauthorizedError("Account is disabled")

    if not user.is_verified:
        record_audit(db, action="auth.login", outcome="unverified", user_id=user.id, request=request)
        db.commit()
        raise ForbiddenError("Email address is not verified")

    if user.totp_enabled:
        mfa_token, mfa_jti, mfa_expires = create_mfa_challenge(str(user.id), settings)
        db.add(MfaChallenge(user_id=user.id, token_jti=mfa_jti, expires_at=mfa_expires))
        record_audit(db, action="auth.login", outcome="mfa_required", user_id=user.id, request=request)
        db.commit()
        return MfaChallengeResponse(mfa_token=mfa_token)

    user.failed_login_count = 0
    user.locked_until = None
    access_token, _ = create_access_token(str(user.id), user.role, settings)
    refresh_token = _store_refresh_token(db, user=user, settings=settings, request=request)
    record_audit(db, action="auth.login", outcome="success", user_id=user.id, request=request)
    db.commit()
    _set_refresh_cookie(response, refresh_token, settings)
    return _token_response(user, access_token, settings)
```

The helpers behind login live in `app/api/v1/auth.py` and `app/core/security.py`:

```python
# app/api/v1/auth.py (helpers)
REFRESH_COOKIE = "refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/auth"


def _now() -> datetime:
    return datetime.now(UTC)


def _set_refresh_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        max_age=settings.refresh_token_days * 86_400,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="strict",
        path=REFRESH_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_COOKIE_PATH)


def _store_refresh_token(
    db: Session,
    *,
    user: User,
    settings: Settings,
    request: Request,
    family_id: str | None = None,
) -> str:
    token, jti, expires_at = create_refresh_token(str(user.id), settings)
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=jti,
            token_hash=hash_token(token),
            family_id=family_id or jti,
            expires_at=expires_at,
            ip=request.client.host if request.client else None,
            user_agent=(request.headers.get("user-agent") or "")[:255] or None,
        )
    )
    return token


def _token_response(user: User, access_token: str, settings: Settings) -> TokenResponse:
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_minutes * 60,
        email_verified=user.is_verified,
    )
```

```python
# app/core/security.py (claims and tokens)
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from jwt import InvalidTokenError

ACCESS_TOKEN = "access"
REFRESH_TOKEN = "refresh"


def _claims(
    settings: Settings,
    subject: str,
    token_type: str,
    jti: str,
    now: datetime,
    expires_at: datetime,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    if extra:
        payload.update(extra)
    return payload


def create_mfa_challenge(user_id: str, settings: Settings) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=5)
    jti = secrets.token_urlsafe(24)
    token = jwt.encode(
        _claims(settings, user_id, "mfa", jti, now, expires_at),
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )
    return token, jti, expires_at


def create_access_token(user_id: str, role: str, settings: Settings) -> tuple[str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.access_token_minutes)
    jti = secrets.token_urlsafe(16)
    token = jwt.encode(
        _claims(settings, user_id, ACCESS_TOKEN, jti, now, expires_at, {"role": role}),
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )
    return token, expires_at
```

`_claims` adds `sub`, `type`, `jti`, `iat`, `exp`, `iss`, and `aud`. Decoding verifies the signature, issuer, audience, expiry, and the token type:

```python
def decode_token(token: str, settings: Settings, expected_type: str) -> dict[str, Any]:
    claims = jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=["HS256"],
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
        options={"require": ["exp", "iat", "sub", "jti", "type"]},
    )
    if claims.get("type") != expected_type:
        raise InvalidTokenError("Unexpected token type")
    return claims
```

The `type` claim stops an access token from being used as a refresh token and vice versa.

Login:

```bash
curl -s -c cookies.txt -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"correct-horse-battery-1"}'
```

Expected (real run, token shortened):

```json
{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...","token_type":"bearer","expires_in":900,"email_verified":true}
```

Call a protected route:

```bash
curl -s http://127.0.0.1:8000/api/v1/auth/me \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

Expected:

```json
{"id":"f44a8b5b-1687-402c-8533-41776bca2b73","email":"ada@example.com","display_name":"Ada","full_name":null,"role":"member","is_verified":true,"created_at":"2026-12-01T23:51:57.296651"}
```

Missing, malformed, expired, or wrong-type tokens return `401` with `WWW-Authenticate: Bearer`.

### A.7 Refresh tokens: rotation, revocation, reuse detection

A short access token limits the damage of theft, but it forces the client to log in every 15 minutes. The refresh token solves that while staying revocable:

1. Login issues a refresh token with a unique `jti` (JWT ID).
2. The database stores the `jti`, a hash of the token, a `family_id`, and an expiry.
3. The token is placed in an `HttpOnly`, `SameSite=Strict` cookie scoped to `/api/v1/auth`.
4. `POST /auth/refresh` validates it, **revokes the old row**, and inserts a new row in the same family.
5. If a revoked token is presented again, the whole family is revoked and the event is audited.

The refresh token is a **signed JWT**, not an opaque random string. It carries a `jti` and an expiry; the database stores its SHA-256 hash and the rotation state. The action tokens (email verification and password reset) are the opaque ones.

```python
# app/core/security.py
def create_refresh_token(user_id: str, settings: Settings) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=settings.refresh_token_days)
    jti = secrets.token_urlsafe(24)
    token = jwt.encode(
        _claims(settings, user_id, REFRESH_TOKEN, jti, now, expires_at),
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )
    return token, jti, expires_at
```

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant D as Database
    C->>A: POST /auth/login
    A->>D: load user, verify Argon2
    A->>D: insert refresh token hash (family = jti)
    A-->>C: access JWT + HttpOnly refresh cookie
    C->>A: POST /auth/refresh (cookie)
    A->>D: find jti, compare hash, revoke old, insert new
    A-->>C: new access JWT + rotated cookie
    C->>A: POST /auth/refresh with old cookie (stolen)
    A->>D: old jti is revoked -> revoke entire family
    A-->>C: 401 reuse detected
```

*A rotated refresh token makes theft visible: the legitimate client and the thief cannot both keep refreshing.*

Rotation code:

```python
@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    db: DbSession,
    settings: SettingsDep,
    payload: RefreshRequest | None = None,
) -> TokenResponse:
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get(
        REFRESH_COOKIE
    )
    if not raw_token:
        raise UnauthorizedError("Missing refresh token")

    try:
        claims = decode_token(raw_token, settings, REFRESH_TOKEN)
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid or expired refresh token") from exc

    stored = db.scalar(select(RefreshToken).where(RefreshToken.jti == claims["jti"]))
    if stored is None or stored.token_hash != hash_token(raw_token):
        raise UnauthorizedError("Invalid or expired refresh token")

    now = _now()
    if stored.revoked_at is not None:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == stored.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        record_audit(
            db,
            action="auth.refresh_reuse",
            outcome="blocked",
            user_id=stored.user_id,
            request=request,
            detail={"family_id": stored.family_id},
        )
        db.commit()
        _clear_refresh_cookie(response)
        raise UnauthorizedError("Refresh token reuse detected; all sessions were revoked")

    if stored.expires_at <= now:
        raise UnauthorizedError("Invalid or expired refresh token")

    user = db.get(User, stored.user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User is not active")

    new_token, new_jti, _ = create_refresh_token(str(user.id), settings)
    stored.revoked_at = now
    stored.replaced_by_jti = new_jti
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=new_jti,
            token_hash=hash_token(new_token),
            family_id=stored.family_id,
            expires_at=now + timedelta(days=settings.refresh_token_days),
            ip=request.client.host if request.client else None,
            user_agent=(request.headers.get("user-agent") or "")[:255] or None,
        )
    )
    access_token, _ = create_access_token(str(user.id), user.role, settings)
    record_audit(db, action="auth.refresh", outcome="success", user_id=user.id, request=request)
    db.commit()
    _set_refresh_cookie(response, new_token, settings)
    return _token_response(user, access_token, settings)
```

Refresh with the cookie jar:

```bash
curl -s -b cookies.txt -c cookies.txt -X POST http://127.0.0.1:8000/api/v1/auth/refresh
```

Expected:

```json
{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...","token_type":"bearer","expires_in":900,"email_verified":true}
```

Reusing the old token:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<old refresh token>"}'
```

Expected (real run):

```json
{"type":"https://task-api.example/problems/unauthorized","title":"Unauthorized","status":401,"detail":"Refresh token reuse detected; all sessions were revoked","instance":"/api/v1/auth/refresh","code":"unauthorized","request_id":"..."}
```

Logout revokes the cookie’s token and clears the cookie. Reset-password revokes **all** refresh tokens for the user.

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

## Part C — Application security and the OWASP Top 10

### C.1 The map

| OWASP risk | What it looks like here | Default defense |
|---|---|---|
| **A01 Broken access control** | reading another user’s task | ownership dependency, 404, tests |
| **A02 Cryptographic failures** | plaintext passwords, weak hashing | Argon2, TLS, no secrets in code |
| **A03 Injection** | SQL built with f-strings | SQLAlchemy parameters, validation |
| **A04 Insecure design** | no lockout, no rate limit | threat model, limits, safe defaults |
| **A05 Security misconfiguration** | debug on in prod, default secret | validated settings, headers |
| **A06 Vulnerable components** | outdated dependency | `pip-audit`, Dependabot, pinning |
| **A07 Identification/auth failures** | credential stuffing | lockout, MFA, rate limit |
| **A08 Integrity failures** | unsigned updates, unsafe deserialization | trusted sources, no `pickle` on input |
| **A09 Logging/monitoring failures** | no audit trail | structured logs, audit log, alerts |
| **A10 SSRF** | server fetches arbitrary URL | allowlist, block private ranges |

### C.2 SQL injection

SQLAlchemy’s ORM and `text()` with bound parameters prevent injection:

```python
# Safe: the value is a bound parameter.
db.execute(text("SELECT * FROM tasks WHERE status = :status"), {"status": status})

# Dangerous: never do this with user input.
db.execute(text(f"SELECT * FROM tasks WHERE status = '{status}'"))
```

The dangerous version lets `status = "todo'; DROP TABLE tasks; --"` change the statement. ORM filters (`Task.status == status`) are parameterized for you.

### C.3 XSS

A JSON API is less exposed to XSS than an HTML app, but not immune:

- Return JSON, not HTML, from API routes.
- Never reflect user input into an HTML page without escaping.
- Keep `Content-Security-Policy: default-src 'none'` on API responses.
- If you add a frontend, use framework escaping and avoid `innerHTML` with untrusted data.
- Store tokens in `HttpOnly` cookies or memory, not `localStorage`, to reduce the impact of an XSS bug.

### C.4 CSRF

CSRF abuses the browser’s automatic cookie sending. This API uses two defenses:

1. Access tokens travel in the `Authorization` header, which a cross-site form cannot set.
2. The refresh cookie is `SameSite=Strict`, `HttpOnly`, and scoped to `/api/v1/auth`.

If you switch to cookie-based access tokens, add a CSRF token (double-submit cookie or synchronizer token) and check `Origin`/`Referer` for state-changing requests.

### C.5 SSRF, unsafe deserialization, and file uploads

- **SSRF:** if a feature fetches a URL (webhooks, image import), validate the scheme, resolve the host, and block loopback, link-local, and private ranges. An allowlist is stronger than a blocklist.
- **Unsafe deserialization:** never `pickle.loads`, `yaml.load` without `SafeLoader`, or `eval` untrusted data. Accept JSON with a schema.
- **File uploads:** validate size, content type, and magic bytes; store outside the web root; generate new names; never trust the extension; scan if you can; serve with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`. Chapter 11 covers uploads in depth.

### C.6 Security headers and secure cookies

`app/core/middleware.py` adds a small, safe set:

```python
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}
```

Auth responses also get `Cache-Control: no-store`, and when `SECURE_COOKIES=true` the app adds HSTS. Verified response headers from a live run:

```text
x-content-type-options: nosniff
x-frame-options: DENY
content-security-policy: default-src 'none'; frame-ancestors 'none'
```

### C.7 CORS is not CSRF protection

CORS controls which **origins** may read responses. It does not stop a cross-site form POST, and `allow_origins=["*"]` with credentials is dangerous. Keep the CORS allowlist explicit and never use a wildcard with cookies.

### C.8 Rate limiting, brute force, and DDoS

`FILE: app/core/rate_limit.py` — the local teaching implementation is a per-process sliding window:

```python
from collections import defaultdict, deque
import threading
import time


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def hit(self, key: str, limit: int, window_seconds: float) -> int | None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, int(hits[0] + window_seconds - now) + 1)
            hits.append(now)
            return None
```

In `app/api/v1/auth.py`, create one shared instance for login and MFA routes:

```python
from app.core.rate_limit import InMemoryRateLimiter

login_limiter = InMemoryRateLimiter()
```

It returns `Retry-After` and a `429`. For multiple workers, use Redis (Chapter 10). DDoS protection belongs at the edge (CDN/WAF); application rate limits are for fairness and credential attacks, not volumetric floods.

**Behind a proxy, `request.client.host` is the proxy.** If you deploy behind Nginx, a load balancer, or a platform router, either trust the platform's forwarding headers or every client shares one rate-limit bucket. Run Uvicorn with `--proxy-headers` and set `--forwarded-allow-ips` to the exact proxy addresses; never accept `X-Forwarded-For` from the public internet. If you cannot trust the header, rate-limit on an authenticated user id or an edge token instead of the IP.

### C.9 Dependency and secret hygiene

- Run `pip-audit` (or `uv pip audit`) in CI. **Verified 2026-12-03:** `uv run --with pip-audit pip-audit` reported `No known vulnerabilities found` for the `task-api` environment.
- Enable Dependabot or Renovate for patch updates.
- Pin application dependencies with a lockfile (`uv.lock` is committed).
- Enable secret scanning on the repository and block pushes that contain keys.
- Review new transitive dependencies; typosquatting is real.
- Never install from an untrusted index or run unpinned scripts in production.

### Checkpoint C

- [ ] `nosniff`, `DENY`, and CSP headers are present.
- [ ] Auth responses have `Cache-Control: no-store`.
- [ ] A bad login returns `401`; repeated attempts return `423`; a flood returns `429`.
- [ ] SQL examples use bound parameters or the ORM.
- [ ] CORS origins are explicit.
- [ ] The project has a plan for `pip-audit` and secret scanning.

### Active recall — Part C

**Basic (5)**
1. Which OWASP category is object-level authorization?
2. How does SQLAlchemy prevent SQL injection?
3. Why does `SameSite=Strict` help against CSRF?
4. Why is CORS not a CSRF defense?
5. What is SSRF, and why is an allowlist better than a blocklist?

**Conceptual (5)**
6. What do `nosniff` and `frame-ancestors 'none'` prevent?
7. Why is a per-process rate limiter insufficient in production?
8. Why should you avoid `pickle` for untrusted input?
9. What does `Cache-Control: no-store` protect on auth responses?
10. Why is dependency scanning a security control, not just maintenance?

**Coding (3)**
11. Write the security-headers middleware and the `no-store` rule for `/api/v1/auth`.
12. Write the CORS configuration for one production origin with credentials.
13. Write a rate-limit key that includes the IP and the normalized email.

**Real-world scenario (2)**
14. A stolen session cookie is replayed from another site. Which browser control blocks the cross-site request, and why is CORS irrelevant?
15. An upload declares `image/png` but contains a script. Which checks do you apply before trusting it?

**Explain it to a child (1)**
16. How would you explain CSRF to a 10-year-old?

### Production considerations — Part C

- Put TLS and HSTS in front of every environment that handles real credentials.
- Use a WAF/CDN for volumetric attacks and bot mitigation.
- Centralize security headers so every response gets them.
- Treat rate limits as configuration and monitor 429 rates.
- Run dependency and container scanning in CI, and fail the build on critical findings.
- Keep a vulnerability disclosure path and a patch SLA.

### Security notes — Part C

- Never return stack traces or SQL in production errors; Chapter 07’s problem details already avoid that.
- Never trust `Content-Type` alone for uploads.
- Do not log full request bodies on auth routes.
- Block dangerous HTTP methods at the edge if the API does not use them.

## Part D — Encryption, secrets, privacy, audit, and threat modeling

### D.1 Encoding vs hashing vs encryption

| Operation | Reversible? | Purpose | Example |
|---|---|---|---|
| **Encoding** | Yes, no key | Representation | Base64, URL encoding |
| **Hashing** | No | Integrity, password storage | SHA-256, Argon2 |
| **Encryption** | Yes, with key | Confidentiality | AES-GCM, TLS |

Base64 is not security. SHA-256 is not password storage. Encryption is not a password hash. Using the wrong one is a common and serious mistake.

### D.2 Symmetric, asymmetric, and TLS

- **Symmetric** (AES-GCM): one key encrypts and decrypts. Fast; use for data at rest and field-level encryption.
- **Asymmetric** (RSA, ECC): a public key encrypts or verifies, a private key decrypts or signs. Use for key exchange and signatures.
- **TLS** combines both: asymmetric handshake, symmetric session keys. It protects data **in transit**.

Use authenticated encryption (AES-GCM or ChaCha20-Poly1305), never a bare block cipher mode such as ECB. Never build your own crypto; use `cryptography`’s high-level recipes.

### D.3 Encryption at rest, in transit, and at the field level

- **In transit:** HTTPS everywhere, HSTS, secure cookies.
- **At rest:** disk/volume encryption and encrypted backups.
- **Field level:** encrypt only the fields that need it (for example a phone number or a government ID), with a key from a KMS. Field-level encryption complicates search and indexing; do not encrypt everything by reflex.
- **Passwords are never encrypted.** They are hashed.
- **Card data is never stored.** Use a payment provider’s hosted fields or tokens; the card number never touches your server. This keeps you out of most of PCI DSS scope.

### D.4 Secrets management

Environment variables are the minimum, not the finish line:

- `.env` is convenient locally and dangerous when committed, copied into images, or printed in logs.
- `SecretStr` hides values in reprs and logs:

```python
secret_key: SecretStr = Field(default=SecretStr(DEFAULT_DEV_SECRET), min_length=32)
```

- In production use a secrets manager (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault, HashiCorp Vault) and inject at runtime.
- Rotate keys on a schedule and after any suspected exposure. Keep a key id (`kid`) so old tokens can be verified during an overlap window.
- Never put secrets in Docker image layers, frontend bundles, mobile apps, or query strings.
- Add a pre-commit hook and CI secret scanner.

### D.5 Keeping secrets out of Git and logs

- Add `.env` to `.gitignore`; commit only `.env.example` with placeholders.
- If a secret is committed, **rotate it**; deleting the commit is not enough.
- Do not log `Authorization`, cookies, passwords, reset tokens, or full request bodies.
- The development email outbox is the one deliberate exception; it is disabled for production bodies.
- Scrub secrets from error trackers and traces.

### D.6 Audit logging

Authentication events are evidence. The `audit_logs` table records `action`, `outcome`, `user_id`, the request id, IP, user agent, and a JSON detail:

```python
def record_audit(
    db: Session,
    *,
    action: str,
    outcome: str,
    user_id: Any = None,
    request: Request | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    request_id = getattr(request.state, "request_id", None) if request is not None else None
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            outcome=outcome,
            request_id=request_id,
            ip=request.client.host if request and request.client else None,
            user_agent=(request.headers.get("user-agent") or "")[:255] if request else None,
            detail=detail,
        )
    )
```

This chapter audits `user.register`, `email.verify`, `auth.login`, `auth.refresh`, `auth.refresh_reuse`, `auth.logout`, `password.forgot`, and `password.reset`.

Rules:

- Append-only; do not let normal users edit or delete audit rows.
- Do not store secrets in `detail`.
- Include a request id and timestamp so logs can be correlated.
- Set a retention period and protect the table with least privilege.
- Alert on refresh reuse, repeated lockouts, and admin changes.

### D.7 Privacy basics

- **PII** is any data that identifies a person. Collect the minimum.
- **Data minimization:** do not collect a phone number “just in case.”
- **Retention:** define how long you keep logs, tokens, and accounts; delete on schedule.
- **Erasure:** support account deletion and remove or anonymize related PII, while keeping legally required records.
- **Access:** only staff who need PII should query it; log those queries.
- **Never store card data.** Use tokens from the payment provider.
- **Do not put PII in URLs** (they end up in logs and referrers).

### D.8 Threat modeling with STRIDE

Threat modeling is a short, structured conversation before code. For the login flow:

| STRIDE | Threat | Mitigation |
|---|---|---|
| **Spoofing** | attacker pretends to be a user | Argon2, MFA, verified email |
| **Tampering** | alter a JWT or token | signature verification, hashed tokens, TLS |
| **Repudiation** | deny doing an action | audit log with request id |
| **Information disclosure** | enumerate emails, leak tokens | generic errors, no token logs, `no-store` |
| **Denial of service** | credential stuffing, lockout abuse | rate limit, backoff, edge protection |
| **Elevation of privilege** | change `role` or `owner_id` | server-side role, mass-assignment guards |

Ask four questions for each feature:

1. What are we building? (a login flow, a reset flow, an export)
2. What can go wrong? (walk STRIDE)
3. What are we going to do about it? (a concrete control)
4. Did we do a good job? (tests, review, monitoring)

### Checkpoint D

- [ ] You can explain encoding vs hashing vs encryption without notes.
- [ ] `SECRET_KEY` comes from the environment and is hidden by `SecretStr`.
- [ ] No secret is committed; `.env` is ignored.
- [ ] Auth events appear in `audit_logs`.
- [ ] You can name the PII you store and the retention rule.
- [ ] You can run STRIDE on the password-reset flow.

### Active recall — Part D

**Basic (5)**
1. Why is Base64 not encryption?
2. When would you use symmetric vs asymmetric encryption?
3. Why are passwords hashed rather than encrypted?
4. What does a KMS protect that an environment variable does not?
5. What should you do first after committing a secret?

**Conceptual (5)**
6. Why is an append-only audit log more useful than ordinary application logs?
7. What is data minimization?
8. What is the STRIDE threat for changing a `role` field?
9. Why should card numbers never reach your server?
10. What is the difference between encryption at rest and in transit?

**Coding (3)**
11. Write a `SecretStr` setting and show how to pass its value to a library without logging it.
12. Write the `record_audit` call for a failed login; include the request so IP and request id are captured.
13. Build a four-row STRIDE table for the password-reset flow.

**Real-world scenario (2)**
14. A database backup is copied to a laptop and the laptop is lost. Which controls still protect the data, and which do not?
15. A developer commits `.env` and pushes. What is the first action, and why is deleting the commit insufficient?

**Explain it to a child (1)**
16. How would you explain encryption to a 10-year-old?

### Production considerations — Part D

- Use a managed KMS and rotate keys with a documented overlap window.
- Encrypt backups and test restore; an unreadable backup is not a backup.
- Keep audit logs in a separate, restricted store with retention and alerting.
- Document data flows and a retention schedule; privacy is an engineering requirement.
- Review third-party processors and their data handling.
- Run tabletop exercises for credential leaks and token theft.

### Security notes — Part D

- Never log decrypted secrets or PII.
- Never store encryption keys beside the encrypted data.
- Never use a static IV/nonce with AES-GCM.
- Do not assume “internal” traffic is safe; encrypt service-to-service too.
- Deleting a row is not always erasure if backups and logs retain it; document the policy.

## Part E — Test the security features

Authentication bugs are security bugs. The suite grows from 21 to 39 tests: 17 integration tests in `tests/test_auth.py`, one bcrypt-compatibility test in `tests/test_security.py`, plus the Chapter 06/07 tests that now run as an authenticated administrator.

If the suite fails with `database "ch06_test" does not exist`, create it once, exactly as in Chapter 06:

```bash
docker compose exec db psql -U app -d postgres -c "CREATE DATABASE ch06_test;"
```

The shared fixture changes shape. `client` is an **admin** so old task tests keep working; the new auth tests replace the header with a member token when they need one:

```python
# tests/conftest.py (authentication additions; keep the Chapter 06/07 imports)
TEST_PASSWORD = "correct-horse-battery-1"
ADMIN_EMAIL = "admin@example.com"


@pytest.fixture(scope="session", autouse=True)
def create_schema() -> Generator[None, None, None]:
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    yield
    Base.metadata.drop_all(test_engine)


@pytest.fixture(autouse=True)
def clean_tables() -> Generator[None, None, None]:
    login_limiter.reset()
    yield
    with test_engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE audit_logs, refresh_tokens, action_tokens, jobs, "
                "idempotency_records, comments, tasks, users RESTART IDENTITY CASCADE"
            )
        )
    login_limiter.reset()


def _install_db_override(session: Session) -> None:
    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    admin = User(
        email=ADMIN_EMAIL,
        hashed_password=hash_password(TEST_PASSWORD),
        display_name="Admin",
        full_name="Test Administrator",
        role="admin",
        is_verified=True,
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()

    _install_db_override(db_session)
    with TestClient(app) as test_client:
        app.state.session_factory = TestingSessionLocal
        login = test_client.post(
            "/api/v1/auth/login",
            json={"email": ADMIN_EMAIL, "password": TEST_PASSWORD},
        )
        assert login.status_code == 200, login.text
        test_client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
        yield test_client
    app.dependency_overrides.clear()
```

The tests read the verification link from a monkeypatched outbox, so no mail server is required:

```python
# tests/test_auth.py
import re
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

PASSWORD = "correct-horse-battery-1"
TOKEN_PATTERN = re.compile(r"token=([A-Za-z0-9_\-]+)")


@pytest.fixture
def outbox(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, str]]:
    sent: list[dict[str, str]] = []

    def fake_send(settings, to: str, subject: str, body: str) -> None:
        sent.append({"to": to, "subject": subject, "body": body})

    monkeypatch.setattr("app.api.v1.auth.send_email", fake_send)
    return sent


def extract_token(body: str) -> str:
    match = TOKEN_PATTERN.search(body)
    assert match is not None, body
    return match.group(1)


def register(client: TestClient, outbox: list[dict[str, str]], email: str) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": email.split("@")[0].title(), "password": PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, email: str, password: str = PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def register_verified(client: TestClient, outbox: list[dict[str, str]], email: str) -> None:
    register(client, outbox, email)
    verification = extract_token(outbox[-1]["body"])
    assert client.post("/api/v1/auth/verify-email", json={"token": verification}).status_code == 200


@contextmanager
def bearer(client: TestClient, token: str) -> Iterator[None]:
    previous = client.headers.get("Authorization")
    client.headers["Authorization"] = f"Bearer {token}"
    try:
        yield
    finally:
        if previous is None:
            client.headers.pop("Authorization", None)
        else:
            client.headers["Authorization"] = previous


def test_register_returns_unverified_user_and_sends_email(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    body = register(client, outbox, "ada@example.com")

    assert body["email"] == "ada@example.com"
    assert body["role"] == "member"
    assert body["is_verified"] is False
    assert "password" not in body
    assert "hashed_password" not in body
    assert outbox[-1]["to"] == "ada@example.com"
    assert "token=" in outbox[-1]["body"]


def test_login_requires_verified_email(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register(client, outbox, "ada@example.com")

    response = login(client, "ada@example.com")

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


def test_verification_token_is_single_use(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register(client, outbox, "ada@example.com")
    token = extract_token(outbox[-1]["body"])

    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 400
    assert login(client, "ada@example.com").status_code == 200
```

The refresh test proves rotation and reuse detection:

```python
def test_refresh_rotation_detects_reuse(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register_verified(client, outbox, "ada@example.com")
    assert login(client, "ada@example.com").status_code == 200
    old_refresh = client.cookies.get("refresh_token")
    assert old_refresh

    rotated = client.post("/api/v1/auth/refresh")

    assert rotated.status_code == 200
    assert rotated.json()["access_token"]
    assert client.cookies.get("refresh_token") != old_refresh

    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401
    assert "reuse" in reuse.json()["detail"].lower()
    assert client.post("/api/v1/auth/refresh").status_code == 401
```

The authorization test proves the IDOR fix without trusting the helper:

```python
def test_object_level_authorization_hides_other_tasks(
    client: TestClient, outbox: list[dict[str, str]]
) -> None:
    register_verified(client, outbox, "ada@example.com")
    member = login(client, "ada@example.com").json()["access_token"]
    admin_id = client.get("/api/v1/auth/me").json()["id"]

    created = client.post(
        "/api/v1/tasks",
        json={"owner_id": admin_id, "title": "Admin only"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    with bearer(client, member):
        hidden = client.get(f"/api/v1/tasks/{task_id}")
        forbidden_owner = client.post(
            "/api/v1/tasks",
            json={"owner_id": admin_id, "title": "Not mine"},
        )

    assert hidden.status_code == 404
    assert forbidden_owner.status_code == 403
```

Run the full suite and the type/lint checks:

```bash
uv run pytest -q
uv run ruff check app tests
uv run mypy app
```

Expected:

```text
.......................................                                   [100%]
39 passed, 1 warning in 48.14s
All checks passed!
Success: no issues found in 44 source files
```

The warning repeats the Starlette `httpx2` deprecation from Chapters 06 and 07. It does not affect the API.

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

Chapter 08 introduces the security foundation for [Project P2 — Secure E-commerce Backend](projects/P2-secure-ecommerce.md). You do not need to finish the whole commerce domain in this chapter; the later chapters extend it.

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
