"""Planning only. Never publish imputed results or mix them with actual reviews."""

from collections import Counter

from dfm12.io import digest, rows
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
        complete = []
        possible = []
        for p in batch:
            v = [votes.get((m, key(p, t))) for m in MODELS for t in RUBRICS]
            if "reject" in v:
                continue
            if None not in v:
                complete.append(p)
            # Estimate how large an additional reserve may be necessary.
            chance = (0.87 if lang == "da" else 0.93) ** v.count(None)
            if int(digest([p["id"], "estimate"])[:6], 16) / 2**24 < chance:
                possible.append(p)
        for tag, group in [("actual", complete), ("forecast", possible)]:
            a, held = choose(group, base, reference, goal=2000)
            print(
                lang,
                len(batch),
                tag,
                len(group),
                len(a)
                - sum(p["group"] == "story" and len(p["messages"]) == 4 for p in base),
                Counter(held.values()),
            )


if __name__ == "__main__":
    main()
