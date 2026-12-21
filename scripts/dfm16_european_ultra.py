"""Measure language shares before DFM16's final removals, by assistant draw."""

import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path("data/dfm16/ultradata-accepted-v1-20261130")
OUT = Path("reports/dfm16/european/ultradata.json")


def calc(p):
    q = ROOT / "tokenized" / p.relative_to(ROOT / "input")
    a, b = [np.load(q / (k + "_len.npy")).astype("int64") for k in ("inst", "resp")]
    with p.open("rb") as f:
        langs = [
            lang
            for line in f
            for lang in [line.split(b'"', 4)[3]] * line.count(b'"role": "assistant"')
        ]
    if len(langs) != len(a) or not set(langs) <= {b"en", b"zh"}:
        raise ValueError(p)
    mask = np.array(langs) == b"en"
    return Counter(
        {
            (lang, k): int(v)
            for lang, m in [("en", mask), ("zh", ~mask)]
            for k, v in zip(
                ["rows", "tokens", "response_tokens"],
                [m.sum(), (a + b)[m].sum(), b[m].sum()],
            )
        }
    )


if __name__ == "__main__":
    totals = Counter()
    with ThreadPoolExecutor(8) as pool:
        for part in pool.map(calc, (ROOT / "input").glob("*/*.jsonl")):
            totals.update(part)
    ref = json.loads((ROOT / "prepared.json").read_text())
    for k in ["rows", "tokens"]:
        assert sum(totals[l, k] for l in ("en", "zh")) == ref[k]
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.write_text(
        json.dumps(
            {
                l: {k: v for (lang, k), v in totals.items() if lang == l}
                for l in ("en", "zh")
            },
            indent=2,
        )
        + "\n"
    )
