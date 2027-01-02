import requests
from app.config import settings

def send_telegram_alert(message: str) -> bool:
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        print(f"[TELEGRAM] No configurado: {message}")
        return False
    
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown",
    }
    
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        print(f"[TELEGRAM] Alerta enviada: {message[:50]}...")
        return True
    except Exception as e:
        print(f"[TELEGRAM] Error enviando alerta: {e}")
        return False
