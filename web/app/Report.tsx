import { useState } from "react";
export function label(s: string) {
  return s.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
}
function show(v: unknown) {
  if (typeof v === "number")
    return v.toLocaleString("en-US", { maximumFractionDigits: 4 });
  return v == null ? "Unavailable" : String(v);
}
export function Data({ value }: { value: any }) {
  const [filter, set] = useState("");
  const [page, go] = useState(0);
  if (!value || typeof value !== "object") return <span>{show(value)}</span>;
  const entries = Object.entries(value);
  if (!entries.length) return <small>No records</small>;
  const rows =
    Array.isArray(value) &&
    typeof value[0] === "object" &&
    value[0] != null &&
    !Array.isArray(value[0]);
  const cols = rows ? Object.keys(value[0]) : ["Field", "Value"];
  const filtered = entries.filter(([key, val]) =>
    (key + JSON.stringify(val)).toLowerCase().includes(filter.toLowerCase()),
  );
  return (
    <div className="table">
      {entries.length > 10 && (
        <div className="bar">
          <input
            placeholder="Filter rows"
            aria-label="Filter rows"
            value={filter}
            onChange={(e) => {
              set(e.target.value);
              go(0);
            }}
          />
          <button disabled={!page} onClick={() => go(page - 1)}>
            Previous
          </button>
          <small>
            {page + 1} / {Math.max(1, Math.ceil(filtered.length / 10))}
          </small>
          <button
            disabled={(page + 1) * 10 >= filtered.length}
            onClick={() => go(page + 1)}
          >
            Next
          </button>
        </div>
      )}
      <table>
        <thead>
          <tr>
            {cols.map((k) => (
              <th key={k}>{label(k)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filtered.slice(page * 10, page * 10 + 10).map(([key, val]: any) => (
            <tr key={key}>
              {(rows ? cols.map((k) => val[k]) : [key, val]).map(
                (v: any, i: number) => (
                  <td key={i}>
                    {v && typeof v === "object" ? (
                      <details>
                        <summary>Inspect ({Object.keys(v).length})</summary>
                        <Data value={v} />
                      </details>
                    ) : (
                      show(v)
                    )}
                  </td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export default function Report({ data }: { data: any }) {
  const [range, set] = useState(12);
  const dates = Object.keys(data.trend || {}).slice(-range);
  const max = Math.max(...dates.map((d) => data.trend[d]), 1);
  const metrics = Object.entries(data)
    .filter(
      ([k, v]) => typeof v === "number" && !["schema", "seed"].includes(k),
    )
    .slice(0, 4);
  return (
    <>
      {data.winner && (
        <p className="badge">
          Validation winner · {data.winner} · {data.metric} · {data.horizon}{" "}
          days
        </p>
      )}
      <section className="metrics">
        {metrics.map(([k, v]) => (
          <article key={k}>
            <small>{label(k)}</small>
            <strong>{show(v)}</strong>
          </article>
        ))}
      </section>
      {dates.length > 0 && (
        <article>
          <div className="bar">
            <h2>Monthly merchandise sales</h2>
            <select
              aria-label="History"
              value={range}
              onChange={(e) => set(+e.target.value)}
            >
              {[6, 12, 36].map((n) => (
                <option key={n} value={n}>
                  {n} months
                </option>
              ))}
            </select>
          </div>
          <div
            className="plot"
            aria-label="Monthly sales, exact values in trend table"
          >
            {dates.map((d) => (
              <div
                key={d}
                tabIndex={0}
                aria-label={d + " " + show(data.trend[d])}
                style={{ height: (100 * data.trend[d]) / max + "%" }}
              >
                <span>
                  {d}
                  <br />
                  {show(data.trend[d])}
                </span>
              </div>
            ))}
          </div>
          <div className="bar">
            <small>{dates[0]}</small>
            <small>{dates.at(-1)}</small>
          </div>
        </article>
      )}
      <article>
        <h2>Results &amp; methods</h2>
        <Data value={data} />
      </article>
    </>
  );
}
