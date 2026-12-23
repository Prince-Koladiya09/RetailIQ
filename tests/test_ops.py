import numpy as np
from sqlalchemy import text

from retailiq.db import engine, uid
from retailiq.jobs import submit, work
from retailiq.monitor import compare


def test_drift():
    assert compare(np.arange(500), np.arange(500) + 100)["status"] == "review"
    assert compare([1], [1])["status"] == "insufficient samples"


def test_integration_recovery():
    id = submit("demo", "admin", uid(), "import", dict(seed=5))
    with engine.begin() as c:
        c.execute(
            text("update jobs set state='running',attempt=1,lease=0 where id=:id"), dict(id=id)
        )
    assert work()
    with engine.connect() as c:
        row = c.execute(text("select state,attempt from jobs where id=:id"), dict(id=id)).one()
        assert tuple(row) == ("succeeded", 2)
