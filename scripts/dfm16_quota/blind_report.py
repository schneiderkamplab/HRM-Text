"""Compare complete independent first reads against replayed original votes."""

import sys
from collections import Counter

from scripts.dfm16_quota import early
from scripts.dfm16_quota import screen as s


def report(lang, start):
    if lang not in ("en", "da") or start < 0 or start % 256:
        raise ValueError("Invalid shard")
    folder = s.ROOT / f"{start:05}-{lang}"
    deck = s.read(s.ROOT / f"{lang}.jsonl")
    path = early.HERE / f"early-{lang}-{start:05}.txt"
    notes = early.parse(path.read_text().splitlines(), deck, start)
    batch = deck[start : start + 256]
    if not batch or len(notes) != len(batch):
        raise ValueError("Incomplete blind reads")
    axes = [s.old.build.verify_votes(*j) for j in s.jobs(folder, batch, lang)]
    models = s.old.build.MODELS
    labels = [notes[i].split()[1] for i in range(start, start + len(batch))]
    print("All", Counter(labels))
    for group in [[m] for m in models] + [models]:
        accepted = Counter()
        for row, label in zip(batch, labels, strict=True):
            if all(
                axis[row["id"]][models.index(m)] == "accept"
                for axis in axes
                for m in group
            ):
                accepted[label] += 1
        print(group, accepted, accepted.total())


if __name__ == "__main__":
    report(sys.argv[1], int(sys.argv[2]))
