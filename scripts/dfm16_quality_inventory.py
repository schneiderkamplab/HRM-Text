"""Reconstruct the five DFM16 sampling stages in reverse order."""

import csv
import json
from pathlib import Path

import numpy as np

from scripts.dfm16_quality_exposure import DATA, OUT, RANGES


def inventory(epoch):
    root = DATA / "sampled_dfm16_silo_finnish_v1_20261208"
    expected = json.loads((root / "ready.json").read_text())["epochs"][epoch]
    rows = []
    while (root / "additions.json").exists():
        additions = json.loads((root / "additions.json").read_text())
        folder = root / f"epoch_{epoch}"
        positions = np.load(folder / "addition_positions.npy")
        rng = np.random.default_rng(16000 + epoch)
        lengths = np.load(folder / "resp_len.npy", mmap_mode="r")
        if not np.array_equal(
            positions, np.sort(rng.choice(len(lengths), len(positions), replace=False))
        ):
            raise ValueError(root)
        order = rng.permutation(len(positions))
        resp = np.empty_like(order)
        inst = np.empty_like(order)
        resp[order] = lengths[positions]
        inst[order] = np.load(folder / "inst_len.npy", mmap_mode="r")[positions]
        start = 0
        for item in additions:
            stop = start + item["sampled_rows"]
            supervised = int(resp[start:stop].sum())
            if supervised + inst[start:stop].sum() != item["sampled_tokens"]:
                raise ValueError(item)
            rows.append(
                [
                    root.name,
                    item["repo_id"],
                    item["sampled_rows"],
                    item["sampled_tokens"],
                    supervised,
                    item["repeat"],
                    item["eligible_rows"],
                ]
            )
            start = stop
        if start != len(order):
            raise ValueError(root)
        root = Path(json.loads((root / "ready.json").read_text())["base"])
    ranges = json.loads(RANGES.read_text())["ranges"]
    limits = np.array([r["end"] for r in ranges])
    folder = root / f"epoch_{epoch}"
    offsets, inst, resp = [
        np.load(folder / (k + ".npy"), mmap_mode="r")
        for k in ("resp_start", "inst_len", "resp_len")
    ]
    totals = np.zeros((len(limits), 3), dtype=np.int64)
    for i in range(0, len(offsets), 1000000):
        s = slice(i, i + 1000000)
        ids = limits.searchsorted(offsets[s], side="right")
        for j, weights in enumerate((None, inst[s] + resp[s], resp[s])):
            totals[:, j] += np.bincount(
                ids, weights=weights, minlength=len(limits)
            ).astype(np.int64)
    for r, counts in zip(ranges, totals):
        if counts[0]:
            rows.append([r["stage"], r["source"], *counts, None, None])
    for key, col in (("rows", 2), ("tokens", 3)):
        if sum(r[col] for r in rows) != expected[key]:
            raise ValueError(key)
    with (OUT / f"dfm16-{epoch}.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "stage",
                "response_source",
                "rows",
                "sampled_tokens",
                "response_tokens",
                "repeat",
                "eligible_rows",
            ]
        )
        writer.writerows(rows)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    for epoch in range(3):
        inventory(epoch)
