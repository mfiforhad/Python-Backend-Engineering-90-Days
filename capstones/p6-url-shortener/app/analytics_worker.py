from __future__ import annotations

import time

from redis.exceptions import RedisError

from app.main import process_click_batch

if __name__ == "__main__":
    while True:
        try:
            handled = process_click_batch()
        except RedisError:
            time.sleep(0.5)
            continue
        if handled == 0:
            time.sleep(0.25)
