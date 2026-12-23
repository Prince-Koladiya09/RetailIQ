"use client";
import { useEffect, useState } from "react";
import { Data, label } from "./Report";
import Insights from "./Insights";
import Operations from "./Operations";
import {
  LayoutDashboard,
  Database,
  Users,
  ChartNoAxesCombined,
  ShoppingBasket,
  ShieldAlert,
  Package,
  FlaskConical,
  Workflow,
  Activity,
  Layers,
  LogOut,
  RefreshCw,
  Download,
} from "lucide-react";
const sections: Record<string, string> = {
  Overview: "Executive overview",
  "Data hub": "Data explorer",
  Customers: "Customer intelligence",
  Sales: "Forecasting center",
  Discovery: "Recommendations",
  Risk: "Fraud monitoring",
  Products: "Product intelligence",
  Evidence: "Experimentation",
  Models: "Model comparison",
  Operations: "MLOps",
};
const icons = [
  LayoutDashboard,
  Database,
  Users,
  ChartNoAxesCombined,
  ShoppingBasket,
  ShieldAlert,
  Package,
  FlaskConical,
  Workflow,
  Activity,
];
const preferred: Record<string, string> = {
  overview: "olist",
  profile: "olist",
  churn: "online",
  clv: "online",
  sales: "online",
  recommendations: "online",
  forecast: "m5",
  fraud: "ieee",
  baskets: "instacart",
  reviews: "olist",
  experiment: "hillstrom",
  neural: "neural",
  drift: "online",
};
const groups: Record<string, string[]> = {
  Overview: ["overview"],
  "Data hub": ["import", "profile", "features"],
  Customers: ["churn", "segments", "clv"],
  Sales: ["forecast", "sales", "inventory", "price"],
  Discovery: ["recommendations"],
  Risk: ["fraud", "anomalies"],
  Products: ["reviews", "baskets"],
  Evidence: ["experiment", "causal"],
  Models: ["churn", "sales", "clv", "reviews", "neural"],
  Operations: ["jobs", "drift"],
};
type Dataset = {
  id: string;
  name: string;
  description: string;
  available: boolean;
  tasks: string[];
};
type Job = {
  source?: string;
  currency?: string;
  task: string;
  id: string;
  state: string;
  snapshot: string;
  created: number;
};
const defaults: Record<string, Record<string, number>> = {
  inventory: {
    stock: 10,
    series: 1,
    budget: 500,
    capacity: 100,
    pack: 6,
    cost: 5,
    holding: 1,
    shortage: 12,
  },
  price: {
    price: 20,
    volume: 100,
    cost: 10,
    lower: 15,
    upper: 28,
    elasticity: -2,
    capacity: 150,
  },
};
export default function Home() {
  const [token, login] = useState(""),
    [role, setRole] = useState(""),
    [error, fail] = useState(""),
    [jobs, update] = useState<Job[]>([]),
    [notice, notify] = useState(""),
    [datasets, setDatasets] = useState<Dataset[]>([]),
    [source, setSource] = useState(""),
    [group, nav] = useState("Overview"),
    [task, view] = useState("overview"),
    [snapshot, select] = useState(""),
    [id, pick] = useState(""),
    [detail, display] = useState<any>(),
    [refresh, tick] = useState(0),
    [busy, wait] = useState(false);
  const imports = jobs.filter(
    (j) => j.task === "import" && j.state === "succeeded",
  );
  const snapshots = imports.filter(
    (j, i) => imports.findIndex((x) => x.snapshot === j.snapshot) === i,
  );
  const key =
    snapshot ||
    snapshots.find((j) => j.source === "olist")?.snapshot ||
    snapshots[0]?.snapshot ||
    "";
  const selected = snapshots.find((j) => j.snapshot === key);
  const dataset = datasets.find((d) => d.id === selected?.source);
  const choice =
    datasets.find((d) => d.id === source) ||
    dataset ||
    datasets.find((d) => d.available) ||
    datasets[0];
  const importing = task === "import";
  const allowed = importing
    ? choice?.available
    : dataset
      ? dataset.tasks.includes(task)
      : task !== "fraud";
  const history = jobs.filter(
    (j) =>
      j.task === task &&
      (importing ? j.source === choice?.id : j.snapshot === key),
  );
  const current = id || history[0]?.id;
  const pending = jobs.some((j) => ["queued", "running"].includes(j.state));
  const active = detail?.id === current ? detail : null;
  async function api(path: string, body?: any) {
    const r = await fetch("/api/v1/" + path, {
      headers: {
        Authorization: "Bearer " + token,
        "Content-Type": "application/json",
      },
      method: body ? "POST" : "GET",
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await r.json();
    if (!r.ok) {
      if (r.status === 401) {
        login("");
        sessionStorage.clear();
      }
      throw Error(data.message + " · " + data.request_id);
    }
    return data;
  }
  useEffect(() => {
    login(sessionStorage.getItem("access") || "");
  }, []);
  useEffect(() => {
    if (!token) return;
    let valid = true;
    Promise.all([
      api("session"),
      api("jobs?limit=200"),
      api("jobs?task=import&limit=200"),
    ])
      .then(([s, recent, imports]) => {
        if (valid) {
          const j = [
            ...recent,
            ...imports.filter(
              (item: Job) => !recent.some((r: Job) => r.id === item.id),
            ),
          ];
          setRole(s.role);
          setDatasets(s.datasets);
          const realKeys = new Set(
            j
              .filter(
                (x: Job) =>
                  x.task === "import" && x.source && x.source !== "retail_demo",
              )
              .map((x: Job) => x.snapshot),
          );
          update(
            s.real_only
              ? j.filter(
                  (x: Job) =>
                    realKeys.has(x.snapshot) ||
                    (x.task === "import" && x.state !== "succeeded"),
                )
              : j,
          );
          sessionStorage.setItem("access", token);
        }
      })
      .catch((e) => {
        if (valid) fail(e.message);
      });
    return () => {
      valid = false;
    };
  }, [token, refresh]);
  useEffect(() => {
    if (!pending) return;
    const handle = setTimeout(() => tick((n) => n + 1), 2000);
    return () => clearTimeout(handle);
  }, [pending, refresh]);
  useEffect(() => {
    let valid = true;
    if (current)
      api("jobs/" + current)
        .then((d) => {
          if (valid) display(d);
        })
        .catch((e) => fail(e.message));
    return () => {
      valid = false;
    };
  }, [current, refresh]);
  useEffect(() => {
    if (
      active?.task === "import" &&
      active.state === "succeeded" &&
      active.id === id
    ) {
      select(active.result.snapshot);
    }
  }, [active, id]);
  function change(t: string) {
    notify("");
    if (
      t !== "import" &&
      t !== "jobs" &&
      dataset &&
      !dataset.tasks.includes(t)
    ) {
      const compatible = snapshots.filter((j) =>
        datasets.find((d) => d.id === j.source)?.tasks.includes(t),
      );
      const target =
        compatible.find((j) => j.source === preferred[t]) || compatible[0];
      if (target) select(target.snapshot);
    }
    setSource("");
    view(t);
    pick("");
    fail("");
  }
  async function act(fn: () => Promise<void>) {
    fail("");
    wait(true);
    try {
      await fn();
      tick((n) => n + 1);
    } catch (e: any) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  const errorBox = error && (
    <p role="alert">
      {error}{" "}
      <button
        onClick={() => {
          fail("");
          tick((n) => n + 1);
        }}
      >
        Retry
      </button>
    </p>
  );
  if (!token || !role)
    return (
      <main className="login">
        <article>
          <h1>RetailIQ</h1>
          <p>Sign in to your analytics workspace</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              fail("");
              login(String(new FormData(e.currentTarget).get("token")).trim());
            }}
          >
            <input
              name="token"
              type="password"
              required
              aria-label="Access token"
              placeholder="Access token"
            />
            <button className="primary">Sign in</button>
          </form>
          {errorBox}
          <p>
            Local access · <code>python -m retailiq token</code>
          </p>
        </article>
      </main>
    );
  return (
    <div className="shell">
      <aside>
        <h2>
          <Layers size={26} /> Retail<span>IQ</span>
        </h2>
        <nav>
          {Object.keys(groups).map((g, i) => {
            const Icon = icons[i];
            return (
              <button
                key={g}
                aria-current={group === g}
                onClick={() => {
                  nav(g);
                  change(groups[g][0]);
                }}
              >
                <Icon size={17} />
                {sections[g]}
              </button>
            );
          })}
        </nav>
        <button
          onClick={() => {
            sessionStorage.clear();
            location.reload();
          }}
        >
          <LogOut size={16} /> Sign out · {role}
        </button>
      </aside>
      <main>
        <header>
          <div>
            <small>RETAILIQ &nbsp; / &nbsp; ANALYTICS</small>
            <h1>{sections[group]}</h1>
          </div>
          <div>
            <span className="badge">
              {selected?.source === "retail_demo"
                ? "Synthetic"
                : dataset?.name || selected?.source || "No snapshot"}
              {selected?.currency && " · " + selected.currency}
            </span>{" "}
            <select
              aria-label="Snapshot"
              value={key}
              onChange={(e) => {
                select(e.target.value);
                setSource("");
                pick("");
              }}
            >
              {snapshots.map((j) => (
                <option value={j.snapshot} key={j.id}>
                  {datasets.find((d) => d.id === j.source)?.name || j.source} ·{" "}
                  {j.snapshot.slice(0, 10)}
                </option>
              ))}
            </select>
          </div>
        </header>
        {groups[group].length > 1 && (
          <div className="tabs">
            {groups[group].map((t) => (
              <button
                key={t}
                aria-current={task === t}
                onClick={() => change(t)}
              >
                {label(t)}
              </button>
            ))}
          </div>
        )}
        {notice && <p role="status">{notice}</p>}
        {errorBox}
        {task === "jobs" ? (
          <>
            <Operations jobs={jobs} api={api} />
            <article>
              <h2>Recent activity</h2>
              {jobs.map((j) => (
                <div className="bar job" key={j.id}>
                  <button
                    onClick={() => {
                      nav(
                        Object.keys(groups).find((g) =>
                          groups[g].includes(j.task),
                        ) || "Operations",
                      );
                      change(j.task);
                      pick(j.id);
                      select(j.snapshot || "");
                    }}
                  >
                    {label(j.task)}
                  </button>
                  <small>{new Date(j.created * 1000).toLocaleString()}</small>
                  {j.state}
                </div>
              ))}
            </article>
          </>
        ) : (
          <>
            {importing && (
              <article>
                <h2>Real datasets</h2>
                <label>
                  Dataset{" "}
                  <select
                    aria-label="Dataset"
                    value={choice?.id || ""}
                    onChange={(e) => {
                      setSource(e.target.value);
                      pick("");
                      fail("");
                    }}
                  >
                    {datasets.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name}
                        {d.available ? "" : " (unavailable)"}
                      </option>
                    ))}
                  </select>
                </label>
                <p>{choice?.description}</p>
                <small>
                  {choice?.available
                    ? "Ready to import · " + choice.tasks.map(label).join(", ")
                    : "No prepared files available for this source."}
                </small>
              </article>
            )}
            {!allowed && !importing && (
              <p role="status">
                This analysis is unavailable for the selected dataset. Switch
                snapshots to use a compatible source.
              </p>
            )}
            {defaults[task] && (
              <article>
                <h2>
                  {task === "inventory"
                    ? "Seven-day replenishment"
                    : "Price sensitivity"}
                </h2>
                <p>
                  {task === "inventory"
                    ? "Series 1–20 follow the M5 forecast selector order. Demand is the sum of the seven forecast days. Enter current site stock, costs and constraints."
                    : "Enter observed price, volume, bounds and an assumed elasticity. The simulation uses your inputs in GBP."}
                </p>
                <small>
                  Scenario assumptions only. Nothing is ordered or changed.
                </small>
              </article>
            )}
            <form
              key={task}
              onSubmit={(e) => {
                e.preventDefault();
                const config = Object.fromEntries(
                  Array.from(new FormData(e.currentTarget), ([k, v]) => [
                    k,
                    Number(v),
                  ]),
                );
                act(async () => {
                  const r = await api("runs", {
                    task,
                    snapshot: key,
                    config,
                    source: importing ? choice?.id : undefined,
                  });
                  pick(r.job_id);
                });
              }}
            >
              {Object.entries(defaults[task] || {}).map(([k, v]) => (
                <label key={k}>
                  {label(k)}
                  <input
                    required
                    name={k}
                    type="number"
                    step="any"
                    defaultValue={v}
                  />
                </label>
              ))}
              {role !== "viewer" &&
                !(role === "analyst" && groups.Models.includes(task)) && (
                  <button
                    className="primary"
                    disabled={
                      busy ||
                      !allowed ||
                      (importing &&
                        ["queued", "running"].includes(active?.state)) ||
                      (!key && !importing)
                    }
                  >
                    <RefreshCw size={15} />
                    {importing ? "Import dataset" : "Run analysis"}
                  </button>
                )}
              {history.length > 0 && (
                <select
                  aria-label="Run history"
                  value={current}
                  onChange={(e) => pick(e.target.value)}
                >
                  {history.map((j) => (
                    <option key={j.id} value={j.id}>
                      {new Date(j.created * 1000).toLocaleString()} · {j.state}
                    </option>
                  ))}
                </select>
              )}
              {active?.state === "succeeded" &&
                [
                  "overview",
                  "profile",
                  "forecast",
                  "baskets",
                  "price",
                  "inventory",
                  "experiment",
                  "causal",
                  "segments",
                  "simulation",
                ].includes(task) && (
                  <button
                    type="button"
                    onClick={() =>
                      act(async () => {
                        const a = document.createElement("a");
                        a.download = task + ".json";
                        a.href = URL.createObjectURL(
                          new Blob([
                            JSON.stringify(
                              await api("exports/" + current, {}),
                              null,
                              2,
                            ),
                          ]),
                        );
                        a.click();
                        URL.revokeObjectURL(a.href);
                      })
                    }
                  >
                    <Download size={15} />
                    Export JSON
                  </button>
                )}
            </form>
            {!current ? (
              <article>
                {importing
                  ? "No imports for this source yet."
                  : !key
                    ? "Import a dataset in Data hub to begin."
                    : role === "viewer"
                      ? "No published results yet."
                      : "No runs for this snapshot yet."}
              </article>
            ) : !active ? (
              <p>Loading…</p>
            ) : active.state !== "succeeded" ? (
              <article role="status">
                {active.state} {active.result.error}{" "}
                {["running", "queued"].includes(active.state) &&
                  role !== "viewer" && (
                    <button
                      onClick={() =>
                        act(async () => {
                          await api("jobs/" + current + "/cancel", {});
                        })
                      }
                    >
                      Cancel
                    </button>
                  )}
              </article>
            ) : (
              <>
                {groups.Models.includes(active.task) &&
                  typeof active.result.version === "string" &&
                  active.result.version.length > 0 && (
                    <p>
                      {active.champion === current ? "Champion" : "Candidate"} ·{" "}
                      {active.result.version.slice(0, 12)}{" "}
                      {role === "admin" && (
                        <button
                          onClick={() => {
                            const mode =
                              active.champion === current
                                ? "rollback"
                                : "promote";
                            const reason = prompt(
                              "Confirm " +
                                mode +
                                " for " +
                                active.result.version +
                                ". Enter review reason",
                            );
                            if (reason)
                              act(async () => {
                                await api("models/" + current + "/" + mode, {
                                  expected: active.champion,
                                  reason,
                                });
                              });
                          }}
                        >
                          {active.champion === current ? "Rollback" : "Promote"}
                        </button>
                      )}
                    </p>
                  )}
                <Insights
                  key={current}
                  d={active.result}
                  unit={selected?.currency || ""}
                  group={group}
                  review={
                    role === "viewer"
                      ? undefined
                      : (line) =>
                          act(async () => {
                            await api(
                              "anomalies/" +
                                current +
                                "/review?disposition=investigate&line=" +
                                encodeURIComponent(line),
                              {},
                            );
                            notify("Investigation recorded for " + line);
                          })
                  }
                />
                <details className="raw">
                  <summary>Results &amp; methods</summary>
                  <Data value={active.result} />
                </details>
              </>
            )}
          </>
        )}
      </main>
    </div>
  );
}
