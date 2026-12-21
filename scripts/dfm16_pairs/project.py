"""Verify every addressed target in each review epoch against its immutable backing span."""

import json

import numpy as np

from scripts.dfm16_pairs.index import BASE, FIELDS, RANGES, ROOT
from scripts.dfm16_quality_build import DEST
from scripts.dfm16_quality_candidate import PREFIX


def project(epoch):
    if not (DEST / "tokens.npy").samefile(BASE / "tokens.npy"):
        raise ValueError("Backing changed")
    records = np.load(ROOT / "targets.npy", "r")
    original = records["x"].copy()
    if np.any(original[1:] <= original[:-1]):
        raise ValueError("Repeated response offset")
    ranges = json.loads(RANGES.read_text())["ranges"]
    wanted = np.zeros(len(ranges) + 1, dtype=bool)
    expected = np.zeros(len(records), dtype=bool)
    for s in json.loads((ROOT / "shards.json").read_text()):
        if not s["name"].startswith(PREFIX):
            expected[s["left"] : s["right"]] = True
            wanted[s["rid"]] = True
    limits = np.array([r["end"] for r in ranges], dtype="uint64")
    active = np.flatnonzero(wanted)
    lows = np.array([ranges[k]["start"] for k in active], dtype="uint64")
    highs = limits[active]
    split = np.r_[True, highs[:-1] != lows[1:]]
    low = lows[split]
    high = highs[np.r_[split[1:], True]]
    folder = DEST / f"epoch_{epoch}"
    arrays = [np.load(folder / (k + ".npy"), "r") for k in FIELDS]
    # Invert the permutation once. Excluding a source must never remove unrelated rows.
    mapping = np.full(len(records), -1, dtype=np.int32)
    count = 0
    for i in range(0, len(arrays[0]), 2000000):
        x = arrays[2][i : i + 2000000]
        j = high.searchsorted(x, side="right")
        ok = (j < len(high)) & (x >= low[np.minimum(j, len(high) - 1)])
        pos = i + np.flatnonzero(ok)
        idx = original.searchsorted(x[ok])
        for name, arr in zip(("a", "b", "x", "y"), arrays, strict=True):
            if not np.array_equal(records[name][idx], arr[pos]):
                raise ValueError((epoch, i, name))
        mapping[idx] = pos
        count += len(pos)
    if count != int(expected.sum()) or not np.array_equal(mapping >= 0, expected):
        raise ValueError("Membership changed")
    np.save(ROOT / f"epoch-{epoch}.npy", mapping)
    print(epoch, count, flush=True)


if __name__ == "__main__":
    for epoch in range(3):
        project(epoch)
