import numpy as np
import pytest

from scripts.dfm16_qualify.decisions import math_reasons
from scripts.dfm16_qualify.pack import count
from scripts.dfm16_qualify.select import Lookup


def test_boxes():
    assert math_reasons(r"answer in \boxed{n}", r"\boxed{45}") == []
    assert math_reasons(r"\boxed{-2}", r"\boxed{-2}") == ["answer_in_prompt"]
    assert math_reasons(r"\boxed{0}", r"\boxed{1}") == ["conflicting_box_example"]
    assert math_reasons(r"\box]", r"\boxed{42}") == ["damaged_box"]


def test_half_open_lookup():
    bounds = np.array([[8192, 9000], [15000, 16400], [24000, 30000]], dtype=np.uint64)
    starts = np.arange(36000, dtype=np.uint64)
    lookup = Lookup(bounds, 36000)
    for n in (0, 1, 4097):
        sizes = np.full_like(starts, n)
        actual = lookup.hits(starts, sizes)
        expected = [
            i
            for i in range(len(starts))
            if n and any(i < y and i + n > x for x, y in bounds.tolist())
        ]
        np.testing.assert_array_equal(actual, expected)
    with pytest.raises(ValueError):
        lookup.hits(starts, np.full_like(starts, 4098))


def test_complete_tail():
    a = np.full(65, 4096, dtype=np.uint64)
    stats, updates = count(a)
    assert stats["microbatches"] == 3 and stats["updates"] == 2
    assert updates.tolist() == [[64, 64 * 4096], [65, 65 * 4096]]
    with pytest.raises(ValueError):
        count(a + 1)


def test_scanner_chunk_boundary(tmp_path):
    import subprocess
    from pathlib import Path

    from scripts.dfm16_qualify.scan import put

    binary = tmp_path / "scan"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-fopenmp",
            Path("scripts/dfm16_qualify/scan.cc"),
            "-o",
            binary,
        ],
        check=True,
    )
    pattern = b"abcdefghijklmnop0123456789abcdefghijk"
    with (tmp_path / "vocab").open("wb") as f:
        for s in (b"x", pattern[:17], b"", pattern[17:]):
            put(f, s)
    with (tmp_path / "queries").open("wb") as f:
        put(f, pattern)
    chunk = 1 << 20
    a = np.zeros(chunk + 30, np.int32)
    a[chunk - 1 : chunk + 2] = [1, 2, 3]
    a.tofile(tmp_path / "data")
    subprocess.run(
        [
            binary,
            tmp_path / "vocab",
            tmp_path / "queries",
            tmp_path / "data",
            "0",
            str(len(a)),
            tmp_path / "hits",
            "0",
        ],
        check=True,
    )
    assert (tmp_path / "hits").read_text().split() == [
        "0",
        str(chunk - 1),
        str(chunk + 2),
    ]
