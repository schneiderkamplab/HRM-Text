"""Bind matched editorial diagnostics without changing paired training eligibility."""

import argparse
import csv
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.residual import OUT
from scripts.dfm16_v12.residual_notes import reconcile


def main(name):
    proof = OUT / f"{name}-diagnostic.json"
    manifest = load(proof)
    if any(file_hash(OUT / f) != h for f, h in manifest["sha256"].items()):
        raise ValueError("diagnostic input drift")
    notes = Path(__file__).with_name(f"{name}_notes.tsv")
    packets = rows(OUT / f"{name}-diagnostic-blind.jsonl")
    keys = (r | {"group": name} for r in rows(OUT / f"{name}-diagnostic-key.jsonl"))
    with notes.open() as stream:
        result = reconcile(
            packets, keys, csv.DictReader(stream, delimiter="\t"), group=name
        )
    pairs = Counter(
        (r["family"], r["edit"], r["first"], r["votes"][0]) for r in result["reviewed"]
    )
    if len(pairs) != manifest["blind"] or any(
        n != 1 or pairs[a, b, c, "accept"] != pairs[a, b, c, "reject"]
        for (a, b, c, _), n in pairs.items()
    ):
        raise ValueError("matched controls")
    immutable(
        OUT / f"{name}-diagnostic-notes.json",
        result | {"notes": file_hash(notes), "parent": file_hash(proof)},
    )
    print(result["counts"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sample", choices=("rotated", "dala"))
    main(parser.parse_args().sample)
