"""Reconstruct the Danish pilot before measuring losses. No automatic admissions."""

import csv
import json
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.da_requests import TRIAL
from scripts.dfm16_v12.story_cast import cast
from scripts.dfm16_v12.story_danish_pilot import (
    JUDGE,
    NAME,
    ROOT,
    WRITER,
    briefs,
    extract,
)
from scripts.dfm16_v12.story_gate import collision_index, repeated_requests


def main():
    proof = ROOT / f"{TRIAL}-comparison.json"
    files = [proof]
    for name, value in load(proof)["hashes"].items():
        if (
            file_hash(
                Path(__file__).with_name(name) if name.endswith(".tsv") else ROOT / name
            )
            != value
        ):
            raise ValueError("inspection drift")
    with Path(__file__).with_name("da_draft.tsv").open() as stream:
        notes = {r["id"]: r["decision"] for r in csv.DictReader(stream, delimiter="\t")}
    source = {r["id"]: r["hold"] for r in rows(ROOT / f"{NAME}-source-screen.jsonl")}
    data = list(briefs())

    def writer(stage, keys):
        path = ROOT / f"{NAME}-{stage}-{WRITER}.jsonl"
        files.append(path)
        out = {}
        for r in rows(path):
            if r["id"] in out or r["model"] != WRITER or r["attempt"] != 1:
                raise ValueError(stage)
            out[r["id"]] = r["decision"]
        if out.keys() != keys:
            raise ValueError("incomplete " + stage)
        return out

    trans = writer(
        "translation",
        {p["id"] for p in data if p["task"] in ("summary", "qa", "rewrite")},
    )
    first = writer("first", source.keys())
    openings = Counter()
    for p in data:
        if p["task"] in ("creative", "revision"):
            try:
                request = json.loads(first[p["id"]])["user"]
                openings[" ".join(request.split()[:5])] += 1
            except (TypeError, KeyError, AttributeError, ValueError):
                openings["unparsed"] += 1
    edits = writer(
        "edits", {p["id"] for p in data if p["task"] == "revision" and first[p["id"]]}
    )
    for i, p in enumerate(data):
        k = p["id"]
        p["source"] = trans.get(k, "")
        try:
            extract(p, first[k], edits.get(k), i)
        except (ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
            p["hold"] = str(exc)
    packets = ROOT / f"{NAME}-packets.jsonl"
    if list(rows(packets)) != data:
        raise ValueError("packet drift")
    path = ROOT / f"{NAME}-dialogue-{JUDGE}.jsonl"
    checks = votes(path, JUDGE, {p["id"] for p in data if "hold" not in p})
    base = ROOT / "bilingual-screen-08-packets.jsonl"
    if (
        file_hash(base)
        != "f7c0ea57c3713bb2f2a5bae24111315b26e0867d33213b7a44ed883e689e8409"
    ):
        raise ValueError("parent")
    files.extend([base, path, packets])
    parent = list(rows(base))
    families = {p["family"] for p in parent}
    ledger = []
    candidates = []
    for p in data:
        k = p["id"]
        hold = list(source[k])
        if "hold" in p:
            hold.append("structure")
        if checks.get(k) != "accept":
            hold.append("dialogue")
        if notes.get(k) != "clear":
            hold.append("first answer")
        if p["task"] == "revision":
            hold.append("needs full edit review")
        if p["family"] in families:
            hold.append("already represented")
        if not hold:
            candidates.append(p)
        ledger.append(
            {
                "id": k,
                "task": p["task"],
                "hold": hold,
                "judge": checks.get(k),
                "editorial": notes.get(k),
            }
        )
    total = parent + candidates
    flags = collision_index(total)
    repeat = repeated_requests(total)
    names = cast(total)
    out = ROOT / f"{NAME}-losses.jsonl"
    immutable_rows(out, ledger)
    files.append(out)
    result = {
        "training_ready": False,
        "creative_revision_request_openings": openings,
        "before_collection_checks": [p["id"] for p in candidates],
        "holds": Counter(reason for p in ledger for reason in p["hold"]),
        "collisions": flags,
        "requests": repeat,
        "names": names,
        "hashes": {f.name: file_hash(f) for f in files},
    }
    immutable(ROOT / f"{NAME}-losses.json", result)
    print(result["holds"], result["before_collection_checks"], flags, repeat, names)


if __name__ == "__main__":
    main()
