"""Audit the native mask and marker ordering on all v6 identities with tool markers."""

from collections import Counter

import numpy as np
from numba import njit

from scripts.dfm16_v7.census import BASE, LOG, V, load


@njit
def inspect(t, a, n, b, m):
    flags = 0
    if n < 3 or m < 2:
        return 128
    if not (
        (t[a + n - 3] == 105 and t[a + n - 2] == 4368 and t[a + n - 1] == 107)
        or t[a + n - 1] == 51
    ):
        flags |= 1
    call = False
    for i in range(b, b + m):
        k = t[i]
        if k == 48:
            if call or i + 2 >= b + m or t[i + 1] != 6639 or t[i + 2] != 236787:
                flags |= 2
            call = True
        if k == 49:
            if not call:
                flags |= 2
            call = False
        if k == 51 or k == 50 and i != b + m - 1:
            flags |= 4
        if k == 46 or k == 47 or k == 105:
            flags |= 8
    if call:
        flags |= 2
    if not (
        (t[b + m - 2] == 49 and t[b + m - 1] == 50)
        or (t[b + m - 2] == 106 and t[b + m - 1] == 107)
    ):
        flags |= 16
    role = 0
    seen = False
    marker = 0
    for i in range(a, a + n):
        k = t[i]
        if k == 105 and i + 1 < a + n:
            role = t[i + 1]
            if role == 2364:
                seen = True
        if k in (46, 48, 50):
            if marker:
                flags |= 32
            marker = k
            if k in (48, 50) and role != 4368:
                flags |= 32
        if k in (47, 49, 51):
            if k != marker + 1:
                flags |= 32
            marker = 0
    if marker:
        flags |= 32
    if not seen:
        flags |= 64
    return flags


@njit(nogil=True)
def run(t, keys):
    out = np.zeros(len(keys), np.uint8)
    for i, row in enumerate(keys):
        a, b, x, y = row
        if a + b > len(t) or x + y > len(t):
            out[i] = 128
        else:
            out[i] = inspect(t, a, b, x, y)
    return out


def main():
    from concurrent.futures import ThreadPoolExecutor

    targets = load(V, "targets")
    keys = load(LOG / "eligibility", "keys")[targets[:, 0]]
    order = keys[:, 2].argsort()
    t = load(BASE, "tokens.base")
    run(t, keys[:1])
    out = np.zeros(len(order), np.uint8)

    def batch(i):
        ix = order[i : i + 50000]
        out[ix] = run(t, keys[ix])

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(batch, range(0, len(keys), 50000)))
    np.save(V / "boundary.npy", out)
    print(Counter(out.tolist()), flush=True)
    print(Counter(targets[out > 0, 1].tolist()).most_common(35), flush=True)


if __name__ == "__main__":
    main()
