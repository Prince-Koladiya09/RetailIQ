from retailiq.analytics import lines
from retailiq.basket import basket
from retailiq.demo import demo
from retailiq.rank import rank


def test_rank():
    t = demo(1, 30, 90)
    x = lines(t)
    top = rank(x, t["products"], "cold", blocked=["0"])
    assert len(top) == 5 and "0" not in {r["sku"] for r in top}
    assert basket(x) == basket(x, algorithm="apriori")
