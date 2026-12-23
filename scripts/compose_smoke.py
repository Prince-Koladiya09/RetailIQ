"""Check the deployed proxy and queue without printing the local access token."""

import subprocess
import time

import httpx

token = subprocess.check_output(
    ["docker", "compose", "exec", "-T", "api", "python", "-m", "retailiq", "token", "admin"],
    text=True,
).strip()
with httpx.Client(
    base_url="http://127.0.0.1:3210/api/v1/",
    headers={"Authorization": "Bearer " + token},
    trust_env=False,
    timeout=15,
) as client:
    jobs = client.get("jobs").raise_for_status().json()
    snapshot = next(
        j["snapshot"] for j in jobs if j["task"] == "import" and j["state"] == "succeeded"
    )
    id = (
        client.post("runs", json=dict(task="drift", snapshot=snapshot))
        .raise_for_status()
        .json()["job_id"]
    )
    for _ in range(60):
        report = client.get("jobs/" + id).raise_for_status().json()
        if report["state"] in ["succeeded", "failed"]:
            break
        time.sleep(1)
    assert report["state"] == "succeeded", report["state"]
    print("Proxy, authorization and worker passed", report["result"]["signals"])
