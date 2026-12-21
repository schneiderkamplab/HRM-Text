"""Balanced writer strata, unique family per sample, withheld identities."""

import random
import sys

from dfm12.io import rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_ten.ratings import DIR, ROOT


def draw(r, pools, n):
    rng = random.Random("masked-" + r)
    used = {p.get("family") for f in DIR.glob("key-*.jsonl") for p in rows(f)}
    selected = []
    for arm, data in pools.items():
        for m in ["gemma-4-31b", "gemma-4-26b-a4b"]:
            pool = [p for p in data if p["author"] == m and p["family"] not in used]
            if len(pool) < n:
                raise ValueError((arm, m, len(pool)))
            for p in rng.sample(pool, n):
                used.add(p["family"])
                selected.append((p, arm))
    rng.shuffle(selected)
    immutable_rows(
        DIR / f"key-{r}.jsonl",
        [
            {
                **{k: p[k] for k in ("id", "family", "author", "language", "task")},
                "status": arm,
            }
            for p, arm in selected
        ],
    )
    immutable_rows(
        DIR / f"blind-{r}.jsonl",
        [[m["content"] for m in p["messages"]] for p, arm in selected],
    )


if __name__ == "__main__":
    draw(
        sys.argv[1],
        {arm: list(rows(ROOT / arm / "passed.jsonl")) for arm in sys.argv[3:]},
        int(sys.argv[2]),
    )
