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
            "args": ("CCS", "MAD", 1, 2.0),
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
def check_anomalies_task(self, origin, destination, adults=1, z_threshold=2.0):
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

    # Persistir en Postgres (incluye airline)
    with next(get_session()) as session:
        route = session.execute(
            select(Route).where(
                Route.origin == origin, Route.destination == destination
            )
        ).scalar_one_or_none()
        if not route:
            route = Route(origin=origin, destination=destination)
            session.add(route)
            session.flush()
        for p in prices:
            airline = next(
                (f["airline"] for f in flights if f["price_usd"] == p), None
            )
            session.add(
                Price(
                    route_id=route.id,
                    price_usd=p,
                    departure_date=target_date,
                    airline=airline,
                    source="serpapi",
                )
            )
        session.commit()
        route_id = route.id

    # Calcular estadisticas del historico (30 dias)
    with next(get_session()) as session:
        cutoff = datetime.now() - timedelta(days=30)
        stats = session.execute(
            select(
                func.avg(Price.price_usd).label("mean"),
                func.stddev(Price.price_usd).label("stddev"),
                func.count(Price.id).label("count"),
            ).where(
                Price.route_id == route_id, Price.captured_at >= cutoff
            )
        ).one()
        mean, stddev, count = stats.mean or 0, stats.stddev or 0, stats.count or 0

    if count < 5:
        return {
            "status": "insufficient_history",
            "count": count,
            "cheapest": cheapest,
        }

    # z-score del precio mas barato
    z_score = (cheapest - mean) / stddev if stddev > 0 else 0.0
    z_score = round(z_score, 2)

    # Determinar nivel de alerta
    if z_score <= -z_threshold * 1.5:  # z <= -3
        severity = "CRITICAL"
        emoji = "🔴"
    elif z_score <= -z_threshold:  # z <= -2
        severity = "WARNING"
        emoji = "🟡"
    else:
        severity = "NORMAL"
        emoji = "🟢"

    # Marcar en DB si es anomalia
    if severity != "NORMAL":
        with next(get_session()) as session:
            recent = session.execute(
                select(Price)
                .where(
                    Price.route_id == route_id,
                    Price.price_usd == cheapest,
                    Price.departure_date == target_date,
                )
                .order_by(Price.id.desc())
                .limit(1)
            ).scalar_one_or_none()
            if recent:
                recent.is_anomaly = True
                recent.anomaly_score = z_score
                session.commit()

    # Enviar alerta si es anomalia
    if severity != "NORMAL":
        from app.alerts.telegram import send_telegram_alert

        message = (
            f"{emoji} *{severity} - Anomalia detectada*\n\n"
            f"Ruta: {origin} -> {destination}\n"
            f"Fecha: {target_date}\n"
            f"Precio mas bajo: *USD {cheapest}*\n"
            f"Media 30d: USD {mean:.0f}\n"
            f"Desv. estandar: USD {stddev:.0f}\n"
            f"Z-score: *{z_score}*\n"
            f"Umbral: {z_threshold}\n"
            f"Posible error fare!"
        )
        send_telegram_alert(message)

    return {
        "status": severity.lower(),
        "cheapest": cheapest,
        "mean": round(mean, 2),
        "stddev": round(stddev, 2),
        "z_score": z_score,
        "count": count,
    }