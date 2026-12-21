from __future__ import annotations

import ipaddress
import json
import os
import re
import secrets
import socket
import time
from datetime import UTC, datetime
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from redis import Redis
from redis.exceptions import ResponseError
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
    if payload.expires_at and payload.expires_at.tzinfo is None:
        raise HTTPException(422, "Expiry must include a timezone")
    if payload.expires_at and payload.expires_at <= datetime.now(UTC):
        raise HTTPException(422, "Expiry must be in the future")
    attempts = 1 if payload.custom_code else 5
    for _ in range(attempts):
        code = payload.custom_code or new_code()
        try:
            with engine.begin() as conn:
                conn.execute(text("""INSERT INTO links(code,target_url,expires_at)
                    VALUES (:code,:target,:expires)"""),
                    {"code": code, "target": target, "expires": payload.expires_at})
            # A prior negative lookup may have cached this exact custom code as missing.
            # Invalidate after the durable insert so newly created links become visible.
            redis.delete(f"p6:link:{code}")
            return {"code": code, "short_path": f"/{code}",
                    "expires_at": payload.expires_at.isoformat() if payload.expires_at else None}
        except IntegrityError:
            if payload.custom_code:
                raise HTTPException(409, "Short code already exists") from None
    raise HTTPException(503, "Could not allocate a unique short code")


@app.get("/{code}")
def redirect(code: str, request: Request) -> RedirectResponse:
    if re.fullmatch(r"[A-Za-z0-9_-]{4,16}", code) is None:
        raise HTTPException(404, "Short link not found")
    cache_key = f"p6:link:{code}"
    cached = redis.get(cache_key)
    if cached == "!missing":
        raise HTTPException(404, "Short link not found")
    expires_at: datetime | None = None
    if cached:
        try:
            cached_value = json.loads(cached)
            target = cached_value["target_url"]
            expires_at = (
                datetime.fromisoformat(cached_value["expires_at"])
                if cached_value.get("expires_at") else None
            )
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            # Accept legacy target-only cache entries until their short TTL expires.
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
        expires_at = row["expires_at"]
        ttl = 300
        if expires_at is not None:
            ttl = max(1, min(ttl, int((expires_at - datetime.now(UTC)).total_seconds())))
        redis.setex(cache_key, ttl, json.dumps({
            "target_url": target,
            "expires_at": expires_at.isoformat() if expires_at else None,
        }))
    cache_max_age = 30
    if expires_at is not None:
        remaining = int((expires_at - datetime.now(UTC)).total_seconds())
        if remaining <= 0:
            redis.delete(cache_key)
            raise HTTPException(404, "Short link not found")
        cache_max_age = min(cache_max_age, remaining)
    # Nginx mirrors every edge request to /internal/click/{code}, including
    # cache hits. Direct TestClient/local-origin requests retain this fallback.
    if request.headers.get("x-p6-edge-cache") != "true":
        redis.xadd("p6:clicks", {"code": code, "at": str(time.time()), "event_id": str(uuid4())})
    return RedirectResponse(
        target, status_code=302, headers={"Cache-Control": f"public, max-age={cache_max_age}"}
    )


@app.post("/internal/click/{code}", status_code=204, include_in_schema=False)
def record_edge_click(code: str) -> Response:
    """Record a click mirrored by the private Nginx edge location."""
    if re.fullmatch(r"[A-Za-z0-9_-]{4,16}", code) is None:
        raise HTTPException(404, "Short link not found")
    cached = redis.get(f"p6:link:{code}")
    valid = False
    if cached and cached != "!missing":
        try:
            value = json.loads(cached)
            expires_at = datetime.fromisoformat(value["expires_at"]) if value.get("expires_at") else None
            valid = expires_at is None or expires_at > datetime.now(UTC)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            # A legacy target-only cache entry is still a positive cache entry.
            valid = True
    if not valid:
        with engine.connect() as conn:
            valid = conn.execute(text("""SELECT EXISTS(
                SELECT 1 FROM links WHERE code=:code AND active=true
                AND (expires_at IS NULL OR expires_at>now())
            )"""), {"code": code}).scalar_one()
    if valid:
        redis.xadd("p6:clicks", {"code": code, "at": str(time.time()), "event_id": str(uuid4())})
    return Response(status_code=204)


def process_click_batch(consumer: str = "analytics-1", batch_size: int = 100) -> int:
    try:
        redis.xgroup_create("p6:clicks", "p6-analytics", id="0-0", mkstream=True)
    except ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise
    claimed = redis.xautoclaim("p6:clicks", "p6-analytics", consumer,
                               min_idle_time=30_000, start_id="0-0", count=batch_size)
    events_to_process = list(claimed[1])
    remaining = max(0, batch_size - len(events_to_process))
    if remaining:
        batches = redis.xreadgroup("p6-analytics", consumer, {"p6:clicks": ">"}, count=remaining, block=1)
        for _, new_events in batches:
            events_to_process.extend(new_events)
    processed = 0
    for stream_id, fields in events_to_process:
            event_id = UUID(fields["event_id"])
            with engine.begin() as conn:
                inserted = conn.execute(text("""INSERT INTO click_events(event_id,code)
                    VALUES (:event,:code) ON CONFLICT(event_id) DO NOTHING RETURNING event_id"""),
                    {"event": event_id, "code": fields["code"]}).scalar_one_or_none()
                if inserted is not None:
                    conn.execute(text("""INSERT INTO link_stats(code,clicks)
                        VALUES (:code,1) ON CONFLICT(code) DO UPDATE
                        SET clicks=link_stats.clicks+1,updated_at=now()"""),
                        {"code": fields["code"]})
            # Ack only after the database commit; event_id uniqueness makes redelivery harmless.
            redis.xack("p6:clicks", "p6-analytics", stream_id)
            processed += 1
    try:
        group = next(item for item in redis.xinfo_groups("p6:clicks")
                     if item["name"] == "p6-analytics")
        if int(group.get("pending", 0)) == 0 and group.get("lag") == 0:
            redis.xtrim("p6:clicks", maxlen=100_000, approximate=True)
    except (ResponseError, StopIteration):
        pass
    return processed


@app.get("/api/v1/links/{code}/stats")
def stats(code: str) -> dict[str, str | int]:
    with engine.connect() as conn:
        row = conn.execute(text("""SELECT l.code,COALESCE(s.clicks,0) AS clicks
            FROM links l LEFT JOIN link_stats s ON s.code=l.code WHERE l.code=:code"""),
            {"code": code}).mappings().first()
    if row is None:
        raise HTTPException(404, "Short link not found")
    try:
        pending = int(redis.xpending("p6:clicks", "p6-analytics")["pending"])
    except ResponseError:
        pending = 0
    return {"code": row["code"], "clicks": int(row["clicks"]),
            "pending_click_events": pending, "stream_length": int(redis.xlen("p6:clicks"))}
