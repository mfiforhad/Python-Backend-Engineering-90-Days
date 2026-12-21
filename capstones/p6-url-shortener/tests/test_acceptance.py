from __future__ import annotations

import os
import socket
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

os.environ.setdefault("DATABASE_URL", os.getenv("TEST_DATABASE_URL", "postgresql+psycopg://p6_app:p6_app_local_only@localhost:5446/p6"))
os.environ.setdefault("REDIS_URL", os.getenv("TEST_REDIS_URL", "redis://localhost:6396/0"))

from app import main

client = TestClient(main.app)
admin_engine = create_engine(os.getenv("ADMIN_DATABASE_URL", "postgresql+psycopg://p6_admin:p6_admin_local_only@localhost:5446/p6"))


@pytest.fixture(autouse=True)
def clean_state() -> Iterator[None]:
    with admin_engine.begin() as conn:
        conn.execute(text("TRUNCATE click_events,link_stats,links CASCADE"))
    main.redis.flushdb()
    yield
    with admin_engine.begin() as conn:
        conn.execute(text("TRUNCATE links CASCADE"))
    main.redis.flushdb()


def public_dns(*args: object, **kwargs: object) -> list[tuple]:
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]


def test_create_redirect_and_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main.socket, "getaddrinfo", public_dns)
    created = client.post("/api/v1/links", json={"target_url": "https://example.com/docs"})
    assert created.status_code == 201, created.text
    code = created.json()["code"]
    first = client.get(f"/{code}", follow_redirects=False)
    second = client.get(f"/{code}", follow_redirects=False)
    assert first.status_code == 302
    assert first.headers["location"] == "https://example.com/docs"
    assert second.status_code == 302
    assert main.redis.xlen("p6:clicks") == 2
    assert main.process_click_batch() == 2
    stats = client.get(f"/api/v1/links/{code}/stats")
    assert stats.status_code == 200
    assert stats.json()["clicks"] == 2
    assert stats.json()["pending_click_events"] == 0
    first_event = main.redis.xrange("p6:clicks", min="-", max="+", count=1)[0][1]
    main.redis.xadd("p6:clicks", {"code": code, "at": "duplicate", "event_id": first_event["event_id"]})
    assert main.process_click_batch() == 1
    replayed = client.get(f"/api/v1/links/{code}/stats")
    assert replayed.json()["clicks"] == 2


def test_private_targets_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    response = client.post("/api/v1/links", json={"target_url": "http://127.0.0.1/admin"})
    assert response.status_code == 422
    monkeypatch.setattr(main.socket, "getaddrinfo", lambda *a, **k: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 0))
    ])
    response = client.post("/api/v1/links", json={"target_url": "https://internal.example"})
    assert response.status_code == 422


def test_negative_cache_and_custom_code_conflict(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main.socket, "getaddrinfo", public_dns)
    assert client.get("/miss1", follow_redirects=False).status_code == 404
    created = client.post("/api/v1/links", json={
        "target_url": "https://example.com/a", "custom_code": "fixed123",
    })
    assert created.status_code == 201
    conflict = client.post("/api/v1/links", json={
        "target_url": "https://example.com/b", "custom_code": "fixed123",
    })
    assert conflict.status_code == 409



def test_negative_cache_is_invalidated_when_custom_code_is_created(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main.socket, "getaddrinfo", public_dns)
    code = "later123"
    assert client.get(f"/{code}", follow_redirects=False).status_code == 404
    assert main.redis.get(f"p6:link:{code}") == "!missing"

    created = client.post("/api/v1/links", json={
        "target_url": "https://example.com/new", "custom_code": code,
    })
    assert created.status_code == 201, created.text
    assert main.redis.get(f"p6:link:{code}") is None

    redirected = client.get(f"/{code}", follow_redirects=False)
    assert redirected.status_code == 302
    assert redirected.headers["location"] == "https://example.com/new"


def test_expiry_requires_timezone_and_valid_future_expiry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main.socket, "getaddrinfo", public_dns)
    naive = client.post("/api/v1/links", json={
        "target_url": "https://example.com/naive",
        "custom_code": "naive123",
        "expires_at": "2030-01-01T00:00:00",
    })
    assert naive.status_code == 422

    expired = client.post("/api/v1/links", json={
        "target_url": "https://example.com/past",
        "custom_code": "past123",
        "expires_at": "2020-01-01T00:00:00Z",
    })
    assert expired.status_code == 422

    future_expiry = datetime.now(UTC) + timedelta(minutes=5)
    created = client.post("/api/v1/links", json={
        "target_url": "https://example.com/future",
        "custom_code": "future123",
        "expires_at": future_expiry.isoformat(),
    })
    assert created.status_code == 201, created.text
    redirected = client.get("/future123", follow_redirects=False)
    assert redirected.status_code == 302
    assert redirected.headers["location"] == "https://example.com/future"

    short_expiry = datetime.now(UTC) + timedelta(seconds=8)
    short_link = client.post("/api/v1/links", json={
        "target_url": "https://example.com/short-expiry",
        "custom_code": "shortexp",
        "expires_at": short_expiry.isoformat(),
    })
    assert short_link.status_code == 201, short_link.text
    first_redirect = client.get("/shortexp", follow_redirects=False)
    second_redirect = client.get("/shortexp", follow_redirects=False)
    assert first_redirect.status_code == second_redirect.status_code == 302
    for response in (first_redirect, second_redirect):
        max_age = int(response.headers["cache-control"].split("max-age=")[1])
        assert 0 <= max_age <= 8


def test_mixed_public_and_private_dns_answers_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main.socket, "getaddrinfo", lambda *a, **k: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.7", 0)),
    ])
    response = client.post("/api/v1/links", json={
        "target_url": "https://mixed.example/resource",
    })
    assert response.status_code == 422



def test_edge_mirror_counts_cache_hits_without_double_counting_origin_misses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(main.socket, "getaddrinfo", public_dns)
    created = client.post("/api/v1/links", json={
        "target_url": "https://example.com/edge", "custom_code": "edge1234",
    })
    assert created.status_code == 201
    edge_headers = {"X-P6-Edge-Cache": "true"}

    # A cache MISS reaches the origin, which suppresses its own event because
    # Nginx's mirror subrequest records the click exactly once.
    origin_miss = client.get("/edge1234", headers=edge_headers, follow_redirects=False)
    assert origin_miss.status_code == 302
    assert main.redis.xlen("p6:clicks") == 0
    assert client.post("/internal/click/edge1234").status_code == 204
    assert main.redis.xlen("p6:clicks") == 1

    # A cache HIT bypasses the redirect handler, but the mirror still records it.
    assert client.post("/internal/click/edge1234").status_code == 204
    assert main.redis.xlen("p6:clicks") == 2
    assert main.process_click_batch() == 2
    stats = client.get("/api/v1/links/edge1234/stats")
    assert stats.status_code == 200
    assert stats.json()["clicks"] == 2
