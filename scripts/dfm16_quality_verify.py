"""Read back every candidate index and verify omitted rows and backing identity."""

import itertools
import json
from hashlib import sha256

import numpy as np

from scripts.dfm16_quality_build import BASE, DEST, KEYS, decisions
from scripts.dfm16_quality_candidate import PREFIX
from scripts.dfm16_quality_exposure import OUT, RANGES


def verify(epoch):
    src = BASE / f"epoch_{epoch}"
    dest = DEST / src.name
    if not (DEST / "tokens.npy").samefile(BASE / "tokens.npy"):
        raise ValueError("Backing changed")
    ranges = [
        r
        for r in json.loads(RANGES.read_text())["ranges"]
        if r["source"].startswith(PREFIX)
    ]
    if len(ranges) != 6 or any(
        a["end"] != b["start"] for a, b in itertools.pairwise(ranges)
    ):
        raise ValueError("Unexpected quarantine intervals")
    left, right = ranges[0]["start"], ranges[-1]["end"]
    keys = (*KEYS, "category_id") if (src / "category_id.npy").exists() else KEYS
    parent, candidate = [
        [np.load(p / (k + ".npy"), "r") for k in keys] for p in (src, dest)
    ]
    records = decisions(epoch, parent)
    if records != json.loads((dest / "decisions.json").read_text()):
        raise ValueError("Decision drift")
    banned = {int(parent[2][r["row"]]) for r in records}
    ids = np.load(dest / "excluded_parent_rows.npy")
    if len(banned) != 32 or np.any(ids[1:] <= ids[:-1]):
        raise ValueError("Duplicate exclusions")
    offset = 0
    digest = sha256()
    for i in range(0, len(parent[0]), 1000000):
        batch = [v[i : i + 1000000] for v in parent]
        a, b, x, y = batch[:4]
        drop = ((a < right) & (a + b > left) & (b > 0)) | (
            (x < right) & (x + y > left) & (y > 0)
        )
        for token in banned:
            drop |= x == token
        lo, hi = ids.searchsorted([i, i + len(a)])
        if not np.array_equal(i + np.flatnonzero(drop), ids[lo:hi]):
            raise ValueError((epoch, i, "wrong rows"))
        stop = offset + len(a) - int(drop.sum())
        for values, out in zip(batch, candidate, strict=True):
            stored = out[offset:stop]
            if not np.array_equal(values[~drop], stored):
                raise ValueError((epoch, i, "content changed"))
            digest.update(stored)
        offset = stop
    if any(len(v) != offset for v in candidate) or offset + len(ids) != len(parent[0]):
        raise ValueError("Length mismatch")
    result = {
        "epoch": epoch,
        "rows": offset,
        "excluded": len(ids),
        "sha256_interleaved_parent_chunks": digest.hexdigest(),
    }
    (OUT / f"readback-{epoch}.json").write_text(json.dumps(result, indent=2))
    print(result, flush=True)


if __name__ == "__main__":
    for epoch in range(3):
        verify(epoch)
