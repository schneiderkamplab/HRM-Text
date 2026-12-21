"""Reconstruct the editorial English additions and both judges' request journals."""

import hashlib
import json

from audit_pipeline import review
from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12 import en_authored, en_letters, en_revisions, en_viewpoints
from scripts.dfm16_v12.story_controls import RULES
from scripts.dfm16_v12.story_names import BASELINE
from scripts.dfm16_v12.story_pilot import SOURCE
from scripts.dfm16_v12.story_sources import MODELS, ROOT


def read_votes(journal, model, ids):
    last = {}
    for r in journal:
        k = r["id"]
        prev = last.get(k)
        if (
            k not in ids
            or r["model"] != model
            or r["expected"] is not None
            or r["attempt"] != (2 if prev else 1)
            or (prev and (prev["attempt"] != 1 or prev["decision"] is not None))
            or r["decision"] not in (None, "accept", "reject")
        ):
            raise ValueError("review journal")
        last[k] = r
    if set(last) != ids:
        raise ValueError("review coverage")
    return last


def main():
    source = ROOT / "fresh-03-sources.jsonl"
    parent = ROOT / "bilingual-screen-09-packets.jsonl"
    if file_hash(parent) != BASELINE:
        raise ValueError("baseline")
    pins = {parent.name: BASELINE, source.name: file_hash(source)}
    counts = {}
    for version, (name, examples) in enumerate(
        [
            ("en-authored-01", en_authored.EXAMPLES),
            ("en-authored-02", en_letters.EXAMPLES),
            ("en-revisions-01", en_revisions.EXAMPLES),
            ("en-viewpoints-01", en_viewpoints.EXAMPLES),
        ],
        10,
    ):
        edition = f"bilingual-screen-{version}"
        packets = ROOT / f"{edition}-packets.jsonl"
        report = ROOT / f"{edition}-receipt.json"
        receipt = load(report)
        proof = receipt["proof"]
        authored = ROOT / f"{name}-packets.jsonl"
        expected = en_authored.build(rows(source), examples, name)
        if (
            expected != list(rows(authored))
            or file_hash(authored) != proof["authored"]
            or file_hash(parent) != proof["parent"]
            or proof["source"] != file_hash(source)
            or proof["models"] != list(MODELS)
            or receipt["training_ready"]
            or file_hash(packets) != receipt["render"]["packets_sha256"]
        ):
            raise ValueError("edition evidence")
        for p in (packets, report, authored):
            pins[p.name] = file_hash(p)
        ids = {p["id"] for p in expected}
        accepted = ids.copy()
        for kind, prompt in (("source", SOURCE), ("dialogue", RULES)):
            items = [
                (
                    p["id"],
                    None,
                    p["text"]
                    if kind == "source"
                    else {k: p[k] for k in ("language", "task", "messages")},
                )
                for p in expected
            ]
            for model, check in zip(MODELS, proof["checks"][kind], strict=True):
                stamp = hashlib.sha256(
                    json.dumps([items, model, prompt, review.VERSION]).encode()
                ).hexdigest()
                journal = ROOT / "journal" / f"{model}-{stamp[:12]}.jsonl"
                exported = ROOT / f"{name}-{kind}-{model}.jsonl"
                last = read_votes(rows(journal), model, ids)
                if [last[k] for k, _, _ in items] != list(rows(exported)) or {
                    k: v["decision"] for k, v in last.items()
                } != check:
                    raise ValueError("vote drift")
                accepted.intersection_update(
                    k for k, v in check.items() if v == "accept"
                )
                pins[str(journal.relative_to(ROOT))] = file_hash(journal)
                pins[exported.name] = file_hash(exported)
        if list(rows(parent)) + [p for p in expected if p["id"] in accepted] != list(
            rows(packets)
        ):
            raise ValueError("selection drift")
        counts[name] = len(accepted)
        parent = packets
    immutable(
        ROOT / "bilingual-screen-13-editorial-proof.json",
        {"training_ready": False, "hashes": pins, "accepted": counts},
    )
    print(counts)


if __name__ == "__main__":
    main()
