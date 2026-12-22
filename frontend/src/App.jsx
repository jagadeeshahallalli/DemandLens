import DatasetManager from "./DatasetManager.jsx";
import { api } from "./api.js";
import { useEffect, useState } from "react";
import {
  LayoutDashboard, TrendingUp, Package,
  Database, Layers, Activity, Boxes, AlertCircle
} from "lucide-react";
import {
  AreaChart, Area, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend
} from "recharts";
import "./index.css";


const num = (value) =>
  value == null ? "--" :
  Number(value).toLocaleString("en-IN", {
    maximumFractionDigits: 2
  });


const navigation = [
  { id: "overview", name: "Overview", icon: LayoutDashboard },
  { id: "forecast", name: "Demand Forecast", icon: TrendingUp },
  { id: "inventory", name: "Inventory Planning", icon: Package },
{ id: "dataset", name: "Datasets", icon: Database }
];

function Metric({ title, value, icon: Icon, subtitle }) {
  return (
    <div className="metric">
      <div className="metric-top">
        <span>{title}</span>
        <div className="metric-icon"><Icon size={19} /></div>
      </div>
      <strong>{value}</strong>
      <small>{subtitle}</small>
    </div>
  );
}

function Panel({ title, description, children }) {
  return (
    <section className="panel">
      <h2>{title}</h2>
      {description && <p className="description">{description}</p>}
      {children}
    </section>
  );
}

function ErrorMessage({ message }) {
  return message ? (
    <div className="error">
      <AlertCircle size={18} />
      {message}
    </div>
  ) : null;
}

