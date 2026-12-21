"""Experimental DFM16 epoch-zero ablation, separate from the review build."""

import csv
import json
from hashlib import sha256

import numpy as np

from scripts.dfm16_quality_build import DEST
from scripts.dfm16_quality_exposure import OUT, RANGES, array


def reduce_majority(labels, seed):
    """Keep all minority targets and an equal sample of the majority."""
    counts = np.bincount(labels.astype(int), minlength=2)
    if min(counts) == 0:
        raise ValueError("Single-class input requires review")
    majority = np.flatnonzero(labels == int(counts.argmax()))
    return np.random.default_rng(seed).choice(
        majority, int(abs(counts[0] - counts[1])), replace=False
    )


def main():
    ranges = json.loads(RANGES.read_text())["ranges"]
    with (OUT / "dala-labels.csv").open() as f:
        expected = {
            r["source"]: (int(r["no"]), int(r["yes"]))
            for r in csv.DictReader(f)
            if r["source"].startswith("dfm13_")
        }
    limits = np.array([r["end"] for r in ranges])
    labels = [r["source"].split("__")[0] for r in ranges]
    selected = np.array([s in expected for s in labels] + [False])
    starts = array(DEST, "resp_start")
    lengths = array(DEST, "inst_len")
    tokens = np.load(DEST / "tokens.npy", "r")
    parts = []
    for i in range(0, len(starts), 2000000):
        ids = limits.searchsorted(starts[i : i + 2000000], side="right")
        parts.append(i + np.flatnonzero(selected[ids]))
    rows = np.concatenate(parts)
    offsets = starts[rows]
    order = np.argsort(offsets, kind="stable")
    rows, offsets = rows[order], offsets[order]
    left = 0
    removed = []
    results = {}
    for name in sorted(expected, key=labels.index):
        end = max(r["end"] for r, s in zip(ranges, labels, strict=True) if s == name)
        right = offsets.searchsorted(end)
        values = tokens[offsets[left:right]]
        no, yes = expected[name]
        if (int((values == 1904).sum()), int((values == 4443).sum())) != (
            no,
            yes,
        ) or len(values) != no + yes:
            raise ValueError(name)
        seed = int(sha256(("dfm16-balance-v1/" + name).encode()).hexdigest()[:16], 16)
        drop = rows[left:right][reduce_majority(values == 4443, seed)]
        results[name] = {
            "no": no,
            "yes": yes,
            "retained_per_class": min(no, yes),
            "held_out": len(drop),
        }
        removed.append(drop)
        left = right
    if left != len(rows):
        raise ValueError("Leftover labels")
    held = np.sort(np.concatenate(removed))
    np.save(OUT / "balance-held-out.npy", held)
    info = {
        "training_ready": False,
        "base": str(DEST),
        "epoch": 0,
        "source_results": results,
        "held_out": len(held),
        "response_tokens": 3 * len(held),
        "sampled_tokens": int(lengths[held].sum()) + 3 * len(held),
    }
    (OUT / "balance.json").write_text(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
