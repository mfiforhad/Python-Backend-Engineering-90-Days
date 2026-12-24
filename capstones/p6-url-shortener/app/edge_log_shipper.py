from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from redis import Redis
from redis.exceptions import RedisError

LOG_PATH = Path(os.getenv("P6_EDGE_LOG", "/var/log/nginx/p6/clicks.jsonl"))
CURSOR_KEY = "p6:edge-log:cursor"
STREAM_KEY = "p6:clicks"


def parse_edge_event(line: str) -> dict[str, str]:
    """Validate the deliberately minimal Nginx click record."""
    value: Any = json.loads(line)
    if not isinstance(value, dict):
        raise TypeError("edge log record must be a JSON object")
    event_id = value.get("event_id")
    code = value.get("code")
    timestamp = value.get("at")
    if not all(isinstance(item, str) and item for item in (event_id, code, timestamp)):
        raise ValueError("edge log record requires non-empty event_id, code and at")
    return {"event_id": event_id, "code": code, "at": timestamp}


def ship_available(redis: Redis, path: Path = LOG_PATH) -> int:
    """Ship complete appended lines, persisting the cursor only after Redis accepts each event.

    A crash between XADD and cursor persistence can replay a line. The stable Nginx
    request ID is the event ID; the SQL materializer's UNIQUE constraint deduplicates it.
    """
    if not path.exists():
        return 0

    raw_cursor = redis.get(CURSOR_KEY)
    cursor = json.loads(raw_cursor) if raw_cursor else {}
    stat = path.stat()
    inode = int(stat.st_ino)
    offset = int(cursor.get("offset", 0)) if int(cursor.get("inode", -1)) == inode else 0
    shipped = 0

    with path.open("rb") as stream:
        stream.seek(offset)
        while True:
            raw_line = stream.readline()
            if not raw_line:
                break
            if not raw_line.endswith(b"\n"):
                # Do not advance over a partially-written final record.
                break
            line = raw_line.decode("utf-8")
            event = parse_edge_event(line)
            redis.xadd(STREAM_KEY, event)
            offset = stream.tell()
            redis.set(CURSOR_KEY, json.dumps({"inode": inode, "offset": offset}))
            shipped += 1
    return shipped


def run_forever() -> None:
    redis = Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"), decode_responses=True)
    while True:
        try:
            if ship_available(redis):
                continue
        except RedisError:
            # Redis unavailable: keep the durable cursor untouched and retry.
            time.sleep(1)
            continue
        except (OSError, TypeError, UnicodeDecodeError, ValueError):
            # Fail closed: leave the cursor at the last accepted event for operator repair.
            time.sleep(1)
            continue
        time.sleep(0.1)


if __name__ == "__main__":
    run_forever()
