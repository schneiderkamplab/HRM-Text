import random

import numpy as np
import pytest

from scripts.dfm16_v6.admit import exact, valid_math
from scripts.dfm16_v6.build import lookup, project
from scripts.dfm16_v6.faroese import extract
from scripts.dfm16_v6.math_tasks import replacement
from scripts.dfm16_v6.rotation import draw
from scripts.dfm16_v6.verify import inverse, invert


def test_independent_arithmetic():
    assert exact("(-10 - 2) / 4") == -3
    assert exact("5 - 2 × (3 - 1)") == 1
    assert valid_math("Rokna: 1 / 2 + 3 / 4", "5/4")
    assert not valid_math("Rokna: 1 / 2 + 3 / 4", "10/8")
    assert valid_math("Finn virðið á x: 5x + 2 = -8", "x = -2")
    assert not valid_math("Finn virðið á x: 5x + 2 = -8", "x = 2")
    with pytest.raises(ValueError):
        replacement("fo", {"expression": "(2+3)*5", "answer": 17})
    with pytest.raises(ValueError):
        replacement("fo", {"expression": "f(1)", "answer": 1})


@pytest.mark.parametrize("extra", [0, 1, 7, 10, 12, 22, 25])
def test_maximal_balanced_rotation(extra):
    initial = set(range(10))
    seen = initial.copy()
    for old, new in draw(
        np.arange(10), np.arange(10, 10 + extra), np.random.default_rng(16)
    ):
        assert set(old) <= initial and not initial.intersection(new)
        current = initial.difference(old).union(new)
        assert len(current) == 10
        seen.update(current)
    assert len(seen) == min(30, 10 + extra)


def test_project_round_trip():
    bounds = np.array([[7, 14], [18, 30], [32780, 32782], [65536, 65542]], np.uint64)
    x = np.array([0, 5, 14, 30, 32782, 65542, 99999], np.uint64)
    sizes = np.full_like(x, 2)
    a = lookup(bounds, 100000)
    b = inverse(bounds, 100000)
    shifted = project(x, sizes, *a)
    np.testing.assert_array_equal(shifted, [0, 5, 7, 11, 32761, 65515, 99972])
    np.testing.assert_array_equal(invert(shifted, sizes, *b), x)
    with pytest.raises(ValueError):
        project(x, sizes + 1, *a)
    with pytest.raises(ValueError):
        invert(shifted, sizes + 1, *b)


def test_extraction_rejects_bad_text():
    assert extract("... bad OCR 1234", random.Random(1)) is None


def test_no_crossing_physical_cut():
    bounds = np.array([[120, 140], [145, 160]], np.uint64)
    offsets = np.array([115, 141], np.uint64)
    sizes = np.array([5, 4], np.uint64)
    projected = project(offsets, sizes, *lookup(bounds, 200))
    assert projected.tolist() == [115, 121]
    with pytest.raises(ValueError):
        invert(projected, sizes + 1, *inverse(bounds, 200))


def test_retrieval_exact_and_unique():
    text = " ".join(
        ["Hetta er ein setningur við einum serligum orði."] * 6
        + ["Í morgin verður framsýningin opin fyri øllum."]
    )
    prompt, answer, word = extract(text, random.Random(1))
    assert (
        text in prompt and answer in text and word in answer and text.count(word) == 1
    )
