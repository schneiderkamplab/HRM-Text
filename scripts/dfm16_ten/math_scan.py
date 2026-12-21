"""Stratified sampling of mathematical source ranges outside the earlier two-source sweep."""

import multiprocessing as mp
import re
from collections import Counter

import numpy as np

from dfm12.io import digest
from scripts.dfm16_scale import inventory, sentinel
from scripts.dfm16_scale.inventory import arrays, sources
from scripts.dfm16_scale.patch import DEST
from scripts.dfm16_scale.sentinel import equations, text
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten.stories import ROOT as OUT


def process(chunk):
    counts = Counter()
    findings = []
    for row in chunk.tolist():
        a, b, x, y, j, pos = row
        s = decode(x, y)
        flags, issues = equations.inspect(s, False, lambda a=a, b=b: decode(a, b))
        counts["checked"] += int(bool(flags))
        counts["rows"] += 1
        counts.update(flags)
        if issues:
            q = decode(a, b)
            findings.append(
                {
                    "row": pos,
                    "coord": [a, b, x, y],
                    "range": j,
                    "stage": data[j]["stage"],
                    "source": data[j]["source"],
                    "sha": digest([q, s]),
                    "issues": issues,
                    "question": q[-750:],
                    "answer": s[-700:],
                }
            )
    return counts, findings


def main():
    global decode, data
    inventory.T = sentinel.T = DEST
    decode = text()
    data, ends = sources()
    fields = arrays(0)
    eligible = np.asarray(
        [
            bool(
                re.search(
                    r"math|arith|numina|reasoning|open.?thought|gsm8|finqa|acereason",
                    r["source"],
                    re.IGNORECASE,
                )
            )
            for r in data
        ]
        + [False]
    )
    indices = []
    for i in range(0, len(fields[0]), 4000000):
        j = ends.searchsorted(fields[2][i : i + 4000000], side="right")
        keep = np.flatnonzero(eligible[j])
        indices.append(np.column_stack([j[keep], i + keep]).astype("i4"))
    data_rows = np.concatenate(indices)
    data_rows = data_rows[data_rows[:, 0].argsort(kind="stable")]
    offsets = np.r_[0, np.bincount(data_rows[:, 0], minlength=len(data)).cumsum()]
    parts = []
    plan = []
    for j in np.flatnonzero(eligible):
        active = data_rows[offsets[j] : offsets[j + 1]]
        if not len(active):
            continue
        n = min(len(active), max(512, min(200000, len(active) // 10)))
        ix = np.random.default_rng(30361217 + int(j)).choice(
            len(active), n, replace=False
        )
        parts.append(active[ix])
        plan.append(
            {
                "range": int(j),
                "stage": data[j]["stage"],
                "draws": len(active),
                "sample": n,
            }
        )
    selected = np.concatenate(parts)
    a = np.column_stack([*[v[selected[:, 1]] for v in fields], selected]).astype("i8")
    a = a[a[:, 2].argsort()]
    print(len(a), len(data_rows), len(plan), flush=True)
    total = Counter()
    results = []
    with mp.get_context("fork").Pool(32) as pool:
        for counts, findings in pool.imap(
            process, [a[i : i + 2000] for i in range(0, len(a), 2000)]
        ):
            total.update(counts)
            results.extend(findings)
    immutable_rows(OUT / "math-sample.jsonl", results)
    immutable(
        OUT / "math-sample.json", {"counts": total, "leads": len(results), "plan": plan}
    )
    print(total, len(results))


if __name__ == "__main__":
    main()
