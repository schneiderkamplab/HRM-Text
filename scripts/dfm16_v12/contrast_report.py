"""Descriptive paired results. Exposed prompts and other prompts are separate."""

import csv
from collections import Counter
from pathlib import Path

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_contrast import EXPOSED, MODEL, PREFIX, ROOT, requests
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_exclusions import PREFIX as SHORT
from scripts.dfm16_v12.story_sampling import PREFIX as SAMPLED
from scripts.dfm16_v12.voice_overlap import shared
from scripts.dfm16_v12.voice_report import summarize

TERMS = [
    "higgins",
    "martha",
    "blackwood",
    "leo",
    "sam",
    "barnaby",
    "brachiosaurus",
    "rhythmic",
    "rhythm",
]


def measure(data, baseline, prompts):
    counts = Counter()
    details = {}
    for r in data:
        key, text = r["id"], r["decision"]
        if not text:
            counts["incomplete"] += 1
            continue
        overlap = shared(baseline[key], text, prompts[key])
        hits = sorted(set(TERMS).intersection(words(text)))
        details[key] = {"terms": hits, "overlap": overlap}
        group = "exposed" if key in EXPOSED else "other"
        counts[group] += 1
        counts[group + "_with_repeat"] += bool(hits)
        counts[group + "_shared_phrase"] += bool(overlap["phrases"])
    return dict(counts), details


def main():
    prompts = {p["id"]: p["request"] for p in requests("en")}
    baseline = {r["id"]: r["decision"] for r in rows(ROOT / f"voice-en-{MODEL}.jsonl")}
    with Path(__file__).with_name("contrast_inspection.tsv").open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    for arm in (PREFIX, SHORT, SAMPLED):
        path = ROOT / (arm + ".jsonl")
        batch = list(rows(path))
        labels = {r["id"]: r for r in entries if r["arm"] == arm}
        if labels.keys() != prompts.keys() or any(r["model"] != MODEL for r in batch):
            raise ValueError("coverage")
        result = summarize(batch, labels)
        result["sha256"] = file_hash(path)
        result["counts"], result["details"] = measure(batch, baseline, prompts)
        immutable(ROOT / (arm + "-inspection.json"), result)
        print(
            arm, result["clear_both_within_length"], result["counts"], result["words"]
        )


if __name__ == "__main__":
    main()
