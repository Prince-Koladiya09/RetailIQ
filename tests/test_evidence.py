import numpy as np
import pytest

from retailiq.causal import estimate, observational
from retailiq.design import Plan
from retailiq.experiment import randomized


def test_experiment():
    assert abs(randomized(Plan())["result"]["effect"] - 2) < 1
    assert randomized(Plan(effect=0))["result"]["p"] > 0.01


def test_observation():
    assert abs(observational()["effect"] - 2) < 0.4
    with pytest.raises(ValueError):
        estimate(np.ones((60, 1)), np.ones(60), np.ones(60))
