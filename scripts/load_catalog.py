"""Load all local sources through the authenticated Compose API."""

import subprocess
import time

import httpx


def run(client, task, **params):
    job = client.post("runs", json=dict(task=task, **params)).raise_for_status().json()
    for _ in range(600):
        item = client.get("jobs/" + job["job_id"]).raise_for_status().json()
        if item["state"] == "succeeded":
            return item["result"]
        if item["state"] in ("failed", "canceled"):
            raise RuntimeError((task, item["result"]))
        time.sleep(1)
    raise TimeoutError(task)


def main():
    token = subprocess.check_output(
        ["docker", "compose", "exec", "-T", "api", "python", "-m", "retailiq", "token", "admin"],
        text=True,
    ).strip()
    with httpx.Client(
        base_url="http://127.0.0.1:8210/api/v1/",
        headers={"Authorization": "Bearer " + token},
        trust_env=False,
        timeout=60,
    ) as c:
        entries = c.get("session").raise_for_status().json()["datasets"]
        for d in reversed(entries):
            if not d["available"]:
                raise RuntimeError(d["name"])
            m = run(c, "import", source=d["id"])
            print(d["id"], m["snapshot"][:10], flush=True)
            for task in d["tasks"]:
                if task in [
                    "overview",
                    "features",
                    "profile",
                    "baskets",
                    "fraud",
                    "forecast",
                    "churn",
                    "sales",
                    "clv",
                    "recommendations",
                    "segments",
                    "drift",
                    "anomalies",
                    "reviews",
                    "experiment",
                    "causal",
                    "neural",
                ]:
                    result = run(c, task, snapshot=m["snapshot"])
                    print(
                        task,
                        {
                            k: v
                            for k, v in result.items()
                            if k
                            in [
                                "revenue",
                                "units",
                                "orders",
                                "customers",
                                "transactions",
                                "rows",
                                "products",
                                "prevalence",
                            ]
                            and isinstance(v, (float, int))
                        },
                        flush=True,
                    )


if __name__ == "__main__":
    main()
