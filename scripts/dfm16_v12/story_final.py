"""Reconcile editorial readings of the exact selected rewrites and check cross-story reuse."""

from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12 import story_names, story_reuse
from scripts.dfm16_v12.story_proof15 import EDITION, ROOT


def reconcile(selected, edited, lines):
    by_id = {r["id"]: digest(r) for r in edited}
    expected = [p for p in selected if p["id"] in by_id]
    result = {}
    for p, line in zip(expected, lines, strict=True):
        k, reason = line.split("\t")
        if k != p["id"] or not reason.strip() or k in result or by_id[k] != digest(p):
            raise ValueError("reviewed rewrite mismatch")
        result[k] = {"hash": by_id[k], "reason": reason}
    return result


def main():
    packets = ROOT / f"{EDITION}-packets.jsonl"
    if (
        file_hash(packets)
        != "b437b2bb24da9e145b3ded691063014f2f5dffa95dab70c8efe1b1b9408f61fe"
    ):
        raise ValueError("edition changed")
    data = list(rows(packets))
    notes = Path(__file__).with_suffix(".tsv")
    reviewed = reconcile(
        data,
        rows(ROOT / "edition-revisions-01-packets.jsonl"),
        notes.read_text().splitlines(),
    )
    reuse = story_reuse.audit(data)
    cast = story_names.audit(data, rows(ROOT / "bilingual-screen-09-packets.jsonl"))
    chain = Counter(
        f"{p['language']}/{len(p['messages']) // 2 - 1}"
        for p in data
        if p["task"] == "revision"
    )
    if (
        len(reviewed) != 15
        or len(data) != 94
        or cast["recurring"]
        or len(cast["cast"]) != 23
        or reuse["cross_answers"]
        or reuse["shared_phrases"]
        or reuse["repeated_requests"]
        or reuse["within_answers"] != [[["en-151", 2], ["en-151", 4]]]
    ):
        raise ValueError("edition coverage or repetition")
    immutable(
        ROOT / f"{EDITION}-final.json",
        {
            "training_ready": False,
            "packets": file_hash(packets),
            "notes": file_hash(notes),
            "replacements": reviewed,
            "edits_per_chain": chain,
            "cast": cast["cast"],
            "totals": reuse["totals"],
            "intentional_restoration": reuse["within_answers"],
        },
    )
    print(len(reviewed), chain)


if __name__ == "__main__":
    main()
