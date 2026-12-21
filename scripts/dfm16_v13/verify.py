"""Offline request, selection, first-attempt and review replay."""

import hashlib
import json
from pathlib import Path

from audit_pipeline import review
from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_editorial_proof import read_votes
from scripts.dfm16_v13 import assessment, experiment, paired
from scripts.dfm16_v13.experiment import MODELS, ROOT


def verify_batch(tag, model, prompt, items, pins, generate=False):
    stamp = hashlib.sha256(
        json.dumps([items, model, prompt, review.VERSION]).encode()
    ).hexdigest()
    journal = ROOT / "journal" / f"{model}-{stamp[:12]}.jsonl"
    export = ROOT / f"{tag}-{model}.jsonl"
    keys = [k for k, _, _ in items]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate key")
    if generate:
        last = {}
        for r in rows(journal):
            k = r["id"]
            prior = last.get(k)
            if (
                r["model"] != model
                or r["attempt"] != (2 if prior else 1)
                or (prior and (prior["decision"] is not None or prior["attempt"] != 1))
                or (
                    r["decision"] is not None
                    and (
                        r["finish"] != "stop"
                        or r["raw"] != r["decision"]
                        or not r["raw"].strip()
                    )
                )
            ):
                raise ValueError("writer history")
            last[k] = r
        if set(last) != set(keys):
            raise ValueError("writer coverage")
    else:
        last = read_votes(rows(journal), model, set(keys))
    if list(rows(export)) != [last[k] for k in keys]:
        raise ValueError("export mismatch")
    for path in (journal, export):
        pins[str(path.relative_to(ROOT))] = file_hash(path)
    return {(k, model): r["decision"] for k, r in last.items()}


def main():
    pins = {}

    def exact(name, expected):
        path = ROOT / f"{name}.jsonl"
        if list(rows(path)) != expected:
            raise ValueError(name)
        pins[path.name] = file_hash(path)

    seeds = experiment.seeds()
    exact("seeds", seeds)
    requests = {}
    for m in MODELS:
        requests.update(
            verify_batch(
                "ask", m, experiment.ASK, experiment.request_items(seeds, m), pins, True
            )
        )
    checks = {}
    items = [
        (
            p["id"],
            None,
            {"language": p["language"], "request": requests[p["id"], p["author"]]},
        )
        for p in seeds
        if requests[p["id"], p["author"]]
    ]
    answers = {}
    for m in MODELS:
        checks.update(verify_batch("brief", m, experiment.CHECK, items, pins))
    refs = experiment.reference()
    selected = paired.pick(seeds, requests, checks, refs)
    exact("pairs", selected)
    for m in MODELS:
        answers.update(
            verify_batch(
                "write",
                m,
                paired.SYSTEM,
                paired.write_items(selected, refs, m),
                pins,
                True,
            )
        )
    packets = paired.assemble(selected, answers)
    exact("packets", packets)
    visible, key = assessment.blind(packets)
    exact("blind", visible)
    exact("key", key)
    data = packets + assessment.controls()
    for kind, prompt in assessment.CRITERIA.items():
        for m in MODELS:
            verify_batch(
                kind, m, prompt + assessment.RULE, assessment.items(data, m, kind), pins
            )
    report = {
        "training_ready": False,
        "pins": pins,
        "reference": file_hash(experiment.REFERENCE),
        "pairs": len(selected),
        "conversations": len(packets),
        "editorial": len(visible),
        "source": {
            Path(mod.__file__).name: file_hash(Path(mod.__file__))
            for mod in (experiment, paired, assessment)
        },
    }
    immutable(ROOT / "verified.json", report)
    print(len(pins), len(selected), len(packets), len(visible))


if __name__ == "__main__":
    main()
