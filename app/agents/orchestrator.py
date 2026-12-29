from smolagents import CodeAgent, Tool, OpenAIModel
from app.services.flight_service import FlightService
from app.analyzers.anomaly import detect_anomalies
from app.alerts.telegram import send_telegram_alert
from app.config import settings

class SearchFlightsTool(Tool):
    name = "search_flights"
    description = "Busca vuelos entre dos aeropuertos por codigo IATA de 3 letras (ej: CCS, MAD, BOG, MIA)."
    inputs = {
        "origin": {"type": "string", "description": "Codigo IATA de 3 letras del origen (ej: CCS)"},
        "destination": {"type": "string", "description": "Codigo IATA de 3 letras del destino (ej: MAD)"},
        "date": {"type": "string", "description": "Fecha YYYY-MM-DD"},
        "adults": {"type": "integer", "description": "Numero de pasajeros (default 1)"},
    }
    output_type = "string"

    def forward(self, origin, destination, date, adults=1):
        try:
            results = FlightService.search_sync(origin, destination, date, int(adults))
        except Exception as e:
            return f"Error consultando API: {e}"
        if not results:
            return "No se encontraron vuelos."
        prices = [r["price_usd"] for r in results if r["price_usd"] > 0]
        return (f"Encontrados {len(results)} vuelos. "
                f"Mas barato: USD {min(prices) if prices else 'N/A'}. "
                f"Precios: {prices}. "
                f"Primera ruta: {results[0]['airline']} {results[0]['stops']} paradas.")

class AnalyzePricesTool(Tool):
    name = "analyze_prices"
    description = "Analiza precios historicos de una ruta y detecta anomalias."
    inputs = {"route_id": {"type": "integer", "description": "ID de la ruta en la DB"}}
    output_type = "string"

    def forward(self, route_id):
        anomalies = detect_anomalies(route_id)
        if anomalies:
            return f"ALERTA: {len(anomalies)} tarifas anomalias: {anomalies}"
        return "Sin anomalias detectadas."

class SendAlertTool(Tool):
    name = "send_alert"
    description = "Envia una alerta a Telegram con el mensaje dado."
    inputs = {"message": {"type": "string", "description": "Mensaje a enviar"}}
    output_type = "string"

    def forward(self, message):
        send_telegram_alert(message)
        return "Alerta enviada correctamente"

def create_orchestrator():
    model = OpenAIModel(
        model_id=settings.OLLAMA_MODEL,
        api_base=settings.OLLAMA_BASE_URL,
        api_key="ollama",
        flatten_messages_as_text=True,
        temperature=0.2,
        max_tokens=1024,
    )
    return CodeAgent(
        tools=[SearchFlightsTool(), AnalyzePricesTool(), SendAlertTool()],
        model=model,
        max_steps=5,
    )
