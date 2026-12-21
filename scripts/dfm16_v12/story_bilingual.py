"""Combine independently reviewed English and Danish development candidates."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.story_edition import baseline, english, package
from scripts.dfm16_v12.story_gate import collision_index, validate
from scripts.dfm16_v12.story_native import MODELS, NAME, ROOT, briefs

EDITION = "bilingual-screen-01"


def native():
    path = ROOT / (NAME + "-packets.jsonl")
    data = list(rows(path))
    expected = list(briefs())
    writer, judge = MODELS
    drafts = ROOT / (NAME + "-first.jsonl")
    for p, r, a in zip(expected, data, rows(drafts), strict=True):
        if a["model"] != writer or a["id"] != p["id"]:
            raise ValueError("identity")
        if not a["decision"]:
            p["hold"] = "incomplete"
        else:
            p["messages"] = [
                {"role": "user", "content": p["request"]},
                {"role": "assistant", "content": a["decision"]},
            ]
            if len(a["decision"].split()) > 100:
                p["hold"] = "length"
        if p != r:
            raise ValueError("packet drift")
    notes = Path(__file__).with_name("native_inspection.tsv")
    with notes.open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    manual = {NAME + f"-{int(r['index']):02}": r for r in entries}
    keys = {p["id"] for p in data}
    if (
        set(manual) != keys
        or len(keys) != len(entries)
        or any(
            not r["evidence"].strip()
            or r["decision"] not in ("clear", "borderline", "defective")
            for r in entries
        )
    ):
        raise ValueError("coverage")
    pins = {f.name: file_hash(f) for f in (path, drafts, notes)}
    checks = {}
    for kind, m in [("original", model) for model in MODELS] + [("by", judge)]:
        f = ROOT / f"{NAME}-{kind}-{m}.jsonl"
        checks[f.name] = votes(
            f,
            m,
            keys if kind == "original" else {r["id"] for r in data if "messages" in r},
        )
        pins[f.name] = file_hash(f)
    collisions = collision_index([p for p in data if "messages" in p])
    selected = []
    for p in data:
        k = p["id"]
        if (
            "hold" in p
            or k in collisions
            or manual[k]["decision"] != "clear"
            or any(v.get(k) != "accept" for v in checks.values())
        ):
            continue
        validate(p)
        selected.append(p)
    result = {
        "training_ready": False,
        "manual": manual,
        "checks": checks,
        "hashes": pins,
        "collisions": collisions,
        "selected": [p["id"] for p in selected],
    }
    print(Counter(r["decision"] for r in entries), result["selected"], flush=True)
    immutable(ROOT / (NAME + "-inspection.json"), result)
    return selected, result


if __name__ == "__main__":
    da, da_proof = native()
    en, en_proof = english()
    package(
        EDITION,
        baseline() + en + da,
        {
            "english": en_proof,
            "danish": da_proof,
            "parent_sha256": file_hash(ROOT / "candidates-02-receipt.json"),
        },
    )
