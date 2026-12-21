"""Reconcile typed JSON keys and count aggregation before proposing holds."""

import json
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.tool_collections import ROOT


def alternative(target, name, args, actual):
    if name == "count_occurrences":
        values = args["lst"]
        numeric_keys = {str(n) for n in values if type(n) is int}
        if (
            len(set(values)) != len(set(map(str, values)))
            and dict(
                Counter(
                    json.dumps(x)
                    if isinstance(x, str) and x in numeric_keys
                    else str(x)
                    for x in values
                )
            )
            == actual
        ):
            return "typed_keys"
    # The inspected user asks to aggregate two word frequency maps.
    if (
        name == "merge_dictionaries"
        and target == 74381504
        and dict(Counter(args["dict1"]) + Counter(args["dict2"])) == actual
    ):
        return "word_totals"
    return "hold"


def main():
    folder = ROOT / "delivery-screened-01"
    report = folder / "collections-01.json"
    proof = load(report)
    if (
        any(file_hash(Path(f)) != h for f, h in proof["pins"].items())
        or file_hash(report.with_suffix(".jsonl")) != proof["findings"]
    ):
        raise ValueError("input drift")
    decisions = []
    for r in rows(report.with_suffix(".jsonl")):
        outcomes = [
            alternative(r["id"], name, a, y) for _, _, name, a, y, _ in r["issues"]
        ]
        decisions.append(
            {"id": r["id"], "outcomes": outcomes, "hold": "hold" in outcomes}
        )
    if (
        len({r["id"] for r in decisions}) != len(decisions)
        or len(decisions) != proof["targets"]
    ):
        raise ValueError("coverage")
    path = folder / "collections-review-01.jsonl"
    immutable_rows(path, decisions)
    counts = Counter(x for d in decisions for x in d["outcomes"])
    held = sum(r["hold"] for r in decisions)
    immutable(
        path.with_suffix(".json"),
        {
            "training_ready": False,
            "held": held,
            "counts": counts,
            "report": file_hash(report),
            "decisions": file_hash(path),
        },
    )
    print(held, counts)


if __name__ == "__main__":
    main()
