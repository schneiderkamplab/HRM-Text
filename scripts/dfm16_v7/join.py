"""Invert immutable v6 compaction for all draws from the audited source shards."""

import json

import numpy as np

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.source import S


def main():
    keys = load(LOG / "eligibility", "keys")
    bounds = load(BASE, "removal-intervals").astype(np.int64)
    prefix = np.r_[0, np.diff(bounds).ravel().cumsum()]
    cut = bounds[:, 0] - prefix[:-1]
    ends = np.array([r["end"] for r in S])
    ids = {i for i, u, k in map(json.loads, (V / "flags.jsonl").open())} | {9515}
    chosen = np.isin(np.arange(len(S) + 1), list(ids))
    parts = []
    for start in range(0, len(keys), 4000000):
        x = keys[start : start + 4000000, 2]
        raw = x + prefix[cut.searchsorted(x, "right")]
        i = ends.searchsorted(raw, "right")
        ix = np.flatnonzero(chosen[i])
        parts.append(np.column_stack([i[ix], raw[ix], start + ix]))
        if start % 40000000 == 0:
            print(start, flush=True)
    a = np.concatenate(parts)
    a = a[a[:, 1].argsort()]
    np.save(V / "join.npy", a)
    print(a.shape)


if __name__ == "__main__":
    main()
