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
