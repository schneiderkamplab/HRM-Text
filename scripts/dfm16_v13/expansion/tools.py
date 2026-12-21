"""Recover only screened, still held single exchange calculation histories."""

import json
from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.tool_math import expected
from scripts.dfm16_v13.expansion.writers import ROOT

PARENT = ROOT.parent / "v12"
COMBINED = PARENT / "quality/combined"
PATCH = "patch-493980"
SOURCE = COMBINED / "editorial-750-stubs12" / PATCH
LIVE = COMBINED / "reviewed-tools-01" / PATCH
OUT = ROOT / "tools-02"


def valid(c, r, tools):
    name = c["name"]
    args = c["arguments"]
    spec = [f["function"]["parameters"] for f in tools if f["function"]["name"] == name]
    if len(spec) != 1:
        return False
    s = spec[0]
    if set(s.get("required", [])) - args.keys() or args.keys() - s["properties"].keys():
        return False
    for k, v in args.items():
        field = s["properties"][k]
        types = {
            "integer": (int,),
            "number": (float, int),
            "boolean": (bool,),
            "string": (str,),
            "array": (list,),
        }
        if type(v) not in types.get(field.get("type"), ()):
            return False
        if isinstance(v, list) and not all(type(a) == int for a in v):
            return False
        if "enum" in field and v not in field["enum"]:
            return False
        if type(v) in (float, int) and not field.get("minimum", v) <= v <= field.get(
            "maximum", v
        ):
            return False
    result = r
    while isinstance(result, dict) and len(result) == 1:
        result = next(iter(result.values()))
    options = expected(name.split(".")[-1], args)
    if len(options) != 1:
        return False
    target = options[0]
    return (
        type(target) == type(result)
        or (type(target) in (float, int) and type(result) in (float, int))
    ) and target == result


def main():
    OUT.mkdir(exist_ok=True)
    full = np.load(SOURCE / "rows.npy")
    active = set(np.load(LIVE / "rows.npy")[:, 0])
    keep = set(full[:, 0]) - active
    if len(keep) != 117817:
        raise ValueError("parent")
    shortlist = []
    counts = Counter()
    for co, m, t, b in rows(PARENT / "orders.jsonl"):
        if co[3] not in keep:
            continue
        counts["matched"] += 1
        if co[2] != 4 or len(m) != 5 or len(b) != 1:
            continue
        calls, results = b[0]
        if len(calls) != len(results) or not calls:
            continue
        counts["shape"] += 1
        if not all(valid(c, r, t) for c, r in zip(calls, results, strict=True)):
            continue
        if [json.loads(line) for line in m[3]["content"].splitlines()] != results:
            raise ValueError("result")
        shortlist.append(
            {
                "id": co[3],
                "coord": co,
                "messages": m,
                "tools": t,
                "calls": calls,
                "results": results,
            }
        )
    shortlist.sort(key=lambda r: digest(r["id"]))
    print(counts, len(shortlist))
    immutable_rows(OUT / "pool.jsonl", shortlist)
    immutable_rows(
        OUT / "blind.jsonl",
        [
            {
                "request": r["messages"][1]["content"],
                "calls": r["calls"],
                "results": r["results"],
                "answer": r["messages"][4]["content"],
            }
            for r in shortlist
        ],
    )
    immutable(
        OUT / "pool.json",
        {
            "counts": counts,
            "passing": len(shortlist),
            "training_ready": False,
            "pins": {
                str(p): file_hash(p)
                for p in (
                    SOURCE / "rows.npy",
                    LIVE / "rows.npy",
                    PARENT / "orders.jsonl",
                    OUT / "pool.jsonl",
                    OUT / "blind.jsonl",
                )
            },
        },
    )


if __name__ == "__main__":
    main()
