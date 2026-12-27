from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from contextlib import asynccontextmanager
from app.database.init_db import init_database
from app.agents.orchestrator import create_orchestrator
from app.scrapers.serpapi import SerpApiAsync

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
async def search_flights(req: SearchRequest, bg: BackgroundTasks):
    if req.use_agent:
        bg.add_task(run_agent_search, req)
        return {"status": "agent_dispatched", "message": "El agente esta trabajando"}
    try:
        flights = await SerpApiAsync().search_flights(req.origin, req.destination, req.date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error consultando API: {e}")
    return {"count": len(flights), "flights": flights[:10]}

async def run_agent_search(req: SearchRequest):
    agent = create_orchestrator()
    agent.run(
        f"Busca vuelos de {req.origin} a {req.destination} para el {req.date}. "
        f"Si detectas tarifas anomalas (muy por debajo del promedio), avisa por Telegram."
    )

@app.get("/health")
async def health():
    return {"status": "ok", "service": "flight-hunter", "demo": False}
