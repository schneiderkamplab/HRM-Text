"""Revalidate the frozen v11 parent, compaction blocks and predecessor manifests."""

import hashlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6.compact import policy
from scripts.dfm16_v7.census import BASE
from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v10.replay import verify
from scripts.dfm16_v12.unique import OUT, P, Q, load

PARENT_PIN = "017356675ca0f60cb8b14f1e5c520f2d468096e60e33bc1b175410576dcb9364"


def check_blocks(data, positions, digests):
    if (
        len(positions) != len(digests) + 1
        or not digests
        or positions[0] != 0
        or positions[-1] != len(data)
        or np.any(positions[1:] < positions[:-1])
    ):
        raise ValueError("projected coverage")

    def check(i):
        start, end = positions[i : i + 2]
        if hashlib.sha256(data[start:end]).hexdigest() != digests[i]:
            raise ValueError(("retained token block", i))

    with ThreadPoolExecutor(8) as pool:
        for i, _ in enumerate(pool.map(check, range(len(digests)))):
            if i % 1024 == 0:
                print("block", i, flush=True)


def main():
    lineage = read(P / "lineage.json")
    manifests = lineage["manifests"] | {"v11": PARENT_PIN}
    if set(manifests) != {"v6", "v7", "v8", "v9", "v10-audit", "v11"}:
        raise ValueError("missing predecessor")
    for name, pin in reversed(list(manifests.items())):
        directory = P.parent / name
        if sha(directory / "SHA256SUMS") != pin:
            raise ValueError(name)
        verify(directory)
        if sha(directory / "SHA256SUMS") != pin:
            raise ValueError("manifest changed")
        print(name, flush=True)
    data = load(OUT, "tokens.base")
    meta = read(BASE / "token-blocks.json")
    path = OUT / "removal-intervals.npy"
    if (
        not (OUT / "tokens.base.npy").samefile(BASE / "tokens.base.npy")
        or read(OUT / "token-blocks.json") != meta
        or sha(path) != lineage["policy"]
        or not np.array_equal(policy(), load(OUT, "removal-intervals"))
        or len(meta["digests"]) != lineage["blocks"]
        or len(data) != lineage["tokens"]
        or len(data) != meta["retained_tokens"]
        or sha(OUT / "validated.json")
        != read(OUT / "metadata.json")["qualification_sha256"]
    ):
        raise ValueError("backing policy")
    n = meta["original_tokens"]
    coords = Coordinates(path)
    positions = coords.project([*range(0, n, meta["block_size_in_original_tokens"]), n])
    check_blocks(data, positions, meta["digests"])
    immutable(
        Q / "lineage-01.json",
        {
            "training_ready": False,
            **lineage,
            "manifests": manifests,
            "parent": sha(OUT / "validated.json"),
            "block_index": sha(OUT / "token-blocks.json"),
        },
    )


if __name__ == "__main__":
    main()
