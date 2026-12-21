"""Differentiate repeated user requests from duplicated or inconsistent tool supervision."""

import argparse
from collections import Counter, defaultdict
from itertools import combinations

import numpy as np

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.pool import Q


def signature(record):
    ms = record[8]
    if not ms or ms[-1]["role"] != "assistant":
        raise ValueError("tool target")
    users = [m["content"] for m in ms if m["role"] == "user"]
    if not users:
        raise ValueError("user history")
    calls = []
    for m in ms:
        if m["role"] == "assistant":
            calls.append(
                digest(
                    [
                        m.get("content") or "",
                        [c["function"] for c in m.get("tool_calls") or []],
                    ]
                )
            )
    return digest(users), {
        "id": record[4],
        "source": record[:2],
        "calls": calls,
        "is_call": bool(ms[-1].get("tool_calls")),
        "prompt": digest(record[6]),
        "target": digest(record[7]),
    }


def relation(a, b):
    if a["prompt"] == b["prompt"]:
        return "duplicate" if a["target"] == b["target"] else "conflicting_targets"
    if a["is_call"] == b["is_call"]:
        if a["source"] == b["source"]:
            return "same_conversation"
        return "same_target" if a["target"] == b["target"] else "different_context"
    call, answer = (a, b) if a["is_call"] else (b, a)
    n = len(call["calls"])
    if n >= len(answer["calls"]):
        return "independent"
    if call["calls"] == answer["calls"][:n]:
        return "continuation"
    return "different_history"


def main(stage, editorial=None):
    from scripts.dfm16_v12 import trial_inputs

    root = Q / stage
    folder = root / trial_inputs.variant(stage, editorial is None, editorial)[0]
    if editorial:
        from scripts.dfm16_v12.editorial_inputs import verify

        verify(folder)
    patch = folder / ("patch-831258" if stage == "initial" else "patch-493980")
    indices = patch / "rows.npy"
    tokens = patch / "tokens.suffix.npy"
    loader = load(patch / "loader.json")
    source = root / "selected.jsonl"
    if (
        loader["indices_sha256"] != file_hash(indices)
        or loader["tokens_sha256"] != file_hash(tokens)
        or file_hash(source)
        != load(root / "argument-exposure.json")["hashes"][source.name]
    ):
        raise ValueError("patch drift")
    data = np.load(indices, "r")
    packed = np.load(tokens, "r")
    keep = {int(r[0]): r for r in data}
    groups = defaultdict(list)
    if len(keep) != len(data):
        raise ValueError("duplicate key")
    for record in rows(source):
        if record[4] in keep:
            coord = keep.pop(record[4])
            a, n, y = map(int, coord[5:])
            if (
                n != len(record[6])
                or y != len(record[7])
                or not np.array_equal(packed[a : a + n + y], record[6] + record[7])
            ):
                raise ValueError("token identity")
            key, entry = signature(record)
            groups[key].append(entry)
    if keep:
        raise ValueError("missing targets")
    findings = []
    counts = Counter()
    for key, group in groups.items():
        for a, b in combinations(group, 2):
            kind = relation(a, b)
            counts[kind] += 1
            findings.append({"users": key, "ids": [a["id"], b["id"]], "kind": kind})
    path = folder / "continuity.jsonl"
    immutable_rows(path, findings)
    report = {
        "training_ready": False,
        "rows": len(data),
        "unique_requests": len(groups),
        "pairs": counts,
        "sha256": {
            str(p.relative_to(root)): file_hash(p)
            for p in (indices, tokens, path, source)
        },
    }
    immutable(folder / "continuity.json", report)
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("initial", "combined"))
    parser.add_argument("--editorial")
    args = parser.parse_args()
    main(args.stage, args.editorial)
