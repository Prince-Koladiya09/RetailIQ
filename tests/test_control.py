from fastapi.testclient import TestClient
from sqlalchemy import text

from retailiq.api import app
from retailiq.auth import token
from retailiq.db import engine, uid
from retailiq.jobs import submit


def test_org_isolation():
    org = uid()
    with engine.begin() as c:
        c.execute(text("insert into organizations values (:id)"), dict(id=org))
        c.execute(text("insert into memberships values (:id,'admin','admin')"), dict(id=org))
    id = submit("demo", "admin", uid(), "import", dict(seed=2))
    client = TestClient(app)
    client.headers["Authorization"] = "Bearer " + token("admin", org)
    assert client.get("/api/v1/jobs/" + id).status_code == 404
    assert client.post("/api/v1/jobs/" + id + "/cancel").status_code == 404
    client.headers["Authorization"] = "Bearer " + token()
    assert client.post("/api/v1/jobs/" + id + "/cancel").status_code == 200
    assert client.post("/api/v1/jobs/" + id + "/cancel").status_code == 409
    client.headers["Authorization"] = "Bearer " + token(expiry=1)
    assert client.get("/api/v1/jobs").status_code == 401
