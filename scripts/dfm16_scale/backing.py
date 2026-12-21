"""Find signs of damaged text and runaway repetitions before projecting to live responses."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from numba import njit
from tokenizers import Tokenizer

from dfm12.io import file_hash
from scripts.dfm15_audit.manifest import TOKENIZER
from scripts.dfm16_story_calibration import immutable

BASE = Path("data/dfm16/quality-revision")
T = BASE / "sampled_dfm16_v13_trial02"
OUT = BASE / "inherited-scale-01"


def array(folder, k):
    return np.load(folder / (k + ".npy"), "r")


@njit(nogil=True)
def flags(data, offset, n):
    hits = []
    run = 0
    for i in range(len(data)):
        x = data[i]
        if i < n and x in (238479, 38914, 207933, 89854, 196995, 58588):
            hits.append((offset + i, 1))
        if i >= 8 and x == data[i - 8]:
            run += 1
        else:
            run = 0
        if run == 120 and i - 127 < n:
            hits.append((offset + i - 127, 2))
    if not len(hits):
        return np.empty((0, 2), dtype=np.int64)
    return np.array(hits, dtype=np.int64).reshape((-1, 2))


def main():
    OUT.mkdir(exist_ok=True)
    vocab = Tokenizer.from_file(str(TOKENIZER)).get_vocab()
    if {v for k, v in vocab.items() if "�" in k} != {
        238479,
        38914,
        207933,
        89854,
        196995,
        58588,
    }:
        raise ValueError("vocab")
    offset = 0
    hits = []
    for part in ("base", "suffix"):
        data = array(T, "tokens." + part)
        size = 2**24
        flags(data[:50], 0, 50)

        def block(i, data=data, offset=offset, size=size):
            return flags(data[i : i + size + 127], offset + i, size)

        with ThreadPoolExecutor(24) as pool:
            for j, found in enumerate(pool.map(block, range(0, len(data), size))):
                hits.append(found)
                if j % 1024 == 0:
                    print(part, j, len(data) // size, flush=True)
        offset += len(data)
    path = OUT / "leads.npy"
    a = np.concatenate(hits)
    if not path.exists():
        np.save(path, a)
    if not np.array_equal(a, np.load(path)):
        raise ValueError("drift")
    immutable(
        OUT / "backing.json",
        {
            "tokens": offset,
            "hits": len(a),
            "leads": file_hash(path),
            "tokenizer": file_hash(TOKENIZER),
            "trial": file_hash(BASE / "v13/trial-02/checked.json"),
        },
    )
    print(len(a))


if __name__ == "__main__":
    main()
