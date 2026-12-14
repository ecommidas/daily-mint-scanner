import httpx
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

def send_message(text):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID: return False
    url=f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        r=httpx.post(url,json={"chat_id":TELEGRAM_CHAT_ID,"text":text,"disable_web_page_preview":True},timeout=15)
        r.raise_for_status()
        return True
    except Exception: return False
