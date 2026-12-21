"""Reproduce the two editors' proposals and independent votes from saved journals."""

import json
import sys

from scripts.dfm16_quota import copyedit as c
from scripts.dfm16_quota import screen as s
from scripts.dfm16_v13 import verify


def drafts(lang):
    folder = c.ROOT / lang
    pairs = c.inputs(lang)
    if [list(pair) for pair in pairs] != s.read(folder / "inputs.jsonl"):
        raise ValueError("editorial input drift")
    verify.ROOT = folder / "write"
    pins = {}
    items = c.writer_batch(pairs)
    proposals = {}
    for model in c.g.MODELS:
        proposals.update(
            verify.verify_batch("vote", model, c.PROMPT[lang], items, pins, True)
        )
    if pins != json.loads((verify.ROOT / "pins.json").read_text()):
        raise ValueError("writer pins")
    unique = {}
    for p, _ in pairs:
        for model in c.g.MODELS:
            row = c.parse(p, proposals[p["id"], model], model)
            if row:
                unique.setdefault(row["id"], row)
    data = list(unique.values())
    if data != s.read(folder / "drafts.jsonl"):
        raise ValueError("proposal drift")
    return data


def survivors(lang):
    folder = c.ROOT / lang
    data = drafts(lang)
    checks = [s.old.build.verify_votes(*j) for j in s.jobs(folder, data, lang)]
    if len(checks) != 2:
        raise ValueError("missing axis")
    result = []
    for p in data:
        votes = [check[p["id"]] for check in checks]
        if s.old.build.eligible(p, votes) == "edited":
            result.append((p, votes))
    if [p for p, _ in result] != s.read(folder / "manual.jsonl"):
        raise ValueError("review queue drift")
    return result


if __name__ == "__main__":
    lang = sys.argv[1]
    if sys.argv[2:] == ["drafts"]:
        print(len(drafts(lang)))
    else:
        rows = survivors(lang)
        print(len(rows), len({p["parent"] for p, _ in rows}))
