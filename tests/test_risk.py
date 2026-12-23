import numpy as np

from retailiq.analytics import lines
from retailiq.demo import demo
from retailiq.risk import anomalies
from retailiq.segments import Projection, cluster, segments


def test_risk():
    a = np.array([[1, 2], [1, 3], [9, 9], [9, 8]])
    assert Projection().fit(a).transform(a).shape == (4, 2)
    assert len(set(cluster(a, 2))) == 2
    t = demo()
    x = lines(t)
    assert segments(x)["models"]["kmeans"]["silhouette"] > 0
    assert anomalies(x, t["truth"])["detectors"]["iqr"]["alerts"]
