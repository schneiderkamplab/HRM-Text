"""Reproduce the exact published input folder from anonymous, pinned downloads."""

import hashlib
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq
import requests

from .build import PUB, read


def fetch(dest):
    receipt = read(Path("reports/dfm16/story5/published.json"))

    def download(item):
        key, h = item
        p = dest / key
        if not p.exists():
            res = requests.get(
                f"https://huggingface.co/datasets/{receipt['repo_id']}/resolve/{receipt['revision']}/{key}",
                timeout=120,
            )
            res.raise_for_status()
            assert hashlib.sha256(res.content).hexdigest() == h
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(res.content)
        assert hashlib.sha256(p.read_bytes()).hexdigest() == h
        print(key, flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, receipt["files"].items()))
    for lang in ("da", "en"):
        t = pq.read_table(dest / f"data/train-{lang}.parquet")
        assert (
            t.num_rows == 5000
            and set(t["language"].to_pylist()) == {lang}
            and sorted(t["rank"].to_pylist()) == list(range(1, 5001))
        )


if __name__ == "__main__":
    import sys

    if "--verify" in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            fetch(Path(tmp))
    else:
        fetch(PUB.parent)
