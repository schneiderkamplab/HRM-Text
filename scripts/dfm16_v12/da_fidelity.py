"""Validate blind Danish translation notes before comparing against the other Gemma."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from audit_pipeline import review as contract
from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.story_danish_pilot import JUDGE, NAME, ROOT, WRITER, briefs
from scripts.dfm16_v12.story_pilot import TRANSLATE


def verify(originals, translations, notes):
    pairs = {}
    for v in translations:
        k = v["id"]
        if (
            k not in originals
            or k in pairs
            or v["model"] != WRITER
            or v["attempt"] != 1
        ):
            raise ValueError("translation identity")
        pairs[k] = v["decision"]
    results = {}
    for note in notes:
        k = note["id"]
        if (
            k in results
            or not pairs.get(k)
            or note["sha256"] != digest([originals[k], pairs[k]])
            or note["decision"] not in ("clear", "borderline", "defective")
            or not note["evidence"].strip()
        ):
            raise ValueError("translation note")
        results[k] = note["decision"]
    return pairs, results


def journal(originals):
    items = [(k, None, v) for k, v in originals.items()]
    stamp = hashlib.sha256(
        json.dumps([items, WRITER, TRANSLATE, contract.VERSION]).encode()
    ).hexdigest()
    return ROOT / "journal" / f"{WRITER}-{stamp[:12]}.jsonl"


def main():
    source = ROOT / f"{NAME}-briefs.jsonl"
    if list(rows(source)) != list(briefs()):
        raise ValueError("briefs")
    originals = {
        p["id"]: p["original"]
        for p in rows(source)
        if p["task"] in ("summary", "rewrite", "qa")
    }
    path = ROOT / f"{NAME}-translation-{WRITER}.jsonl"
    if not path.exists():
        path = journal(originals)
    notes = Path(__file__).with_suffix(".tsv")
    with notes.open() as stream:
        pairs, results = verify(
            originals, rows(path), csv.DictReader(stream, delimiter="\t")
        )
    print(len(pairs), Counter(results.values()))
    if len(originals) != 60 or pairs.keys() != originals.keys():
        print("awaiting translations")
        return
    valid = {k for k, v in pairs.items() if v}
    if valid != results.keys():
        print("pending", sorted(valid - results.keys()))
        return
    review = ROOT / f"{NAME}-fidelity-{JUDGE}.jsonl"
    if not review.exists():
        print("awaiting independent verdicts")
        return
    checks = votes(review, JUDGE, valid)
    report = {
        "training_ready": False,
        "missing": sorted(originals.keys() - valid),
        "counts": Counter(v + "/" + checks[k] for k, v in results.items()),
        "hashes": {f.name: file_hash(f) for f in (source, path, notes, review)},
    }
    immutable(ROOT / f"{NAME}-fidelity-inspection.json", report)
    print(report["counts"])


if __name__ == "__main__":
    main()
