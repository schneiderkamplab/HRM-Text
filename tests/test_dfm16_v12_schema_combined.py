import pytest

from scripts.dfm16_v12.schema_combined import compare


def test_source_and_prompt_conflicts_are_independent():
    proposals = [[1, 4, 0, "a", 7, 1, [3], [5]], [1, 5, 0, "b", 8, 1, [6], [9]]]
    matches, n = compare(
        proposals, [[1, 4, 0, "a", 8, 1, [6], [4]], [1, 6, 0, "a", 9, 1, [3], [5]]]
    )
    assert n == 2
    assert matches == [
        [7, 8, "source"],
        [8, 8, "source"],
        [8, 8, "conflicting"],
        [7, 9, "same"],
    ]
    with pytest.raises(ValueError):
        compare(proposals * 2, [])
    with pytest.raises(ValueError):
        compare([], proposals * 2)
