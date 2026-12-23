import { useEffect, useState } from "react";
import { Cards, Grid } from "./Charts";
export default function Operations({
  jobs,
  api,
}: {
  jobs: any[];
  api: (path: string) => Promise<any>;
}) {
  const [versions, set] = useState<any[]>([]);
  const [error, fail] = useState("");
  useEffect(() => {
    let valid = true;
    const models = jobs
      .filter(
        (j) =>
          ["churn", "sales", "clv", "reviews"].includes(j.task) &&
          j.state === "succeeded",
      )
      .slice(0, 15);
    Promise.all(models.map((j) => api("jobs/" + j.id)))
      .then((rows) => {
        if (valid) set(rows);
      })
      .catch((e) => {
        if (valid) fail(e.message);
      });
    return () => {
      valid = false;
    };
  }, [jobs]);
  return (
    <>
      <Cards
        values={{
          "Recent jobs": jobs.length,
          active: jobs.filter((j) => ["queued", "running"].includes(j.state))
            .length,
          failed: jobs.filter((j) => j.state === "failed").length,
          "Published versions": versions.filter((v) => v.champion === v.id)
            .length,
        }}
      />
      <article>
        <h2>Model health</h2>
        <p>
          Holdout against validation · positive deterioration means worse
          performance. This comparison does not measure live production
          accuracy.
        </p>
        {error && <p role="alert">{error}</p>}
        <Grid
          rows={versions.map((v) => {
            const d = v.result;
            const val = d.validation?.[d.winner];
            return {
              task: v.task,
              version: d.version?.slice(0, 10),
              stage: v.id === v.champion ? "Champion" : "Candidate",
              metric: d.metric || "Macro F1",
              validation: val,
              test: d.test ?? d.macro_f1,
              deterioration:
                val == null
                  ? null
                  : (d.test - val) * (v.task === "churn" ? -1 : 1),
              retraining: jobs.find(
                (j) => j.task === v.task && j.snapshot === d.snapshot,
              )?.state,
            };
          })}
        />
      </article>
    </>
  );
}
