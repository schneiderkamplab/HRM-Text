"""Measure request adherence, idiom and cross-story repetition independently."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_diversity import distribution, words
from scripts.dfm16_v12.story_voice import MODELS, ROOT, requests


def summarize(outputs, labels):
    if len(outputs) != len(labels) or {r["id"] for r in outputs} != labels.keys():
        raise ValueError("coverage")
    texts = []
    clear = 0
    lengths = {}
    for r in outputs:
        key = r["id"]
        label = labels[key]
        grades = {label[k] for k in ("task", "naturalness")}
        if not label["evidence"].strip() or not grades <= {
            "clear",
            "borderline",
            "defective",
        }:
            raise ValueError("missing assessment")
        text = r["decision"]
        if not text:
            if label["task"] != "defective":
                raise ValueError("incomplete")
            continue
        texts.append(text)
        lengths[key] = len(text.split())
        clear += grades == {"clear"} and lengths[key] < 200
    terms = Counter(t for text in texts for t in set(words(text)))
    return {
        "training_ready": False,
        "clear_both_within_length": clear,
        "words": lengths,
        "task": Counter(r["task"] for r in labels.values()),
        "naturalness": Counter(r["naturalness"] for r in labels.values()),
        "style": distribution(texts),
        "repeated_terms": {k: v for k, v in sorted(terms.items()) if v >= 3},
        "assessment": labels,
    }


def main():
    with Path(__file__).with_name("voice_inspection.tsv").open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    for lang in ("en", "da"):
        keys = {r["id"] for r in requests(lang)}
        for model in MODELS:
            labels = {
                r["id"]: r for r in entries if r["model"] == model and r["id"] in keys
            }
            if labels.keys() != keys:
                print(lang, model, "awaiting inspection", len(keys - labels.keys()))
                continue
            prefix = f"voice-{lang}-{model}"
            path = ROOT / (prefix + ".jsonl")
            outputs = list(rows(path))
            if any(r["model"] != model for r in outputs):
                raise ValueError("model mismatch")
            result = summarize(outputs, labels)
            result["sha256"] = file_hash(path)
            immutable(ROOT / (prefix + "-inspection.json"), result)
            print(lang, model, result["clear_both_within_length"], result["words"])


if __name__ == "__main__":
    main()
