import { useEffect, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "";

// Datos demo para producción (cuando no hay backend accesible)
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
    // Si no hay API_URL configurada (producción sin backend), usar demo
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

      // Validar que sea JSON con prices array (no HTML del SPA redirect)
      if (!json || !Array.isArray(json.prices)) {
        throw new Error("Respuesta inválida");
      }

      setData({
        prices: json.prices,
        flights: Array.isArray(json.flights) ? json.flights : [],
        anomalies: Array.isArray(json.anomalies) ? json.anomalies : [],
      });
      setUseDemo(false);
    } catch (err) {
      // Fallback a demo si la API no responde
      setData({ prices: DEMO_PRICES, flights: [], anomalies: [] });
      setUseDemo(true);
      setError("API no disponible — mostrando datos demo");
    }
  }

  async function searchFlights(useAgent = false) {
    if (!API_URL) {
      setError("API no configurada. Busca vuelos en local.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({
        origin,
        destination,
        date,
        adults: "1",
        use_agent: String(useAgent),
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
    <div
      style={{
        maxWidth: 1000,
        margin: "2rem auto",
        fontFamily: "sans-serif",
        padding: "0 1rem",
      }}
    >
      <h1>✈️ Flight Hunter</h1>
      {useDemo && (
        <span
          style={{
            display: "inline-block",
            background: "#fff3cd",
            color: "#856404",
            padding: "0.25rem 0.75rem",
            borderRadius: 4,
            fontSize: "0.875rem",
            marginBottom: "1rem",
          }}
        >
          🔧 Modo Demo — datos de ejemplo
        </span>
      )}

      <div
        style={{
          display: "flex",
          gap: "0.5rem",
          flexWrap: "wrap",
          marginBottom: "1rem",
        }}
      >
        <input
          value={origin}
          onChange={(e) => setOrigin(e.target.value.toUpperCase())}
          placeholder="Origen (IATA)"
        />
        <input
          value={destination}
          onChange={(e) => setDestination(e.target.value.toUpperCase())}
          placeholder="Destino (IATA)"
        />
        <input
          type="date"
          value={date}
          onChange={(e) => setDate(e.target.value)}
        />
        <button onClick={() => searchFlights(false)} disabled={loading}>
          Buscar vuelos
        </button>
        <button onClick={() => searchFlights(true)} disabled={loading}>
          Buscar con agente
        </button>
        <button onClick={loadHistory} disabled={loading}>
          Ver historial
        </button>
      </div>

      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {loading && <p>Cargando...</p>}

      <section>
        <h2>Historial de precios ({prices.length})</h2>
        {prices.length === 0 ? (
          <p>Sin precios registrados todavía.</p>
        ) : (
          <ul>
            {prices.slice(0, 20).map((p, i) => (
              <li key={p.id ?? `${p.departure_date ?? "x"}-${i}`}>
                {p.departure_date ?? "sin fecha"} — {p.airline ?? "N/A"} —{" "}
                <strong>${p.price_usd ?? p.price ?? "?"}</strong>{" "}
                {p.source ? `(${p.source})` : ""}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section>
        <h2>Vuelos encontrados ({flights.length})</h2>
        {flights.length === 0 ? (
          <p>Sin vuelos para mostrar.</p>
        ) : (
          <ul>
            {flights.map((f, i) => (
              <li key={`${f.departure_date ?? "f"}-${f.airline ?? "a"}-${i}`}>
                {f.airline ?? "Unknown"} — ${f.price_usd ?? "?"} —{" "}
                {f.stops ?? 0} escala(s) — {f.departure_date ?? ""}
              </li>
            ))}
          </ul>
        )}
      </section>

      {anomalies.length > 0 && (
        <section>
          <h2>Anomalías ({anomalies.length})</h2>
          <ul>
            {anomalies.map((a, i) => (
              <li key={i}>
                {typeof a === "string" ? a : JSON.stringify(a)}
              </li>
            ))}
          </ul>
        </section>
      )}

      {agentResult && (
        <section>
          <h2>Resultado del agente</h2>
          <pre style={{ whiteSpace: "pre-wrap" }}>
            {typeof agentResult === "string"
              ? agentResult
              : JSON.stringify(agentResult, null, 2)}
          </pre>
        </section>
      )}
    </div>
  );
}