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
)

@celery_app.task(name="agent_analyze")
def agent_analyze_task(origin, destination, date):
    from app.agents.orchestrator import create_orchestrator
    agent = create_orchestrator()
    agent.run(
        f"Busca vuelos de {origin} a {destination} para el {date}. "
        f"Si detectas tarifas anomalias, avisa por Telegram."
    )
    return {"status": "done", "route": f"{origin}->{destination}"}
