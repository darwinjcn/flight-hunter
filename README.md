# ✈️ Flight Price Hunter

[![Python 3.13](https://img.shields.io/badge/Python-3.13-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://www.docker.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis)](https://redis.io/)
[![Ollama](https://img.shields.io/badge/Ollama-Qwen2.5-FF7000?logo=ollama)](https://ollama.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/darwinjcn/flight-hunter?style=social)](https://github.com/darwinjcn/flight-hunter)

AI-powered flight price tracker that autonomously searches flights, detects price anomalies, and sends alerts. Runs 100% locally with open-source LLM.

## 🏗️ Architecture

\\\
┌─────────────────┐     ┌──────────────────┐
│  FastAPI        │────▶│  smolagents      │
│  (REST API)     │     │  CodeAgent       │
└─────────────────┘     └────────┬─────────┘
                                 │
                                 ▼
┌─────────────────┐     ┌──────────────────┐
│  SerpApi        │◀────│  Ollama Local    │
│  (Google Flights)│    │  (Qwen2.5 7B)    │
└─────────────────┘     └──────────────────┘
         │
         ▼
┌─────────────────┐     ┌──────────────────┐
│  PostgreSQL     │◀────│  Redis Cache     │
│  (Persistence)  │     │  (Quota saving)  │
└─────────────────┘     └──────────────────┘
\\\

## 🚀 Features

- **Autonomous AI Agent**: Uses smolagents + Ollama to reason about flight prices
- **Local LLM**: Qwen2.5 7B runs on CPU (no GPU required)
- **Real Flight Data**: SerpApi Google Flights with live prices (250 requests/month)
- **Smart Caching**: Redis reduces API quota consumption by 3-4x
- **Price Anomaly Detection**: Statistical analysis to find error fares
- **DEMO_MODE**: Develop without API quota using mock data
- **Distributed Ready**: Celery + Redis for parallel workers (Week 2)

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI 0.115 (Python 3.13) |
| AI Agent | smolagents 1.26 + OpenAIModel |
| Local LLM | Ollama (Qwen2.5 7B Q4_K_M) |
| Flight Data | SerpApi Google Flights |
| Database | PostgreSQL 16 + SQLAlchemy 2.0 |
| Cache | Redis 7 |
| Containerization | Docker Compose |
| Task Queue | Celery 5.4 (Week 2) |

## 📦 Installation

\\\ash
# 1. Clone the repo
git clone https://github.com/darwinjcn/flight-hunter.git
cd flight-hunter

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Start infrastructure (Postgres + Redis + Ollama)
docker compose up -d

# 4. Download the LLM model (~4.7GB)
docker exec fh-ollama ollama pull qwen2.5:7b-instruct-q4_K_M

# 5. Configure environment variables
cp .env.example .env
# Edit .env with your SERPAPI_KEY (get it at https://serpapi.com)

# 6. Start the server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
\\\

## 🔑 API Endpoints

### GET /health
Health check endpoint.

### POST /search
Search flights with optional AI agent analysis.

**Request:**
\\\json
{
  "origin": "CCS",
  "destination": "MAD",
  "date": "2027-01-15",
  "use_agent": false
}
\\\

**Response (200 OK):**
\\\json
{
  "count": 7,
  "flights": [
    {
      "price_usd": 1219,
      "airline": "COPA",
      "departure_date": "2027-01-15T13:37",
      "stops": 0,
      "origin_airport": "Simón Bolívar International Airport",
      "destination_airport": "Tocumen International Airport Panama"
    }
  ]
}
\\\

### POST /search (with AI Agent)
\\\json
{
  "origin": "CCS",
  "destination": "MAD",
  "date": "2027-01-15",
  "use_agent": true
}
\\\

**Response:**
\\\json
{
  "status": "agent_dispatched",
  "message": "El agente está trabajando"
}
\\\

## 🧠 How the AI Agent Works

1. **Receives task**: "Search flights from Caracas to Madrid on 2027-01-15"
2. **Writes code**: Generates Python code to call \search_flights()\ tool
3. **Executes**: Runs the code in a sandbox, gets real flight data from SerpApi
4. **Analyzes**: Calls \nalyze_prices()\ to detect anomalies
5. **Decides**: If price is abnormally low, calls \send_alert()\
6. **Responds**: Returns final answer with findings

**Example agent run:**
\\\
Step 1 (207s)  →  search_flights()  →  8 flights found
                  "COPA, USD 1219, 0 stops"
Step 2 (27s)   →  analyze_prices(route_id=1)  →  "No anomalies"
Step 3 (29s)   →  final_answer("Cheapest: COPA at USD 1219")
\\\

## 📊 Project Structure

\\\
flight-hunter/
├── app/
│   ├── agents/
│   │   └── orchestrator.py      # smolagents CodeAgent
│   ├── alerts/
│   │   └── telegram.py          # Telegram notifications
│   ├── analyzers/
│   │   └── anomaly.py           # Price anomaly detection
│   ├── database/
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── session.py           # DB connection
│   │   └── init_db.py           # Table creation
│   ├── scrapers/
│   │   ├── serpapi.py           # SerpApi scraper (sync+async)
│   │   └── cache.py             # Redis cache layer
│   ├── config.py                # Pydantic settings
│   └── main.py                  # FastAPI entrypoint
├── docker-compose.yml           # Infrastructure
├── requirements.txt             # Python dependencies
└── .env.example                 # Environment template
\\\

## 🎯 Use Cases

- **Price Drop Tracker**: Monitor routes and get alerts when prices drop
- **Error Fare Hunter**: Detect abnormally cheap flights before they disappear
- **Cheap Date Finder**: Use price calendar to find cheapest travel dates
- **Travel Comparison**: Compare prices across multiple routes

## 📈 Roadmap

- [x] **Week 1**: FastAPI + Ollama agent + SerpApi + PostgreSQL + Redis cache
- [ ] **Week 2**: Celery workers + Redis cache + scheduled searches
- [ ] **Week 3**: Telegram alerts + price calendar + anomaly detection (ML)
- [ ] **Week 4**: Web dashboard + multi-user support + deployment

## 🧪 Testing

\\\ash
# Test the API
curl http://localhost:8000/health

# Search flights without agent
curl -X POST http://localhost:8000/search \\
  -H "Content-Type: application/json" \\
  -d '{"origin":"CCS","destination":"MAD","date":"2027-01-15","use_agent":false}'

# Search with AI agent
curl -X POST http://localhost:8000/search \\
  -H "Content-Type: application/json" \\
  -d '{"origin":"CCS","destination":"MAD","date":"2027-01-15","use_agent":true}'
\\\

## ⚠️ Important Notes

- **SerpApi Quota**: Free tier gives 250 requests/month. Redis cache reduces consumption by 3-4x.
- **DEMO_MODE**: Set \DEMO_MODE=true\ in \.env\ to develop without API quota (uses mock data).
- **Hardware**: Tested on i7 8700 + 16GB RAM (no GPU). First agent run takes ~3 min (model loading).
- **Model**: Qwen2.5 7B Q4_K_M (~4.7GB) runs on CPU at ~5-10 tokens/sec.
- **Windows**: Celery requires \-P solo\ flag for worker pool.

## 📄 License

MIT

## 👤 Author

**Darwin Colmenares**

- GitHub: [@darwinjcn](https://github.com/darwinjcn)
- Portfolio: [darwin-colmenares.netlify.app](https://darwin-colmenares.netlify.app)
- LinkedIn: [linkedin.com/in/darwin-colmenares](https://linkedin.com/in/darwin-colmenares)
