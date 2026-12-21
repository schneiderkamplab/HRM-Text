"""Bind first-answer assessments separately from dependent edits and source votes."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.da_requests import REQUESTS, TRIAL
from scripts.dfm16_v12.story_danish_pilot import JUDGE, NAME, ROOT, WRITER, briefs


def bind(inputs, outputs, notes, writer=WRITER):
    seen = set()
    for r in outputs:
        k = r["id"]
        if k in seen or k not in inputs or r["model"] != writer or r["attempt"] != 1:
            raise ValueError("draft identity")
        seen.add(k)
        if r["decision"] and (r["finish"] != "stop" or r["raw"] != r["decision"]):
            raise ValueError("draft completion")
    if seen != inputs.keys():
        raise ValueError("missing draft")
    expected = {
        r["id"]: digest([*inputs[r["id"]], r["decision"]])
        for r in outputs
        if r["decision"] and inputs[r["id"]] is not None
    }
    decisions = {}
    for n in notes:
        k = n["id"]
        if (
            k in decisions
            or k not in expected
            or n["sha256"] != expected[k]
            or not n["evidence"].strip()
            or n["decision"] not in ("clear", "borderline", "defective")
        ):
            raise ValueError("draft note")
        decisions[k] = n["decision"]
    if expected.keys() != decisions.keys():
        raise ValueError("missing note")
    return decisions


def main():
    data = list(briefs())
    screen = ROOT / f"{NAME}-source-screen.jsonl"
    proof = load(ROOT / f"{NAME}-source-screen.json")
    for f, h in proof["hashes"].items():
        if (
            file_hash(Path(__file__).with_name(f) if f.endswith(".tsv") else ROOT / f)
            != h
        ):
            raise ValueError("source screen drift")
    eligible = {r["id"] for r in rows(screen) if not r["hold"]}
    translations = {
        r["id"]: r["decision"]
        for r in rows(ROOT / f"{NAME}-translation-{WRITER}.jsonl")
    }
    inputs = {
        p["id"]: [p, translations.get(p["id"], "")] if p["id"] in eligible else None
        for p in data
    }
    creative = [p for p in data if p["task"] == "creative"]
    paired = {p["id"]: [p, q] for p, q in zip(creative, REQUESTS, strict=True)}
    files = [screen, ROOT / f"{NAME}-source-screen.json"]
    results = []
    for stem, mod, items in [
        (NAME + "-first", "da_draft", inputs),
        (TRIAL, "da_requests", paired),
    ]:
        path = ROOT / f"{stem}-{WRITER}.jsonl"
        notes = Path(__file__).with_name(mod + ".tsv")
        files.extend([path, notes])
        with notes.open() as stream:
            results.append(
                bind(items, list(rows(path)), csv.DictReader(stream, delimiter="\t"))
            )
    baseline, authored = results
    packets = ROOT / f"{TRIAL}-packets.jsonl"
    judge = ROOT / f"{TRIAL}-{JUDGE}.jsonl"
    files.extend([packets, judge])
    checks = votes(judge, JUDGE, {p["id"] for p in rows(packets) if not p.get("hold")})
    report = {
        "request_judgment": Counter(
            authored.get(k, "missing") + "/" + checks.get(k, "held") for k in paired
        ),
        "training_ready": False,
        "first_answers": Counter(baseline.get(k, "missing") for k in eligible),
        "creative_pairs": Counter(
            baseline.get(k, "missing") + "/" + authored.get(k, "missing")
            for k in paired
        ),
        "hashes": {f.name: file_hash(f) for f in files},
    }
    immutable(ROOT / f"{TRIAL}-comparison.json", report)
    print(report["first_answers"], report["creative_pairs"])


if __name__ == "__main__":
    main()
