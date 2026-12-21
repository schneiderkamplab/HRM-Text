"""Intersect physical warning spans with exact live prompt and answer spans across all epochs."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import file_hash, load
from scripts.dfm16_scale.backing import BASE, OUT
from scripts.dfm16_scale.inventory import arrays, sources
from scripts.dfm16_story_calibration import immutable, immutable_rows


def match(starts, lengths, offsets, width):
    i = offsets.searchsorted(starts)
    m = np.flatnonzero(i < len(offsets))
    return m[offsets[i[m]] + width <= starts[m] + lengths[m]]


def main():
    report = load(OUT / "backing.json")
    if report["trial"] != file_hash(BASE / "v13/trial-02/checked.json") or report[
        "leads"
    ] != file_hash(OUT / "leads.npy"):
        raise ValueError("input drift")
    leads = np.load(OUT / "leads.npy")
    marks = [
        (np.unique(leads[leads[:, 1] == kind, 0]).astype("u8"), n, kind)
        for kind, n in [(1, 1), (2, 128)]
    ]
    _data, ends = sources()
    result = {}
    totals = {}
    for e in range(3):
        fields = arrays(e)

        def block(start, fields=fields):
            views = [a[start : start + 1000000] for a in fields]
            flags = np.zeros(len(views[0]), np.uint8)
            for x, y, shift in [(0, 1, 2), (2, 3, 0)]:
                for offsets, width, kind in marks:
                    flags[match(views[x], views[y], offsets, width)] |= kind << shift
                if x == 2:
                    flags[views[y] <= 2] |= 16
            ix = np.flatnonzero(flags)
            return np.column_stack(
                [v[ix] for v in views] + [flags[ix], start + ix]
            ).astype("i8")

        counts = Counter()
        with ThreadPoolExecutor(12) as pool:
            for batch in pool.map(block, range(0, len(fields[0]), 1000000)):
                for a, b, x, y, mask, pos in batch.tolist():
                    counts[mask] += 1
                    k = (a, b, x, y)
                    if k not in result:
                        result[k] = {
                            "coord": list(k),
                            "mask": mask,
                            "epochs": [[], [], []],
                            "range": int(ends.searchsorted(x, side="right")),
                        }
                    result[k]["epochs"][e].append(pos)
        totals[str(e)] = {str(k): v for k, v in counts.items()}
        print(e, counts, len(result), flush=True)
    immutable_rows(OUT / "live.jsonl", result.values())
    immutable(
        OUT / "live.json",
        {
            "draws": totals,
            "unique": len(result),
            "sha256": file_hash(OUT / "live.jsonl"),
            "training_ready": False,
        },
    )


if __name__ == "__main__":
    main()
