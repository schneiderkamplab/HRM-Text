"""Reconcile independently recorded ratings against hidden strata and save an enforceable hold list."""

import math
from collections import Counter

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_ten.stories import ROOT

DIR = ROOT / "editorial"


def interval(k, n):
    z = 1.96
    middle = (k + z * z / 2) / (n + z * z)
    radius = z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return [round(max(0, middle - radius), 3), round(min(1, middle + radius), 3)]


def results():
    seen = set()
    stats = {}
    holds = {}
    for path in sorted(DIR.glob("*.txt")):
        r = path.stem
        key = DIR / f"key-{r}.jsonl"
        blind = DIR / f"blind-{r}.jsonl"
        counts = {}
        for i, (p, item, line) in enumerate(
            zip(rows(key), rows(blind), path.read_text().splitlines(), strict=True), 1
        ):
            rank, verdict, comment = line.split(" ", 2)
            if (
                int(rank) != i
                or p["id"] in seen
                or len(item) != 4
                or verdict not in ("pass", "borderline", "fail")
            ):
                raise ValueError((r, i))
            seen.add(p["id"])
            if verdict != "pass":
                holds[p["id"]] = [r, i, verdict, comment]
            k = p["language"] + "-" + p["status"]
            counts.setdefault(k, Counter())[verdict] += 1
        stats[r] = {
            "pins": {f.name: file_hash(f) for f in (path, key, blind)},
            "strata": {
                k: {
                    "counts": v,
                    "clean_wilson_95": interval(v["pass"], sum(v.values())),
                }
                for k, v in counts.items()
            },
        }
    return stats, holds


if __name__ == "__main__":
    stats, holds = results()
    immutable(
        DIR / ("results-" + "".join(stats) + ".json"), {"rounds": stats, "holds": holds}
    )
    for k, v in stats.items():
        print(k, v["strata"])
