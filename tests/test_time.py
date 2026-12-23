import numpy as np

from retailiq.forecast import backtest
from retailiq.network import Network


def test_net():
    x = np.linspace(-1, 1, 20)[:, None]
    y = x[:, 0]
    n = Network(1)
    assert np.mean((n.fit(x, y).predict(x) - y) ** 2) < 0.01


def test_forecast():
    a = np.tile(np.arange(7.0), 15)
    r = backtest(a)
    assert r["mae"] == 0 and r["mase"] is None and r["coverage"] == 1
