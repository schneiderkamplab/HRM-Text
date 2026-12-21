"""Measure request formulae and recurring story language without counting unchanged revision text twice."""

import csv
import re
from collections import Counter
from pathlib import Path

from dfm12.io import rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_development import NAME
from scripts.dfm16_v12.story_review import votes
from scripts.dfm16_v12.story_sources import ROOT


def words(s):
    return re.findall(r"[^\W\d_]+", s.casefold())


def distribution(texts):
    starts = Counter()
    endings = Counter()
    phrases = Counter()
    lexicon = Counter()
    for text in texts:
        tokens = words(text)
        starts[" ".join(tokens[:4])] += 1
        endings[" ".join(tokens[-4:])] += 1
        phrases.update({" ".join(tokens[i : i + 5]) for i in range(len(tokens) - 4)})
        lexicon.update(set(tokens))
    return {
        "count": len(texts),
        "unique": len(set(texts)),
        "openings": starts.most_common(10),
        "endings": endings.most_common(10),
        "five_word_document_counts": sorted(
            phrases.items(), key=lambda x: (-x[1], x[0])
        )[:20],
        "recurring_words": {k: v for k, v in sorted(lexicon.items()) if v >= 5},
    }


def main():
    raw = votes(NAME + "-first")
    with Path(__file__).with_name("development_inspection.tsv").open() as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    manual = {int(r["id"]): r for r in entries}
    if len(entries) != 100 or set(manual) != set(range(100)):
        raise ValueError("coverage")
    reviews = votes(NAME + "-review")
    corrected = votes(NAME + "-single-source-review")
    groups = Counter()
    comparisons = Counter()
    prompts = []
    follow = []
    stories = []
    findings = []
    for i, r in enumerate(rows(ROOT / (NAME + "-packets.jsonl"))):
        key = r["id"]
        if key != f"{NAME}-{i:03}" or ("hold" in r) == (key in reviews):
            raise ValueError("identity")
        label = manual[i]["decision"]
        groups[f"{r['task']}/{label}"] += 1
        verdict = reviews.get(key, "structural_hold")
        comparisons[f"{label}/{verdict}"] += 1
        findings.append(
            {
                **manual[i],
                "id": key,
                "family": r["family"],
                "task": r["task"],
                "automated": verdict,
                "corrected_vote": corrected.get(key),
            }
        )
        if r["task"] in ("creative", "revision"):
            if "messages" in r:
                messages = r["messages"]
                follow.extend(m["content"] for m in messages[2::2])
                user, answer = messages[0]["content"], messages[1]["content"]
            else:
                from scripts.dfm16_v12.story_development import decode

                try:
                    obj = decode(raw[key])
                    user, answer = obj["user"], obj["answer"]
                except (ValueError, TypeError, KeyError):
                    continue
            prompts.append(user)
            stories.append(answer)
    if len(findings) != 100:
        raise ValueError("missing packets")
    result = {
        "training_ready": False,
        "decision": "hold",
        "manual": groups,
        "comparison": comparisons,
        "requests": distribution(prompts),
        "stories": distribution(stories),
        "followups": distribution(follow),
        "findings": findings,
    }
    immutable(ROOT / (NAME + "-inspection.json"), result)
    print(groups, comparisons)
    for k in ("requests", "stories", "followups"):
        print(k, result[k]["openings"][:3], result[k]["five_word_document_counts"][:3])


if __name__ == "__main__":
    main()
