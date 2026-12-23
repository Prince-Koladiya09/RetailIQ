from fastapi.testclient import TestClient

from retailiq.api import app


def test_health():
    for endpoint in ["live", "ready"]:
        r = TestClient(app).get("/health/" + endpoint)
        assert r.status_code == 200 and r.headers["X-Request-ID"]
