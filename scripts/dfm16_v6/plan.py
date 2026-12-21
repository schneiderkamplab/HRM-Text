"""Plan whole-row removals and map paired rotations to v5 ordinals."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_qualify.build import DEST, FIELDS, ROOT
from scripts.dfm16_qualify.select import Lookup
from scripts.dfm16_v6.compact import FLOOR, V5, V, guard, load, policy


def positions(e, ids):
    name = f"epoch_{e}"
    x = load(ROOT, f"epoch-{e}")[ids]
    for folder in (DEST, V5):
        ex = load(folder / name, "excluded_parent_rows")
        n = len(load(folder / name, "inst_len")) + len(ex)
        if np.any((x < 0) | (x >= n)):
            raise ValueError("missing row")
        held = np.zeros(n, bool)
        held[ex] = True
        if held[x].any():
            raise ValueError("excluded")
        x = x - held.cumsum(dtype=np.int32)[x]
    return x


def expanded(e):
    if e == 0:
        return np.empty((0, 2), np.int32)
    pairs = load(V, f"rotation-{e}")
    peers = load(ROOT, "peers")
    return np.concatenate([pairs, peers[pairs]])


def plan(e):
    src = V5 / f"epoch_{e}"
    arrays = [load(src, k) for k in FIELDS]
    n = len(arrays[0])
    pairs = expanded(e)
    x = positions(e, pairs[:, 0]) if len(pairs) else np.empty(0, np.int32)
    order = x.argsort()
    pos = x[order]
    if np.any(np.diff(pos) <= 0):
        raise ValueError("position collision")
    records = load(ROOT, "targets")
    for key, v in zip("abxy", arrays, strict=True):
        if not np.array_equal(v[pos], records[key][pairs[order, 0]]):
            raise ValueError("rotation identity")
    np.save(V / f"swaps-{e}.npy", np.column_stack([pos, pairs[order]]))
    end = 296679337414 + 559842
    lookup = Lookup(policy(), end)
    agreement = Lookup(load(FLOOR, "agreement-intervals"), end)
    strict = Lookup(load(V, "strict"), end)
    extra = positions(e, load(V, "strict-drop"))
    drops = []
    for i in range(0, n, 1000000):
        a, b, y, z = [v[i : i + 1000000] for v in arrays]
        rows = np.union1d(lookup.hits(a, b), lookup.hits(y, z))
        if not np.array_equal(rows, agreement.hits(y, z)):
            raise ValueError("nonagreement change")
        rows = np.union1d(rows, np.union1d(strict.hits(a, b), strict.hits(y, z)))
        drops.append(i + rows)
    removed = np.union1d(np.concatenate(drops).astype(np.int32), extra)
    if np.intersect1d(removed, pos).size:
        raise ValueError("overlap")
    np.save(V / f"removed-{e}.npy", removed)
    print(e, len(pos), len(removed), flush=True)


if __name__ == "__main__":
    guard()
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(plan, range(3)))
