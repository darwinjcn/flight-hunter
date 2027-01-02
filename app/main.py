import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from contextlib import asynccontextmanager
from app.database.init_db import init_database
from app.services.flight_service import FlightService

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_database()
    yield

app = FastAPI(title="Flight Price Hunter", lifespan=lifespan)

class SearchRequest(BaseModel):
    origin: str
    destination: str
    date: str
    use_agent: bool = False
    adults: int = 1

@app.post("/search")
async def search_flights(req: SearchRequest):
    if req.use_agent:
        from app.tasks import agent_analyze_task
        task = agent_analyze_task.delay(req.origin, req.destination, req.date, req.adults)
        return {"status": "agent_dispatched", "task_id": task.id}
    try:
        flights = await FlightService.search_async(req.origin, req.destination, req.date, req.adults)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"count": len(flights), "flights": flights[:10]}

@app.post("/search/async")
async def search_flights_async(req: SearchRequest):
    from app.tasks import scrape_route_task
    task = scrape_route_task.delay(req.origin, req.destination, req.date, req.adults)
    return {"status": "queued", "task_id": task.id}

@app.get("/result/{task_id}")
async def get_result(task_id: str):
    from app.tasks import celery_app
    res = celery_app.AsyncResult(task_id)
    state = await asyncio.to_thread(lambda: res.state)
    result = await asyncio.to_thread(lambda: res.result)
    return {"task_id": task_id, "state": state, "result": result}

@app.get("/history/{origin}/{destination}")
async def get_price_history(
    origin: str,
    destination: str,
    days: int = 30,
):
    """Devuelve el histórico de precios de una ruta para los últimos N días."""
    from datetime import datetime, timedelta
    from app.database.session import get_session
    from app.database.models import Route, Price
    from sqlalchemy import select, func

    cutoff = datetime.now() - timedelta(days=days)

    with next(get_session()) as session:
        route = session.execute(
            select(Route).where(
                Route.origin == origin.upper(),
                Route.destination == destination.upper(),
            )
        ).scalar_one_or_none()

        if not route:
            return {
                "route": f"{origin.upper()}->{destination.upper()}",
                "status": "not_found",
                "prices": [],
            }

        rows = session.execute(
            select(
                Price.departure_date,
                Price.price_usd,
                Price.airline,
                Price.is_anomaly,
                Price.anomaly_score,
                Price.captured_at,
            )
            .where(
                Price.route_id == route.id,
                Price.captured_at >= cutoff,
            )
            .order_by(Price.captured_at.desc())
        ).all()

        prices = [
            {
                "departure_date": r.departure_date.isoformat() if r.departure_date else None,
                "price_usd": r.price_usd,
                "airline": r.airline,
                "is_anomaly": r.is_anomaly,
                "anomaly_score": r.anomaly_score,
                "captured_at": r.captured_at.isoformat() if r.captured_at else None,
            }
            for r in rows
        ]

        stats = session.execute(
            select(
                func.min(Price.price_usd).label("min"),
                func.max(Price.price_usd).label("max"),
                func.avg(Price.price_usd).label("avg"),
                func.stddev(Price.price_usd).label("stddev"),
                func.count(Price.id).label("count"),
            )
            .where(
                Price.route_id == route.id,
                Price.captured_at >= cutoff,
            )
        ).one()

    return {
        "route": f"{route.origin}->{route.destination}",
        "period_days": days,
        "status": "ok",
        "count": stats.count or 0,
        "stats": {
            "min": round(stats.min or 0, 2),
            "max": round(stats.max or 0, 2),
            "avg": round(stats.avg or 0, 2),
            "stddev": round(stats.stddev or 0, 2),
        },
        "prices": prices,
    }

@app.get("/health")
async def health():
    return {"status": "ok", "service": "flight-hunter"}