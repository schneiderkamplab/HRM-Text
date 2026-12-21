"""Reapply the complete scale ledger and new holds to the common immutable v13 parent."""

import sys

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_scale import readback
from scripts.dfm16_scale import trial as base
from scripts.dfm16_scale.inventory import FIELDS
from scripts.dfm16_scale.patch import T, array
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_ten.edition import FOLDER, ROOT

AUDIT = ROOT.parent / "ten-trial-01"
DEST = ROOT.parent / "sampled_dfm16_ten_trial01"
LEDGER = ROOT / "holds.jsonl"
original = base.removal


def positions(e, holds):
    folder = T / f"epoch_{e}"
    a, b, x, y = [array(folder, k) for k in FIELDS]
    targets = np.array(sorted({c[2] for c in holds}), dtype=x.dtype)
    for i in range(0, len(x), 4000000):
        batch = x[i : i + 4000000]
        j = targets.searchsorted(batch)
        for k in np.flatnonzero(targets[np.minimum(j, len(targets) - 1)] == batch):
            r = i + k
            coord = tuple(int(z[r]) for z in [a, b, x, y])
            if coord in holds:
                yield int(r), holds[coord]


def removal(e):
    removed, data = original(e)
    by = {(r[0], r[1]): r for r in data[1:]}
    holds = {tuple(p["coord"]): p for p in rows(LEDGER)}
    extra = []
    seen = set()
    for i, p in positions(e, holds):
        extra.append(i)
        seen.add(tuple(p["coord"]))
        record = by[p["stage"], p["source"]]
        _, b, _, y = p["coord"]
        for j, n in enumerate([1, b + y, y], 2):
            record[j] = str(int(record[j]) - n)
            if int(record[j]) < 0:
                raise ValueError(record)
    if e == 0 and set(holds) != seen:
        raise ValueError("missing rows")
    result = np.sort(np.r_[removed, np.array(extra, dtype="i8")])
    if (
        np.any(np.diff(result) <= 0)
        or np.intersect1d(array(T / f"epoch_{e}", "insertions")[:, 0], result).size
    ):
        raise ValueError("overlap")
    immutable(
        ROOT / f"withdrawals-{e}.json",
        {"ledger": file_hash(LEDGER), "draws": len(extra), "distinct": len(seen)},
    )
    return result, data


def main():
    if file_hash(LEDGER) != load(ROOT / "changes.json")["ledger"]:
        raise ValueError("ledger")
    for module in (base, readback):
        module.AUDIT = AUDIT
        module.DEST = DEST
        module.FOLDER = FOLDER
        module.removal = removal
    if "check" not in sys.argv:
        base.main()
    readback.main()


if __name__ == "__main__":
    main()
