import pytest

from scripts.dfm16_v12.argument_holds import classify


def test_history_exposure_counts_turns_not_arguments():
    messages = [{"role": role} for role in ("user", "assistant", "tool", "assistant")]
    assert classify(messages, []) == "unflagged"
    assert classify(messages, [[1], [1]]) == "history"
    assert classify(messages, [[3], [3]]) == "target"
    assert classify(messages, [[1], [3]]) == "both"
    for i in (-1, 0, 2, 4):
        with pytest.raises(ValueError, match="flag position"):
            classify(messages, [[i]])
    with pytest.raises(ValueError, match="target"):
        classify(messages[:-1], [])


def test_screened_repack_removes_history_and_preserves_exact_target_offsets():
    import numpy as np

    from scripts.dfm16_v12.screened_patch import compact

    rows = np.array([[i, 0, 0, 0, 0, i * 4, 3, 1] for i in range(3)])
    tokens = np.arange(12)
    exposure = [
        {
            "id": i,
            "exposure": "history" if i == 1 else "unflagged",
            "flagged_prefixes": ["prefix"] if i == 1 else [],
        }
        for i in range(3)
    ]
    proposal = [{"patch_index": i, "id": i} for i in (0, 2)]
    result, packed = compact(rows, tokens, proposal, exposure)
    assert result[:, 5].tolist() == [0, 4]
    assert packed.tolist() == [0, 1, 2, 3, 8, 9, 10, 11]
    assert rows[2, 5] == 8
    with pytest.raises(ValueError, match="screen"):
        compact(rows, tokens, proposal[::-1], exposure)
    with pytest.raises(ValueError, match="bounds"):
        compact(rows, tokens[:-1], proposal, exposure)
