import { useState } from "react";
import { Bars, Cards, Grid, Demand, Sales, Plot, fmt, pct } from "./Charts";
import { label, Data } from "./Report";
function Explorer({ d }: { d: any }) {
  const [measure, choose] = useState("sales");
  const dist = d.distributions[measure],
    stats = d.stats[measure];
  return (
    <>
      <Cards
        values={{
          observations: stats.count,
          mean: stats.mean,
          median: stats["50%"],
          "Standard deviation": stats.std,
        }}
      />
      <div className="pair">
        <article>
          <div className="bar">
            <h2>Empirical distribution</h2>
            <select
              aria-label="Measure"
              value={measure}
              onChange={(e) => choose(e.target.value)}
            >
              {Object.keys(d.distributions).map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </div>
          <Plot
            bars
            name="Share %"
            rows={dist.probabilities.map((v: number, i: number) => ({
              period: fmt(dist.edges[i]),
              value: v * 100,
            }))}
          />
          <small>
            Line items grouped by lower bound. Values above P99 ({fmt(dist.p99)}
            ) fall in the last bin.
          </small>
        </article>
        <article>
          <h2>Pearson correlation</h2>
          <div className="matrix">
            <span />
            {Object.keys(d.correlation).map((k) => (
              <small key={k}>{k}</small>
            ))}
            {Object.entries(d.correlation).map(([k, row]: any) => (
              <div className="matrixrow" key={k}>
                <small>{k}</small>
                {Object.values(row).map((v: any, i) => (
                  <b
                    key={i}
                    style={{
                      background:
                        v === null
                          ? "#eee"
                          : v < 0
                            ? "rgba(233,121,83," + Math.abs(v) + ")"
                            : "rgba(9,137,109," + Math.abs(v) + ")",
                      color: Math.abs(v) > 0.65 ? "white" : "inherit",
                    }}
                  >
                    {fmt(v)}
                  </b>
                ))}
              </div>
            ))}
          </div>
          <p className="muted">
            Sales are quantity × price. Correlation alone cannot establish
            causality.
          </p>
        </article>
      </div>
      <article>
        <h2>Field quality</h2>
        <Grid
          rows={Object.keys(d.types).map((k) => ({
            field: k,
            type: d.types[k],
            missing: d.nulls[k],
            skew: d.skew[k],
            outliers: d.high_outliers[k],
          }))}
        />
      </article>
    </>
  );
}
function Evidence({ d }: { d: any }) {
  const [idx, set] = useState(0);
  const a = d.outcomes[idx];
  const display = (v: number) => (idx === 2 ? fmt(v, 4) : pct(v));
  return (
    <>
      <article>
        <div className="bar">
          <h2>Hillstrom · randomized email campaign</h2>
          <div className="pills">
            {d.outcomes.map((v: any, i: number) => (
              <button key={i} aria-current={i === idx} onClick={() => set(i)}>
                {label(v.metric)}
              </button>
            ))}
          </div>
        </div>
        <p>{a.assumption}</p>
      </article>
      <Cards
        values={{
          assigned: a.sample,
          "Control size": a.control_n,
          "Control mean": display(a.control),
          "Allocation check · p": a.srm,
        }}
      />
      <article>
        <h2>Observed outcome by assignment</h2>
        <Bars
          percent={idx !== 2}
          items={Object.fromEntries([
            ["No email", a.control],
            ...a.arms.map((r: any) => [r.arm, r.average]),
          ])}
        />
      </article>
      <article>
        <h2>Estimated effects against control</h2>
        <Grid
          rows={a.arms.map((r: any) => ({
            arm: r.arm,
            n: r.n,
            difference: display(r.effect),
            "95% interval": display(r.low) + " to " + display(r.high),
            "p value": r.p.toPrecision(3),
            "Holm p": r.adjusted.toPrecision(3),
          }))}
        />
        <small>
          Rate differences are absolute. Effects apply to this campaign and
          audience.
        </small>
      </article>
    </>
  );
}
function Personal({ d }: { d: any }) {
  const [id, set] = useState(Object.keys(d.rankings)[0]);
  return (
    <>
      <Cards
        values={{
          "Holdout accounts": d.users,
          "Precision @ 5": pct(d.precision),
          "Recall @ 5": pct(d.recall),
          "Popularity recall": pct(d.baseline),
        }}
      />
      <article>
        <div className="bar">
          <h2>Product picks</h2>
          <label>
            Customer{" "}
            <select value={id} onChange={(e) => set(e.target.value)}>
              {Object.keys(d.rankings).map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </label>
        </div>
        <p>{d.method}</p>
        <Grid
          rows={d.rankings[id].map((r: any, i: number) => ({
            rank: i + 1,
            sku: r.sku,
            "Ranking score": r.score,
            "Popularity benchmark": d.popular[i],
          }))}
        />
        <small>
          Ranking scores express relative preference. Availability is unknown.
        </small>
      </article>
    </>
  );
}
function Model({ d, compare }: { d: any; compare: boolean }) {
  const [threshold, set] = useState(d.details.threshold ?? 0);
  const entries = Object.entries(d.predictions)
    .map(([id, v]: any) => ({ customer: id, estimate: v }))
    .sort((a, b) => b.estimate - a.estimate);
  const risk = d.task === "churn";
  const rows = entries.filter((r) => !risk || r.estimate >= threshold);
  return (
    <>
      <Cards
        values={{
          "Validation winner": d.winner,
          ["Test · " + d.metric]: d.test,
          baseline: d.baseline,
          "Test samples": d.samples,
        }}
      />
      {!compare && (
        <article>
          <div className="bar">
            <h2>
              {risk
                ? "Inactivity risk"
                : d.task === "clv"
                  ? "Customer value"
                  : "Expected spend"}{" "}
              · {d.horizon} days
            </h2>
            {risk && (
              <label>
                Minimum risk {pct(threshold)}{" "}
                <input
                  type="range"
                  min={0}
                  max={1}
                  step={0.01}
                  value={threshold}
                  onChange={(e) => set(+e.target.value)}
                />
              </label>
            )}
          </div>
          <p>
            {rows.length} of {entries.length} active customers · {d.units} · as
            of {d.as_of.slice(0, 10)}
          </p>
          <Grid
            rows={rows.map((r) => ({
              customer: r.customer,
              [risk ? "Probability" : "Spend"]: risk
                ? pct(r.estimate)
                : r.estimate,
            }))}
          />
        </article>
      )}
      <div className="equal">
        <article>
          <h2>Validation · {d.metric}</h2>
          <Bars items={d.validation} />
        </article>
        <article>
          <h2>Permutation importance</h2>
          <p className="muted">
            Mean loss of validation performance after scrambling each feature.
          </p>
          <Bars items={d.importance} />
          <p>Selected inputs · {d.selected.join(", ")}</p>
        </article>
      </div>
      <article>
        <h2>Hyperparameter search</h2>
        <p>
          {d.training_rows} training records · validation from{" "}
          {d.validation_start.slice(0, 10)} · test from{" "}
          {d.test_start.slice(0, 10)}
        </p>
        <Grid
          rows={Object.keys(d.validation).map((k) => ({
            candidate: k,
            validation: d.validation[k],
            parameters: Object.entries(d.parameters[k])
              .map(([p, v]) => p + " = " + v)
              .join(", "),
          }))}
        />
      </article>
    </>
  );
}
export default function Insights({
  d,
  unit,
  group,
  review,
}: {
  d: any;
  unit: string;
  group: string;
  review?: (line: string) => void;
}) {
  if (d.sku && d.assumptions)
    return (
      <article>
        <h2>{d.sku}</h2>
        <Cards
          values={{
            "Forecast units": d.assumptions.demand,
            "Proposed units": d.proposed_units ?? "—",
            status: d.status,
            "Expected cost": d.expected_cost ?? "—",
          }}
        />
        <Data value={d.assumptions} />
      </article>
    );
  if (d.scenarios)
    return (
      <article>
        <h2>Contribution scenarios</h2>
        <p>{d.warning}</p>
        <Grid rows={d.scenarios} />
      </article>
    );
  if (d.trend && d.monthly_orders) return <Sales d={d} unit={unit} />;
  if (d.distributions) return <Explorer d={d} />;
  if (d.outcomes) return <Evidence d={d} />;
  if (d.series && d.horizon_days) return <Demand d={d} />;
  if (d.rankings && d.popular) return <Personal d={d} />;
  if (d.importance) return <Model d={d} compare={group === "Models"} />;
  if (d.evaluations)
    return (
      <article>
        <h2>Neural model evaluations</h2>
        <p>
          Offline CPU runs · lower error is better for MAE and MSE. Higher
          accuracy and F1 are better.
        </p>
        <Grid
          rows={d.evaluations.map((r: any) => ({
            model: r.model,
            source: r.source,
            metric: r.metric,
            held_out: r.value,
            baseline: r.baseline,
            train: r.train,
            test: r.test,
            epochs: r.epochs,
            initial_loss: r.loss_start,
            final_loss: r.loss_end,
          }))}
        />
      </article>
    );
  if (d.models?.kmeans)
    return (
      <>
        <div className="equal">
          {Object.entries(d.models).map(([k, m]: any) => (
            <article key={k}>
              <h2>{label(k)}</h2>
              <p>
                Silhouette {fmt(m.silhouette)} · noise {m.noise}
              </p>
              <Bars
                items={Object.fromEntries(
                  m.sizes.map((v: number, i: number) => [
                    "Group " + m.profiles[i].index,
                    v,
                  ]),
                )}
              />
            </article>
          ))}
        </div>
        <article>
          <h2>K-means · 90-day behavior</h2>
          <p>Up to 2,000 active accounts. Group numbers are arbitrary.</p>
          <Grid rows={d.models.kmeans.profiles} />
        </article>
      </>
    );
  if (d.alerts)
    return (
      <>
        <Cards
          values={{
            "Labeled holdout": d.samples,
            prevalence: pct(d.prevalence),
            "Forest AP": d.models.forest.ap,
            "Logistic AP": d.models.logistic.ap,
          }}
        />
        <article>
          <h2>Highest ranked transactions</h2>
          <p>
            Held-out IEEE-CIS records · amount-only forest score · known
            outcomes shown for review. Scores are uncalibrated.
          </p>
          <Grid rows={d.alerts} />
        </article>
      </>
    );
  if (d.detectors)
    return (
      <>
        <article>
          <h2>Flagged lines by detector</h2>
          <p>{d.meaning}</p>
          <Bars
            items={Object.fromEntries(
              Object.entries(d.detectors).map(([k, v]: any) => [
                k,
                v.alerts.length,
              ]),
            )}
          />
          <small>Up to 20 highest scores per detector</small>
        </article>
        <article>
          <h2>Investigation queue</h2>
          <div className="table">
            <table>
              <thead>
                <tr>
                  <th>Detector</th>
                  <th>Line</th>
                  <th>Signal</th>
                  <th>Score</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(d.detectors).flatMap(([k, v]: any) =>
                  v.alerts.map((a: any) => (
                    <tr key={k + a.line}>
                      <td>{k}</td>
                      <td>{a.line}</td>
                      <td>{a.signal}</td>
                      <td>{fmt(a.score, 4)}</td>
                      <td>
                        {review && (
                          <button onClick={() => review(a.line)}>
                            Investigate
                          </button>
                        )}
                      </td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>
        </article>
      </>
    );
  if (d.sentiment)
    return (
      <>
        <Cards
          values={{
            "Test reviews": d.samples,
            "Macro F1": d.macro_f1,
            baseline: d.baseline,
            "Mean confidence": pct(d.confidence),
          }}
        />
        <div className="equal">
          <article>
            <h2>Predicted sentiment</h2>
            <Bars items={d.sentiment} />
            <p>{d.labels}</p>
          </article>
          <article>
            <h2>Review themes</h2>
            <Grid
              rows={d.topics.map((v: string[], i: number) => ({
                topic: i + 1,
                keywords: v.join(" · "),
                reviews: d.counts[i],
              }))}
            />
          </article>
        </div>
      </>
    );
  if (d.rules)
    return (
      <article>
        <h2>Frequently paired products</h2>
        <p>
          {d.scope} · {fmt(d.orders)} orders · lift above 1 indicates positive
          association.
        </p>
        <Grid rows={d.rules} />
      </article>
    );
  if (d.signals)
    return (
      <article>
        <h2>Input drift</h2>
        <p>
          {fmt(d.reference)} reference lines · {fmt(d.current)} recent lines ·
          review at PSI ≥ 0.20
        </p>
        <Grid
          rows={Object.entries(d.signals).map(([field, v]: any) => ({
            field,
            ...v,
          }))}
        />
        <small>
          {d.action} · {d.performance}
        </small>
      </article>
    );
  if (d.monthly_units)
    return (
      <>
        <Cards
          values={{
            units: d.units,
            stores: d.stores,
            products: d.products,
            days: d.days,
          }}
        />
        <article>
          <h2>Monthly units sold</h2>
          <Plot
            name="Units"
            rows={Object.entries(d.monthly_units).map(([period, value]) => ({
              period,
              value,
            }))}
          />
        </article>
      </>
    );
  if (d.files)
    return (
      <article>
        <h2>Imported tables</h2>
        <Grid
          rows={Object.entries(d.files).map(([table, v]: any) => ({
            table,
            rows: v.rows,
            columns: v.columns.length,
            checksum: v.sha256.slice(0, 12),
          }))}
        />
      </article>
    );
  return (
    <article>
      <h2>{label(d.task || "Dataset")} report</h2>
      <Data value={d} />
    </article>
  );
}
