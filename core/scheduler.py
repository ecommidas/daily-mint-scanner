
import time

from core.worker import run_once
from config import SCAN_INTERVAL_MINUTES


def run_worker():
    while True:
        started = time.time()

        run_once()

        elapsed = time.time() - started
        sleep_time = max(
            10,
            SCAN_INTERVAL_MINUTES * 60 - elapsed
        )

        time.sleep(sleep_time)