function SalesChart({ data }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="date" tickFormatter={x => x.slice(5)}
            minTickGap={45} fontSize={11} />
          <YAxis fontSize={11} />
          <Tooltip />
          <Area type="monotone" dataKey="units_sold"
            name="Units sold" stroke="#0f9f90"
            fill="#a7e8df" fillOpacity={0.45}
            strokeWidth={2} dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

function ForecastChart({ data, backtest = false }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="date" tickFormatter={x => x.slice(5)}
            minTickGap={30} fontSize={11} />
          <YAxis fontSize={11} />
          <Tooltip />
          {backtest && <Legend />}
          {backtest && (
            <Line type="monotone" dataKey="actual"
              name="Actual" stroke="#0f9f90"
              strokeWidth={2} dot={false} />
          )}
          <Line type="monotone"
            dataKey={backtest ? "predicted" : "predicted_units"}
            name="Predicted" stroke="#6366f1"
            strokeWidth={2.5} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function App() {

  const [view, setView] = useState("overview");
  const [summary, setSummary] = useState(null);
const [dataset, setDataset] = useState(null);
  const [products, setProducts] = useState([]);
  const [trend, setTrend] = useState([]);
  const [product, setProduct] = useState("P001");
  const [horizon, setHorizon] = useState(30);
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [forecastLoading, setForecastLoading] = useState(false);
  const [error, setError] = useState("");
  const [forecastError, setForecastError] = useState("");
  const [inventoryError, setInventoryError] = useState("");
  const [stock, setStock] = useState(100);
  const [leadTime, setLeadTime] = useState(7);
  const [review, setReview] = useState(7);
  const [buffer, setBuffer] = useState(3);
  const [inventory, setInventory] = useState(null);
  const [inventoryLoading, setInventoryLoading] = useState(false);

  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const [s, p, t, d] = await Promise.all([
        api("/api/summary"),
        api("/api/products"),
        api("/api/sales/trend"), api("/api/dataset")
      ]);

      setSummary(s);
      setProducts(p);
      setTrend(t); setDataset(d);
      setProduct(current =>
        p.some(item => item.product_id === current)
          ? current : (p[0]?.product_id || "")
      );

    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  useEffect(() => {
    if (view !== "forecast" || !product) return;

    const controller = new AbortController();
    setForecast(null);
    setForecastError("");
    setForecastLoading(true);

    api(
      `/api/forecast/${encodeURIComponent(product)}?horizon=${horizon}`,
      controller.signal
    )
      .then(setForecast)
      .catch(e => {
        if (e.name !== "AbortError") setForecastError(e.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setForecastLoading(false);
      });

    return () => controller.abort();

  }, [view, product, horizon]);

  async function calculateInventory(event) {
    event.preventDefault();

    setInventoryLoading(true);
    setInventoryError("");
    setInventory(null);

    try {
      const params = new URLSearchParams({
        stock_on_hand: stock,
        lead_time_days: leadTime,
        review_period_days: review,
        buffer_days: buffer
      });

      setInventory(await api(
        `/api/inventory/${encodeURIComponent(product)}?${params}`
      ));

    } catch (e) {
      setInventoryError(e.message);
    } finally {
      setInventoryLoading(false);
    }
  }

  const sortedProducts = [...products].sort(
    (a, b) => b.units_sold - a.units_sold
  );

  const productSelect = (
    <select value={product}
      disabled={inventoryLoading}
      onChange={e => {
        setProduct(e.target.value);
        setInventory(null);
      }}>
      {products.map(p => (
        <option key={p.product_id} value={p.product_id}>
          {p.product_name} ({p.product_id})
        </option>
      ))}
    </select>
  );

  return (
    <div className="shell">

      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon"><TrendingUp size={25} /></div>
          <div>
            <strong>DemandLens</strong>
            <small>Retail intelligence</small>
          </div>
        </div>

        <nav>
          {navigation.map(({ id, name, icon: Icon }) => (
            <button key={id}
              className={view === id ? "nav active" : "nav"}
              onClick={() => setView(id)}>
              <Icon size={19} /> {name}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <Database size={17} />
          {dataset?.source === "uploaded" ? "Personal dataset" : "Synthetic demo dataset"}
        </div>

      </aside>

      <main className="main">

        <header className="topbar">
          <div>
            <h1>{navigation.find(n => n.id === view)?.name}</h1>
            <p>DemandLens analytics workspace</p>
          </div>

          <button className="secondary"
            onClick={loadDashboard}
            disabled={loading}>
            {loading ? "Loading..." : "Refresh data"}
          </button>
        </header>

        <ErrorMessage message={error} />

        {view === "overview" && (
          <>
            <div className="date-range">
              Historical period:
              {" "}
              {summary?.start_date || "--"} to
              {" "}
              {summary?.end_date || "--"}
            </div>

            <div className="metrics">
              <Metric title="Total units sold"
                value={num(summary?.total_units_sold)}
                icon={TrendingUp} subtitle="Historical sales volume" />
              <Metric title="Products"
                value={num(summary?.total_products)}
                icon={Package} subtitle="Tracked products" />
              <Metric title="Categories"
                value={num(summary?.total_categories)}
                icon={Layers} subtitle="Retail categories" />
              <Metric title="Sales records"
                value={num(summary?.total_records)}
                icon={Database} subtitle="Validated daily records" />
            </div>

            <Panel title="Historical sales trend"
              description="Daily units sold across all products.">
              <SalesChart data={trend} />
            </Panel>

            <Panel title="Product performance"
              description="Products ranked by historical sales volume.">
              <div className="rank-list">
                {sortedProducts.map(p => (
                  <div className="rank-row" key={p.product_id}>
                    <div className="rank-name">
                      <strong>{p.product_name}</strong>
                      <small>{p.category}</small>
                    </div>
                    <div className="bar-track">
                      <div className="bar-fill" style={{
                        width: `${p.units_sold /
                          Math.max(1, sortedProducts[0].units_sold) * 100}%`
                      }} />
                    </div>
                    <span>{num(p.units_sold)}</span>
                  </div>
                ))}
              </div>
            </Panel>
          </>
        )}

        {view === "forecast" && (
          <>
            <Panel title="Forecast configuration">
              <div className="controls">
                <label>Product {productSelect}</label>
                <label>Forecast horizon
                  <select value={horizon}
                    onChange={e => setHorizon(Number(e.target.value))}>
                    <option value={7}>7 days</option>
                    <option value={30}>30 days</option>
                  </select>
                </label>
              </div>
            </Panel>

            <ErrorMessage message={forecastError} />

            {forecastLoading && (
              <div className="loading">
                Training and evaluating forecasting models...
              </div>
            )}

            {forecast && (
              <>
                <div className="metrics">
                  <Metric title="Selected model"
                    value={forecast.selected_model}
                    icon={Activity} subtitle="Lowest validation MAE" />
                  <Metric title="Predicted demand"
                    value={num(forecast.total_predicted_demand)}
                    icon={TrendingUp} subtitle={`Next ${horizon} days`} />
                  <Metric title="Validation days"
                    value={forecast.validation_days}
                    icon={Database} subtitle="Chronological validation" />
                  <Metric title="Test days"
                    value={forecast.test_days}
                    icon={Boxes} subtitle="Unseen holdout data" />
                </div>

                <Panel title="Future demand prediction"
                  description="Recursive multi-day forecast.">
                  <ForecastChart data={forecast.forecast} />
                </Panel>

                <Panel title="Model comparison"
                  description="Model selection uses validation MAE. Lower error is better.">
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Model</th>
                          <th>Validation MAE</th>
                          <th>Test MAE</th>
                          <th>Test RMSE</th>
                          <th>Test WAPE</th>
                        </tr>
                      </thead>
                      <tbody>
                        {forecast.models.map(m => (
                          <tr key={m.model}>
                            <td>{m.model}
                              {forecast.selected_model === m.model &&
                                <span className="tag">Selected</span>}
                            </td>
                            <td>{num(m.validation.mae)}</td>
                            <td>{num(m.test.mae)}</td>
                            <td>{num(m.test.rmse)}</td>
                            <td>{m.test.wape == null ? "N/A" :
                              `${num(m.test.wape)}%`}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Panel>

                <Panel title="Backtest performance"
                  description="Actual sales compared with holdout predictions.">
                  <ForecastChart data={forecast.backtest} backtest />
                </Panel>
              </>
            )}
          </>
        )}

        {view === "inventory" && (
          <>
            <Panel title="Inventory configuration"
              description="Calculate recommended replenishment from predicted demand.">
              <form onSubmit={calculateInventory}>
                <div className="controls">
                  <label>Product {productSelect}</label>
                  <label>Current stock
                    <input type="number" min="0" step="1"
                      required value={stock}
                      onChange={e => setStock(e.target.value)} />
                  </label>
                  <label>Lead time (days)
                    <input type="number" min="1" max="30"
                      required value={leadTime}
                      onChange={e => setLeadTime(e.target.value)} />
                  </label>
                  <label>Review period (days)
                    <input type="number" min="1" max="30"
                      required value={review}
                      onChange={e => setReview(e.target.value)} />
                  </label>
                  <label>Buffer days
                    <input type="number" min="0" max="30"
                      required value={buffer}
                      onChange={e => setBuffer(e.target.value)} />
                  </label>
                </div>
                <button className="primary" type="submit"
                  disabled={inventoryLoading || !product}>
                  {inventoryLoading ? "Calculating..." : "Analyze inventory"}
                </button>
              </form>
            </Panel>

            <ErrorMessage message={inventoryError} />

            {inventory && (
              <Panel title={`${inventory.product_name} recommendation`}
                description={`Forecast model: ${inventory.forecasting_model}`}>
                <div className={`status ${
                  inventory.status === "HEALTHY" ? "healthy" :
                  inventory.status === "STOCKOUT RISK" ? "danger" : "warning"
                }`}>
                  {inventory.status}
                </div>

                <div className="metrics">
                  <Metric title="Current stock"
                    value={num(inventory.current_stock)}
                    icon={Boxes} />
                  <Metric title="Recommended order"
                    value={num(inventory.recommended_order_quantity)}
                    icon={Package} />
                  <Metric title="Reorder point"
                    value={num(inventory.reorder_point)}
                    icon={Activity} />
                  <Metric title="Target stock"
                    value={num(inventory.target_stock)}
                    icon={TrendingUp} />
                </div>

                <p className="description">
                  Assumes no outstanding purchase orders.
                  Recommendation uses the configured buffer and review periods.
                </p>
              </Panel>
            )}
          </>
        )}

        {view === "dataset" && (
  <DatasetManager dataset={dataset} onChanged={async () => {
    setForecast(null);
    setInventory(null);
    await loadDashboard();
  }} />
)}
<footer>DemandLens | Data Science &amp; Full Stack Development</footer>

      </main>
    </div>
  );
}
