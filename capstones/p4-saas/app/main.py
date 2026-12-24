from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, cast
from uuid import UUID, uuid4

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
    multiprocess,
)
from pydantic import BaseModel, Field
from redis import Redis
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import SQLAlchemyError

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://p4_app:p4_app_local_only@localhost:5439/p4")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6389/0")
JWT_SECRET = os.getenv("JWT_SECRET", "local-development-secret-change-me-32-bytes")
TOKEN_TTL = 900
RATE_LIMIT = int(os.getenv("RATE_LIMIT_REQUESTS", "30"))
RATE_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
MAX_PENDING_JOBS = int(os.getenv("P4_MAX_PENDING_JOBS_PER_TENANT", "100"))
MAX_REPLICA_LAG_SECONDS = float(os.getenv("P4_MAX_REPLICA_LAG_SECONDS", "2"))
READ_YOUR_WRITES_SECONDS = int(os.getenv("P4_READ_YOUR_WRITES_SECONDS", "15"))
DB_POOL_SIZE = int(os.getenv("P4_DB_POOL_SIZE", "10"))
DB_MAX_OVERFLOW = int(os.getenv("P4_DB_MAX_OVERFLOW", "10"))
DB_POOL_TIMEOUT = int(os.getenv("P4_DB_POOL_TIMEOUT", "30"))
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=DB_POOL_SIZE,
                       max_overflow=DB_MAX_OVERFLOW, pool_timeout=DB_POOL_TIMEOUT)
redis = Redis.from_url(REDIS_URL, decode_responses=True)
REPLICA_URL = os.getenv("READ_REPLICA_DATABASE_URL")
replica_engine = create_engine(REPLICA_URL, pool_pre_ping=True, pool_size=5,
                               max_overflow=5, pool_timeout=DB_POOL_TIMEOUT) if REPLICA_URL else None
app = FastAPI(title="P4 Multi-tenant SaaS", version="0.1.0")
tracer_provider = TracerProvider(resource=Resource.create({"service.name": "p4-saas"}))
trace_endpoint = os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT")
if trace_endpoint:
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=trace_endpoint)))
trace.set_tracer_provider(tracer_provider)
SQLAlchemyInstrumentor().instrument(engine=engine)
if replica_engine is not None:
    SQLAlchemyInstrumentor().instrument(engine=replica_engine)
FastAPIInstrumentor.instrument_app(app)

# Only explicitly configured tenant IDs receive their own series; all others are grouped as
# "other" to bound cardinality and avoid turning arbitrary customer IDs into metric labels.
METRIC_TENANTS = {value.strip() for value in os.getenv("P4_METRIC_TENANTS", "").split(",") if value.strip()}
REQUESTS = Counter("p4_http_requests_total", "HTTP requests", ["method", "route", "status", "tenant"])
LATENCY = Histogram("p4_http_request_duration_seconds", "HTTP request duration",
                    ["method", "route", "tenant"])


@app.middleware("http")
async def observe_http(request: Request, call_next: Any) -> Response:
    started = time.perf_counter()
    response = await call_next(request)
    route_obj = request.scope.get("route")
    route = getattr(route_obj, "path", "unmatched")
    tenant = "other"
    try:
        principal = principal_from_request(request)
        if principal and principal["tenant_id"] in METRIC_TENANTS:
            tenant = principal["tenant_id"]
    except HTTPException:
        tenant = "unauthenticated"
    trace.get_current_span().set_attribute("tenant.id", tenant)
    if route != "/metrics":
        REQUESTS.labels(request.method, route, str(response.status_code), tenant).inc()
        LATENCY.labels(request.method, route, tenant).observe(time.perf_counter() - started)
    return response


if os.getenv("P4_ENABLE_FAILURE_INJECTION", "false").lower() == "true":
    @app.get("/__test/fail")
    def injected_failure() -> None:
        raise HTTPException(500, "intentional P4 observability failure injection")


@app.get("/metrics")
def metrics() -> Response:
    if os.getenv("PROMETHEUS_MULTIPROC_DIR"):
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


class Signup(BaseModel):
    tenant_name: str = Field(min_length=2, max_length=120)
    tenant_slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,48}$")
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=256)


class Login(BaseModel):
    tenant_slug: str
    email: str
    password: str


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class JobIn(BaseModel):
    metric: str = Field(min_length=1, max_length=80)
    quantity: int = Field(gt=0, le=1000000)


def password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return base64.urlsafe_b64encode(salt + digest).decode()


def password_matches(password: str, encoded: str) -> bool:
    try:
        raw = base64.urlsafe_b64decode(encoded.encode())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), raw[:16], 310_000)
        return hmac.compare_digest(actual, raw[16:])
    except (ValueError, TypeError):
        return False


