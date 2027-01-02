from celery import Celery
from app.config import settings

celery_app = Celery(
    "flight_hunter",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="America/Caracas",
    task_track_started=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "search-ccs-mad-every-15min": {
            "task": "scheduled_search",
            "schedule": 900.0,
            "args": ("CCS", "MAD", 1),
        },
        "check-anomalies-every-30min": {
            "task": "check_anomalies",
            "schedule": 1800.0,
            "args": ("CCS", "MAD", 1, 30),
        },
    },
)

@celery_app.task(bind=True, max_retries=2, name="scrape_route")
def scrape_route_task(self, origin, destination, date, adults=1):
    from app.services.flight_service import FlightService
    try:
        flights = FlightService.search_sync(origin, destination, date, adults)
        prices = [f["price_usd"] for f in flights if f["price_usd"] > 0]
        return {
            "status": "ok",
            "count": len(flights),
            "cheapest": min(prices) if prices else None,
            "task_id": self.request.id,
        }
    except Exception as exc:
        raise self.retry(exc=exc, countdown=10)

@celery_app.task(name="scheduled_search")
def scheduled_search_task(origin, destination, adults=1):
    from datetime import datetime, timedelta
    target_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    task = scrape_route_task.delay(origin, destination, target_date, adults)
    return {"status": "scheduled", "scrape_task_id": task.id, "target_date": target_date}

@celery_app.task(name="agent_analyze")
def agent_analyze_task(origin, destination, date, adults=1):
    from app.agents.orchestrator import create_orchestrator
    agent = create_orchestrator()
    agent.run(
        f"Busca vuelos de {origin} a {destination} para el {date} ({adults} pasajeros). "
        f"Si detectas tarifas anomalias, avisa por Telegram."
    )
    return {"status": "done", "route": f"{origin}->{destination}"}

@celery_app.task(name="check_anomalies")
def check_anomalies_task(origin, destination, adults=1, threshold_percent=30):
    from datetime import datetime, timedelta
    from app.services.flight_service import FlightService
    target_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    flights = FlightService.search_sync(origin, destination, target_date, adults)
    if not flights:
        return {"status": "no_flights"}
    prices = [f["price_usd"] for f in flights if f["price_usd"] > 0]
    if not prices:
        return {"status": "no_prices"}
    cheapest = min(prices)
    avg_price = sum(prices) / len(prices)
    threshold = avg_price * (1 - threshold_percent / 100)
    if cheapest < threshold:
        from app.alerts.telegram import send_telegram_alert
        message = (
            f"ALERTA ANOMALIA\n"
            f"Ruta: {origin} -> {destination}\n"
            f"Fecha: {target_date}\n"
            f"Precio mas bajo: USD {cheapest}\n"
            f"Promedio: USD {avg_price:.0f}\n"
            f"Diferencia: -{threshold_percent}%\n"
            f"Posible error fare!"
        )
        send_telegram_alert(message)
        return {"status": "anomaly", "cheapest": cheapest, "avg": avg_price}
    return {"status": "normal", "cheapest": cheapest, "avg": avg_price}