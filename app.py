import threading, time
from dashboard.main import run_dashboard
from core.scheduler import run_worker

def start_worker():
    run_worker()

if __name__ == "__main__":
    t = threading.Thread(target=start_worker, daemon=True)
    t.start()
    run_dashboard()
