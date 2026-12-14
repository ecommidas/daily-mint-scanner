
import subprocess
import sys
import threading

from core.db import init_db
from core.scheduler import run_worker


def main():
    # Initialize database exactly once before starting other processes
    init_db()

    # Start blockchain scanner in background
    worker = threading.Thread(
        target=run_worker,
        daemon=True
    )
    worker.start()

    # Start dashboard through Streamlit CLI
    dashboard = subprocess.Popen([
        sys.executable,
        "-m",
        "streamlit",
        "run",
        "dashboard/main.py"
    ])

    try:
        dashboard.wait()
    except KeyboardInterrupt:
        print("Stopping NFT Mint Radar...")
        dashboard.terminate()


if __name__ == "__main__":
    main()
