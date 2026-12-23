import numpy as np

from retailiq.analytics import lines
from retailiq.artifacts import load, save
from retailiq.demo import demo
from retailiq.scratch import Bayes, Linear, Neighbors, Tree
from retailiq.supervised import train


def test_estimators():
    x = np.arange(-3, 4.0)[:, None]
    y = (x[:, 0] > 0).astype(int)
    for model in [Tree(), Bayes(), Neighbors()]:
        assert np.array_equal(model.fit(x, y).predict(x), y)
    assert np.allclose(Linear().fit(x, x[:, 0]).predict(x), x[:, 0])
    assert np.array_equal(Linear(True).fit(x, y).predict(x) > 0.5, y)


def test_training():
    x = lines(demo())
    for task in ("churn", "sales"):
        report, model = train(x, task)
        restored, _ = load("demo", save("demo", model, dict(task=task)))
        assert report["samples"] > 10 and restored is not None
