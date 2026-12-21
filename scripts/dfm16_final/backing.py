"""Rehash the shared compacted token array using its original exclusion boundaries."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

from dfm12.io import file_hash, load
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_final.overlap import ROOT
from scripts.dfm16_scale.backing import T, array
from scripts.dfm16_story_calibration import immutable


def main():
    pins = {
        "token-blocks.json": "ba982416ffaf34e02e3098c79d37e495ed7786c5dba1e2a645a8c13989c556d1",
        "removal-intervals.npy": "66c75996b84d731590163072764e310d9f46aad5a3c49a7708c365117dea448e",
    }
    if any(file_hash(T / k) != v for k, v in pins.items()):
        raise ValueError("exclusions")
    info = load(T / "token-blocks.json")
    data = array(T, "tokens.base")
    n = info["original_tokens"]
    bounds = Coordinates(T / "removal-intervals.npy").project(
        [*range(0, n, info["block_size_in_original_tokens"]), n]
    )
    if (
        len(bounds) != len(info["digests"]) + 1
        or bounds[-1] != len(data)
        or data.dtype != "<i4"
        or len(data) != info["retained_tokens"]
    ):
        raise ValueError("shape")

    def check(i):
        if sha256(data[bounds[i] : bounds[i + 1]]).hexdigest() != info["digests"][i]:
            raise ValueError(i)

    with ThreadPoolExecutor(12) as pool:
        for i, _ in enumerate(pool.map(check, range(len(bounds) - 1))):
            if i % 1000 == 0:
                print(i, flush=True)
    immutable(
        ROOT / "backing.json",
        {
            "pins": pins,
            "blocks": len(bounds) - 1,
            "tokens": len(data),
            "mtime_ns": (T / "tokens.base.npy").stat().st_mtime_ns,
        },
    )


if __name__ == "__main__":
    main()
