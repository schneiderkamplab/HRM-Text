"""Reconcile current Silo and UltraData targets across the three frozen epochs."""

import csv

import numpy as np

from dfm12.io import file_hash
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.label_overlay import inputs
from scripts.dfm16_v12.retained import bounds
from scripts.dfm16_v12.seal import PATCH, TOOLS
from scripts.dfm16_v13.locate import BASE, arrays

DEST = BASE / "sampled_dfm16_v12"
OUT = BASE / "v13" / "numbers-02"
STAGES = ["sampled_dfm16_release_v1_20261205", "sampled_dfm16_silo_finnish_v1_20261208"]
PIN = "f19988106bc18bbbc2a4634e4434fbc8277317c9021eeb4ef2bd058d29f11c8d"


def main():
    OUT.mkdir(exist_ok=True)
    if file_hash(DEST / "validated.json") != PIN:
        raise ValueError("base")
    coords = Coordinates(DEST / "removal-intervals.npy")
    ranges = [
        (repo, int(lo), int(hi))
        for stage in STAGES
        for repo, (lo, hi) in bounds(stage, coords)
    ]
    print(ranges, flush=True)
    labels, _, _ = inputs("52a496111f7b42c3", "4b39d41fb06e8782")
    old = BASE / "sampled_dfm16_v11"
    cut = sum(
        len(np.load(old / f"tokens.{k}.npy", mmap_mode="r")) for k in ("base", "suffix")
    )
    cut += int(np.load(TOOLS / PATCH / "rows.npy")[:, 6:].sum())
    fixed = labels[:, 4] + labels[:, 5] + cut
    files = {}
    for e in range(3):
        data = arrays(12, e)
        x = data[2]
        with (DEST / f"epoch_{e}/inventory.csv").open() as f:
            inv = {r["response_source"]: r for r in csv.DictReader(f)}
        for j, (repo, lo, hi) in enumerate(ranges):
            repaired = fixed[(labels[:, 2] >= lo) & (labels[:, 2] < hi)]
            pieces = []
            for start in range(0, len(x), 8000000):
                part = x[start : start + 8000000]
                mask = (part >= lo) & (part < hi)
                suffix = np.flatnonzero(part >= cut)
                mask[suffix] = np.isin(part[suffix], repaired)
                pieces.append(start + np.flatnonzero(mask))
            pos = np.concatenate(pieces)
            pos = pos[x[pos].argsort()]
            key = np.column_stack([v[pos] for v in data]).astype(np.int64)
            if (
                len(key) != int(inv[repo]["rows"])
                or int(key[:, 3].sum()) != int(inv[repo]["response_tokens"])
                or np.any(np.diff(key[:, 2]) <= 0)
            ):
                raise ValueError((repo, len(key), inv[repo]))
            path = OUT / f"part-{j}.npy"
            if not e and not path.exists():
                np.save(path, key)
            if not np.array_equal(np.load(path, mmap_mode="r"), key):
                raise ValueError("different coverage")
            dest = OUT / f"part-{j}-epoch-{e}.npy"
            if not dest.exists():
                np.save(dest, pos)
            if not np.array_equal(np.load(dest, mmap_mode="r"), pos):
                raise ValueError("positions")
            for f in (path, dest):
                files[f.name] = file_hash(f)
            print(e, repo, len(key), len(repaired), flush=True)
    immutable(
        OUT / "index.json",
        {"base": PIN, "ranges": ranges, "files": files, "training_ready": False},
    )


if __name__ == "__main__":
    main()
