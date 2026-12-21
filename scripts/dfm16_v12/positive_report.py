"""Reconcile masked inspection IDs and flag cross-family repetition by writer and arm."""

import csv
import hashlib
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_gate import collision_index
from scripts.dfm16_v12.story_positive import EXAMPLES, MODELS, PROMPTS, ROOT, inputs


def main():
    path = Path(__file__).with_name("positive_inspection.tsv")
    with path.open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    labels = {r["id"]: r for r in entries}
    if len(labels) != len(entries):
        raise ValueError("duplicate")
    report = {"training_ready": False, "labels_sha256": file_hash(path), "arms": {}}
    for lang in PROMPTS:
        data = list(inputs(lang))
        for model in MODELS:
            for arm in ("plain", "examples"):
                name = f"positive-01-{lang}-{model}-{arm}"
                source = ROOT / (name + ".jsonl")
                batch = []
                grades = Counter()
                ledger = []
                for p, r in zip(data, rows(source), strict=True):
                    key = hashlib.sha256((source.name + p["id"]).encode()).hexdigest()[
                        :8
                    ]
                    label = labels.pop(key)
                    if (
                        r["id"] != p["id"]
                        or model != r["model"]
                        or not label["evidence"].strip()
                    ):
                        raise ValueError("inspection")
                    answer = r["decision"] or ""
                    grade = label["decision"]
                    if grade not in ("clear", "borderline", "defective"):
                        raise ValueError("grade")
                    if not answer or len(answer.split()) >= 120:
                        grade = "structural_hold"
                    grades[grade] += 1
                    ledger.append([key, p["id"], grade])
                    batch.append(
                        {
                            **p,
                            "task": "creative",
                            "language": lang,
                            "messages": [
                                {"content": p["request"]},
                                {"content": answer},
                            ],
                        }
                    )
                flags = collision_index(batch, EXAMPLES[lang])
                report["arms"][name] = {
                    "outputs_sha256": file_hash(source),
                    "grades": grades,
                    "flags": flags,
                    "ledger": ledger,
                }
                print(name, grades, flags)
    if labels:
        raise ValueError("unmatched")
    immutable(ROOT / "positive-01-report.json", report)


if __name__ == "__main__":
    main()
