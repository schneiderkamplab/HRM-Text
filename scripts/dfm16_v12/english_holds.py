"""Rebind editorial language failures to all epochs, independent of model votes."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.silo_labels import OUT
from scripts.dfm16_v12.story_pilot import MODELS

NOTES = Path(__file__).with_suffix(".tsv")


def verified(data, notes):
    index = {p["id"]: p for p in data}
    if len(index) != len(data):
        raise ValueError("duplicate translation")
    held = {}
    for n in notes:
        k = n["id"]
        if (
            k not in index
            or k in held
            or digest(index[k]) != n["sha256"]
            or not n["evidence"].strip()
        ):
            raise ValueError("editorial note")
        held[k] = index[k]
    return held


def proposals(decode):
    with NOTES.open() as f:
        held = verified(
            list(rows(OUT / "silo-english-visible.jsonl")),
            csv.DictReader(f, delimiter="\t"),
        )
    found = []
    for r in rows(OUT / "silo-english-01.jsonl"):
        k = digest(r["coord"])
        if k not in held:
            continue
        a, b, x, y = r["coord"]
        prompt = decode(a, b).split("<|turn>user", 1)[1].split("<turn|>", 1)[0].strip()
        answer = (
            decode(x, y).rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
        )
        if held[k] != {"id": k, "prompt": prompt, "answer": answer}:
            raise ValueError("translation drift")
        found.append(r | {"status": "english_inspection"})
    if len(found) != 3 * len(held) or any(
        {digest(r["coord"]) for r in found if r["epoch"] == e} != held.keys()
        for e in range(3)
    ):
        raise ValueError("translation coverage")
    return found


def main():
    source = OUT / "silo-english-visible.jsonl"
    data = list(rows(source))
    with NOTES.open() as f:
        held = verified(data, csv.DictReader(f, delimiter="\t"))
    paths = [OUT / f"silo-english-review-01-{m}.jsonl" for m in MODELS]
    a, b = [
        votes(p, m, {r["id"] for r in data}) for p, m in zip(paths, MODELS, strict=True)
    ]
    counts = Counter(a[k] + "/" + b[k] for k in held)
    immutable(
        OUT / f"english-holds-{file_hash(NOTES)[:16]}.json",
        {
            "training_ready": False,
            "held": len(held),
            "votes": counts,
            "hashes": {f.name: file_hash(f) for f in [source, NOTES, *paths]},
        },
    )
    print(counts)


if __name__ == "__main__":
    main()
