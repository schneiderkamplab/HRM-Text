"""Cross-check synthetic inventory deltas by language and task without range lookup."""

import csv
from collections import defaultdict

from dfm12.io import file_hash, load, rows
from scripts.dfm16_v12.retained import BASE, OUT


def expected(proof):
    manifest = OUT / "residual-holds-01.json"
    if file_hash(manifest) != proof["residual_sha256"]:
        raise ValueError("residual identity")
    meta = load(manifest)
    notes = OUT / "diagnostic-notes.json"
    math = OUT / "math-output-01.jsonl"
    holds = OUT / "residual-holds-01.jsonl"
    if any(
        file_hash(p) != meta[k]
        for p, k in [(notes, "inspection"), (math, "math"), (holds, "sha256")]
    ):
        raise ValueError("changed residual data")
    groups = {r["id"]: (r["language"], "math-code") for r in rows(math)}
    for r in load(notes)["reviewed"]:
        group = (r["language"], r["task"])
        if groups.setdefault(r["id"], group) != group:
            raise ValueError("ambiguous task")
    selected = {}
    for r in rows(holds):
        coord = tuple(r["coord"])
        if selected.setdefault(coord, r["id"]) != r["id"]:
            raise ValueError("conflicting ownership")
    if len(selected) != meta["distinct"] or selected.keys() != {
        tuple(r["coord"])
        for r in proof["targets"]
        if set(r["reasons"]) & {"raw_duplicate", "english_draft", "residual_inspection"}
    }:
        raise ValueError("residual coverage")
    totals = defaultdict(lambda: [0, 0, 0])
    for (_, b, _, y), key in selected.items():
        language, task = groups[key]
        delta = totals[
            f"dfm12-multilingual-synthetic-{language}__train-{task}.jsonl.gz"
        ]
        delta[0] += 1
        delta[1] += b + y
        delta[2] += y
    return dict(totals)


def inventory(path):
    result = {}
    with path.open() as stream:
        for r in csv.DictReader(stream):
            name = r["response_source"]
            if not name.startswith("dfm12-multilingual-synthetic-"):
                continue
            if r["stage"] != "dfm12" or name in result:
                raise ValueError("invalid inventory source")
            result[name] = [
                int(r[k]) for k in ("rows", "sampled_tokens", "response_tokens")
            ]
    return result


def verify(path, proof):
    changes = expected(proof)
    for e in range(3):
        file = f"epoch_{e}/inventory.csv"
        before = inventory(BASE / file)
        after = inventory(path / file)
        if (
            len(before) != 114
            or before.keys() != after.keys()
            or not changes.keys() <= before.keys()
        ):
            raise ValueError("synthetic sources")
        for key, prior in before.items():
            delta = [a - b for a, b in zip(prior, after[key], strict=True)]
            if delta != changes.get(key, [0, 0, 0]):
                raise ValueError(f"synthetic inventory drift {e} {key} {delta}")
    return changes
