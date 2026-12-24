from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.edge_log_shipper import CURSOR_KEY, STREAM_KEY, parse_edge_event, ship_available


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.events: list[dict[str, str]] = []

    def get(self, key: str) -> str | None:
        return self.values.get(key)

    def set(self, key: str, value: str) -> None:
        self.values[key] = value

    def xadd(self, key: str, fields: dict[str, str]) -> str:
        assert key == STREAM_KEY
        self.events.append(fields)
        return str(len(self.events))


def test_parse_edge_event_rejects_missing_fields() -> None:
    with pytest.raises(ValueError):
        parse_edge_event('{"code":"abc123"}')


def test_parse_edge_event_rejects_non_object() -> None:
    with pytest.raises(TypeError):
        parse_edge_event("[]")


def test_shipper_waits_for_complete_line_and_resumes(tmp_path: Path) -> None:
    path = tmp_path / "clicks.jsonl"
    redis = FakeRedis()
    first = {"event_id": "req-1", "code": "abc123", "at": "1798100000.1"}
    path.write_bytes((json.dumps(first) + "\n" + '{"event_id":"partial"').encode())
    line = (json.dumps(first) + "\n").encode()

    assert ship_available(redis, path) == 1
    assert redis.events == [first]
    saved = json.loads(redis.values[CURSOR_KEY])
    assert saved["offset"] == len(line)

    with path.open("ab") as stream:
        stream.write(b', "code":"abc123", "at":"1798100000.2"}\n')
    assert ship_available(redis, path) == 1
    assert [event["event_id"] for event in redis.events] == ["req-1", "partial"]


def test_shipper_restarts_from_new_inode(tmp_path: Path) -> None:
    path = tmp_path / "clicks.jsonl"
    redis = FakeRedis()
    path.write_text('{"event_id":"old","code":"old123","at":"1"}\n', encoding="utf-8")
    assert ship_available(redis, path) == 1

    rotated = tmp_path / "rotated.jsonl"
    rotated.write_text('{"event_id":"new","code":"new123","at":"2"}\n', encoding="utf-8")
    rotated.replace(path)
    assert ship_available(redis, path) == 1
    assert [event["event_id"] for event in redis.events] == ["old", "new"]
