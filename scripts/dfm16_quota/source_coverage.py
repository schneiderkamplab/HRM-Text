"""Report first-read calibration and gaps in source revision attempts."""

import json
from collections import Counter
from pathlib import Path

ROOT = Path("data/dfm16/quality-revision/quota-01")


def rows(path):
    with path.open() as stream:
        yield from map(json.loads, stream)


def report(root):
    book = root / "verified"
    attempts = Counter()
    for pattern in ("revised_*", "english_revision_*", "missed_en_*"):
        for path in root.glob(f"{pattern}/drafts.jsonl"):
            attempts.update(p["parent"] for p in rows(path))
    results = {"da": Counter(), "en": Counter()}
    missing = []
    for path in sorted(book.glob("source_*/ledger.jsonl")):
        for record in rows(path):
            stats = results[record["lang"]]
            stats["read"] += 1
            if record["votes"] == [["accept", "accept"]] * 2:
                stats["unanimous"] += 1
                if record["manual"] != "pass":
                    stats["unanimous_editor_excluded"] += 1
            if record["action"] in ("edit", "review-disagreement"):
                stats["eligible"] += 1
                count = attempts.pop(record["id"], 0)
                if count > 1:
                    raise ValueError(("repeated first revision", record["id"]))
                if not count:
                    missing.append((record["lang"], record["index"]))
    if attempts:
        raise ValueError(("unexpected revision parents", sorted(attempts)))
    return results, missing


if __name__ == "__main__":
    counts, gaps = report(ROOT)
    for lang, stats in counts.items():
        print(lang, dict(stats))
    print("No revision draft", gaps)
