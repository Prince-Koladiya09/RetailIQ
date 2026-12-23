import { useState } from "react";
import {
  AreaChart,
  Area,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Line,
  ComposedChart,
  Bar,
  BarChart,
} from "recharts";
import { ArrowUpRight, ArrowDownRight } from "lucide-react";
import { label } from "./Report";
export const fmt = (n: number, d = 2) =>
  n == null ? "—" : n.toLocaleString("en-US", { maximumFractionDigits: d });
export const pct = (v: number) => (v == null ? "—" : fmt(v * 100) + "%");
export const compact = (n: number) =>
  new Intl.NumberFormat("en", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(n);
export function Cards({ values }: { values: Record<string, any> }) {
  return (
    <section className="metrics">
      {Object.entries(values).map(([k, v]) => (
        <article key={k}>
          <small>{label(k)}</small>
          <strong>{typeof v === "number" ? fmt(v, 4) : v}</strong>
        </article>
      ))}
    </section>
  );
}
export function Bars({
  items,
  percent = false,
}: {
  items: Record<string, number>;
  percent?: boolean;
}) {
  const max = Math.max(0.000001, ...Object.values(items).map(Math.abs));
  return (
    <div className="ranking">
      {Object.entries(items).map(([k, v]) => (
        <div key={k} title={k}>
          <span>{label(k)}</span>
          <i>
            <b
              style={{
                width: (100 * Math.abs(v)) / max + "%",
                background: v < 0 ? "#cf6348" : undefined,
              }}
            />
          </i>
          <em>{percent ? pct(v) : fmt(v, 4)}</em>
        </div>
      ))}
    </div>
  );
}
export function Plot({
  rows,
  name = "Sales",
  bars = false,
}: {
  rows: any[];
  name?: string;
  bars?: boolean;
}) {
  const Chart = bars ? BarChart : AreaChart;
  return (
    <div
      className="chart"
      role="img"
      aria-label={name + " across " + rows.length + " periods"}
    >
      <ResponsiveContainer width="100%" height={255}>
        <Chart data={rows} margin={{ left: 0, right: 14, top: 10, bottom: 0 }}>
          <defs>
            <linearGradient id="salesFill" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#049677" stopOpacity={0.23} />
              <stop offset="100%" stopColor="#049677" stopOpacity={0.01} />
            </linearGradient>
          </defs>
          <CartesianGrid
            stroke="#e5ecea"
            strokeDasharray="3 4"
            vertical={false}
          />
          <XAxis
            dataKey="period"
            tickLine={false}
            axisLine={false}
            minTickGap={20}
            tickMargin={9}
          />
          <YAxis
            width={55}
            tickFormatter={compact}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            formatter={(v: any) => fmt(v)}
            contentStyle={{ borderRadius: 10, border: "1px solid #deeae7" }}
          />
          {bars ? (
            <Bar
              dataKey="value"
              name={name}
              fill="#15977e"
              radius={[4, 4, 0, 0]}
            />
          ) : (
            <Area
              dataKey="value"
              name={name}
              type="linear"
              fill="url(#salesFill)"
              stroke="#00886e"
              strokeWidth={2.5}
              activeDot={{ r: 5 }}
            />
          )}
        </Chart>
      </ResponsiveContainer>
    </div>
  );
}
export function Sales({ d, unit }: { d: any; unit: string }) {
  const [range, setRange] = useState(12),
    [metric, setMetric] = useState("Revenue");
  const months = Object.keys(d.trend).sort().slice(-range);
  const money = unit === "BRL" ? "R$" : unit === "GBP" ? "£" : "$";
  const totals = (values: any) => months.reduce((n, m) => n + values[m], 0);
  const sales = totals(d.trend),
    orders = totals(d.monthly_orders);
  const values =
    metric === "Revenue"
      ? d.trend
      : metric === "Orders"
        ? d.monthly_orders
        : d.monthly_customers;
  const rows = months.map((m) => ({ period: m, value: values[m] }));
  const last = rows.at(-1)!.value,
    prior = rows.at(-2)?.value;
  const delta = prior ? (last - prior) / prior : null;
  const best = rows.reduce((a, b) => (a.value > b.value ? a : b));
  return (
    <>
      <div className="bar period">
        <span>
          {months[0]} — {months.at(-1)} · {unit} · recorded sales
        </span>
        <div className="pills">
          {[6, 12, 24, 60].map((n) => (
            <button
              key={n}
              aria-current={n === range}
              onClick={() => setRange(n)}
            >
              {n === 60 ? "All" : n + "M"}
            </button>
          ))}
        </div>
      </div>
      <Cards
        values={{
          "Merchandise revenue": money + fmt(sales),
          Orders: orders,
          "Average order value": money + fmt(sales / orders),
          "Customers · all dates": d.customers,
        }}
      />
      <div className="pair">
        <article>
          <div className="bar">
            <h2>Monthly merchandise sales</h2>
            <select
              aria-label="Trend metric"
              value={metric}
              onChange={(e) => setMetric(e.target.value)}
            >
              {["Revenue", "Orders", "Customers"].map((m) => (
                <option key={m}>{m}</option>
              ))}
            </select>
          </div>
          <Plot rows={rows} name={metric} />
          <div className="bar muted">
            <span>
              Peak · {best.period} · {fmt(best.value)}
            </span>
            {delta !== null && (
              <span className={delta < 0 ? "down" : "up"}>
                {delta < 0 ? (
                  <ArrowDownRight size={16} />
                ) : (
                  <ArrowUpRight size={16} />
                )}
                {pct(delta)} last recorded month
              </span>
            )}
          </div>
        </article>
        <article>
          <h2>Top products</h2>
          <p className="muted">All dates · revenue by SKU</p>
          <Bars items={d.top} />
        </article>
      </div>
      <article>
        <h2>Monthly breakdown</h2>
        <p className="muted">
          Boundary months may be incomplete. Freight and returns are excluded.
        </p>
        <Grid
          rows={[...months].reverse().map((m) => ({
            month: m,
            revenue: fmt(d.trend[m]),
            orders: d.monthly_orders[m],
            customers: d.monthly_customers[m],
            AOV: fmt(d.trend[m] / d.monthly_orders[m]),
          }))}
        />
      </article>
    </>
  );
}
export function Grid({ rows }: { rows: any[] }) {
  const [query, search] = useState(""),
    [limit, setLimit] = useState(10),
    [sort, order] = useState(""),
    [desc, reverse] = useState(true);
  if (!rows.length) return <p>No matching records.</p>;
  const cols = Object.keys(rows[0]);
  const shown = rows.filter((r) =>
    Object.values(r).join(" ").toLowerCase().includes(query.toLowerCase()),
  );
  if (sort)
    shown.sort(
      (a, b) =>
        (desc ? -1 : 1) *
        (typeof a[sort] === "number"
          ? a[sort] - b[sort]
          : String(a[sort]).localeCompare(String(b[sort]))),
    );
  return (
    <>
      {rows.length > 10 && (
        <div className="bar">
          <input
            placeholder="Search records"
            aria-label="Search records"
            value={query}
            onChange={(e) => {
              search(e.target.value);
              setLimit(10);
            }}
          />
          <small>{shown.length.toLocaleString()} records</small>
        </div>
      )}
      <div className="table">
        <table>
          <thead>
            <tr>
              {cols.map((k) => (
                <th key={k}>
                  <button
                    className="sort"
                    onClick={() => {
                      order(k);
                      reverse(k === sort ? !desc : true);
                    }}
                  >
                    {label(k)}
                    {k === sort ? (desc ? " ↓" : " ↑") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {shown.slice(0, limit).map((r, i) => (
              <tr key={i}>
                {cols.map((k) => (
                  <td key={k}>
                    {typeof r[k] === "number"
                      ? fmt(r[k], 4)
                      : String(r[k] ?? "—")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {limit < shown.length && (
        <button onClick={() => setLimit(limit + 20)}>Show more</button>
      )}
    </>
  );
}
export function Demand({ d }: { d: any }) {
  const [sku, choose] = useState(Object.keys(d.series)[0]);
  const s = d.series[sku];
  const date = (i: number) =>
    new Date(Date.parse(d.as_of) + i * 86400000).toISOString().slice(0, 10);
  const future = s.units.map((v: number, i: number) => ({
    day: date(i + 1),
    forecast: v,
    interval: [s.low[i], s.high[i]],
  }));
  const past = s.history.map((v: number, i: number) => ({
    day: date(i - 27),
    actual: v,
    ...(i === 27 ? { forecast: v } : {}),
  }));
  return (
    <>
      <article className="bar">
        <h2>Demand by item and store</h2>
        <select
          aria-label="Item and store"
          value={sku}
          onChange={(e) => choose(e.target.value)}
        >
          {Object.keys(d.series).map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
      </article>
      <Cards
        values={{
          "Next 7 days · units": s.units.reduce(
            (a: number, b: number) => a + b,
            0,
          ),
          "Selected model": s.winner,
          "Holdout MAE": s.mae,
          "Interval coverage": pct(s.coverage),
        }}
      />
      <article>
        <h2>Actual and forecast units</h2>
        <p className="muted">
          28 observed days in green · seven-day forecast in indigo · bounds from
          the 90th percentile of validation errors
        </p>
        <ResponsiveContainer width="100%" height={300}>
          <ComposedChart data={[...past, ...future]}>
            <CartesianGrid vertical={false} strokeDasharray="3 4" />
            <XAxis dataKey="day" minTickGap={24} />
            <YAxis />
            <Tooltip />
            <Area dataKey="interval" fill="#c0c6fd" stroke="none" />
            <Line dataKey="actual" stroke="#067f69" strokeWidth={2} />
            <Line
              dataKey="forecast"
              stroke="#574fd0"
              strokeDasharray="5 3"
              strokeWidth={2}
            />
          </ComposedChart>
        </ResponsiveContainer>
        <small>
          {d.scope}. Stockouts may censor sales. These are historical
          projections.
        </small>
      </article>
      <article>
        <Grid
          rows={future.map((r: any) => ({
            date: r.day,
            forecast: r.forecast,
            low: r.interval[0],
            high: r.interval[1],
          }))}
        />
      </article>
    </>
  );
}
