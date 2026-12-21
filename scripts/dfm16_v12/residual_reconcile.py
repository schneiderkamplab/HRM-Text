"""Resolve v5 format-only edits by exact prompt tokens and unchanged response identity."""

import asyncio
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from audit_pipeline import runtime
from dfm12.io import file_hash, load, rows
from scripts import dfm16_quality_judges as judges
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_qualify.scan import TOKENIZER
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v5.formatting import trim
from scripts.dfm16_v12.residual import D
from scripts.dfm16_v12.residual_positions import BASE, FIELDS, OUT, ROOT, project
from scripts.dfm16_v12.residual_review import PROMPT
from scripts.dfm16_v12.story_sources import MODELS


def locate(path, targets):
    a, b, x, y = [np.load(path / (k + ".npy"), "r") for k in FIELDS]
    wanted = {int(r[2]): i for i, r in enumerate(targets)}
    if len(wanted) != len(targets):
        raise ValueError("ambiguous response")
    offsets = np.asarray(sorted(wanted), dtype=x.dtype)
    for start in range(0, len(x), 1000000):
        part = x[start : start + 1000000]
        ids = np.flatnonzero((part >= offsets[0]) & (part <= offsets[-1]))
        for j in start + ids[np.isin(part[ids], offsets, kind="sort")]:
            i = wanted[int(x[j])]
            if y[j] != targets[i, 3]:
                raise ValueError("response length")
            yield i, int(j), int(a[j]), int(b[j])


def reconcile():
    path = OUT / "v11-positions.jsonl"
    proof = load(OUT / "v11-positions.json")
    if (
        file_hash(path) != proof["sha256"]
        or file_hash(BASE / "validated.json") != proof["v11"]
    ):
        raise ValueError("positions changed")
    mappings = list(rows(path))
    missed = [
        p for p in mappings if p["group"] == "fresh" and not any(p["positions"][0])
    ]
    lookup = {p["id"]: p for p in missed}
    ledger = {r["id"]: r for r in rows(D / "ledger.jsonl") if r["id"] in lookup}
    patches = {r["id"]: r for r in rows(D / "format.jsonl") if r["id"] in lookup}
    if (
        len(lookup) != 118
        or lookup.keys() != ledger.keys()
        or lookup.keys() != patches.keys()
    ):
        raise ValueError("format coverage")
    original = OUT / "fresh.jsonl"
    if file_hash(original) != load(OUT / "intake.json")["outputs"][original.name]:
        raise ValueError("sample changed")
    fresh = {r["id"]: r for r in rows(original) if r["id"] in lookup}
    rec = np.load(ROOT / "targets.npy", "r")[[p["start"] for p in missed]]
    t, intact = project(rec, Coordinates(BASE / "removal-intervals.npy"))
    if not intact.all():
        raise ValueError("removed response")
    base = np.load(BASE / "tokens.base.npy", "r")
    suffix = np.load(BASE / "tokens.suffix.npy", "r")
    tok = Tokenizer.from_file(str(TOKENIZER))
    expected = []
    for p in missed:
        key = p["id"]
        patch = patches[key]
        (edit,) = patch["patches"]
        if (
            not ledger[key]["formatted"]
            or ledger[key]["repaired"]
            or p["task"] != "math-code"
            or p["start"] != patch["start"]
            or p["end"] != p["start"] + 1
            or edit["kind"] != "inst"
            or edit["offset"] != 0
            or p["positions"] != [[[]], [[]], [[]]]
        ):
            raise ValueError("format identity")
        user = fresh[key]["messages"][0]
        text = user["content"]
        user["content"] = trim(text)
        if (
            user["role"] != "user"
            or text == user["content"]
            or user["content"]
            not in tok.decode(edit["tokens"], skip_special_tokens=False)
        ):
            raise ValueError("format transformation")
        expected.append(edit["tokens"])
    for e in range(3):
        for i, j, a, b in locate(BASE / f"epoch_{e}", t):
            left = a - len(base)
            if left < 0 or suffix[left : left + b].tolist() != expected[i]:
                raise ValueError("unexpected replacement")
            missed[i]["positions"][e][0].append(j)
    for p in mappings:
        for epoch in p["positions"]:
            if any(
                len(draws) != (1 if p["group"] == "fresh" else 0) for draws in epoch
            ):
                raise ValueError("unexpected multiplicity")
    merged = OUT / "v11-reconciled.jsonl"
    immutable_rows(merged, mappings)
    fixed = OUT / "formatted.jsonl"
    immutable_rows(fixed, list(fresh.values()))
    report = {
        "training_ready": False,
        "positions": file_hash(merged),
        "formatted": file_hash(fixed),
        "previous": proof["sha256"],
        "groups": Counter(r["group"] for r in mappings),
    }
    immutable(OUT / "v11-reconciled.json", report)
    print(report, flush=True)
    return list(fresh.values())


async def review(model, items):
    adapter = judges.Pilot(model, PROMPT, lambda: items)
    await runtime.run(adapter, judges.ENDPOINT, 8, signals=False)
    immutable_rows(
        OUT / f"formatted-{model}.jsonl", [adapter.last[k] for k, _, _ in items]
    )


async def main():
    judges.OUT = OUT / "journal"
    data = reconcile()
    items = [
        (p["id"], p["language"], {"standard": p["standard"], "dialogue": p["messages"]})
        for p in data
    ]
    await asyncio.gather(*(review(m, items) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())
