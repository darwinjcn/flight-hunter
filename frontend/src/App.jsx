import { useEffect, useState } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "";

const DEMO_PRICES = [
  { id: 1, departure_date: "2027-01-09", airline: "LASER", price_usd: 460, source: "demo" },
  { id: 2, departure_date: "2027-01-09", airline: "Iberia", price_usd: 676.4, source: "demo" },
  { id: 3, departure_date: "2027-01-09", airline: "Air Europa", price_usd: 1153.82, source: "demo" },
  { id: 4, departure_date: "2027-01-09", airline: "COPA", price_usd: 1219, source: "demo" },
  { id: 5, departure_date: "2027-01-15", airline: "Copa", price_usd: 1326.08, source: "demo" },
  { id: 6, departure_date: "2027-01-15", airline: "Avianca", price_usd: 1640.78, source: "demo" },
  { id: 7, departure_date: "2027-01-15", airline: "Avianca", price_usd: 1854.57, source: "demo" },
  { id: 8, departure_date: "2027-01-15", airline: "Avianca", price_usd: 1929.75, source: "demo" },
  { id: 9, departure_date: "2027-01-15", airline: "Iberia", price_usd: 2487.55, source: "demo" },
];

// Colores por aerolínea
const AIRLINE_COLORS = {
  LASER: "#e53e3e",
  Iberia: "#c53030",
  "Air Europa": "#3182ce",
  COPA: "#dd6b20",
  Copa: "#dd6b20",
  Avianca: "#805ad5",
};

function formatDate(d) {
  return d.toISOString().split("T")[0];
}

