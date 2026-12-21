"""Reconcile both Danish answer trials, including structurally held first attempts."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.da_draft import bind
from scripts.dfm16_v12.da_requests import (
    JUDGE,
    REQUESTS,
    ROOT,
    TRIAL,
    WRITER,
    briefs,
    dialogue,
)
from scripts.dfm16_v12.da_reverse import NAME


def main():
    data = [p for p in briefs() if p["task"] == "creative"]
    inputs = {p["id"]: [p, q] for p, q in zip(data, REQUESTS, strict=True)}
    pins = {}
    labels = []
    verdicts = {}
    for stem, author, judge, file in [
        (TRIAL, WRITER, JUDGE, "da_requests.tsv"),
        (NAME, JUDGE, WRITER, "da_reverse.tsv"),
    ]:
        raw = ROOT / f"{stem}-{author}.jsonl"
        packet = ROOT / f"{stem}-packets.jsonl"
        path = ROOT / f"{stem}-{judge}.jsonl"
        notes = Path(__file__).with_name(file)
        for f in (raw, packet, path, notes):
            pins[f.name] = file_hash(f)
        outputs = list(rows(raw))
        with notes.open() as stream:
            decisions = bind(
                inputs, outputs, csv.DictReader(stream, delimiter="\t"), author
            )
        labels.append(decisions)
        ids = set()
        for r, p in zip(outputs, rows(packet), strict=True):
            k = r["id"]
            original, q = inputs[k]
            expected = original | {"direction": q, "source": ""}
            answer = r["decision"]
            if answer and len(answer.split()) <= 100:
                expected["messages"] = dialogue(q, answer, [])
                ids.add(k)
            else:
                expected["hold"] = "missing or over length"
            if expected != p:
                raise ValueError("answer drift")
        checks = votes(path, judge, ids)
        verdicts[author] = Counter(
            decisions.get(k, "missing") + "/" + checks.get(k, "held") for k in inputs
        )
    old = load(ROOT / f"{TRIAL}-comparison.json")
    if old["request_judgment"] != verdicts[WRITER]:
        raise ValueError("baseline changed")
    result = {
        "training_ready": False,
        "writers": [WRITER, JUDGE],
        "paired": Counter(
            "/".join(v.get(k, "missing") for v in labels) for k in inputs
        ),
        "editorial_and_review": verdicts,
        "sha256": pins,
    }
    immutable(ROOT / f"{NAME}-comparison.json", result)
    print(result["paired"], verdicts)


if __name__ == "__main__":
    main()
