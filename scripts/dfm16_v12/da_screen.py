"""Preserve all first attempts and hold nonclear Danish adaptations before selection."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.da_fidelity import verify
from scripts.dfm16_v12.story_danish_pilot import (
    JUDGE,
    MODELS,
    NAME,
    ROOT,
    WRITER,
    briefs,
)


def reasons(key, original, manual, fidelity, grounded):
    result = []
    if any(v[key] != "accept" for v in original):
        result.append("original")
    if grounded:
        if manual.get(key) != "clear":
            result.append("editorial")
        if fidelity.get(key) != "accept":
            result.append("fidelity")
    return result


def main():
    data = list(briefs())
    source = ROOT / f"{NAME}-briefs.jsonl"
    if list(rows(source)) != data or len({p["id"] for p in data}) != 100:
        raise ValueError("briefs")
    keys = {p["id"] for p in data}
    originals = {
        p["id"]: p["original"]
        for p in data
        if p["task"] in ("summary", "rewrite", "qa")
    }
    path = ROOT / f"{NAME}-translation-{WRITER}.jsonl"
    notes = Path(__file__).with_name("da_fidelity.tsv")
    judge = ROOT / f"{NAME}-fidelity-{JUDGE}.jsonl"
    proof = load(ROOT / f"{NAME}-fidelity-inspection.json")
    if proof["hashes"] != {f.name: file_hash(f) for f in (source, path, notes, judge)}:
        raise ValueError("fidelity drift")
    with notes.open() as stream:
        pairs, manual = verify(
            originals, rows(path), csv.DictReader(stream, delimiter="\t")
        )
    if pairs.keys() != originals.keys() or manual.keys() != {
        k for k, v in pairs.items() if v
    }:
        raise ValueError("coverage")
    fidelity = votes(judge, JUDGE, manual.keys())
    files = [ROOT / f"{NAME}-original-{m}.jsonl" for m in MODELS]
    original = [votes(f, m, keys) for f, m in zip(files, MODELS, strict=True)]
    ledger = []
    for p in data:
        k = p["id"]
        ledger.append(
            {
                "id": k,
                "task": p["task"],
                "hold": reasons(k, original, manual, fidelity, k in originals),
            }
        )
    out = ROOT / f"{NAME}-source-screen.jsonl"
    immutable_rows(out, ledger)
    counts = Counter(p["task"] for p in ledger if not p["hold"])
    immutable(
        ROOT / f"{NAME}-source-screen.json",
        {
            "training_ready": False,
            "eligible_for_dialogue_review": counts,
            "hashes": proof["hashes"] | {f.name: file_hash(f) for f in [out, *files]},
        },
    )
    print(counts)


if __name__ == "__main__":
    main()
