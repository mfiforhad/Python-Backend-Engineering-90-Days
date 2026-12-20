# 08.2 — Registration, Login, and Token Lifecycle

Implement registration, verification, login, access tokens, refresh rotation, revocation, and reuse detection.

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
