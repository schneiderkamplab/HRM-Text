"""Confirm pair identities against original tokens without relying on hash equality."""

import numpy as np
from numba import njit

from scripts.dfm16_pairs.index import BASE, ROOT


@njit
def verify(a, z, v, p, r):
    n = 0
    for i in range(len(p)):
        j = p[i]
        if j < 0 or r[i] or z[i]["label"] == 2:
            continue
        if p[j] != i or z[j]["label"] != 2 or r[j]:
            raise ValueError("asymmetric")
        l = np.int64(a[i]["a"]) + np.int64(z[i]["prefix"])
        m = np.int64(a[j]["a"]) + np.int64(z[j]["prefix"])
        x = np.int64(a[j]["x"])
        length = np.int64(a[i]["b"]) - np.int64(z[i]["prefix"]) - 5
        if length != np.int64(a[j]["b"]) - np.int64(z[j]["prefix"]) - 5:
            raise ValueError("length")
        same = length == np.int64(a[j]["y"]) - 2
        for k in range(length):
            if v[l + k] != v[m + k]:
                raise ValueError("collision")
            if same and v[l + k] != v[x + k]:
                same = False
        if same != (z[i]["label"] == 1):
            raise ValueError("contradiction")
        n += 1
    return n


if __name__ == "__main__":
    print(
        verify(
            *(
                np.load(path, "r")
                for path in [
                    ROOT / "targets.npy",
                    ROOT / "features.npy",
                    BASE / "tokens.npy",
                    ROOT / "peers.npy",
                    ROOT / "reasons.npy",
                ]
            )
        )
    )
