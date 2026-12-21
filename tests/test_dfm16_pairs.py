import ast

import numpy as np
import pytest

from scripts.dfm16_pairs.arithmetic import compute
from scripts.dfm16_pairs.build import batches
from scripts.dfm16_pairs.exact import verify
from scripts.dfm16_pairs.features import FEATURE
from scripts.dfm16_pairs.index import DTYPE
from scripts.dfm16_pairs.leakage import leaked
from scripts.dfm16_pairs.pairs import inspect
from scripts.dfm16_pairs.policy import balance
from scripts.dfm16_pairs.serialization import issues


def test_conflicts_copies_duplicates_and_unmatched():
    mask = np.array([0] * 9 + [8], dtype=np.uint8)
    peers = inspect(
        np.array([1, 1, 1, 2, 2, 3, 3, 4, 5, 5]),
        np.array([0, 2, 2, 0, 2, 0, 3, 0, 0, 5]),
        np.array([0, 2, 2, 0, 2, 1, 2, 0, 1, 2]),
        mask,
    )
    assert peers.tolist() == [1, 0, -1, 4, 3, 6, 5, -1, -1, -1]
    assert mask.tolist() == [0, 0, 4, 2, 2, 0, 0, 0, 0, 8]


def test_exact_checks_tokens_even_on_hash_match():
    a = np.zeros(2, dtype=DTYPE)
    z = np.zeros(2, dtype=FEATURE)
    a["a"] = [0, 1]
    a["b"] = 6
    a["x"] = 2
    a["y"] = 3
    z["label"] = [0, 2]
    peers = np.array([1, 0])
    mask = np.zeros(2)
    assert verify(a, z, np.array([2, 2, 3]), peers, mask) == 1
    with pytest.raises(ValueError, match="collision"):
        verify(a, z, np.array([2, 3, 3]), peers, mask)
    with pytest.raises(ValueError, match="contradiction"):
        verify(a, z, np.array([2, 2, 2]), peers, mask)


def test_sampling_is_repeatable_and_keeps_minority():
    labels = np.array([0, 0, 2, 1, 0, 2, 1])
    ids = np.arange(len(labels))
    drop = balance(ids, labels, "example")
    assert len(drop) == 1 and labels[drop[0]] == 0
    assert np.array_equal(drop, balance(ids, labels, "example"))
    with pytest.raises(ValueError):
        balance(ids[:2], labels, "example")


def test_epoch_boundaries():
    x = np.arange(1000002)
    drop = np.array([0, 999999, 1000000], dtype=np.int32)
    assert np.array_equal(
        np.concatenate([x[s][m] for s, m in batches(len(x), drop)]), np.delete(x, drop)
    )


def test_only_premature_values():
    scenario = {"missing_field": "postcode", "arguments": {"postcode": "12345"}}
    turns = [
        {"role": "user", "content": "id 123456"},
        {"role": "assistant", "content": "postcode 12345"},
    ]
    assert leaked(turns, scenario) == ("postcode", "12345")
    turns[0]["content"] = "postcode 12345"
    assert leaked(turns, scenario) is None


def test_generated_fields_and_invalid_python():
    block = "```python\nreturn_value = 1\n```"
    assert issues('text","assistant":"answer\n' + block) == ["serialized_field"]
    assert issues(block) == []
    assert issues(block.replace("= 1", "=")) == ["syntax"]


def test_numeric_reference_is_not_executable():
    assert compute(ast.parse("21*(2+3)/5", mode="eval").body) == 21
    with pytest.raises(ValueError):
        compute(ast.parse("f()", mode="eval").body)
