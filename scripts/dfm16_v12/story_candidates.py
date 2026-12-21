"""Reconcile reviews with full packet identity. Export development messages separately."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12 import story_reading as reading
from scripts.dfm16_v12 import story_reading_fix as patch
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.story_correction import FIX, corrected
from scripts.dfm16_v12.story_editor import EDITION, MODELS, ROOT, build
from scripts.dfm16_v12.story_render import render

NAME = "candidates-02"


def verified_reading():
    inputs = list(reading.packets())
    records = list(rows(ROOT / (reading.PREFIX + "-packets.jsonl")))
    answers = list(rows(ROOT / (reading.PREFIX + "-answers.jsonl")))
    for p, r, a in zip(inputs, records, answers, strict=True):
        if a["model"] != MODELS[1] or a["id"] != p["id"] or not a["decision"]:
            raise ValueError("answer")
        p["draft"] = a["model"]
        p["messages"] = [
            {"role": "user", "content": p["request"]},
            {"role": "assistant", "content": a["decision"]},
        ]
        if p != r:
            raise ValueError("reading identity")
    return records


def collect(prefix, data, proofs, original="sources", *, unchanged_source=False):
    path = ROOT / (prefix + "-packets.jsonl")
    if list(rows(path)) != data:
        raise ValueError("packet identity")
    proofs[path.name] = file_hash(path)
    decisions = {p["id"]: {} for p in data}
    if len(decisions) != len(data):
        raise ValueError("duplicate")
    for kind in (original, "fidelity", "by"):
        if kind is None or (unchanged_source and kind == "fidelity"):
            continue
        keys = {
            p["id"]
            for p in data
            if kind != "fidelity" or (p["language"] == "da" and p["source"])
        }
        if not keys:
            continue
        for model in MODELS:
            if kind == "by" and model == MODELS[1]:
                continue  # Never count the draft writer as an independent judge.
            path = ROOT / f"{prefix}-{kind}-{model}.jsonl"
            results = votes(path, model, keys)
            proofs[path.name] = file_hash(path)
            for k, decision in results.items():
                decisions[k][kind + "/" + model] = decision
    return decisions


def eligible(p, checks):
    required = {"by/" + model for model in MODELS if model != p["draft"]}
    required.update("source/" + m for m in MODELS)
    if p["language"] == "da" and p["source"]:
        required.update("fidelity/" + m for m in MODELS)
    return (
        p["draft"] in MODELS
        and set(checks) == required
        and all(v == "accept" for v in checks.values())
    )


def main():
    data = list(build())
    hashes = {}
    decisions = collect(EDITION, data, hashes)
    fix = corrected()
    old = decisions[fix["id"]]
    if not any(v == "reject" for k, v in old.items() if k.startswith("fidelity/")):
        raise ValueError("no correction warranted")
    revised = collect(FIX, [fix], hashes, None)[fix["id"]]
    decisions[fix["id"]] = {**old, **revised}
    data = [fix if p["id"] == fix["id"] else p for p in data]
    extra = verified_reading()
    other = collect(reading.PREFIX, extra, hashes, "original")
    if other.keys() & decisions.keys():
        raise ValueError("duplicate id")
    edit = patch.repair()
    (prior,) = [p for p in extra if p["id"] == edit["id"]]
    if edit["prior_sha256"] != digest(prior) or any(
        edit[k] != prior[k] for k in ("source", "original", "family", "request")
    ):
        raise ValueError("changed source")
    reviewed = collect(patch.NAME, [edit], hashes, None, unchanged_source=True)[
        edit["id"]
    ]
    other[edit["id"]].update(reviewed)
    extra = [edit if p["id"] == edit["id"] else p for p in extra]
    decisions.update(other)
    notes = Path(__file__).with_name("story_editorial.tsv")
    with notes.open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    manual = {r["id"]: r for r in entries}
    if (
        len(manual) != len(entries)
        or manual.keys() != decisions.keys()
        or any(
            not r["evidence"].strip()
            or r["decision"] not in ("clear", "hold")
            or r["sha256"] != digest(p)
            for p in data + extra
            for r in [manual[p["id"]]]
        )
    ):
        raise ValueError("manual coverage")
    hashes[notes.name] = file_hash(notes)
    picked = []
    ledger = []
    for p in data + extra:
        key = p["id"]
        checks = {
            k.replace("sources/", "source/").replace("original/", "source/"): v
            for k, v in decisions[key].items()
        }
        passed = eligible(p, checks) and manual[key]["decision"] == "clear"
        ledger.append(
            {"id": key, "checks": checks, "sha256": digest(p), "passed": passed}
        )
        if passed:
            picked.append(p)
    immutable_rows(ROOT / (NAME + "-packets.jsonl"), picked)
    result = render(NAME, picked)
    if result["review"]:
        raise ValueError("unresolved collection collision")
    clean = ROOT / (NAME + "-messages.jsonl")
    immutable_rows(clean, [{"messages": p["messages"]} for p in picked])
    if list(rows(clean)) != [{"messages": p["messages"]} for p in picked]:
        raise ValueError("message readback")
    counts = Counter(p["language"] + "/" + p["task"] for p in picked)
    immutable(
        ROOT / (NAME + "-receipt.json"),
        {
            "training_ready": False,
            "status": "development_only",
            "counts": counts,
            "reviews": ledger,
            "prior": old,
            "manual": manual,
            "inputs": hashes,
            "render": result,
            "messages_sha256": file_hash(clean),
        },
    )
    print(counts, [r["id"] for r in ledger if not r["passed"]])


if __name__ == "__main__":
    main()
