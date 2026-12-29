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

@celery_app.task(name="agent_analyze")
def agent_analyze_task(origin, destination, date, adults=1):
    from app.agents.orchestrator import create_orchestrator
    agent = create_orchestrator()
    agent.run(
        f"Busca vuelos de {origin} a {destination} para el {date} ({adults} pasajeros). "
        f"Si detectas tarifas anomalias, avisa por Telegram."
    )
    return {"status": "done", "route": f"{origin}->{destination}"}