def principal_from_request(request: Request) -> dict[str, str] | None:
    header = request.headers.get("Authorization", "")
    if not header:
        return None
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "Invalid bearer token")
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return {"user_id": str(UUID(claims["sub"])), "tenant_id": str(UUID(claims["tenant_id"])),
                "role": str(claims["role"])}
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise HTTPException(401, "Invalid or expired token") from None


@contextmanager
def tenant_transaction(principal: dict[str, str] | None = None) -> Generator[Connection]:
    with engine.begin() as conn:
        if principal:
            conn.execute(text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                         {"tenant_id": principal["tenant_id"]})
        yield conn


def require_principal(request: Request) -> dict[str, str]:
    principal = principal_from_request(request)
    if principal is None:
        raise HTTPException(401, "Authentication required")
    return principal


def require_admin(principal: dict[str, str] = Depends(require_principal)) -> dict[str, str]:
    if principal["role"] not in {"owner", "admin"}:
        raise HTTPException(403, "Administrator role required")
    return principal


def rate_limit(principal: dict[str, str] = Depends(require_principal)) -> None:
    key = f"p4:rate:{principal['tenant_id']}"
    script = (
        "local capacity=tonumber(ARGV[1]); local refill=tonumber(ARGV[2]); "
        "local now=tonumber(ARGV[3]); "
        "local values=redis.call('HMGET',KEYS[1],'tokens','updated'); "
        "local tokens=tonumber(values[1]) or capacity; "
        "local updated=tonumber(values[2]) or now; "
        "tokens=math.min(capacity,tokens+math.max(0,now-updated)*refill); "
        "if tokens<1 then "
        "local retry=math.ceil((1-tokens)/refill); "
        "redis.call('HSET',KEYS[1],'tokens',tokens,'updated',now); "
        "redis.call('EXPIRE',KEYS[1],math.ceil(capacity/refill*2)); "
        "return {0,retry}; end; "
        "tokens=tokens-1; redis.call('HSET',KEYS[1],'tokens',tokens,'updated',now); "
        "redis.call('EXPIRE',KEYS[1],math.ceil(capacity/refill*2)); return {1,0}"
    )
    allowed, retry_after = cast(
        tuple[int, int],
        redis.eval(script, 1, key, str(RATE_LIMIT), str(RATE_LIMIT / RATE_WINDOW),
                   str(time.time())),
    )
    if int(allowed) == 0:
        raise HTTPException(429, "Tenant rate limit exceeded",
                            headers={"Retry-After": str(max(1, int(retry_after)))})


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict[str, str]:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    redis.ping()
    return {"status": "ready"}


@app.post("/api/v1/tenants", status_code=201)
def signup(payload: Signup) -> dict[str, str]:
    tenant_id, user_id = uuid4(), uuid4()
    try:
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO tenants(id,name,slug) VALUES (:id,:name,:slug)"),
                         {"id": tenant_id, "name": payload.tenant_name, "slug": payload.tenant_slug})
            conn.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"),
                         {"tenant": str(tenant_id)})
            conn.execute(text("""INSERT INTO users(id,tenant_id,email,password_hash,role)
                VALUES (:id,:tenant,:email,:password,'owner')"""),
                {"id": user_id, "tenant": tenant_id, "email": payload.email.lower(),
                 "password": password_hash(payload.password)})
    except Exception as exc:
        if "unique" in str(exc).lower():
            raise HTTPException(409, "Tenant slug or email already exists") from None
        raise
    return {"tenant_id": str(tenant_id), "owner_user_id": str(user_id)}


@app.post("/api/v1/auth/login")
def login(payload: Login) -> dict[str, str]:
    with tenant_transaction() as conn:
        row = conn.execute(text("""SELECT * FROM p4_auth_lookup(:slug,:email)"""),
            {"slug": payload.tenant_slug, "email": payload.email}).mappings().first()
    if not row or not row["is_active"] or not password_matches(payload.password, row["password_hash"]):
        raise HTTPException(401, "Invalid credentials")
    now = int(time.time())
    token = jwt.encode({"sub": str(row["id"]), "tenant_id": str(row["tenant_id"]),
                        "role": row["role"], "iat": now, "exp": now + TOKEN_TTL},
                       JWT_SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "expires_in": str(TOKEN_TTL)}


