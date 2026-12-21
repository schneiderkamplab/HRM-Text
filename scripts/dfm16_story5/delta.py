"""Portable post-DFM15 token tail. Pair with the cache minus tokens.base.npy."""

import argparse
import hashlib
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .build import load, read, write
from .cache import CACHE

DELTA = CACHE.parent / "rebuild-story5-tail-v1"
RANGES = Path("data/dfm16/quality-revision/inherited-scale-01/source-ranges.jsonl")
BLOCK = 512 * 1024**2


def export():
    DELTA.mkdir()
    with RANGES.open() as f:
        import json

        sources = list(map(json.loads, f))
    i = next(i for i, r in enumerate(sources) if r["stage"] == "sampled_dfm16")
    assert all(r["stage"].startswith("sampled_dfm16") for r in sources[i:])
    start = sources[i - 1]["mapped_end"]
    base = load(CACHE / "tokens.base.npy")
    assert base.dtype == np.int32 and len(base) == sources[-1]["mapped_end"]
    offset = base.offset + 4 * start
    with (CACHE / "tokens.base.npy").open("rb") as f:
        header = f.read(base.offset)
    write(DELTA / "ranges.json", sources[i:])
    data = memoryview(base).cast("B")[4 * start :]

    def save(j):
        chunk = data[j : j + BLOCK]
        p = DELTA / f"{j // BLOCK:04}.bin"
        p.write_bytes(chunk)
        h = hashlib.sha256(chunk).hexdigest()
        with p.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == h
        return p.name, h

    with ThreadPoolExecutor(5) as pool:
        hashes = dict(pool.map(save, range(0, len(data), BLOCK)))
    write(
        DELTA / "tail.json",
        {
            "prefix_tokens": start,
            "offset": offset,
            "header": header.hex(),
            "length": len(base),
            "files": hashes,
        },
    )
    print(start, len(data), len(hashes))


def rebuild(prefix, dst):
    """Use the exact compacted inherited prefix, never an unfiltered DFM15."""
    info = read(DELTA / "tail.json")
    src = load(prefix)
    assert src.dtype == np.int32 and len(src) >= info["prefix_tokens"]
    with dst.open("xb") as f:
        f.write(bytes.fromhex(info["header"]))
        f.write(memoryview(src).cast("B")[: 4 * info["prefix_tokens"]])
        assert f.tell() == info["offset"]
        for name, h in sorted(info["files"].items()):
            with (DELTA / name).open("rb") as inp:
                assert hashlib.file_digest(inp, "sha256").hexdigest() == h
                inp.seek(0)
                shutil.copyfileobj(inp, f, 16 * 1024**2)
    verify_base(dst)
    if dst.resolve() == (CACHE / "tokens.base.npy").resolve():
        expected = read(CACHE / "manifest.json")["tokens.base.npy"]
        import os

        os.utime(dst, ns=(expected[1], expected[1]))


def verify_base(dst):
    from scripts.dfm15_audit.build_decontaminated import Coordinates

    data = load(dst)
    info = read(CACHE / "token-blocks.json")
    n = info["original_tokens"]
    bounds = Coordinates(CACHE / "removal-intervals.npy").project(
        [*range(0, n, info["block_size_in_original_tokens"]), n]
    )
    assert len(data) == bounds[-1] and len(bounds) == len(info["digests"]) + 1
    for i, h in enumerate(info["digests"]):
        if hashlib.sha256(data[bounds[i] : bounds[i + 1]]).hexdigest() != h:
            raise ValueError(f"wrong token block {i}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rebuild", nargs=2, type=Path)
    args = p.parse_args()
    if args.rebuild:
        rebuild(*args.rebuild)
    else:
        export()
