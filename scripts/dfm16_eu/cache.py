"""Pin European epoch arrays alongside the standard restore cache."""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.dfm16_story5 import cache

from .build import DEST

ROOT = cache.CACHE.parent / "rebuild-european-v2"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path)
    args = parser.parse_args()
    cache.CACHE = ROOT
    cache.MANIFEST = ROOT / "manifest.json"
    cache.OUT = DEST
    if args.destination:
        cache.restore(args.destination)
        return
    assert cache.read(DEST / "metadata.json")["training_ready"]
    ROOT.mkdir()
    for p in DEST.iterdir():
        if p.is_dir():
            (ROOT / p.name).mkdir()
            for q in p.iterdir():
                os.link(q, ROOT / p.name / q.name)
        else:
            os.link(p.resolve(), ROOT / p.name)
    os.link(
        Path(
            cache.read(DEST / "metadata.json")["tokenizer_info"]["tokenizer_path"]
        ).resolve(),
        ROOT / "tokenizer.json",
    )

    def describe(f):
        s = f.stat()
        return str(f.relative_to(ROOT)), [
            s.st_size,
            s.st_mtime_ns,
            None if f.name == "tokens.base.npy" else cache.digest(f),
        ]

    with ThreadPoolExecutor(6) as pool:
        files = dict(pool.map(describe, [f for f in ROOT.rglob("*") if f.is_file()]))
    cache.write(cache.MANIFEST, files)


if __name__ == "__main__":
    main()
