"""Verify direct reuse of the frozen parent's benchmark coordinates."""

import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm15_audit.manifest import CORPUS
from scripts.dfm16_qualify.resolve import Q
from scripts.dfm16_v5.build import DEST


def main():
    files = [CORPUS / "tokens.npy", DEST / "tokens.base.npy"]
    arrays = [np.load(p, "r") for p in files]
    if arrays[0].dtype != arrays[1].dtype or len(arrays[0]) != 264134952845:
        raise ValueError("prefix")
    handles = [os.open(p, os.O_RDONLY) for p in files]

    def compare(i):
        size = min(2**26, arrays[0].nbytes - i)
        x, y = [
            os.pread(fd, size, i + a.offset)
            for fd, a in zip(handles, arrays, strict=True)
        ]
        if len(x) != size or x != y:
            raise ValueError(i)
        return hashlib.sha256(x).hexdigest()

    digests = []
    with ThreadPoolExecutor(20) as pool:
        for i, digest in enumerate(
            pool.map(compare, range(0, arrays[0].nbytes, 2**26))
        ):
            digests.append(digest)
            if i % 500 == 0:
                print(i, flush=True)
    (Q / "prefix.json").write_text(
        json.dumps({"tokens": len(arrays[0]), "block_bytes": 2**26, "digests": digests})
    )


if __name__ == "__main__":
    main()
