"""Reconcile blind tool packets with source replay and the screened token patch."""

import argparse
from collections import Counter

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import replay
from scripts.dfm16_v12.pool import Q


def disposition(status, duplicate, exposure):
    if status != "supported":
        if duplicate is not None or exposure is not None:
            raise ValueError("held target in selection")
        return status
    if duplicate is None or duplicate:
        if exposure is not None:
            raise ValueError("held target in patch")
        return "history_hold" if duplicate is None else "duplicate"
    if exposure not in ("target", "history", "both", "unflagged"):
        raise ValueError("missing argument decision")
    return "retained" if exposure == "unflagged" else "argument_" + exposure


def check_span(record, coord, tokens):
    i, row, j, _, k, u, p, t, *_ = record
    start = int(coord[5])
    if (
        list(coord) != [k, i, u, row, j, start, len(p), len(t)]
        or start < 0
        or not p
        or not t
        or not np.array_equal(tokens[start : start + len(p) + len(t)], p + t)
    ):
        raise ValueError("screened replay mismatch")


def main(stage):
    root = Q / stage
    draw = load(root / "manual-draw.json")
    for kind in ("input", "key"):
        if file_hash(root / f"manual-{kind}.jsonl") != draw[kind + "_sha256"]:
            raise ValueError("sample drift")
    name = "patch-831258" if stage == "initial" else "patch-493980"
    final = root / "screened" / name
    data = np.load(final / "rows.npy", "r")
    tokens = np.load(final / "tokens.suffix.npy", "r")
    coords = {int(r[0]): r for r in data}
    screen = list(rows(root / "argument-screen.jsonl"))
    if len(coords) != len(data) or list(coords) != [r["id"] for r in screen]:
        raise ValueError("screen order")
    decisions = {}
    for k, group, status, _ in rows(root / "decisions.jsonl"):
        if k in decisions:
            raise ValueError("duplicate decision")
        decisions[k] = (group, status)
    unique = {}
    for k, duplicate in rows(root / "unique.jsonl"):
        if k in unique or type(duplicate) is not bool:
            raise ValueError("invalid uniqueness ledger")
        unique[k] = duplicate
    exposure = {}
    expected_screen = []
    for i, r in enumerate(rows(root / "argument-exposure.jsonl")):
        k = r["id"]
        if k in exposure or bool(r["flagged_prefixes"]) == (
            r["exposure"] == "unflagged"
        ):
            raise ValueError("invalid exposure ledger")
        exposure[k] = r["exposure"]
        if r["exposure"] == "unflagged":
            expected_screen.append({"patch_index": i, "id": k})
    if screen != expected_screen or list(exposure) != [
        k for k, dup in unique.items() if not dup
    ]:
        raise ValueError("patch index drift")
    reasons = {
        k: disposition(status, unique.get(k), exposure.get(k))
        for k, (_, status) in decisions.items()
    }
    if (
        not exposure.keys() <= unique.keys() <= decisions.keys()
        or {k for k, v in reasons.items() if v == "retained"} != coords.keys()
    ):
        raise ValueError("population")
    replay.init()
    audit = []
    counts = Counter()
    seen = set()
    for packet, key in zip(
        rows(root / "manual-input.jsonl"), rows(root / "manual-key.jsonl"), strict=True
    ):
        k = packet["id"]
        group, status = decisions[k]
        retained = k in exposure if stage == "initial" else k in coords
        expected = (
            "argument_" + exposure[k] if k in exposure and not retained else status
        )
        if (
            k in seen
            or key
            != {"id": k, "group": group, "reason": expected, "retained": retained}
            or packet["source"][3] != k
        ):
            raise ValueError("manual key")
        seen.add(k)
        counts[group + ("-accepted" if retained else "-held")] += 1
        record = replay.prep.prepare(
            [packet[f] for f in ("source", "messages", "tools", "bundles")]
        )
        if k in coords:
            check_span(record, coords[k], tokens)
        audit.append({"id": k, "group": group, "screened": reasons[k]})
    if counts != {k: v["drawn"] for k, v in draw["counts"].items()}:
        raise ValueError("sample coverage")
    path = root / "manual-screened-key.jsonl"
    immutable_rows(path, audit)
    report = {
        "training_ready": False,
        "population": Counter(reasons.values()),
        "sample": Counter(r["screened"] for r in audit),
        "hashes": {
            str(p.relative_to(root)): file_hash(p)
            for p in (
                path,
                root / "manual-draw.json",
                root / "decisions.jsonl",
                root / "unique.jsonl",
                root / "argument-exposure.jsonl",
                root / "argument-screen.jsonl",
                final / "rows.npy",
                final / "tokens.suffix.npy",
            )
        },
    }
    immutable(root / "manual-readback.json", report)
    print(report["population"], report["sample"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    main(parser.parse_args().stage)
