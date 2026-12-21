"""Expand raw hits to whole source examples before projecting onto sampled rows."""

import json
import sqlite3
from functools import lru_cache
from pathlib import Path

import numpy as np

from scripts.dfm15_audit.manifest import RANGES, digest
from scripts.dfm15_audit.removal_impact import AUDIT, merge
from scripts.dfm16_qualify.resolve import Q
from scripts.dfm16_v5.build import DEST


def raw():
    db = sqlite3.connect(
        (AUDIT / "evidence.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    near = list(
        db.execute(
            """select distinct s.start,s.stop from field f join item i on f.item_id=i.id cross join occurrence o indexed by occurrence_group on o.group_id=f.group_id join span s on s.id=o.span_id where i.task in ('humaneval','humaneval_plus') and o.method='near'"""
        )
    )
    if not near:
        raise ValueError("missing near spans")
    hle = AUDIT / "hle-text-only"
    ids = json.loads((hle / "edition.json").read_text())["query_ids"]
    hits = [
        (p, p + b - a)
        for i, a, b, p in np.loadtxt(hle / "candidate-spans.tsv", dtype=int)
        if b - a >= 48 and ids[i] == "6720e064a9e1d1cc990cc8e0"
    ]
    if not hits:
        raise ValueError("missing HLE spans")
    hits.extend(np.loadtxt(hle / "normalized-spans.tsv", dtype=int, ndmin=2)[:, 1:])
    refresh = [
        (r["offset"], r["offset"] + 1)
        for r in json.loads(Path("data/dfm16/dala-v2-holdout/result.json").read_text())[
            "hits"
        ]
    ]
    return {
        "humaneval": near,
        "hle": hits,
        "refresh": refresh,
        "additions": np.loadtxt(Q / "base.tsv", dtype=int, ndmin=2)[:, 1:],
    }


def expand(spans):
    tokens = np.load(DEST / "tokens.base.npy", "r")
    bos = 2  # Gemma 4 <bos>
    limits = np.array(
        [0, *[r["end"] for r in json.loads(RANGES.read_text())["ranges"]], len(tokens)]
    )
    block = 8192

    @lru_cache(maxsize=4096)
    def boundaries(k):
        return k * block + np.flatnonzero(tokens[k * block : (k + 1) * block] == bos)

    for a, b in sorted(map(tuple, spans)):
        if not 0 <= a < b <= len(tokens):
            raise ValueError((a, b))
        lo = limits[limits.searchsorted(a, "right") - 1]
        hi = limits[limits.searchsorted(b)]
        k = a // block
        while True:
            v = boundaries(k)
            j = v.searchsorted(a, "right")
            if j or k * block <= lo:
                left = max(lo, v[j - 1]) if j else lo
                break
            k -= 1
        k = b // block
        while True:
            v = boundaries(k)
            j = v.searchsorted(b)
            if j < len(v) or (k + 1) * block >= hi:
                right = min(hi, v[j]) if j < len(v) else hi
                break
            k += 1
        yield left, right


def main():
    if (
        digest(Q / "inherited.npy")
        != json.loads((AUDIT / "superseded-combined20-receipt.json").read_text())[
            "intervals_sha256"
        ]
    ):
        raise ValueError("inherited")
    groups = raw()
    print({k: len(v) for k, v in groups.items()}, flush=True)
    for k, v in groups.items():
        np.save(Q / (k + "-bounds.npy"), merge(list(expand(v))))
        print(k, "complete", flush=True)


def finalize():
    if not (Q / "supplement.json").exists() or not (Q / "prefix.json").exists():
        raise ValueError("unfinished scans")
    for p in ["suffix.tsv", "supplement-suffix.tsv"]:
        if (Q / p).stat().st_size:
            raise ValueError("suffix review required")
    extra = np.loadtxt(Q / "supplement-base.tsv", dtype=int, ndmin=2)
    bounds = merge(
        [
            *np.load(Q / "inherited.npy").tolist(),
            *expand(extra),
            *[
                r
                for k in ["humaneval", "hle", "refresh", "additions"]
                for r in np.load(Q / (k + "-bounds.npy")).tolist()
            ],
        ]
    )
    np.save(Q / "bounds.npy", bounds)
    print(len(bounds), flush=True)


if __name__ == "__main__":
    main()
