from fastapi.testclient import TestClient

from retailiq.api import app
from retailiq.auth import token
from retailiq.jobs import work


def test_integration_api():
    c = TestClient(app, base_url="http://test/api/v1/")
    assert c.get("jobs").status_code == 401
    c.headers["Authorization"] = "Bearer " + token("viewer")
    assert c.post("runs", json=dict(task="import")).status_code == 403
    c.headers["Authorization"] = "Bearer " + token()

    def run(task, key=""):
        r = c.post("runs", json=dict(task=task, snapshot=key))
        assert r.status_code == 202, r.text
        id = r.json()["job_id"]
        while work():
            pass
        a = c.get("jobs/" + id).json()
        assert a["state"] == "succeeded", a
        return id, a["result"]["snapshot"]

    _, key = run("import")
    a, _ = run("sales", key)
    b, _ = run("sales", key)
    for mode, id, expect, target in [
        ("promote", a, None, a),
        ("promote", b, a, b),
        ("rollback", b, b, a),
    ]:
        r = c.post(f"models/{id}/{mode}", json=dict(expected=expect, reason="test"))
        assert r.json()["champion"] == target, r.text
    assert c.get("predictions/sales/" + key).json()["predictions"]
    features = dict(recency=8, frequency=2, monetary=14, units=3)
    response = c.post("predictions/sales/" + key, json=features)
    assert response.status_code == 200 and response.json()["model_id"] == a
    assert c.post("predictions/sales/" + key, json={**features, "units": -1}).status_code == 422
    alert, _ = run("anomalies", key)
    line = c.get("jobs/" + alert).json()["result"]["detectors"]["iqr"]["alerts"][0]["line"]
    assert not c.post(
        f"anomalies/{alert}/review", params=dict(line=line, disposition="investigate")
    ).json()["verified_label"]
    c.headers["Authorization"] = "Bearer " + token("admin", "other")
    assert c.get("jobs/" + a).status_code == 403
