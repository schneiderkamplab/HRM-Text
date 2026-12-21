"""Find literal think-tag candidates in every eligible v10 response and its prompt."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numba import njit

from scripts.dfm16_v7.census import BASE, LOG
from scripts.dfm16_v7.index import detect
from scripts.dfm16_v11.screen import PARENT, P, Q, S, load, writable


@njit(nogil=True)
def positions(t, offset):
    out = []
    for i in range(len(t)):
        if t[i] == 36345:
            out.append(i + offset)
    return np.array(out, dtype=np.int64)


def main():
    writable()
    chunks = []
    offset = 0
    positions(np.array([36345], np.int32), 0)
    for part in ["base", "suffix"]:
        data = load(PARENT, "tokens." + part)
        step = 2**24

        def block(i, data=data, offset=offset, step=step):
            return positions(data[i : i + step], offset + i)

        with ThreadPoolExecutor(12) as pool:
            for n, m in enumerate(pool.map(block, range(0, len(data), step))):
                chunks.append(m)
                if n % 1024 == 0:
                    print(part, n, flush=True)
        offset += len(data)
    marks = np.concatenate(chunks)
    np.save(Q / "think-positions.npy", marks)
    print("positions", len(marks), flush=True)
    page = marks.searchsorted(np.arange(0, offset, 16384, dtype=np.int64)).astype(
        np.int32
    )
    keys = load(LOG / "eligibility", "keys")
    edits = load(P, "changes")
    retained = detect(keys, marks, page).astype(np.int64)
    retained = retained[~np.isin(retained, np.r_[edits[:, 0], load(P, "holds")["k"]])]
    changed = detect(edits[:, 5:], marks, page)
    ids = np.r_[retained, edits[changed, 0]]
    coords = np.concatenate([keys[retained], edits[changed, 5:]])
    bounds = load(BASE, "removal-intervals").astype(np.int64)
    prefix = np.r_[0, np.diff(bounds).ravel().cumsum()]
    x = keys[ids, 2]
    raw = x + prefix[(bounds[:, 0] - prefix[:-1]).searchsorted(x, "right")]
    src = np.array([r["end"] for r in S]).searchsorted(raw, "right")
    table = np.column_stack([ids, src, raw, coords])
    np.save(Q / "think-targets.npy", table[np.argsort(coords[:, 0])])
    print("targets", len(ids), flush=True)


if __name__ == "__main__":
    main()
