"""Report Danish first-revision votes including batches with zero admissions."""

from collections import Counter
from pathlib import Path

from scripts.dfm16_quota.source_coverage import ROOT, rows


def indexed(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(("duplicate", key))
        result[key] = value
    return result


def classify(pairs):
    slots = []
    rejected = False
    for axis, pair in zip(("idiom", "logic"), pairs, strict=True):
        if len(pair) != 2:
            raise ValueError(pair)
        for i, vote in enumerate(pair, 1):
            if vote is None:
                slots.append(f"{axis}-{i}")
            elif vote == "reject":
                rejected = True
            elif vote != "accept":
                raise ValueError(vote)
    if rejected:
        return "reject"
    return "missing " + " ".join(slots) if slots else "unanimous"


def report(root=ROOT, here=Path(__file__).parent):
    result = Counter()
    for path in sorted(root.glob("revised_*/drafts.jsonl")):
        folder = path.parent
        labels = (here / f"{folder.name}-review.txt").read_text().splitlines()
        manual = indexed(
            (f"{lang}-{number}", decision)
            for lang, number, decision, _ in (line.split(maxsplit=3) for line in labels)
        )
        drafts = indexed((row["id"], row["seed_id"]) for row in rows(path))
        votes = [
            indexed(
                (row["id"], row["votes"]) for row in rows(folder / axis / "votes.jsonl")
            )
            for axis in ("idiom", "logic")
        ]
        if any(group.keys() != drafts.keys() for group in votes):
            raise ValueError(("vote coverage", folder))
        for key, seed in drafts.items():
            result[manual.pop(seed), classify([group[key] for group in votes])] += 1
        if manual:
            raise ValueError(("extra labels", folder))
    return result


if __name__ == "__main__":
    for key, count in sorted(report().items()):
        print(*key, count)
