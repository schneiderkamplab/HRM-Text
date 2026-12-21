"""Bind independent inspection notes to verified epoch draws, without editing v11."""

import csv
import io
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.retained import OUT
from scripts.dfm16_v12.retained_positions import sample


def reconcile(blind, keys, positions, notes):
    decisions = {}
    for note in notes:
        if set(note) != {"index", "sha256", "decision", "evidence"}:
            raise ValueError("unexpected note fields")
        i = int(note["index"])
        if (
            i in decisions
            or not 0 <= i < len(blind)
            or note["sha256"] != digest(blind[i])
            or note["decision"] not in ("clear", "defect", "uncertain")
            or not note["evidence"].strip()
        ):
            raise ValueError("invalid inspection")
        decisions[i] = note
    evidence = []
    seen = set()
    selected = sample(positions.values())
    for i, (packet, k, row) in enumerate(zip(blind, keys, selected, strict=True)):
        if k["id"] != row["id"]:
            raise ValueError("selection changed")
        if k["index"] != i or k["sha256"] != digest(packet) or k["id"] in seen:
            raise ValueError("packet identity")
        seen.add(k["id"])
        r = positions[k["id"]]
        if i in decisions:
            evidence.append(r | decisions[i])
    return {
        "training_ready": False,
        "pending": sorted(set(range(len(blind))) - decisions.keys()),
        "reviewed": evidence,
    }


def main():
    proof = OUT / "retained-map.json"
    manifest = load(proof)
    for name, h in (manifest["inputs"] | manifest["outputs"]).items():
        if file_hash(OUT / name) != h:
            raise ValueError("changed map")
    notes = Path(__file__).with_name("retained_inspection.tsv")
    note_hash = file_hash(notes)
    with io.StringIO(notes.read_text()) as stream:
        if file_hash(notes) != note_hash:
            raise ValueError("notes changed")
        result = reconcile(
            list(rows(OUT / "retained-blind.jsonl")),
            rows(OUT / "retained-key.jsonl"),
            {r["id"]: r for r in rows(OUT / "retained-positions.jsonl")},
            csv.DictReader(stream, delimiter="\t"),
        )
    result.update(map_sha256=file_hash(proof), notes_sha256=note_hash)
    immutable(OUT / f"retained-inspection-{note_hash[:16]}.json", result)
    print(len(result["reviewed"]), len(result["pending"]))


if __name__ == "__main__":
    main()
