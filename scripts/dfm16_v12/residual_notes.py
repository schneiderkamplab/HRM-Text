"""Reconcile blind notes with corrected Gemma votes and v11 positions."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.residual import OUT


def reconcile(blind, keys, notes, group="fresh"):
    counts = Counter()
    evidence = []
    seen = set()
    for i, (packet, key, note) in enumerate(zip(blind, keys, notes, strict=True)):
        if (
            key["index"] != i
            or int(note["index"]) != i
            or key["sha256"] != digest(packet)
            or note["sha256"] != digest(packet)
            or key["id"] in seen
            or key["group"] != group
            or key["votes"] not in (["accept"] * 2, ["reject"] * 2)
            or note["decision"] not in ("clear", "defect", "uncertain")
            or not note["evidence"].strip()
        ):
            raise ValueError("invalid blind review")
        seen.add(key["id"])
        counts[key["votes"][0] + "/" + note["decision"]] += 1
        evidence.append(
            key | {"decision": note["decision"], "evidence": note["evidence"]}
        )
    return {"training_ready": False, "counts": counts, "reviewed": evidence}


def main():
    report = OUT / "diagnostic.json"
    proof = load(report)
    if any(file_hash(OUT / name) != sha for name, sha in proof["sha256"].items()):
        raise ValueError("diagnostic drift")
    path = Path(__file__).with_suffix(".tsv")
    with path.open() as stream:
        result = reconcile(
            rows(OUT / "diagnostic-blind.jsonl"),
            rows(OUT / "diagnostic-key.jsonl"),
            csv.DictReader(stream, delimiter="\t"),
        )
    if len(result["reviewed"]) != proof["count"]:
        raise ValueError("missing notes")
    immutable(
        OUT / "diagnostic-notes.json",
        result | {"parent": file_hash(report), "notes": file_hash(path)},
    )
    print(result["counts"])


if __name__ == "__main__":
    main()
