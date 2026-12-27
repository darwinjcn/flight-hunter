import httpx
from app.config import settings

def send_telegram_alert(message: str):
    """
    Stub para la Semana 1. Imprime en consola. 
    En la Semana 2 conectaremos la API real de Telegram.
    """
    print(f"🚨 [TELEGRAM ALERT] 🚨\n{message}\n")
    
    # Descomentar en Semana 2 cuando tengas tu BOT_TOKEN:
    # url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    # httpx.post(url, json={"chat_id": settings.TELEGRAM_CHAT_ID, "text": message})