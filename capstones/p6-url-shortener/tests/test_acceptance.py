from __future__ import annotations

import os
import socket
from collections.abc import Iterator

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
        conn.execute(text("TRUNCATE links"))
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
