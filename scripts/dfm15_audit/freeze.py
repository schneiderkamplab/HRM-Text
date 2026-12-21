"""Record backing identity and complete hashes for every DFM15 epoch index."""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .manifest import CORPUS, digest


def freeze(path):
    stat = path.stat()
    arr = np.load(path, mmap_mode="r")
    return {
        "path": str(path),
        "shape": arr.shape,
        "dtype": str(arr.dtype),
        "bytes": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
        "sha256": digest(path),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    receipt = json.loads((CORPUS / "full-mixture-verified.json").read_text())
    backing = np.load(CORPUS / "tokens.npy", mmap_mode="r")
    if (
        len(backing) != receipt["stored_tokens"]
        or digest(CORPUS / "metadata.json") != receipt["metadata_sha256"]
    ):
        raise ValueError("backing or metadata differs from transferred receipt")
    files = [
        CORPUS / f"epoch_{e['epoch']}" / f"{seg}_{suffix}.npy"
        for e in receipt["epochs"]
        for seg in ("inst", "resp")
        for suffix in ("start", "len")
    ]
    with ThreadPoolExecutor(4) as pool:
        indices = list(pool.map(freeze, files))
    for index in indices:
        epoch = int(Path(index["path"]).parent.name.split("_")[1])
        if index["shape"] != (receipt["epochs"][epoch]["rows"],):
            raise ValueError(f"epoch index size mismatch at {index['path']}")
    path = CORPUS / "tokens.npy"
    with path.open("rb") as stream:
        header_hash = hashlib.sha256(stream.read(backing.offset)).hexdigest()
    result = {
        "backing": str(path),
        "shape": backing.shape,
        "dtype": str(backing.dtype),
        "bytes": path.stat().st_size,
        "mtime_ns": path.stat().st_mtime_ns,
        "header_sha256": header_hash,
        "receipt_sha256": digest(CORPUS / "full-mixture-verified.json"),
        "indices": indices,
    }
    dest = args.audit / "corpus.json"
    dest.with_suffix(".tmp").write_text(json.dumps(result, indent=2))
    dest.with_suffix(".tmp").replace(dest)


if __name__ == "__main__":
    main()
