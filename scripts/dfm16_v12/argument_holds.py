"""Measure unsupported argument exposure in provisional recovery rows and histories."""

import argparse
from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.argument_evidence import Q, flags


def classify(messages, issues):
    last = len(messages) - 1
    if not messages or messages[last]["role"] != "assistant":
        raise ValueError("target")
    positions = sorted({v[0] for v in issues})
    if any(not 0 <= i <= last or messages[i]["role"] != "assistant" for i in positions):
        raise ValueError("flag position")
    return (
        ("both" if len(positions) > 1 else "target")
        if last in positions
        else ("history" if positions else "unflagged")
    )


def build(stage):
    root = Q / stage
    selected = root / "selected.jsonl"
    proof = load(root / "argument-review-v3.json")
    if proof["selected_sha256"] != file_hash(selected):
        raise ValueError("selected drift")
    ledger = root / "argument-review-v3.jsonl"
    recorded = {p["id"]: p["flags"] for p in rows(ledger)}
    if len(recorded) != proof["flagged"]:
        raise ValueError("flag coverage")
    patch = root / ("patch-831258" if stage == "initial" else "patch-493980")
    coords = np.load(patch / "rows.npy", "r")
    tokens = np.load(patch / "tokens.suffix.npy", "r")
    counts, labels, spans = Counter(), Counter(), Counter()
    decisions = []
    offset = 0
    for r, (k, dup) in zip(rows(selected), rows(root / "unique.jsonl"), strict=True):
        i, row, j, _, key, u, p, t, ms, tools = r
        if key != k:
            raise ValueError("duplicate ledger")
        if dup:
            continue
        if (
            coords[len(decisions)].tolist() != [k, i, u, row, j, offset, len(p), len(t)]
            or tokens[offset : offset + len(p) + len(t)].tolist() != p + t
        ):
            raise ValueError("patch identity")
        offset += len(p) + len(t)
        issues = list(flags(ms, tools, i not in (5532, 5533)))
        if issues != recorded.pop(k, []):
            raise ValueError("flag mismatch")
        kind = classify(ms, issues)
        starts = [
            digest([ms[: pos + 1], tools]) for pos in sorted({v[0] for v in issues})
        ]
        counts[kind] += 1
        labels[kind] += len(t)
        spans.update(starts)
        decisions.append({"id": k, "exposure": kind, "flagged_prefixes": starts})
    if (
        recorded
        or len(decisions) != len(coords)
        or offset != len(tokens)
        or len({r["id"] for r in decisions}) != len(coords)
    ):
        raise ValueError("coverage")
    out = root / "argument-exposure.jsonl"
    immutable_rows(out, decisions)
    result = {
        "training_ready": False,
        "rows": counts,
        "labels": labels,
        "distinct_prefixes": len(spans),
        "repeated_prefixes": sum(n > 1 for n in spans.values()),
        "hashes": {
            f.name: file_hash(f)
            for f in (
                out,
                ledger,
                selected,
                root / "unique.jsonl",
                patch / "rows.npy",
                patch / "tokens.suffix.npy",
            )
        },
    }
    immutable(root / "argument-exposure.json", result)
    proposal = root / "argument-screen.jsonl"
    immutable_rows(
        proposal,
        [
            {"patch_index": n, "id": r["id"]}
            for n, r in enumerate(decisions)
            if r["exposure"] == "unflagged"
        ],
    )
    immutable(
        root / "argument-screen.json",
        {
            "training_ready": False,
            "exposure_sha256": file_hash(root / "argument-exposure.json"),
            "proposal_sha256": file_hash(proposal),
            "rows": counts["unflagged"],
            "labels": labels["unflagged"],
        },
    )
    print(counts, labels, len(spans), result["repeated_prefixes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    build(parser.parse_args().stage)
