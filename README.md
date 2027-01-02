# ✈️ Flight Price Hunter

[![Python 3.13](https://img.shields.io/badge/Python-3.13-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Ollama](https://img.shields.io/badge/Ollama-Qwen2.5-000000)](https://ollama.com/)
![Status](https://img.shields.io/badge/status-in%20development-yellow)

AI agent that searches real flight prices using a **local open-source LLM**. The goal: detect abnormally cheap fares and send alerts.

> **Status:** Week 2 of 4 complete. Celery workers, scheduled searches and Telegram alerts are in place. Alerts currently use a fixed threshold; price history and z-score detection come next.

## 🏗️ Architecture

```mermaid
flowchart TD
    Client --> API[FastAPI]
    API -->|use_agent: false| Search[Flight search]
    API -->|use_agent: true| Queue[(Redis queue)]
    Queue --> Worker[Celery worker]
    Worker --> Agent[smolagents CodeAgent]
    Agent <--> LLM[Ollama · Qwen2.5 7B]
    Agent --> Search
    Search <--> Cache[(Redis)]
    Search --> SerpApi[SerpApi · Google Flights]
    API -->|startup| DB[(PostgreSQL)]
```

## 🚀 Features

- **AI agent:** smolagents `CodeAgent` that writes Python to call its tools
- **Local LLM:** Qwen2.5 7B on CPU, no GPU required
- **Real flight data:** Google Flights results via SerpApi
- **Caching:** identical searches are cached in Redis for 15 minutes to save API quota
- **Scheduled searches:** Celery Beat checks CCS → MAD for the date 7 days ahead
- **Telegram alerts:** sent when the cheapest fare is 30% below the average of the current results
- **Demo mode:** mock flight data, no API quota needed

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.13, FastAPI 0.115 |
| AI agent | smolagents 1.26 (`OpenAIModel`) |
| LLM | Ollama, Qwen2.5 7B Instruct Q4_K_M |
| Flight data | SerpApi (Google Flights) |
| Database | PostgreSQL 16 (TimescaleDB image), SQLAlchemy 2.0 |
| Cache | Redis 7 |
| Infrastructure | Docker Compose |

## 📦 Installation

Requirements: Python 3.13, Docker and a [SerpApi](https://serpapi.com) key.

```bash
# 1. Clone the repository
git clone https://github.com/darwinjcn/flight-hunter.git
cd flight-hunter

# 2. Create a virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env           # then set SERPAPI_KEY

# 4. Start PostgreSQL, Redis, Ollama and the Celery worker
docker compose up -d

# 5. Download the model (~4.7 GB)
docker exec fh-ollama ollama pull qwen2.5:7b-instruct-q4_K_M

# 6. Start the API
uvicorn app.main:app --reload
```

### ⚙️ Celery worker

The worker processes tasks from the Redis queue. Without it, `/search/async` and `use_agent: true` queue tasks that never run.

`docker compose up -d` already starts it. Check its output with:

```bash
docker compose logs -f celery-worker
```

To run it locally instead, stop the container and use a separate terminal:

```bash
docker compose stop celery-worker

# Windows (-P solo is required)
celery -A app.tasks worker -P solo -l info

# Linux / macOS
celery -A app.tasks worker -P prefork -l info
```

### ⏱️ Scheduled tasks

Scheduled searches and alerts also need Celery Beat. Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`, then run in a separate terminal:

```bash
celery -A app.tasks beat -l info
```

Interactive API docs: http://localhost:8000/docs

## 🔑 API

### `GET /health`

Service health check.

### `POST /search`

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"origin":"CCS","destination":"MAD","date":"2027-01-15","use_agent":false}'
```

Returns the number of flights found and up to 10 results:

```json
{
  "count": 7,
  "flights": [
    {
      "price_usd": 1219,
      "airline": "COPA",
      "departure_date": "2027-01-15T13:37"
    }
  ]
}
```

*Response abridged.*

With `"use_agent": true`, the request is queued for the Celery worker, and the agent's output appears in the worker logs.

```json
{
  "status": "agent_dispatched",
  "task_id": "<task_id>"
}
```

### `POST /search/async`

Queues a flight search (same body as `/search`) and returns a `task_id`.

### `GET /result/{task_id}`

Returns the state and result of a queued task.

## 🧠 How the Agent Works

1. Receives the search request as a natural-language task
2. Writes and runs Python code that calls `search_flights()`
3. Can call `analyze_prices()` to check for anomalies in price history (not implemented yet)
4. Can call `send_alert()` to notify via Telegram
5. Returns a final answer, within a maximum of 5 steps

Example run on CPU:

```text
Step 1 (207s)  →  search_flights()          →  8 flights found
Step 2 (27s)   →  analyze_prices(route_id=1) →  no anomalies
Step 3 (29s)   →  final_answer()             →  cheapest: COPA, USD 1219
```

## 📊 Project Structure

```text
flight-hunter/
├── app/
│   ├── agents/orchestrator.py   # Agent and tools
│   ├── alerts/telegram.py       # Telegram alerts
│   ├── analyzers/anomaly.py     # History-based detection (pending)
│   ├── database/                # Models, session, table creation
│   ├── scrapers/
│   │   └── serpapi.py           # SerpApi client + FlightCache (sync and async)
│   ├── services/                # Flight search service
│   ├── tasks.py                 # Celery tasks
│   ├── config.py                # Settings
│   └── main.py                  # FastAPI entry point
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## 📈 Roadmap

- [x] **Week 1:** FastAPI, Ollama agent, SerpApi, PostgreSQL setup, Redis cache
- [x] **Week 2:** Celery workers, Redis cache, scheduled searches, Telegram alerts
- [ ] **Week 3:** Price history in PostgreSQL, anomaly detection with z-score
- [ ] **Week 4:** Web dashboard, price calendar, multi-user support

## ⚠️ Notes

- **API quota:** SerpApi's free tier allows 250 searches per month. With Beat running at the current intervals, this can run out in about 3 days.
- **Demo mode:** set `DEMO_MODE=true` in `.env`. Redis must still be running.
- **Hardware:** tested on an i7-8700 with 16 GB RAM. The first agent run takes a few minutes.

## 👤 Author

**Darwin Colmenares**

- GitHub: [@darwinjcn](https://github.com/darwinjcn)
- Portfolio: [darwinjcn.github.io](https://darwinjcn.github.io)
- LinkedIn: [linkedin.com/in/darwin-colmenares](https://linkedin.com/in/darwin-colmenares)