@app.get("/api/v1/projects")
def list_projects(
    principal: dict[str, str] = Depends(require_principal),
    _: None = Depends(rate_limit),
) -> list[dict[str, str]]:
    with tenant_transaction(principal) as conn:
        rows = conn.execute(text("SELECT id,name,created_at FROM projects ORDER BY created_at DESC"))
        return [{"id": str(r.id), "name": r.name, "created_at": r.created_at.isoformat()} for r in rows]


@app.post("/api/v1/projects", status_code=201)
def create_project(
    payload: ProjectIn, principal: dict[str, str] = Depends(require_principal),
    _: None = Depends(rate_limit),
) -> dict[str, str]:
    with tenant_transaction(principal) as conn:
        row = conn.execute(text("""INSERT INTO projects(tenant_id,name)
            VALUES (:tenant,:name) RETURNING id,name,created_at"""),
            {"tenant": principal["tenant_id"], "name": payload.name}).mappings().one()
        conn.execute(text("""INSERT INTO usage_events(tenant_id,event_key,metric,quantity)
            VALUES (:tenant,:key,'project.created',1) ON CONFLICT (tenant_id,event_key) DO NOTHING"""),
            {"tenant": principal["tenant_id"], "key": f"project:{row['id']}"})
    result = {"id": str(row["id"]), "name": row["name"], "created_at": row["created_at"].isoformat()}
    redis.setex(f"p4:rw:{principal['tenant_id']}:{row['id']}", READ_YOUR_WRITES_SECONDS, "1")
    redis.setex(f"p4:project:{principal['tenant_id']}:{row['id']}", 60, json.dumps(result))
    return result


@app.get("/api/v1/projects/{project_id}")
def get_project(
    project_id: UUID, principal: dict[str, str] = Depends(require_principal),
    _: None = Depends(rate_limit),
) -> dict[str, str]:
    cache_key = f"p4:project:{principal['tenant_id']}:{project_id}"
    cached = cast(str | None, redis.get(cache_key))
    if cached:
        return json.loads(cached)
    read_your_writes = redis.exists(f"p4:rw:{principal['tenant_id']}:{project_id}")
    row = None
    if replica_engine is not None and not read_your_writes:
        try:
            with replica_engine.begin() as replica:
                replica.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"),
                                {"tenant": principal["tenant_id"]})
                lag: float = float(replica.execute(text("""SELECT COALESCE(
                    EXTRACT(EPOCH FROM now()-pg_last_xact_replay_timestamp()),0)""")).scalar_one())
                if lag <= MAX_REPLICA_LAG_SECONDS:
                    row = replica.execute(text("SELECT id,name,created_at FROM projects WHERE id=:id"),
                                          {"id": project_id}).mappings().first()
        except SQLAlchemyError:
            # A failed replica read is not allowed to turn a tenant-scoped read into an outage.
            row = None
    if row is None:
        # Recent writes, stale replicas, and replica misses fall back to the primary.
        with tenant_transaction(principal) as conn:
            row = conn.execute(text("SELECT id,name,created_at FROM projects WHERE id=:id"),
                               {"id": project_id}).mappings().first()
    if row is None:
        raise HTTPException(404, "Project not found")
    result = {"id": str(row["id"]), "name": row["name"], "created_at": row["created_at"].isoformat()}
    redis.setex(cache_key, 60, json.dumps(result))
    return result


@app.get("/api/v1/admin/users")
def admin_users(
    email_prefix: str | None = None, limit: int = 50,
    principal: dict[str, str] = Depends(require_admin), _: None = Depends(rate_limit),
) -> list[dict[str, str]]:
    if not 1 <= limit <= 100:
        raise HTTPException(422, "Limit must be between 1 and 100")
    with tenant_transaction(principal) as conn:
        rows = conn.execute(text("""SELECT id,email,role FROM users
            WHERE (:prefix IS NULL OR email LIKE :prefix || '%')
            ORDER BY email LIMIT :limit"""),
            {"prefix": email_prefix.lower() if email_prefix else None, "limit": limit})
        return [{"id": str(r.id), "email": r.email, "role": r.role} for r in rows]


@app.get("/api/v1/usage")
def usage_summary(
    principal: dict[str, str] = Depends(require_principal),
    _: None = Depends(rate_limit),
) -> list[dict[str, str | int]]:
    with tenant_transaction(principal) as conn:
        rows = conn.execute(text("""SELECT metric,sum(quantity)::bigint AS quantity
            FROM usage_events GROUP BY metric ORDER BY metric"""))
        return [{"metric": r.metric, "quantity": int(r.quantity)} for r in rows]

