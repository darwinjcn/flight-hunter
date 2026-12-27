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

@app.post("/search")
async def search_flights(req: SearchRequest):
    if req.use_agent:
        from app.tasks import agent_analyze_task
        task = agent_analyze_task.delay(req.origin, req.destination, req.date)
        return {"status": "agent_dispatched", "task_id": task.id}
    try:
        flights = await FlightService.search_async(req.origin, req.destination, req.date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"count": len(flights), "flights": flights[:10]}

@app.get("/health")
async def health():
    return {"status": "ok", "service": "flight-hunter"}
