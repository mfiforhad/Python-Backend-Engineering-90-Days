from __future__ import annotations

import time

from app.main import run_pending_jobs

if __name__ == "__main__":
    while True:
        if run_pending_jobs() == 0:
            time.sleep(0.5)
