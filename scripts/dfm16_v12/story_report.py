"""Reconcile manual first-attempt labels with independent arbiter votes."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_review import votes
from scripts.dfm16_v12.story_sources import HISTORICAL_MODELS, MODELS, ROOT


def report(lang, model, reviews):
    name = f"diagnostic-{lang}-{model}"
    data = list(rows(ROOT / (name + ".jsonl")))
    expected = {f"{lang}-{i:02}-{model}" for i in range(20)}
    if len(data) != 20 or {r["id"] for r in data} != expected:
        raise ValueError("coverage")
    reviewers = {m: votes(name + "-by-" + m) for m in MODELS if m != model}
    parsed = {r["id"] for r in data if "hold" not in r}
    if any(v.keys() != parsed for v in reviewers.values()):
        raise ValueError("review coverage")
    counts = Counter()
    tasks = Counter()
    matrix = Counter()
    findings = []
    for row in data:
        key = row["id"]
        manual = reviews[key]
        decision = manual["decision"]
        if (
            decision not in ("clear", "defective", "borderline", "unresolved")
            or not manual["evidence"].strip()
        ):
            raise ValueError("manual evidence")
        if "hold" in row and decision == "clear":
            raise ValueError("structural hold")
        counts[decision] += 1
        tasks[row["task"] + "/" + decision] += 1
        auto = {m: v.get(key, "structural_hold") for m, v in reviewers.items()}
        for reviewer, vote in auto.items():
            matrix[f"{reviewer}/{decision}/{vote}"] += 1
        findings.append(
            {
                **manual,
                "reviewers": auto,
                "task": row["task"],
                "family": row["family"],
                "source_votes": row["source_votes"],
                "fidelity": row["fidelity"],
            }
        )
    return {
        "manual": counts,
        "tasks": tasks,
        "comparison": matrix,
        "meets_first_attempt_threshold": counts["clear"] >= 10,
        "training_ready": False,
        "packets_sha256": file_hash(ROOT / (name + ".jsonl")),
        "findings": findings,
    }


def main():
    with Path(__file__).with_name("story_inspection.tsv").open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    reviews = {r["id"]: r for r in entries}
    if len(entries) != len(reviews):
        raise ValueError("duplicate inspection")
    for lang in ("en", "da"):
        for model in HISTORICAL_MODELS:
            if all(f"{lang}-{i:02}-{model}" in reviews for i in range(20)):
                result = report(lang, model, reviews)
                immutable(ROOT / f"inspection-{lang}-{model}.json", result)
                print(lang, model, result["manual"])


if __name__ == "__main__":
    main()
