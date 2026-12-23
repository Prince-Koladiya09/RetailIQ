import pytest

from retailiq.demo import demo
from retailiq.images import decode, swatches
from retailiq.language import clean, reviews
from retailiq.vision import vision


def test_text():
    assert "@" not in clean("private@example.com")
    assert reviews(demo()["reviews"])[0]["macro_f1"] > 0.6


def test_image(tmp_path):
    assert vision(*swatches())[0]["hit_at_3"] == 1
    with pytest.raises(ValueError):
        decode(tmp_path, "../file", "test")
