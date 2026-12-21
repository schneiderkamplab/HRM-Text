"""Independently compare every surviving field against the parent using deletion ranks."""

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_qualify.build import FIELDS
from scripts.dfm16_v7.census import BASE, LOG, OUT, V, load


def ordered(a):
    return a[np.lexsort(a.T)]


def verify(e):
    src = BASE / f"epoch_{e}"
    dest = OUT / src.name
    stats = json.loads((dest / "review.json").read_text())
    names = list(FIELDS) + (["category_id"] if e == 0 else [])
    old = [load(src, k) for k in names]
    new = [load(dest, k) for k in names]
    drop = load(V, f"dropped-{e}")
    if not (np.diff(drop) > 0).all() or len(old[0]) - len(drop) != len(new[0]):
        raise ValueError("drops")
    keys = load(LOG / "eligibility", "keys")
    counts = load(LOG / "eligibility", "counts")
    ids = load(V, "holds")["k"]
    expected = np.repeat(keys[ids], counts[ids, e], axis=0)
    if not np.array_equal(
        ordered(expected), ordered(np.column_stack([a[drop] for a in old[:4]]))
    ):
        raise ValueError("holds")
    changes = load(V, "changes")
    ids = changes[:, 0]
    repairs = np.repeat(
        np.column_stack([keys[ids], changes[:, 5:]]), counts[ids, e], axis=0
    )
    start = len(load(BASE, "tokens.base"))
    stop = start + len(load(BASE, "tokens.suffix"))
    actual = []
    edits = []
    for offset in range(0, len(new[0]), 2000000):
        end = min(offset + 2000000, len(new[0]))
        ix = np.arange(offset, end, dtype=np.int64)
        parent = ix + (drop - np.arange(len(drop))).searchsorted(ix, "right")
        a, n, x, y = [v[offset:end] for v in new[:4]]
        mask = a >= stop
        if not np.array_equal(mask, x >= stop) or not np.all(
            (n > 0) & (y > 0) & (n + y <= 4097)
        ):
            raise ValueError("span")
        edits.append(offset + np.flatnonzero((a >= start) | (x >= start)))
        actual.append(
            np.column_stack(
                [v[parent[mask]] for v in old[:4]] + [v[mask] for v in (a, n, x, y)]
            )
        )
        for j, (before, after) in enumerate(zip(old, new)):
            diff = before[parent] != after[offset:end]
            if j < 4:
                diff[mask] = False
            if diff.any():
                raise ValueError(("unexpected mutation", j, offset))
    if not np.array_equal(ordered(np.concatenate(actual)), ordered(repairs)):
        raise ValueError("repairs")
    idx = np.concatenate(edits)
    if not np.array_equal(idx, load(V, f"edited-{e}")) or len(idx) != 7885 + len(
        repairs
    ):
        raise ValueError("edits")
    stats.update(edited_rows=len(idx))
    print(stats, flush=True)
    return stats


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(verify, range(3)))
    (V / "verified.json").write_text(json.dumps(results, indent=2))
