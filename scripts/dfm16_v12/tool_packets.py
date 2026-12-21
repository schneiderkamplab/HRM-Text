"""Sample unique conversations from provisional or combined recovery decisions."""

import argparse
from collections import defaultdict

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.pool import Q, parent


def prepare(stage):
    root = Q / stage
    report = load(root / "receipt.json")
    retained = {k for k, dup in rows(root / "unique.jsonl") if not dup}
    if len(retained) != report["rows"]:
        raise ValueError("coverage")
    exposure = {}
    if stage == "combined":
        from scripts.dfm16_v12.argument_holds import build

        build(stage)
        exposure = {
            r["id"]: r["exposure"] for r in rows(root / "argument-exposure.jsonl")
        }
        if exposure.keys() != retained:
            raise ValueError("argument screen coverage")
        retained = {r["id"] for r in rows(root / "argument-screen.jsonl")}
    candidates = defaultdict(dict)
    decisions = {
        k: (cat, status) for k, cat, status, _ in rows(root / "decisions.jsonl")
    }
    paths = [parent / "bindings.jsonl"]
    if stage == "combined":
        paths.append(Q / "bindings.jsonl")
    for path in paths:
        for i, row, j, cat, k, *_ in rows(path):
            if k not in decisions or cat != decisions[k][0]:
                continue
            outcome = "accepted" if k in retained else "held"
            key = i, row
            group = candidates[cat, outcome]
            if key not in group or j > group[key][0]:
                group[key] = (j, k)
    selected = {}
    coverage = {}
    for (cat, outcome), group in sorted(candidates.items()):
        limit = 100 if outcome == "accepted" else 50
        chosen = sorted(
            group, key=lambda key: digest(["v12-tool-01", cat, outcome, key])
        )[:limit]
        coverage[f"{cat}-{outcome}"] = {"available": len(group), "drawn": len(chosen)}
        for key in chosen:
            j, k = group[key]
            selected[(*key, j)] = k
    packets = []
    labels = []
    for line in rows(parent / "orders.jsonl"):
        coords, messages, tools, bundles = line
        key = tuple(coords[:3])
        if key not in selected:
            continue
        k = selected.pop(key)
        if k != coords[3]:
            raise ValueError("source coordinates")
        packets.append(
            {
                "id": k,
                "source": coords,
                "messages": messages,
                "tools": tools,
                "bundles": bundles,
            }
        )
        labels.append(
            {
                "id": k,
                "retained": k in retained,
                "reason": "argument_" + exposure[k]
                if k in exposure and k not in retained
                else decisions[k][1],
                "group": decisions[k][0],
            }
        )
    if selected:
        raise ValueError("missing sources")
    immutable_rows(root / "manual-input.jsonl", packets)
    immutable_rows(root / "manual-key.jsonl", labels)
    immutable(
        root / "manual-draw.json",
        {
            "counts": coverage,
            "input_sha256": file_hash(root / "manual-input.jsonl"),
            "key_sha256": file_hash(root / "manual-key.jsonl"),
            "training_ready": False,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    prepare(parser.parse_args().stage)
