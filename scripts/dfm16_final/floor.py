"""Recheck both sides of every final draw against physical cuts and extra DaLA holds."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dfm12.io import file_hash, load
from scripts.dfm16_final.overlap import BASE, FIELDS, ROOT, array
from scripts.dfm16_final.trial import DEST
from scripts.dfm16_qualify.select import Lookup
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v6.compact import policy
from scripts.dfm16_v6.finish import verify_floor
from scripts.dfm16_v6.verify import inverse, invert


def epoch(e, coords, strict, base, end):
    folder = DEST / f"epoch_{e}"
    rec = load(folder / "review.json")
    arrays = [array(folder, k) for k in FIELDS]
    checked = 0
    for start in range(0, rec["rows"], 1000000):
        for j in (0, 2):
            a, b = [v[start : start + 1000000] for v in arrays[j : j + 2]]
            if (
                np.any(a < 0)
                or np.any(a >= end)
                or np.any(b < 1)
                or np.any(b > 4097)
                or np.any(a + b > end)
                or np.any((a < base) & (a + b > base))
            ):
                raise ValueError("span")
            keep = a < base
            size = b[keep]
            orig = invert(a[keep], size, *coords)
            if len(strict.hits(orig, size)):
                raise ValueError("extra DaLA exclusion")
            checked += len(a)
    if checked != 2 * rec["rows"]:
        raise ValueError("coverage")
    return checked


def main():
    bounds = policy()
    verify_floor(bounds)
    path = BASE / "v6/strict.npy"
    if (
        file_hash(path)
        != "b4dbf6bcc4f10d4d44c50b5007e0e132db032e24cfbf21656483c263734bacfd"
        or not np.array_equal(bounds, array(DEST, "removal-intervals"))
    ):
        raise ValueError("floor")
    coords = inverse(bounds)
    strict = Lookup(np.load(path), 296681000000)
    n = len(array(DEST, "tokens.base"))
    end = n + len(array(DEST, "tokens.suffix"))
    with ThreadPoolExecutor(3) as pool:
        counts = list(pool.map(lambda e: epoch(e, coords, strict, n, end), range(3)))
    immutable(
        ROOT / "floor.json",
        {"spans": counts, "cuts": len(bounds), "strict": file_hash(path)},
    )
    print(counts)


if __name__ == "__main__":
    main()
