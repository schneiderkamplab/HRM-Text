"""Freeze the first accepted multi-turn families in registry order, including v2."""

from collections import Counter
from pathlib import Path

from dfm12.io import file_hash
from scripts.dfm16_quota.edition import BOOK, replay
from scripts.dfm16_quota.status import count
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten.edition import export

ROOT = Path("data/dfm16/quality-revision/story5-01")


def main():
    data, _, parent = replay()
    print(count(data), parent, flush=True)
    ROOT.mkdir(exist_ok=True)
    seq = []
    tally = Counter()
    for i, p in enumerate(data):
        lang = p["language"]
        if len(p["messages"]) >= 4 and tally[lang] < 5000:
            tally[lang] += 1
            seq.append((i, p))
    assert count([p for i, p in seq]) == {"da": 5000, "en": 5000}
    assert count(data[:395]) == {"da": 116, "en": 201}
    immutable_rows(
        ROOT / "selection.jsonl",
        [
            {
                "order": i,
                "id": p["id"],
                "language": p["language"],
                "family": p["family"],
                "existing": i < 395,
                "targets": len(p["messages"]) // 2,
            }
            for i, p in seq
        ],
    )
    immutable(
        ROOT / "origin.json",
        {
            "receipt": next(
                f.name
                for f in sorted(BOOK.glob("*.jsonl"), reverse=True)
                if file_hash(f) == parent
            ),
            "sha256": parent,
            "selection": file_hash(ROOT / "selection.jsonl"),
        },
    )
    export([p for i, p in seq], ROOT / "selected")


if __name__ == "__main__":
    main()
