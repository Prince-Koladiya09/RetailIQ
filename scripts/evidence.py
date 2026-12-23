"""Export aggregate metrics for review, excluding individual predictions and identifiers."""

import json
import subprocess

import httpx


def collect():
    token = subprocess.check_output(
        ["docker", "compose", "exec", "-T", "api", "python", "-m", "retailiq", "token", "viewer"],
        text=True,
    ).strip()
    with httpx.Client(
        base_url="http://127.0.0.1:8210/api/v1/",
        headers={"Authorization": "Bearer " + token},
        trust_env=False,
        timeout=30,
    ) as client:
        jobs = client.get("jobs?limit=200").raise_for_status().json()
        report = {}
        for task, fields in dict(
            churn="winner validation test baseline metric samples",
            sales="winner validation test baseline metric samples",
            clv="winner validation test baseline metric samples",
            recommendations="cut users precision recall baseline",
            experiment="outcomes",
            reviews="macro_f1 baseline samples",
            forecast="as_of scope",
            fraud="prevalence models samples",
            neural="evaluations",
        ).items():
            job = next(j for j in jobs if j["task"] == task and j["state"] == "succeeded")
            d = client.get("jobs/" + job["id"]).raise_for_status().json()["result"]
            report[task] = {k: d[k] for k in ["snapshot", *fields.split()]}
            if task == "forecast":
                series = list(d["series"].values())
                for key in ["mae", "weekly_mae", "coverage"]:
                    report[task][key] = sum(r[key] for r in series) / len(series)
        return report


if __name__ == "__main__":
    print(json.dumps(collect(), indent=2))
