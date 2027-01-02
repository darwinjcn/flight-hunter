import { useState, useEffect } from 'react'
import axios from 'axios'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'
import './App.css'

// Datos demo para cuando la API no esté disponible
const DEMO_DATA = {
  route: "CCS->MAD",
  period_days: 30,
  status: "ok",
  count: 9,
  stats: { min: 460, max: 2487.55, avg: 1020.32, stddev: 464.02 },
  prices: [
    { departure_date: "2027-01-09", price_usd: 460, airline: "LASER", is_anomaly: false, anomaly_score: null, captured_at: "2027-01-02T16:55:46" },
    { departure_date: "2027-01-09", price_usd: 676.4, airline: "Iberia", is_anomaly: false, anomaly_score: null, captured_at: "2027-01-02T16:55:46" },
    { departure_date: "2027-01-09", price_usd: 1153.82, airline: "Air Europa", is_anomaly: false, anomaly_score: null, captured_at: "2027-01-02T16:55:46" },
    { departure_date: "2027-01-09", price_usd: 1219, airline: "COPA", is_anomaly: false, anomaly_score: null, captured_at: "2027-01-02T16:55:46" },
    { departure_date: "2027-01-15", price_usd: 1326.08, airline: "Copa", is_anomaly: false, anomaly_score: null, captured_at: "2026-12-27T15:40:58" },
    { departure_date: "2027-01-15", price_usd: 1640.78, airline: "Avianca", is_anomaly: false, anomaly_score: null, captured_at: "2026-12-27T15:40:58" },
    { departure_date: "2027-01-15", price_usd: 1854.57, airline: "Avianca", is_anomaly: false, anomaly_score: null, captured_at: "2026-12-27T15:40:58" },
    { departure_date: "2027-01-15", price_usd: 1929.75, airline: "Avianca", is_anomaly: false, anomaly_score: null, captured_at: "2026-12-27T15:40:58" },
    { departure_date: "2027-01-15", price_usd: 2487.55, airline: "Iberia", is_anomaly: false, anomaly_score: null, captured_at: "2026-12-27T15:40:58" },
  ]
}

function App() {
  const [origin, setOrigin] = useState('CCS')
  const [destination, setDestination] = useState('MAD')
  const [days, setDays] = useState(30)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [useDemo, setUseDemo] = useState(false)

  const fetchData = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await axios.get(`/history/${origin}/${destination}?days=${days}`, {
        timeout: 3000,
      })
      // Fix: si Netlify devolvió HTML en vez de JSON, caer a demo
      if (!res.data || !Array.isArray(res.data.prices)) {
        throw new Error('API no disponible')
      }
      setData(res.data)
      setUseDemo(false)
    } catch (err) {
      setData(DEMO_DATA)
      setUseDemo(true)
      setError('API no disponible — mostrando datos demo')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  const chartData = data?.prices
    ? data.prices
        .map(p => ({
          date: new Date(p.captured_at).toLocaleDateString(),
          price: p.price_usd,
          anomaly: p.is_anomaly,
        }))
        .reverse()
    : []

  return (
    <div className="dashboard">
      <header>
        <h1>✈️ Flight Price Hunter</h1>
        <p>Dashboard de precios históricos</p>
        {useDemo && <span className="demo-badge">🔧 Modo Demo</span>}
      </header>

      <div className="controls">
        <div className="control-group">
          <label>Origen</label>
          <input value={origin} onChange={e => setOrigin(e.target.value)} />
        </div>
        <div className="control-group">
          <label>Destino</label>
          <input value={destination} onChange={e => setDestination(e.target.value)} />
        </div>
        <div className="control-group">
          <label>Días</label>
          <input type="number" value={days} onChange={e => setDays(e.target.value)} />
        </div>
        <button onClick={fetchData} disabled={loading}>
          {loading ? 'Cargando...' : 'Buscar'}
        </button>
      </div>

      {error && <div className="error">{error}</div>}

      {data && (
        <>
          <div className="stats">
            <div className="stat-card">
              <h3>Mínimo</h3>
              <p className="stat-value">${data.stats.min}</p>
            </div>
            <div className="stat-card">
              <h3>Máximo</h3>
              <p className="stat-value">${data.stats.max}</p>
            </div>
            <div className="stat-card">
              <h3>Promedio</h3>
              <p className="stat-value">${data.stats.avg}</p>
            </div>
            <div className="stat-card">
              <h3>Desv. Est.</h3>
              <p className="stat-value">${data.stats.stddev}</p>
            </div>
          </div>

          <div className="chart-container">
            <h2>Evolución de precios</h2>
            <ResponsiveContainer width="100%" height={400}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <ReferenceLine y={data.stats.avg} stroke="red" strokeDasharray="3 3" label="Promedio" />
                <Line type="monotone" dataKey="price" stroke="#8884d8" strokeWidth={2} dot={{ r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="table-container">
            <h2>Últimos precios capturados</h2>
            <table>
              <thead>
                <tr>
                  <th>Fecha vuelo</th>
                  <th>Aerolínea</th>
                  <th>Precio</th>
                  <th>Anomalía</th>
                  <th>Capturado</th>
                </tr>
              </thead>
              <tbody>
                {data?.prices?.slice(0, 20).map((p, i) => (
                  <tr key={i} className={p.is_anomaly ? 'anomaly' : ''}>
                    <td>{new Date(p.departure_date).toLocaleDateString()}</td>
                    <td>{p.airline}</td>
                    <td>${p.price_usd}</td>
                    <td>{p.is_anomaly ? `⚠️ ${p.anomaly_score}` : '—'}</td>
                    <td>{new Date(p.captured_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}

export default App