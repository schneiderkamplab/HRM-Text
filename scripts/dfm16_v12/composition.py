"""Count exposure and exact coordinate coverage. A unique target is a prompt/response span pair."""

import argparse
from pathlib import Path

import numpy as np

from scripts.dfm15_audit.manifest import CORPUS
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6.compact import FLOOR, load
from scripts.dfm16_v12.unique import OUT, Q


def summarize(path, epoch):
    folder = path / f"epoch_{epoch}"
    a, n, x, y = (
        load(folder, k) for k in ("inst_start", "inst_len", "resp_start", "resp_len")
    )
    if len({len(v) for v in (a, n, x, y)}) != 1:
        raise ValueError("coverage")
    # Sort by response start first. Only repeated offsets need full tuple comparison.
    order = np.argsort(x, kind="stable")
    offsets = x[order]
    left = np.flatnonzero(offsets[1:] == offsets[:-1])
    ids = order[np.union1d(left, left + 1)]
    del offsets, order
    duplicated = np.column_stack([v[ids] for v in (a, n, x, y)])
    unique = len(x) - len(ids) + len(np.unique(duplicated, axis=0))
    labels = int(y.sum(dtype=np.uint64))
    total = labels + int(n.sum(dtype=np.uint64))
    return {
        "rows": len(x),
        "unique_coordinates": unique,
        "tokens": total,
        "supervised": labels,
        "density": labels / total,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--sample",
        type=Path,
        default=OUT.parent / "sampled_dfm16_v12_initial_rehearsal",
    )
    sample = parser.parse_args().sample
    for path in (CORPUS, FLOOR, OUT, sample):
        for epoch in range(3):
            result = summarize(path, epoch)
            print(path, epoch, result, flush=True)
            immutable(Q / "composition" / f"{path.name}-{epoch}.json", result)


if __name__ == "__main__":
    main()
