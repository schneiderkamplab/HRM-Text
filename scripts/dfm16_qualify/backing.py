"""Fingerprint all remaining backing blocks, with offsets in token coordinates."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_qualify.bounds import DEST, Q


def main():
    a = np.load(DEST / "tokens.base.npy", "r")
    start = 264134952845
    width = 2**24

    def hash_block(i):
        return hashlib.sha256(a[i : i + width]).hexdigest()

    with ThreadPoolExecutor(12) as pool:
        hashes = list(pool.map(hash_block, range(start, len(a), width)))
    (Q / "additions.json").write_text(
        json.dumps(
            {
                "start": start,
                "tokens": len(a) - start,
                "block_bytes": width * a.itemsize,
                "digests": hashes,
            }
        )
    )


if __name__ == "__main__":
    main()
