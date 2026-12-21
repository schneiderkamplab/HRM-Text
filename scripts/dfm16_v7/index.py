"""Find every sampled tool span and attribute it to its original source."""

import json
from collections import Counter

import numpy as np
from numba import njit

from scripts.dfm16_v7.census import BASE, LOG, V, load
from scripts.dfm16_v7.source import S


@njit
def detect(rows, marks, page):
    out = []
    for i, r in enumerate(rows):
        bits = 0
        for k in (0, 2):
            start = r[k]
            pos = page[start >> 14]
            while pos < len(marks) and marks[pos] < start:
                pos += 1
            if pos < len(marks) and marks[pos] < start + r[k + 1]:
                bits |= 1 + k
        if bits:
            out.append(i)
    return np.array(out, dtype=np.int32)


def main():
    m = load(V, "markers")
    page = m.searchsorted(np.arange(0, 296680000000, 16384, dtype=np.int64)).astype(
        np.int32
    )
    keys = load(LOG / "eligibility", "keys")
    hits = detect(keys, m, page)
    bounds = load(BASE, "removal-intervals").astype(np.int64)
    prefix = np.r_[0, np.diff(bounds).ravel().cumsum()]
    x = keys[hits, 2]
    raw = x + prefix[(bounds[:, 0] - prefix[:-1]).searchsorted(x, "right")]
    ends = np.array([r["end"] for r in S])
    ids = ends.searchsorted(raw, "right")
    np.save(V / "targets.npy", np.column_stack([hits, ids, raw]))
    counts = Counter(int(i) for i in ids)
    print(len(hits), len(counts), flush=True)
    total = Counter()
    for i, n in counts.items():
        name = S[i]["source"].split("__")[0] if i < len(S) else "suffix"
        total[name] += n
    print(total.most_common(45), flush=True)
    (V / "sources.json").write_text(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
