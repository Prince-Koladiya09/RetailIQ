import pytest

from retailiq.inventory import Inventory
from retailiq.policy import simulate
from retailiq.pricing import Price


def test_inventory():
    s = Inventory()
    assert s.solve()["expected_cost"] == min(
        5 * q + 12 * max(0, 50 - q) + max(0, q - 50) for q in range(0, 91, 6)
    )
    assert Inventory(minimum=20, budget=0).solve()["status"] == "infeasible"


def test_policy():
    assert simulate() == simulate()
    with pytest.raises(ValueError):
        Price(cost=-1)
