"""Fresh epoch-zero draws from affected additions after quarantine."""

import json
import random

import numpy as np

from scripts.dfm16_quality_build import DEST, additions
from scripts.dfm16_quality_exposure import OUT
from scripts.dfm16_quality_targets import decode


def draws():
    root = DEST / "epoch_0"
    removed = np.load(root / "excluded_parent_rows.npy")
    packages = {r["source"] for r in json.loads((root / "decisions.json").read_text())}
    seen = set()
    for path in (OUT / "packages").glob("*.jsonl"):
        if path.stem not in packages:
            continue
        with path.open() as f:
            for r in map(json.loads, f):
                seen.add(
                    (
                        path.stem,
                        int(r["file"].split("-")[-1].split(".")[0]) * 2048 + r["index"],
                    )
                )
    for package in sorted(packages):
        rows = additions(0, package)
        keep = np.flatnonzero(~np.isin(rows, removed))
        pool = [int(i) for i in keep if (package, i) not in seen]
        for j in random.Random("dfm16-review-v3:" + package).sample(pool, 100):
            i = int(rows[j])
            yield package, i - int(removed.searchsorted(i))


if __name__ == "__main__":
    decode(DEST, draws(), "fresh-targets.jsonl")
