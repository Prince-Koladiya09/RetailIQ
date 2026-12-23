import pandas as pd
import pytest

from retailiq.analytics import lines, profile
from retailiq.campaign import analyze
from retailiq.demo import demo
from retailiq.personalize import personalized


def test_campaign():
    frame = pd.DataFrame(
        {
            "segment": ["No E-Mail"] * 100 + ["Mens E-Mail"] * 100 + ["Womens E-Mail"] * 100,
            "conversion": ([0] * 90 + [1] * 10) * 2 + [0] * 70 + [1] * 30,
        }
    )
    result = analyze(frame)
    assert result["arms"][0]["effect"] == 0
    assert result["arms"][1]["effect"] == pytest.approx(0.2)
    assert result["arms"][1]["low"] > 0
    with pytest.raises(ValueError):
        analyze(frame.iloc[:200])


def test_probabilities_and_holdout():
    t = demo()
    for dist in profile(t)["distributions"].values():
        assert sum(dist["probabilities"]) == pytest.approx(1)
    result = personalized(lines(t))
    assert 0 <= result["recall"] <= 1
    assert all(len(rows) == 5 for rows in result["rankings"].values())
