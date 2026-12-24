from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import datetime
from typing import Self
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

os.environ.setdefault("DATABASE_URL", os.getenv("TEST_DATABASE_URL", "postgresql+psycopg://p4_app:p4_app_local_only@localhost:5439/p4"))
os.environ.setdefault("REDIS_URL", os.getenv("TEST_REDIS_URL", "redis://localhost:6389/0"))
os.environ.setdefault("JWT_SECRET", "test-secret-with-more-than-32-bytes-for-p4")

from app import main
from app.main import app, engine, password_hash, redis

client = TestClient(app)
admin_engine = create_engine(os.getenv("ADMIN_DATABASE_URL", "postgresql+psycopg://p4_admin:p4_admin_local_only@localhost:5439/p4"))


@pytest.fixture(autouse=True)
def clean_state() -> Iterator[None]:
    with admin_engine.begin() as conn:
        conn.execute(text("TRUNCATE audit_log,usage_events,projects,users,tenants CASCADE"))
    redis.flushdb()
    yield
    with admin_engine.begin() as conn:
        conn.execute(text("TRUNCATE audit_log,usage_events,projects,users,tenants CASCADE"))
    redis.flushdb()


def tenant(slug: str, email: str) -> tuple[str, str]:
    created = client.post("/api/v1/tenants", json={
        "tenant_name": f"Tenant {slug}", "tenant_slug": slug,
        "email": email, "password": "correct-horse-battery-staple",
    })
    assert created.status_code == 201, created.text
    login = client.post("/api/v1/auth/login", json={
        "tenant_slug": slug, "email": email, "password": "correct-horse-battery-staple",
    })
    assert login.status_code == 200, login.text
    return created.json()["tenant_id"], login.json()["access_token"]


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_m1_cross_tenant_id_is_404_and_raw_rls_isolated() -> None:
    _, token_a = tenant("tenant-a", "a@example.test")
    tenant_b, token_b = tenant("tenant-b", "b@example.test")
    created = client.post("/api/v1/projects", headers=headers(token_a), json={"name": "private"})
    assert created.status_code == 201
    project_id = created.json()["id"]
    assert client.get(f"/api/v1/projects/{project_id}", headers=headers(token_b)).status_code == 404
    with engine.begin() as conn:
        conn.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"), {"tenant": tenant_b})
        assert conn.execute(text("SELECT count(*) FROM projects WHERE id=:id"),
                            {"id": project_id}).scalar_one() == 0


def test_m1_rls_disabled_negative_control() -> None:
    _, token_a = tenant("tenant-a", "a@example.test")
    created = client.post("/api/v1/projects", headers=headers(token_a), json={"name": "policy-control"})
    project_id = created.json()["id"]
    with admin_engine.begin() as conn:
        conn.execute(text("ALTER TABLE projects DISABLE ROW LEVEL SECURITY"))
    try:
        with engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"),
                         {"tenant": "00000000-0000-0000-0000-000000000001"})
            assert conn.execute(text("SELECT count(*) FROM projects WHERE id=:id"),
                                {"id": project_id}).scalar_one() == 1
    finally:
        with admin_engine.begin() as conn:
            conn.execute(text("ALTER TABLE projects ENABLE ROW LEVEL SECURITY"))
            conn.execute(text("ALTER TABLE projects FORCE ROW LEVEL SECURITY"))


def test_m2_member_forbidden_and_rate_limit_is_per_tenant() -> None:
    _, owner_a = tenant("tenant-a", "a@example.test")
    _, owner_b = tenant("tenant-b", "b@example.test")
    # A second user is created through the admin fixture path solely to issue a member token.
    with admin_engine.begin() as conn:
        tenant_id = conn.execute(text("SELECT id FROM tenants WHERE slug='tenant-a'")).scalar_one()
        conn.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"), {"tenant": str(tenant_id)})
        conn.execute(text("""INSERT INTO users(tenant_id,email,password_hash,role)
            VALUES (:tenant,'member@example.test',:hash,'member') RETURNING id"""),
            {"tenant": tenant_id, "hash": password_hash("member-password-123")}).scalar_one()
    member_login = client.post("/api/v1/auth/login", json={
        "tenant_slug": "tenant-a", "email": "member@example.test", "password": "member-password-123",
    })
    assert member_login.status_code == 200
    member = member_login.json()["access_token"]
    assert client.get("/api/v1/admin/users", headers=headers(member)).status_code == 403
    for _ in range(35):
        response = client.get("/api/v1/projects", headers=headers(owner_a))
    assert response.status_code == 429
    assert "Retry-After" in response.headers
    assert client.get("/api/v1/projects", headers=headers(owner_b)).status_code == 200


