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

const AIRLINE_COLORS = {
  LASER: "#dc2626",
  Iberia: "#b91c1c",
  "Air Europa": "#2563eb",
  COPA: "#ea580c",
  Copa: "#ea580c",
  Avianca: "#7c3aed",
};

/* ===== Iconos SVG (Lucide-style) ===== */
const Icon = {
  Plane: (props) => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>
    </svg>
  ),
  Search: (props) => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>
    </svg>
  ),
  Bot: (props) => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/>
    </svg>
  ),
  Chart: (props) => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="m19 9-5 5-4-4-3 3"/>
    </svg>
  ),
  Calendar: (props) => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <rect width="18" height="18" x="3" y="4" rx="2"/><path d="M16 2v4"/><path d="M8 2v4"/><path d="M3 10h18"/>
    </svg>
  ),
  Alert: (props) => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>
    </svg>
  ),
  Refresh: (props) => (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>
    </svg>
  ),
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
      const list = Array.isArray(json) ? json
        : Array.isArray(json?.flights) ? json.flights
        : Array.isArray(json?.results) ? json.results : [];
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

  useEffect(() => { loadHistory(); }, []);

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <h1>
            <span className="logo-mark">
              <Icon.Plane style={{ width: 16, height: 16, color: "white" }} />
            </span>
            Flight Hunter
          </h1>
          <p className="subtitle">
            Detección de anomalías en tiempo real · FastAPI + Celery + PostgreSQL
          </p>
        </div>
        <div className="header-right">
          <span className="route-tag">
            {origin} → {destination}
          </span>
          {useDemo && <span className="demo-badge">Modo demo</span>}
        </div>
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
        <div className="control-group">
          <label>Período</label>
          <input type="number" defaultValue={30} min={1} max={365} />
        </div>
        <div className="controls-actions">
          <button className="btn btn-primary" onClick={() => searchFlights(false)} disabled={loading}>
            <Icon.Search /> Buscar vuelos
          </button>
          <button className="btn btn-secondary" onClick={() => searchFlights(true)} disabled={loading}>
            <Icon.Bot /> Con agente IA
          </button>
          <button className="btn btn-ghost" onClick={loadHistory} disabled={loading}>
            <Icon.Refresh /> Actualizar
          </button>
        </div>
      </div>

      {error && <div className="alert-error"><Icon.Alert style={{ width: 16, height: 16 }} /> {error}</div>}
      {loading && <div className="alert-loading">Consultando API...</div>}

      <section className="section">
        <div className="section-header">
          <h2>
            <Icon.Chart /> Historial de precios
          </h2>
          <span className="count">{prices.length} registros</span>
        </div>
        <div className="section-body">
          {prices.length === 0 ? (
            <p className="empty">Sin precios registrados todavía.</p>
          ) : (
            <ul className="price-list">
              {prices.slice(0, 20).map((p, i) => (
                <li key={p.id ?? `${p.departure_date}-${i}`} className="price-card">
                  <div className="airline-row">
                    <span className="airline">
                      <span
                        className="airline-dot"
                        style={{ background: AIRLINE_COLORS[p.airline] || "#a1a1aa" }}
                      />
                      {p.airline ?? "N/A"}
                    </span>
                    <span className="source">{p.source ?? "real"}</span>
                  </div>
                  <div className="price">${p.price_usd ?? p.price ?? "?"}</div>
                  <div className="date">
                    <Icon.Calendar style={{ width: 12, height: 12 }} />
                    {p.departure_date ?? "sin fecha"}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      <section className="section">
        <div className="section-header">
          <h2>
            <Icon.Plane /> Vuelos encontrados
          </h2>
          <span className="count">{flights.length} resultados</span>
        </div>
        <div className="section-body">
          {flights.length === 0 ? (
            <p className="empty">Sin vuelos para mostrar. Usa "Buscar vuelos" para consultar.</p>
          ) : (
            <ul className="flight-list">
              {flights.map((f, i) => (
                <li key={`${f.departure_date}-${f.airline}-${i}`} className="flight-card">
                  <div className="flight-info">
                    <span
                      className="airline-dot"
                      style={{ background: AIRLINE_COLORS[f.airline] || "#a1a1aa" }}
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
        </div>
      </section>

      {anomalies.length > 0 && (
        <section className="section">
          <div className="section-header">
            <h2>
              <Icon.Alert /> Anomalías detectadas
            </h2>
            <span className="count">{anomalies.length}</span>
          </div>
          <div className="section-body">
            <ul className="flight-list">
              {anomalies.map((a, i) => (
                <li key={i} className="flight-card">
                  {typeof a === "string" ? a : JSON.stringify(a)}
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}

      {agentResult && (
        <section className="section">
          <div className="section-header">
            <h2>
              <Icon.Bot /> Resultado del agente
            </h2>
          </div>
          <div className="section-body">
            <pre className="agent-result">
              {typeof agentResult === "string" ? agentResult : JSON.stringify(agentResult, null, 2)}
            </pre>
          </div>
        </section>
      )}

      <footer className="footer">
        <p>
          Construido por{" "}
          <a href="https://darwin-colmenares.netlify.app" target="_blank" rel="noreferrer">
            Darwin Colmenares
          </a>
        </p>
        <p className="tech-stack">FastAPI · Celery · Redis · PostgreSQL · React · Telegram</p>
      </footer>
    </div>
  );
}