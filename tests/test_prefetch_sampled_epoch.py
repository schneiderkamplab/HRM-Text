import numpy as np
import pytest
from scripts.prefetch_sampled_epoch import ranges_from_spans


def test_page_union_keeps_holes_deduplicates_and_clips_eof():
    actual=ranges_from_spans(20000,128,4,[(0,1),(10,10),(0,1),(3000,10),(4900,68)])
    assert actual.tolist()==[[0,4096],[8192,12288],[16384,20000]]


def test_empty_and_invalid_spans():
    assert ranges_from_spans(20000,128,4,[(0,0)]).shape==(0,2)
    with pytest.raises(ValueError):ranges_from_spans(20000,128,4,[(4999,1)])
