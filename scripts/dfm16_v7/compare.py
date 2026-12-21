"""Measure actual changed prompt and target token sequences."""

import json
from collections import Counter

import numpy as np

from scripts.dfm16_v7.census import LOG, OUT, V, load


def main():
    old = load(OUT, "tokens.base")
    new = load(OUT, "tokens.suffix")
    changes = load(V, "changes")
    keys = load(LOG / "eligibility", "keys")[changes[:, 0]]
    result = Counter()
    for z in keys[:, 0].argsort():
        a, n, x, y = keys[z]
        b, m, r, s = changes[z, 5:]
        b -= len(old)
        r -= len(old)
        p = n != m or not np.array_equal(old[a : a + n], new[b : b + m])
        t = y != s or not np.array_equal(old[x : x + y], new[r : r + s])
        result[
            "both" if p and t else "prompt" if p else "target" if t else "identical"
        ] += 1
    if not (OUT / "validated.json").exists():
        (V / "compare.json").write_text(json.dumps(result))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
