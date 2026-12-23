import sqlite3

import pytest

from retailiq.analytics import lines, overview
from retailiq.demo import demo
from retailiq.features import DAY, rfm, sample, splits
from retailiq.stats import compare


def test_sql():
    t = demo()
    db = sqlite3.connect(":memory:")
    t["items"].to_sql("items", db)
    assert overview(t)["revenue"] == db.execute("select sum(qty*price) from items").fetchone()[0]
    assert "warning" in compare([], [])
    assert compare(range(20), range(10, 30))["p"] < 0.01


def test_cut():
    x = lines(demo())
    cut = x.time.max() - 30 * DAY
    assert rfm(x, cut).equals(rfm(x[x.time < cut], cut))
    with pytest.raises(ValueError):
        sample(x, cut, 60)
    a, b, c = splits(x, 60, True)
    assert a.cut.max() + 60 * DAY <= b.cut.min() < c.cut.min()
