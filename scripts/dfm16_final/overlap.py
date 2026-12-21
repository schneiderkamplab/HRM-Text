"""Find passage reuse across the three sampled Faroese inventories."""

import re
from pathlib import Path

import ahocorasick
import numpy as np

from dfm12.io import file_hash, rows
from scripts.dfm16_scale.backing import BASE, array
from scripts.dfm16_scale.inventory import FIELDS, sources
from scripts.dfm16_scale.sentinel import text
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten.trial import DEST as PRIOR

ROOT = BASE / "final-01"
FO = BASE / "fo-editorial-01/final/edition-packets.jsonl"
PAR = Path("data/dfm16/faroese-parallel-v1")


def norm(s):
    return " ".join(s.casefold().split())


def patterns(data):
    ids = {p["source_id"]: p for p in data}
    found = set()
    keys = {}
    for path in sorted(PAR.glob("*/accepted.jsonl")):
        for r in rows(path):
            if r["id"] not in ids:
                continue
            p = ids[r["id"]]
            if p["source"] != r["provenance"] or p["source"]["split"] != "train":
                raise ValueError(r)
            found.add(r["id"])
            q, a = [m["content"] for m in r["messages"]]
            raw = q.split("\n\n", 1)[1] if p["source"]["synthetic"] else a
            for s in [raw, p["reference"]]:
                keys.setdefault(norm(s), set()).add(p["id"])
    if len(found) != len(data):
        raise ValueError(len(found))
    machine = ahocorasick.Automaton()
    for s, k in keys.items():
        machine.add_word(s, sorted(k))
    machine.make_automaton()
    return machine


def main():
    ROOT.mkdir(exist_ok=True)
    machine = patterns(list(rows(FO)))
    src, ends = sources()
    sel = np.array(
        [
            bool(
                re.search(
                    r"(?:^|[-_])fo(?:[-_.]|$)|faroese|sprotin", r["source"].lower()
                )
            )
            for r in src
        ]
        + [False]
    )
    decode = text()
    cache = {}
    summary = []
    for e in range(3):
        fs = [array(PRIOR / f"epoch_{e}", k) for k in FIELDS]
        hits = []
        n = 0
        for i in range(0, len(fs[2]), 2000000):
            x = fs[2][i : i + 2000000]
            for j in np.flatnonzero(sel[ends.searchsorted(x, side="right")]):
                c = tuple(int(a[i + j]) for a in fs)
                n += 1
                if c not in cache:
                    a, b, u, v = c
                    cache[c] = sorted(
                        {
                            k
                            for t in (decode(a, b), decode(u, v))
                            for _, keys in machine.iter(norm(t))
                            for k in keys
                        }
                    )
                if cache[c]:
                    owner = src[ends.searchsorted(c[2], side="right")]
                    hits.append(
                        {
                            "row": int(i + j),
                            "coord": list(c),
                            "stage": owner["stage"],
                            "source": owner["source"],
                            "matches": cache[c],
                        }
                    )
        immutable_rows(ROOT / f"overlap-{e}.jsonl", hits)
        summary.append({"scanned": n, "hits": len(hits)})
        print(summary[-1], flush=True)
    immutable(
        ROOT / "overlap.json",
        {
            "epochs": summary,
            "files": {
                str(p): file_hash(p)
                for p in [FO, *sorted(PAR.glob("*/accepted.jsonl"))]
            },
        },
    )


if __name__ == "__main__":
    main()
