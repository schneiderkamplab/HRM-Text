"""Measure false acceptance on matched, deliberately corrupted follow-ups, outside the export."""

import asyncio
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_growth.draft import ROOT, w
from scripts.dfm16_growth.export import NAME
from scripts.dfm16_growth.stress import PROMPT
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v13 import verify
from scripts.dfm16_v13.expansion.collection import RUBRICS, batch

ERRORS = [
    ("husene", "bygningerne"),
    ("to fingre", "tre fingre"),
    ("hunden", "hvalpen"),
    ("forbi", "bag dig"),
    ("hos bageren", "i skolegården"),
    ("Det får vi ikke at vide.", "De hedder Knud og Erik."),
    ("piletræ", "æbletræ"),
    ("tegneserier", "bøger"),
    ("mel fra bageren", "sukker fra bageren"),
    ("bagfra", "forfra"),
    ("Fortælleren holder fast i sin bror.", "Broren holder fast i fortælleren."),
    ("tiny snap", "little snap"),
    ("the string", "the treaty and the string"),
    ("stay put", "float away"),
    ("gentleman", "man"),
    ("more corners", "fewer corners"),
    ("four beats", "three beats"),
    ("two people", "three people"),
    ("He doesn't say how long it took.", "He says it took four hours."),
    ("three brass keys", "four brass keys"),
    ("the night before", "that morning"),
]


def examples():
    path = ROOT / f"{NAME}-packets.jsonl"
    if (
        file_hash(path)
        != "c64736613d82b8e3978a49027dd70864a830bd65f090a22a3c1db3f7aa85a4af"
    ):
        raise ValueError("control sample drift")
    if file_hash(path) != load(ROOT / f"{NAME}-render.json")["packets_sha256"]:
        raise ValueError("input drift")
    data = []
    for p, (a, b) in zip(list(rows(path))[53:74], ERRORS, strict=True):
        if p["group"] != "story" or len(p["messages"]) != 4:
            raise ValueError("source")
        for changed in (False, True):
            r = deepcopy(p)
            t = r["messages"][-1]
            if t["content"].count(a) != 1:
                raise ValueError(a)
            if changed:
                t["content"] = t["content"].replace(a, b)
            r["id"] = digest(r["messages"])
            r["corrupt"] = changed
            data.append(r)
    return sorted(data, key=lambda p: p["id"])


async def main():
    data = examples()
    items = batch(data)
    w.exp.ROOT = ROOT
    w.exp.setup()
    prompts = {"probe-meaning": RUBRICS["meaning"], "probe-cause": PROMPT}
    await asyncio.gather(
        *(
            w.exp.run(tag, m, prompt, items)
            for tag, prompt in prompts.items()
            for m in w.MODELS
        )
    )
    pins = {}
    with patch.object(verify, "ROOT", ROOT):
        scores = {
            (tag, m): verify.verify_batch(tag, m, prompt, items, pins)
            for tag, prompt in prompts.items()
            for m in w.MODELS
        }
    results = Counter()
    misses = []
    for p in data:
        passed = all(v[p["id"], m] == "accept" for (_, m), v in scores.items())
        results[
            ("changed" if p["corrupt"] else "original")
            + ("-pass" if passed else "-flag")
        ] += 1
        if p["corrupt"] and passed:
            misses.append([p["language"], p["task"], p["family"]])
    immutable(
        ROOT / "calibration.json", {"counts": results, "misses": misses, "pins": pins}
    )
    print(results, [(l, t) for l, t, _ in misses])


if __name__ == "__main__":
    asyncio.run(main())