def process_job(job_id: UUID, tenant_id: UUID) -> bool:
    """Process a durable job once; the usage event's unique key is the effect guard."""
    with engine.begin() as conn:
        conn.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"),
                     {"tenant": str(tenant_id)})
        job = conn.execute(text("SELECT id,job_type,payload,status FROM jobs WHERE id=:id FOR UPDATE"),
                           {"id": job_id}).mappings().first()
        if job is None or job["status"] == "done":
            return False
        payload = job["payload"] if isinstance(job["payload"], dict) else json.loads(job["payload"])
        conn.execute(text("""INSERT INTO usage_events(tenant_id,event_key,metric,quantity)
            VALUES (:tenant,:key,:metric,:quantity) ON CONFLICT(tenant_id,event_key) DO NOTHING"""),
            {"tenant": str(tenant_id), "key": f"job:{job_id}",
             "metric": payload["metric"], "quantity": int(payload["quantity"])})
        conn.execute(text("UPDATE jobs SET status='done',completed_at=now() WHERE id=:id"),
                     {"id": job_id})
        return True


@app.post("/api/v1/jobs", status_code=202)
def enqueue_job(
    payload: JobIn, idempotency_key: str = Header(alias="Idempotency-Key"),
    principal: dict[str, str] = Depends(require_principal),
) -> dict[str, str]:
    if not idempotency_key or len(idempotency_key) > 128:
        raise HTTPException(422, "A bounded Idempotency-Key is required")
    tenant_id = principal["tenant_id"]
    with tenant_transaction(principal) as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:tenant,0))"),
                     {"tenant": tenant_id})
        existing = conn.execute(text("""SELECT id,status FROM jobs
            WHERE tenant_id=:tenant AND job_key=:key"""),
            {"tenant": tenant_id, "key": idempotency_key}).mappings().first()
        if existing:
            return {"job_id": str(existing["id"]), "status": existing["status"]}
        pending: int = int(conn.execute(text("""SELECT count(*) FROM jobs
            WHERE tenant_id=:tenant AND status='queued'"""), {"tenant": tenant_id}).scalar_one())
        if pending >= MAX_PENDING_JOBS:
            raise HTTPException(429, "Tenant job queue is full", headers={"Retry-After": "5"})
        row = conn.execute(text("""INSERT INTO jobs(tenant_id,job_key,job_type,payload)
            VALUES (:tenant,:key,'usage',CAST(:payload AS jsonb)) RETURNING id,status"""),
            {"tenant": tenant_id, "key": idempotency_key,
             "payload": json.dumps(payload.model_dump())}).mappings().one()
        return {"job_id": str(row["id"]), "status": row["status"]}


@app.post("/api/v1/admin/users/{user_id}/role")
def change_role(
    user_id: UUID, role: str, principal: dict[str, str] = Depends(require_admin),
) -> dict[str, str]:
    if role not in {"admin", "member"}:
        raise HTTPException(422, "Role must be admin or member")
    with tenant_transaction(principal) as conn:
        row = conn.execute(text("""UPDATE users SET role=:role WHERE id=:id
            RETURNING id,email,role"""), {"role": role, "id": user_id}).mappings().first()
        if row is None:
            raise HTTPException(404, "User not found")
        conn.execute(text("""INSERT INTO audit_log(tenant_id,actor_id,action,resource,metadata)
            VALUES (:tenant,:actor,'user.role_changed',:resource,CAST(:metadata AS jsonb))"""),
            {"tenant": principal["tenant_id"], "actor": principal["user_id"],
             "resource": f"user:{user_id}", "metadata": json.dumps({"role": role})})
        return {"id": str(row["id"]), "email": row["email"], "role": row["role"]}


@app.get("/api/v1/admin/audit")
def list_audit(
    _: None = Depends(rate_limit), principal: dict[str, str] = Depends(require_admin),
) -> list[dict[str, str]]:
    with tenant_transaction(principal) as conn:
        rows = conn.execute(text("SELECT action,resource,created_at FROM audit_log ORDER BY created_at DESC"))
        return [{"action": r.action, "resource": r.resource, "created_at": r.created_at.isoformat()} for r in rows]

def run_pending_jobs(batch_size: int = 100) -> int:
    with engine.connect() as conn:
        tenants = cast(list[UUID], conn.execute(
            text("SELECT id FROM tenants ORDER BY created_at")).scalars().all())
    processed = 0
    for tenant_id in tenants:
        with engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"),
                         {"tenant": str(tenant_id)})
            job_ids = cast(list[UUID], conn.execute(text("""SELECT id FROM jobs WHERE status='queued'
                ORDER BY created_at LIMIT :limit"""), {"limit": batch_size}).scalars().all())
        for job_id in job_ids:
            processed += int(process_job(job_id, tenant_id))
    return processed
