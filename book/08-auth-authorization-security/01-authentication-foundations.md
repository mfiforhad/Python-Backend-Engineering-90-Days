# 08.1 — Authentication Foundations

> **You are here:** Stage 3 → [00 Setup](../00-setup.md) → [01 Web Fundamentals](../01-web-fundamentals/README.md) → [02 Git & First Deployment](../02-git-and-first-deployment.md) → [02a Linux, WSL2 & Shells](../02a-linux-wsl2-and-shells.md) → [03 SQL & Database Design](../03-sql-and-database-design/README.md) → [04 PostgreSQL Engineering](../04-postgresql-engineering/README.md) → [05 Python, SQLAlchemy & Alembic](../05-python-sqlalchemy-alembic/README.md) → [06 FastAPI Fundamentals](../06-fastapi-fundamentals/README.md) → [07 Professional FastAPI](../07-professional-fastapi/README.md) → **08 Auth, Authorization & Security** → 09 Async Python & Concurrency
>
> **Roadmap reference:** [Part 8 — Authentication, Authorization, and Security](../../archive/Python-Backend-Engineering-90-Days.md#part-8-authentication-authorization-and-security)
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
