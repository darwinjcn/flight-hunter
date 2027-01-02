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

@celery_app.task(
    bind=True,
    name="check_anomalies",
    max_retries=2,
    autoretry_for=(Exception,),
    retry_backoff=10,
    retry_jitter=True,
)
def check_anomalies_task(self, origin, destination, adults=1, threshold_percent=30):
    from datetime import datetime, timedelta
    from app.services.flight_service import FlightService
    from app.database.session import get_session
    from app.database.models import Route, Price
    from sqlalchemy import select, func
    
    target_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    flights = FlightService.search_sync(origin, destination, target_date, adults)
    if not flights:
        return {"status": "no_flights"}
    
    prices = [f["price_usd"] for f in flights if f["price_usd"] > 0]
    if not prices:
        return {"status": "no_prices"}
    
    cheapest = min(prices)
    
    # Persistir en Postgres
    with next(get_session()) as session:
        route = session.execute(
            select(Route).where(Route.origin == origin, Route.destination == destination)
        ).scalar_one_or_none()
        if not route:
            route = Route(origin=origin, destination=destination)
            session.add(route)
            session.flush()
        for p in prices:
            session.add(Price(route_id=route.id, price_usd=p, departure_date=target_date))
        session.commit()
        route_id = route.id
    
    # Comparar contra histórico (últimos 30 días)
    with next(get_session()) as session:
        cutoff = datetime.now() - timedelta(days=30)
        hist = session.execute(
            select(func.avg(Price.price_usd), func.count(Price.id))
            .where(Price.route_id == route_id, Price.created_at >= cutoff)
        ).one()
        avg_hist, count_hist = hist[0] or 0, hist[1] or 0
    
    if count_hist < 3:
        return {"status": "insufficient_history", "count": count_hist}
    
    threshold = avg_hist * (1 - threshold_percent / 100)
    if cheapest < threshold:
        from app.alerts.telegram import send_telegram_alert
        message = (
            f"ALERTA ANOMALIA\n"
            f"Ruta: {origin} -> {destination}\n"
            f"Fecha: {target_date}\n"
            f"Precio mas bajo: USD {cheapest}\n"
            f"Promedio 30d: USD {avg_hist:.0f}\n"
            f"Diferencia: -{threshold_percent}%\n"
            f"Posible error fare!"
        )
        send_telegram_alert(message)
        return {"status": "anomaly", "cheapest": cheapest, "avg_hist": avg_hist}
    
    return {"status": "normal", "cheapest": cheapest, "avg_hist": avg_hist}