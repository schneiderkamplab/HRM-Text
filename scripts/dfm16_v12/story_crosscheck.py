"""Reconcile the paired cross-language diagnostic with original writer and vote journals."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from audit_pipeline import review
from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_crossreading import (
    EVIDENCE_FIRST,
    MODELS,
    NAME,
    PROMPT,
    ROOT,
    SOURCE,
    parse,
    sources,
)
from scripts.dfm16_v12.story_editorial_proof import read_votes
from scripts.dfm16_v12.story_names import audit
from scripts.dfm16_v12.story_proof15 import verify_journals


def verify(items, model, prompt, name, pins, writer=False):
    key = hashlib.sha256(
        json.dumps([items, model, prompt, review.VERSION]).encode()
    ).hexdigest()
    journal = ROOT / "journal" / f"{model}-{key[:12]}.jsonl"
    export = ROOT / f"{name}.jsonl"
    ids = [k for k, _, _ in items]
    if writer:
        history = list(rows(journal))
        if any(
            r["model"] != model
            or r["attempt"] != 1
            or r["finish"] != "stop"
            or r["raw"] != r["decision"]
            for r in history
        ):
            raise ValueError("writer attempts")
        last = {r["id"]: r for r in history}
        if len(history) != len(ids) or set(last) != set(ids):
            raise ValueError("writer coverage")
    else:
        last = read_votes(rows(journal), model, set(ids))
    if list(rows(export)) != [last[k] for k in ids]:
        raise ValueError("journal mismatch")
    for path in (journal, export):
        pins[str(path.relative_to(ROOT))] = file_hash(path)
    return {k: last[k]["decision"] for k in ids}


def main(fresh=False):
    data = sources(fresh)
    label_name = NAME + "-fresh" if fresh else NAME
    pins = {}
    source = [(p["id"], None, p["source"]) for p in data]
    screens = [
        verify(source, m, SOURCE, f"{label_name}-source-{m}", pins) for m in MODELS
    ]
    source = [r for r in source if all(v[r[0]] == "accept" for v in screens)]
    base = ROOT / "bilingual-screen-15-packets.jsonl"
    pins[base.name] = file_hash(base)
    parent = list(rows(base))
    result = {}
    for suffix, prompt in (
        [("-fresh", EVIDENCE_FIRST)]
        if fresh
        else [("", PROMPT), ("-sentence", EVIDENCE_FIRST)]
    ):
        stem = NAME + suffix
        raw = verify(source, MODELS[1], prompt, stem + "-writer", pins, True)
        packets = []
        held = []
        for p in data:
            if p["id"] not in raw:
                held.append([p["id"], "source"])
                continue
            try:
                packets.append(parse(p, raw[p["id"]]))
            except ValueError as exc:
                held.append([p["id"], str(exc)])
        for label, expected in [("held", held), ("packets", packets)]:
            f = ROOT / f"{stem}-unwrapped-{label}.jsonl"
            if list(rows(f)) != expected:
                raise ValueError("packet drift")
            pins[f.name] = file_hash(f)
        notes = Path(__file__).with_name(
            "crossreading" + suffix.replace("-", "_") + ".tsv"
        )
        pins[str(notes)] = file_hash(notes)
        items = [
            (p["id"], None, {k: p[k] for k in ("language", "task", "messages")})
            for p in packets
        ]
        votes = verify_journals(stem, items, pins)
        counts = Counter()
        selected = []
        for line, p in zip(notes.read_text().splitlines(), packets, strict=True):
            i, decision, reason = line.split("\t")
            k = p["id"]
            if (
                NAME + "-" + i != k
                or decision not in ("clear", "inspect", "hold")
                or not reason
            ):
                raise ValueError("inspection")
            passed = all(v[k] == "accept" for v in votes.values())
            counts[decision + ("/pass" if passed else "/flag")] += 1
            if decision == "clear" and passed:
                selected.append(p)
        recurring = audit(parent + selected, parent)["recurring"]
        blocked = {k for group in recurring.values() for k in group}
        result[stem] = {
            "counts": counts,
            "structural": held,
            "recurring": recurring,
            "remaining": [p["id"] for p in selected if p["id"] not in blocked],
        }
        print(result[stem])
    immutable(
        ROOT / f"{label_name}-comparison.json",
        {"training_ready": False, "pins": pins, "results": result},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh", action="store_true")
    main(parser.parse_args().fresh)
