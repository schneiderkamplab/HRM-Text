import numpy as np
import pytest

from scripts.dfm16_v12.story_trial import scatter, shift
from scripts.dfm16_v12.story_trial_check import undo


@pytest.mark.parametrize("positions", [[], [0], [4], [0, 1, 4, 6, 8], [2, 3, 4]])
def test_insert_and_recover(positions):
    src = np.arange(4, dtype=np.uint64)
    pos = np.array(positions, dtype=np.int64)
    dst = np.empty(len(pos) + len(src), dtype=src.dtype)
    values = np.arange(10, 10 + len(pos))
    scatter(dst, src, pos, values)
    remaining = np.delete(np.arange(len(dst)), pos)
    np.testing.assert_array_equal(dst[pos], values)
    np.testing.assert_array_equal(dst[remaining], src)
    np.testing.assert_array_equal(shift(src, pos), remaining)
    np.testing.assert_array_equal(undo(remaining, pos), src)
    if positions:
        with pytest.raises(ValueError):
            undo(pos, pos)
