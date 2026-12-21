"""Measure repetition across distinct dialogues, excluding intentional revisions."""

from collections import Counter

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.story_diversity import words
from scripts.dfm16_v12.story_gate import grams, proper
from scripts.dfm16_v13.expansion.writing_export import NAME, OUT


def profile(texts):
    tokens = [words(text) for text in texts]
    if not tokens or not all(tokens):
        raise ValueError("empty text")
    names = Counter(n for text in texts for n in proper(text))
    phrases = Counter(g for text in texts for g in grams(text, 5))
    return {
        "documents": len(texts),
        "distinct_openings": len({tuple(t[:4]) for t in tokens}),
        "distinct_endings": len({tuple(t[-4:]) for t in tokens}),
        "shared_five_word_spans": sum(n > 1 for n in phrases.values()),
        "recurring_name_hints": sorted(k for k, n in names.items() if n > 1),
    }


def main():
    path = OUT / f"{NAME}-packets.jsonl"
    pin = file_hash(path)
    if load(OUT / f"{NAME}-render.json")["packets_sha256"] != pin:
        raise ValueError("packet drift")
    data = list(rows(path))
    report = {}
    for language in ("da", "en"):
        for group in ("story", "practical"):
            batch = [
                r for r in data if r["language"] == language and r["group"] == group
            ]
            report[f"{language}-{group}"] = {
                "tasks": Counter(r["task"] for r in batch),
                "requests": profile([r["messages"][0]["content"] for r in batch]),
                "responses": profile([r["messages"][1]["content"] for r in batch]),
            }
    if sum(r["requests"]["documents"] for r in report.values()) != len(
        {r["family"] for r in data}
    ) or len(data) != len({r["family"] for r in data}):
        raise ValueError("coverage")
    immutable(OUT / f"{NAME}-diversity.json", {"packets_sha256": pin, "groups": report})
    for k, r in report.items():
        print(k, r["responses"])


if __name__ == "__main__":
    main()
