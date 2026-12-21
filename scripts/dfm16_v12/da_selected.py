"""Combine independently reviewed first answers, keeping existing editorial families."""

import csv
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.da_requests import REQUESTS, TRIAL
from scripts.dfm16_v12.story_cast import cast
from scripts.dfm16_v12.story_danish_pilot import JUDGE, NAME, ROOT, WRITER, briefs
from scripts.dfm16_v12.story_edition import package
from scripts.dfm16_v12.story_editor import dialogue
from scripts.dfm16_v12.story_gate import validate


def main():
    report = ROOT / f"{NAME}-losses.json"
    comparison = ROOT / f"{TRIAL}-comparison.json"
    pins = load(report)["hashes"] | load(comparison)["hashes"]
    for name, value in pins.items():
        path = Path(__file__).with_name(name) if name.endswith(".tsv") else ROOT / name
        if file_hash(path) != value:
            raise ValueError(name)
    base = list(rows(ROOT / "bilingual-screen-08-packets.jsonl"))
    eligible = {r["id"] for r in rows(ROOT / f"{NAME}-losses.jsonl") if not r["hold"]}
    initial = [p for p in rows(ROOT / f"{NAME}-packets.jsonl") if p["id"] in eligible]
    with Path(__file__).with_name("da_requests.tsv").open() as stream:
        clear = {
            r["id"]
            for r in csv.DictReader(stream, delimiter="\t")
            if r["decision"] == "clear"
        }
    alternatives = list(rows(ROOT / f"{TRIAL}-packets.jsonl"))
    allowed = {
        r["id"] for r in rows(ROOT / f"{NAME}-source-screen.jsonl") if not r["hold"]
    }
    checks = votes(
        ROOT / f"{TRIAL}-{JUDGE}.jsonl",
        JUDGE,
        {p["id"] for p in alternatives if "hold" not in p},
    )
    direct = [
        p
        for p in alternatives
        if p["id"] in clear & allowed and checks.get(p["id"]) == "accept"
    ]
    raw = {r["id"]: r["decision"] for r in rows(ROOT / f"{TRIAL}-{WRITER}.jsonl")}
    expected = {
        p["id"]: (p, q)
        for p, q in zip(
            (p for p in briefs() if p["task"] == "creative"), REQUESTS, strict=True
        )
    }
    for p in direct:
        original, q = expected[p["id"]]
        original.update(direction=q, source="", messages=dialogue(q, raw[p["id"]], []))
        if original != p:
            raise ValueError("direct packet drift")
    candidates = initial + direct
    names = cast(base + candidates)
    held = {k for group in names.values() for k in group}
    selected = [p for p in candidates if p["id"] not in held]
    for p in selected:
        validate(p)
    if cast(base + selected):
        raise ValueError("cast")
    package(
        "bilingual-screen-09",
        base + selected,
        {
            "pins": pins,
            "losses": file_hash(report),
            "comparison": file_hash(comparison),
            "recurring": names,
            "selected": [p["id"] for p in selected],
        },
    )


if __name__ == "__main__":
    main()
