import pytest

from retailiq.data import publish, read
from retailiq.demo import demo
from retailiq.jobs import submit, work


def test_snapshot():
    def make(seed):
        return publish("demo", "retail_demo", demo(seed, 20, 60))["snapshot"]

    a = make(1)
    assert a == make(1) != make(2)
    assert len(read("demo", a)["items"])
    with pytest.raises(FileNotFoundError):
        read("other", a)
    t = demo()
    t["items"].loc[0, "sku"] = -1
    with pytest.raises(ValueError):
        publish("demo", "bad", t)


def test_integration_queue():
    def send(n):
        return submit("demo", "admin", "fixed", "import", dict(n=n))

    assert send(50) == send(50)
    with pytest.raises(ValueError):
        send(51)
    assert work() and not work()
