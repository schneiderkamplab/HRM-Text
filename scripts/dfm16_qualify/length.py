"""Physical bounds, turn lengths, actual autoregressive row length and quarantine candidates."""

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_qualify.resolve import Q
from scripts.dfm16_v5.build import DEST, FIELDS


def check(epoch):
    parts = json.loads((DEST / "tokens.parts.json").read_text())
    boundary = parts["base_length"]
    end = boundary + parts["suffix_length"]
    arrays = [np.load(DEST / f"epoch_{epoch}" / (k + ".npy"), "r") for k in FIELDS]
    sizes = []
    empty = 0
    bad = []
    for i in range(0, len(arrays[0]), 1000000):
        a, b, x, y = [z[i : i + 1000000] for z in arrays]
        for s, n in [(a, b), (x, y)]:
            if (
                np.any(s >= end)
                or np.any(s + n > end)
                or np.any((s < boundary) & (s + n > boundary))
            ):
                raise ValueError((epoch, i))
        empty += np.count_nonzero(b == 0)
        sizes.append(np.bincount((b + y).astype(np.int64)))
        bad.append(i + np.flatnonzero((y == 0) | (b + y < 2) | (b + y > 4097)))
    hist = np.zeros(max(map(len, sizes)), dtype=np.int64)
    for h in sizes:
        hist[: len(h)] += h
    np.save(Q / f"lengths-{epoch}.npy", hist)
    np.save(Q / f"oversize-{epoch}.npy", np.concatenate(bad))
    print(
        epoch, len(hist) - 1, int(hist.sum()), int(hist[4098:].sum()), empty, flush=True
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(check, range(3)))
