"""Rehash the shared physical backing against the original compaction receipt."""

import hashlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_v6.compact import policy
from scripts.dfm16_v7.census import BASE
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v10.replay import verify
from scripts.dfm16_v11.screen import PARENT, P, Q, load, writable


def main():
    writable()
    base = load(PARENT, "tokens.base")
    meta = read(BASE / "token-blocks.json")
    if (
        not (PARENT / "tokens.base.npy").samefile(BASE / "tokens.base.npy")
        or read(PARENT / "token-blocks.json") != meta
        or not np.array_equal(policy(), load(PARENT, "removal-intervals"))
    ):
        raise ValueError("backing policy")
    coord = Coordinates(PARENT / "removal-intervals.npy")
    n = meta["original_tokens"]
    positions = coord.project([*range(0, n, meta["block_size_in_original_tokens"]), n])
    if (
        len(positions) != len(meta["digests"]) + 1
        or len(base) != positions[-1]
        or len(base) != meta["retained_tokens"]
    ):
        raise ValueError("size")

    def check(i):
        start, end = positions[i : i + 2]
        if hashlib.sha256(base[start:end]).hexdigest() != meta["digests"][i]:
            raise ValueError(("retained token block", i))

    with ThreadPoolExecutor(12) as pool:
        for i, _ in enumerate(pool.map(check, range(len(positions) - 1))):
            if i % 1024 == 0:
                print("block", i, flush=True)
    evidence = {}
    for name in ["v6", "v7", "v8", "v9", "v10-audit"]:
        folder = P.parent / name
        verify(folder)
        evidence[name] = sha(folder / "SHA256SUMS")
        print(name, flush=True)
    write(
        Q / "lineage.json",
        {
            "blocks": len(positions) - 1,
            "tokens": len(base),
            "manifests": evidence,
            "policy": sha(PARENT / "removal-intervals.npy"),
        },
    )


if __name__ == "__main__":
    main()
