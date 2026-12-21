"""Partial review monitoring. Forecasts are not acceptance receipts."""

from collections import Counter

from dfm12.io import rows
from scripts.dfm16_scale.select import (
    MODELS,
    ROOT,
    RUBRICS,
    ballots,
    choose,
    key,
    prior,
    stream,
    w,
)


def main():
    seeds = {p["id"]: p for p in rows(ROOT / "seeds.jsonl")}
    votes = ballots()
    data = list(stream(seeds))
    base = prior()
    reference = w.exp.reference()
    for lang in ("da", "en"):
        batch = [p for p in data if p["language"] == lang]
        print(lang, "parsed", len(batch))
        for models in ([MODELS[1]], MODELS):
            keep = []
            counts = Counter()
            for p in batch:
                scores = [votes.get((m, key(p, t))) for m in models for t in RUBRICS]
                if None in scores:
                    continue
                counts[p["author"], "reviewed"] += 1
                if "reject" in scores:
                    continue
                counts[p["author"], "keep"] += 1
                keep.append(p)
            a, held = choose(keep, base, reference)
            print(models, counts, len(a) - 54, Counter(held.values()))


if __name__ == "__main__":
    main()
