from __future__ import annotations

import time

from app.main import process_click_batch

if __name__ == "__main__":
    while True:
        handled = process_click_batch()
        if handled == 0:
            time.sleep(0.25)