def test_m3_cache_keys_are_tenant_scoped_and_two_second_replica_lag_is_safe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tenant_a, token_a = tenant("tenant-a", "a@example.test")
    tenant_b, token_b = tenant("tenant-b", "b@example.test")
    created = client.post("/api/v1/projects", headers=headers(token_a), json={"name": "fresh-write"})
    project_id = created.json()["id"]
    key_a = f"p4:project:{tenant_a}:{project_id}"
    key_b = f"p4:project:{tenant_b}:{project_id}"
    assert redis.exists(key_a) == 1
    assert redis.exists(key_b) == 0
    cross_tenant = client.get(f"/api/v1/projects/{project_id}", headers=headers(token_b))
    assert cross_tenant.status_code == 404

    class UnavailableReplica:
        def begin(self) -> None:
            raise AssertionError("read-your-writes window must pin the primary")

    monkeypatch.setattr(main, "replica_engine", UnavailableReplica())
    redis.delete(key_a)
    immediate_read = client.get(f"/api/v1/projects/{project_id}", headers=headers(token_a))
    assert immediate_read.status_code == 200

    row = {"id": UUID(project_id), "name": "fresh-write",
           "created_at": datetime.fromisoformat(created.json()["created_at"])}

    class QueryResult:
        def __init__(self, value: object = None, result_row: dict[str, object] | None = None) -> None:
            self.value = value
            self.result_row = result_row

        def scalar_one(self) -> object:
            return self.value

        def mappings(self) -> QueryResult:
            return self

        def first(self) -> dict[str, object] | None:
            return self.result_row

    class LaggingConnection:
        def __init__(self, lag: float) -> None:
            self.lag = lag

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def execute(self, statement: object, params: object = None) -> QueryResult:
            if "pg_last_xact_replay_timestamp" in str(statement):
                return QueryResult(value=self.lag)
            return QueryResult(result_row=row)

    class LaggingReplica:
        def __init__(self, lag: float) -> None:
            self.lag = lag

        def begin(self) -> LaggingConnection:
            return LaggingConnection(self.lag)

    redis.delete(key_a, f"p4:rw:{tenant_a}:{project_id}")
    monkeypatch.setattr(main, "replica_engine", LaggingReplica(2.0))
    within_budget = client.get(f"/api/v1/projects/{project_id}", headers=headers(token_a))
    assert within_budget.status_code == 200
    assert within_budget.json()["name"] == "fresh-write"

    redis.delete(key_a)
    monkeypatch.setattr(main, "replica_engine", LaggingReplica(2.01))
    over_budget = client.get(f"/api/v1/projects/{project_id}", headers=headers(token_a))
    assert over_budget.status_code == 200
    assert over_budget.json()["name"] == "fresh-write"


def test_m4_replayed_job_is_idempotent_and_admin_action_is_audited() -> None:
    tenant_id, owner = tenant("tenant-a", "a@example.test")
    queued = client.post("/api/v1/jobs", headers={**headers(owner), "Idempotency-Key": "usage-job-1"},
                         json={"metric": "api.calls", "quantity": 7})
    assert queued.status_code == 202
    job_id = UUID(queued.json()["job_id"])
    assert main.run_pending_jobs() == 1
    assert main.run_pending_jobs() == 0
    with engine.begin() as conn:
        conn.execute(text("SELECT set_config('app.tenant_id',:tenant,true)"), {"tenant": tenant_id})
        assert conn.execute(text("SELECT count(*) FROM usage_events WHERE event_key=:key"),
                            {"key": f"job:{job_id}"}).scalar_one() == 1
        member_id = conn.execute(text("""INSERT INTO users(tenant_id,email,password_hash,role)
            VALUES (:tenant,'member@example.test',:hash,'member') RETURNING id"""),
            {"tenant": tenant_id, "hash": password_hash("member-password-123")}).scalar_one()
    usage = client.get("/api/v1/usage", headers=headers(owner))
    assert usage.status_code == 200
    assert any(item["metric"] == "api.calls" and item["quantity"] == 7 for item in usage.json())
    changed = client.post(f"/api/v1/admin/users/{member_id}/role?role=admin", headers=headers(owner))
    assert changed.status_code == 200
    audit = client.get("/api/v1/admin/audit", headers=headers(owner))
    assert audit.status_code == 200
    assert any(item["action"] == "user.role_changed" for item in audit.json())


def test_m5_red_metrics_endpoint_exposes_route_latency_and_status() -> None:
    assert client.get("/healthz").status_code == 200
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "p4_http_requests_total" in response.text
    assert "p4_http_request_duration_seconds_bucket" in response.text
    failure = client.get("/__test/fail")
    assert failure.status_code == 500
    metrics_after_failure = client.get("/metrics")
    assert 'route="/__test/fail"' in metrics_after_failure.text
    assert 'status="500"' in metrics_after_failure.text

def test_m2_tenant_job_queue_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    _, owner = tenant("tenant-a", "a@example.test")
    monkeypatch.setattr(main, "MAX_PENDING_JOBS", 1)
    first = client.post("/api/v1/jobs", headers={**headers(owner), "Idempotency-Key": "bounded-1"},
                        json={"metric": "api.calls", "quantity": 1})
    second = client.post("/api/v1/jobs", headers={**headers(owner), "Idempotency-Key": "bounded-2"},
                         json={"metric": "api.calls", "quantity": 1})
    assert first.status_code == 202
    assert second.status_code == 429
    assert second.headers.get("retry-after") == "5"