export default function App() {
  const [origin, setOrigin] = useState("CCS");
  const [destination, setDestination] = useState("MAD");
  const [date, setDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 7);
    return formatDate(d);
  });

  const [data, setData] = useState({ prices: [], flights: [], anomalies: [] });
  const [flights, setFlights] = useState([]);
  const [agentResult, setAgentResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [useDemo, setUseDemo] = useState(false);

  const prices = Array.isArray(data?.prices) ? data.prices : [];
  const anomalies = Array.isArray(data?.anomalies) ? data.anomalies : [];

  async function loadHistory() {
    setError("");
    if (!API_URL) {
      setData({ prices: DEMO_PRICES, flights: [], anomalies: [] });
      setUseDemo(true);
      return;
    }
    try {
      const res = await fetch(
        `${API_URL}/history/${encodeURIComponent(origin)}/${encodeURIComponent(destination)}`,
        { signal: AbortSignal.timeout(3000) }
      );
      if (!res.ok) throw new Error(`Error historial: ${res.status}`);
      const json = await res.json();
      if (!json || !Array.isArray(json.prices)) throw new Error("Respuesta inválida");
      setData({
        prices: json.prices,
        flights: Array.isArray(json.flights) ? json.flights : [],
        anomalies: Array.isArray(json.anomalies) ? json.anomalies : [],
      });
      setUseDemo(false);
    } catch (err) {
      setData({ prices: DEMO_PRICES, flights: [], anomalies: [] });
      setUseDemo(true);
      setError("API no disponible — mostrando datos demo");
    }
  }

  async function searchFlights(useAgent = false) {
    if (!API_URL) {
      setError("API no configurada. Ejecuta el backend localmente para buscar vuelos.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({
        origin, destination, date, adults: "1", use_agent: String(useAgent),
      });
      const res = await fetch(`${API_URL}/search?${params.toString()}`);
      if (!res.ok) throw new Error(`Error búsqueda: ${res.status}`);
      const json = await res.json();
      const list = Array.isArray(json)
        ? json
        : Array.isArray(json?.flights)
        ? json.flights
        : Array.isArray(json?.results)
        ? json.results
        : [];
      setFlights(list);
      if (useAgent && json && typeof json === "object" && !Array.isArray(json)) {
        setAgentResult(json.agent_result ?? json.analysis ?? json);
      }
    } catch (err) {
      setError(err.message || "No se pudo buscar vuelos");
      setFlights([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  return (
    <div className="app">
      <header className="header">
        <h1>✈️ Flight Hunter</h1>
        <p>Dashboard de precios con detección de anomalías · CCS → MAD</p>
        {useDemo && <span className="demo-badge">🔧 Modo Demo — datos de ejemplo</span>}
      </header>

      <div className="controls">
        <div className="control-group">
          <label>Origen</label>
          <input value={origin} onChange={(e) => setOrigin(e.target.value.toUpperCase())} maxLength={3} />
        </div>
        <div className="control-group">
          <label>Destino</label>
          <input value={destination} onChange={(e) => setDestination(e.target.value.toUpperCase())} maxLength={3} />
        </div>
        <div className="control-group">
          <label>Fecha</label>
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </div>
        <button className="btn btn-primary" onClick={() => searchFlights(false)} disabled={loading}>
          🔍 Buscar vuelos
        </button>
        <button className="btn btn-secondary" onClick={() => searchFlights(true)} disabled={loading}>
          🤖 Con agente IA
        </button>
        <button className="btn btn-secondary" onClick={loadHistory} disabled={loading}>
          📊 Ver historial
        </button>
      </div>

      {error && <div className="alert-error">⚠️ {error}</div>}
      {loading && <div className="alert-loading">⏳ Cargando...</div>}

      <section className="section">
        <h2>
          📈 Historial de precios <span className="count">{prices.length}</span>
        </h2>
        {prices.length === 0 ? (
          <p className="empty">Sin precios registrados todavía.</p>
        ) : (
          <ul className="price-list">
            {prices.slice(0, 20).map((p, i) => (
              <li key={p.id ?? `${p.departure_date}-${i}`} className="price-card">
                <div className="airline">
                  <span
                    className="airline-dot"
                    style={{ background: AIRLINE_COLORS[p.airline] || "#a0aec0" }}
                  />
                  {p.airline ?? "N/A"}
                </div>
                <div className="price">${p.price_usd ?? p.price ?? "?"}</div>
                <div className="meta">
                  <span>📅 {p.departure_date ?? "sin fecha"}</span>
                  <span className="source">{p.source ?? "real"}</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="section">
        <h2>
          ✈️ Vuelos encontrados <span className="count">{flights.length}</span>
        </h2>
        {flights.length === 0 ? (
          <p className="empty">Sin vuelos para mostrar. Usa "Buscar vuelos" para consultar.</p>
        ) : (
          <ul className="flight-list">
            {flights.map((f, i) => (
              <li key={`${f.departure_date}-${f.airline}-${i}`} className="flight-card">
                <div className="flight-info">
                  <span
                    className="airline-dot"
                    style={{ background: AIRLINE_COLORS[f.airline] || "#a0aec0" }}
                  />
                  <div>
                    <div className="flight-airline">{f.airline ?? "Unknown"}</div>
                    <div className="flight-detail">
                      {f.departure_date ?? ""} · {f.stops ?? 0} escala(s)
                    </div>
                  </div>
                </div>
                <div className="flight-price">${f.price_usd ?? "?"}</div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {anomalies.length > 0 && (
        <section className="section">
          <h2>
            🚨 Anomalías <span className="count">{anomalies.length}</span>
          </h2>
          <ul className="flight-list">
            {anomalies.map((a, i) => (
              <li key={i} className="flight-card">
                {typeof a === "string" ? a : JSON.stringify(a)}
              </li>
            ))}
          </ul>
        </section>
      )}

      {agentResult && (
        <section className="section">
          <h2>🤖 Resultado del agente</h2>
          <pre className="agent-result">
            {typeof agentResult === "string" ? agentResult : JSON.stringify(agentResult, null, 2)}
          </pre>
        </section>
      )}

      <footer className="footer">
        <p>
          Por <a href="https://darwin-colmenares.netlify.app" target="_blank" rel="noreferrer">Darwin Colmenares</a> ·
          FastAPI · Celery · React · PostgreSQL · Telegram
        </p>
      </footer>
    </div>
  );
}