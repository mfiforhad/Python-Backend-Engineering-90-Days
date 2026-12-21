from __future__ import annotations

import ipaddress
import os
import secrets
import socket
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from redis import Redis
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://p6_app:p6_app_local_only@localhost:5446/p6")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6396/0")
RATE_LIMIT = int(os.getenv("RATE_LIMIT_REQUESTS", "60"))
RATE_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BLOCKED_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal"}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=20, max_overflow=40)
redis = Redis.from_url(REDIS_URL, decode_responses=True)
app = FastAPI(title="P6 URL Shortener", version="0.1.0")


class LinkCreate(BaseModel):
    target_url: str = Field(min_length=10, max_length=4096)
    custom_code: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{4,16}$")
    expires_at: datetime | None = None


def validate_target(raw: str) -> str:
    parsed = urlsplit(raw)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise HTTPException(422, "Only absolute HTTP(S) URLs are allowed")
    if parsed.username or parsed.password:
        raise HTTPException(422, "Credentials in target URLs are not allowed")
    host = parsed.hostname.rstrip(".").lower()
    if host in BLOCKED_HOSTS or host.endswith((".localhost", ".local", ".internal", ".onion")):
        raise HTTPException(422, "Target host is not allowed")
    try:
        literal = ipaddress.ip_address(host)
        addresses = [literal]
    except ValueError:
        try:
            addresses = [ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)]
        except (OSError, ValueError):
            raise HTTPException(422, "Target host could not be safely resolved") from None
    if not addresses or any(not address.is_global for address in addresses):
        raise HTTPException(422, "Private, loopback, link-local and reserved targets are blocked")
    allowlist = {item.strip().lower() for item in os.getenv("P6_ALLOWED_HOSTS", "").split(",") if item.strip()}
    if allowlist and host not in allowlist:
        raise HTTPException(422, "Target host is not on the configured allowlist")
    return raw


def check_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"p6:create:{client_ip}"
    script = ("local n=redis.call('INCR',KEYS[1]); "
              "if n==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]) end; "
              "return {n,redis.call('TTL',KEYS[1])}")
    current, ttl = redis.eval(script, 1, key, RATE_WINDOW)
    if int(current) > RATE_LIMIT:
        raise HTTPException(429, "Creation rate limit exceeded",
                            headers={"Retry-After": str(max(1, int(ttl)))})


def new_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(8))


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict[str, str]:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    redis.ping()
    return {"status": "ready"}


@app.post("/api/v1/links", status_code=201)
def create_link(payload: LinkCreate, request: Request) -> dict[str, str | None]:
    check_rate_limit(request)
    target = validate_target(payload.target_url)
    if payload.expires_at and payload.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(422, "Expiry must be in the future")
    attempts = 1 if payload.custom_code else 5
    for _ in range(attempts):
        code = payload.custom_code or new_code()
        try:
            with engine.begin() as conn:
                conn.execute(text("""INSERT INTO links(code,target_url,expires_at)
                    VALUES (:code,:target,:expires)"""),
                    {"code": code, "target": target, "expires": payload.expires_at})
            return {"code": code, "short_path": f"/{code}",
                    "expires_at": payload.expires_at.isoformat() if payload.expires_at else None}
        except IntegrityError:
            if payload.custom_code:
                raise HTTPException(409, "Short code already exists") from None
    raise HTTPException(503, "Could not allocate a unique short code")


@app.get("/{code}")
def redirect(code: str) -> RedirectResponse:
    if not code.isascii() or not code.isalnum() or not 4 <= len(code) <= 16:
        raise HTTPException(404, "Short link not found")
    cache_key = f"p6:link:{code}"
    cached = redis.get(cache_key)
    if cached == "!missing":
        raise HTTPException(404, "Short link not found")
    if cached:
        target = cached
    else:
        with engine.connect() as conn:
            row = conn.execute(text("""SELECT target_url,expires_at FROM links
                WHERE code=:code AND active=true AND (expires_at IS NULL OR expires_at>now())"""),
                {"code": code}).mappings().first()
        if row is None:
            redis.setex(cache_key, 15, "!missing")
            raise HTTPException(404, "Short link not found")
        target = row["target_url"]
        ttl = 300
        if row["expires_at"] is not None:
            ttl = max(1, min(ttl, int((row["expires_at"] - datetime.now(timezone.utc)).total_seconds())))
        redis.setex(cache_key, ttl, target)
    # Analytics is appended to a Redis stream so redirect requests do not synchronously write PostgreSQL.
    redis.xadd("p6:clicks", {"code": code, "at": str(time.time()), "event_id": str(uuid4())},
               maxlen=1_000_000, approximate=True)
    return RedirectResponse(target, status_code=302, headers={"Cache-Control": "public, max-age=30"})


@app.get("/api/v1/links/{code}/stats")
def stats(code: str) -> dict[str, str | int]:
    with engine.connect() as conn:
        exists = conn.execute(text("SELECT 1 FROM links WHERE code=:code"), {"code": code}).scalar_one_or_none()
    if exists is None:
        raise HTTPException(404, "Short link not found")
    # Stream length is an operational backlog metric; click totals are materialized by the consumer.
    pending = redis.xlen("p6:clicks")
    return {"code": code, "pending_click_events": int(pending)}
