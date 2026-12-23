"use client";
import { useEffect, useState } from "react";
import Report, { label } from "./Report";
const groups: Record<string, string[]> = {
  Overview: ["overview"],
  "Data hub": ["import", "profile", "features"],
  Customers: ["churn", "segments", "clv"],
  Sales: ["sales", "forecast"],
  Discovery: ["recommendations", "baskets"],
  Risk: ["anomalies"],
  Products: ["reviews", "vision"],
  Evidence: ["experiment", "causal"],
  Decisions: ["inventory", "price", "simulation"],
  Models: ["churn", "sales", "clv", "reviews", "vision"],
  Operations: ["jobs", "drift"],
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
  import: { seed: 42 },
  experiment: { effect: 2, n: 2000 },
  inventory: {
    stock: 10,
    demand: 60,
    budget: 500,
    capacity: 100,
    pack: 6,
    cost: 5,
  },
  price: {
    price: 20,
    volume: 100,
    cost: 10,
    lower: 15,
    upper: 28,
    elasticity: -2,
  },
};
export default function Home() {
  const [token, login] = useState(""),
    [role, setRole] = useState(""),
    [error, fail] = useState(""),
    [jobs, update] = useState<Job[]>([]),
    [group, nav] = useState("Overview"),
    [task, view] = useState("overview"),
    [snapshot, select] = useState(""),
    [id, pick] = useState(""),
    [detail, display] = useState<any>(),
    [refresh, tick] = useState(0),
    [busy, wait] = useState(false);
  const snapshots = jobs.filter(
    (j) => j.task === "import" && j.state === "succeeded",
  );
  const key = snapshot || snapshots[0]?.snapshot || "";
  const history = jobs.filter((j) => j.task === task && j.snapshot === key);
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
    Promise.all([api("session"), api("jobs?limit=200")])
      .then(([s, j]) => {
        if (valid) {
          setRole(s.role);
          update(j);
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
  function change(t: string) {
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
          Retail<span>IQ</span>
        </h2>
        <nav>
          {Object.keys(groups).map((g) => (
            <button
              key={g}
              aria-current={group === g}
              onClick={() => {
                nav(g);
                change(groups[g][0]);
              }}
            >
              {g}
            </button>
          ))}
        </nav>
        <button
          onClick={() => {
            sessionStorage.clear();
            location.reload();
          }}
        >
          Sign out · {role}
        </button>
      </aside>
      <main>
        <header>
          <div>
            <small>WORKSPACE / {group.toUpperCase()}</small>
            <h1>{label(task)}</h1>
          </div>
          <div>
            <span className="badge">
              {snapshots.find((j) => j.snapshot === key)?.source ===
              "retail_demo"
                ? "Synthetic"
                : snapshots.find((j) => j.snapshot === key)?.source}{" "}
              · {snapshots.find((j) => j.snapshot === key)?.currency}
            </span>{" "}
            <select
              aria-label="Snapshot"
              value={key}
              onChange={(e) => {
                select(e.target.value);
                pick("");
              }}
            >
              {snapshots.map((j) => (
                <option value={j.snapshot} key={j.id}>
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
        {errorBox}
        {task === "jobs" ? (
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
        ) : (
          <>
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
                    seed: config.seed,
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
                    disabled={busy || (!key && task !== "import")}
                  >
                    {task === "import" ? "Import demo" : "Run analysis"}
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
                    Export JSON
                  </button>
                )}
            </form>
            {!current ? (
              <article>
                {!key
                  ? "Import a demo snapshot in Data hub to begin."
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
                <Report key={current} data={active.result} />
              </>
            )}
          </>
        )}
      </main>
    </div>
  );
}
