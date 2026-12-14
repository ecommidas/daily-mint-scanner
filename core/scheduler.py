import time
from core.db import init_db
from core.worker import run_once
from config import SCAN_INTERVAL_MINUTES

def run_worker():
    init_db()
    while True:
        started=time.time()
        run_once()
        time.sleep(max(10,SCAN_INTERVAL_MINUTES*60-(time.time()-started)))
