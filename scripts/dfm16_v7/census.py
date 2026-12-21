"""Find native Gemma tool markers on the v6 backing without touching live converter state."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from numba import njit

from scripts.dfm16_qualify.build import load

BASE = Path("data/dfm16/quality-revision/sampled_dfm16_v6")
TAG = os.environ.get("DFM16_V7_REPLAY", "")
if TAG and not TAG.isalnum():
    raise ValueError("use an alphanumeric replay tag")
NAME = "v7" + ("_" + TAG if TAG else "")
V = BASE.parent / NAME
OUT = BASE.parent / ("sampled_dfm16_" + NAME)
LOG = Path("logs/repairs/qwen35-dfm16")


@njit(nogil=True)
def markers(t, offset):
    out = []
    for i in range(len(t)):
        if 46 <= t[i] <= 51:
            out.append(i + offset)
    return np.array(out, dtype=np.int64)


def main():
    step = 2**24
    markers(np.array([48], np.int32), 0)
    parts = []
    offset = 0
    for part in ("base", "suffix"):
        data = load(BASE, "tokens." + part)

        def block(i, data=data, offset=offset):
            return markers(data[i : i + step], offset + i)

        with ThreadPoolExecutor(24) as pool:
            for i, a in enumerate(pool.map(block, range(0, len(data), step))):
                parts.append(a)
                if i % 1024 == 0:
                    print(part, i, flush=True)
        offset += len(data)
    marks = np.concatenate(parts)
    np.save(V / "markers.npy", marks)
    print(len(marks), flush=True)


if __name__ == "__main__":
    main()
